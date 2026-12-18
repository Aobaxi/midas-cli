#!/usr/bin/env python
"""MIDAS Civil NX Open API 命令行桥。

通过 HTTP API 读写 MIDAS 模型。

配置：~/.dsh/midas-agent/config.json
    {"mapi_key": "...", "base_url": "https://moa-engineers.midasit.com:443/civil", "product": "civil"}

用法：
    python midas_cli.py status                 # 验证连接
    python midas_cli.py key <MAPIKEY>          # 保存 key
    python midas_cli.py opt                    # 看当前配置（key 打码）
    python midas_cli.py summary                # 模型概览：各表条数
    python midas_cli.py get NODE               # 读表
    python midas_cli.py post NODE '{"Assign":{...}}'
    python midas_cli.py put  NODE '{...}'
    python midas_cli.py del  NODE 3,4
    python midas_cli.py op   ANALYSIS '{...}'  # /ope/*
    python midas_cli.py result BEAMFORCE '{...}'  # /post/*
    python midas_cli.py view ...               # /view/*
    python midas_cli.py raw GET /db/NODE
    python midas_cli.py --out out.json get NODE   # 结果写文件（中文更稳）

通用参数（放最前）：
    --out PATH     把完整 JSON 写进文件，stdout 只打摘要
    --max N        返回行数上限（默认 500）
    --timeout N    秒（默认 60）
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

CONFIG_DIR = os.path.join(os.path.expanduser("~"), ".dsh", "midas-agent")
CONFIG_PATH = os.path.join(CONFIG_DIR, "config.json")

# 模型概览里关心的表
SUMMARY_TABLES = [
    ("NODE", "节点"), ("ELEM", "单元"), ("MATL", "材料"), ("SECT", "截面"),
    ("STLD", "静力荷载工况"), ("CNLD", "施工阶段荷载"),
    ("CONL", "约束"), ("BODY", "刚体"), ("NGRP", "节点组"), ("EGRP", "单元组"),
    ("BNGR", "边界组"), ("LDGR", "荷载组"), ("LCOM", "荷载组合"),
    ("STAG", "施工阶段"),
]


def load_config() -> dict:
    cfg: dict = {}
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                cfg = json.load(f)
        except Exception:
            cfg = {}
    # 环境变量优先
    if os.getenv("MIDAS_MAPI_KEY"):
        cfg["mapi_key"] = os.getenv("MIDAS_MAPI_KEY")
    if os.getenv("MIDAS_BASE_URL"):
        cfg["base_url"] = os.getenv("MIDAS_BASE_URL")
    return cfg


def save_config(cfg: dict) -> None:
    os.makedirs(CONFIG_DIR, exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


def make_client(args):
    from midas_nx import MidasClient

    cfg = load_config()
    key = cfg.get("mapi_key", "")
    if not key:
        die("还没有 MAPI-Key。先在 Midas 里开「工具 > API 设置」复制，然后 `midas_cli.py key <KEY>` 存下来。")
    product = cfg.get("product", "civil")
    base = cfg.get("base_url") or None
    return MidasClient(
        mapi_key=key,
        base_url=base,
        product=product,
        timeout=args.timeout,
    )


def die(msg: str, code: int = 2):
    print("ERROR: " + msg, file=sys.stderr)
    sys.exit(code)


def table_name(raw: str) -> str:
    raw = raw.strip().strip("/")
    if raw.lower().startswith("db/"):
        raw = raw[3:]
    return raw.upper()


def dump(obj, args, *, failed=False) -> None:
    """输出：--out 写文件，否则 stdout 打（带行数截断）。"""
    text = json.dumps(obj, ensure_ascii=False, indent=1)
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
        key = table_name(args.table) if args.cmd == "get" else None
        n = count_rows(obj, "delete" if args.cmd == "del" else key)
        status = "FAILED" if failed else "OK"
        print(f"{status} -> {args.out}" + (f"  rows={n}" if n is not None else ""))
        return
    print(text)


def count_rows(obj, table=None) -> int | None:
    if not isinstance(obj, dict):
        return None
    for k in (table, "Assign", "DATA", "data", "rows", "summary"):
        v = obj.get(k)
        if isinstance(v, dict):
            return len(v)
        if isinstance(v, list):
            return len(v)
    if obj:
        return len(obj)
    return 0


def trim(obj, limit: int, table=None):
    """把过大的 dict 截断到 limit 条（保持结构）。"""
    if not isinstance(obj, dict):
        return obj
    for k in (table, "Assign", "DATA", "data", "rows"):
        v = obj.get(k)
        if isinstance(v, dict) and len(v) > limit:
            items = list(v.items())[:limit]
            return {**obj, k: dict(items), "_truncated": len(v), "_total": len(v)}
        if isinstance(v, list) and len(v) > limit:
            return {**obj, k: v[:limit], "_truncated": len(v), "_total": len(v)}
    return obj


def parse_json_arg(s: str | None, default=None):
    if s is None:
        return default
    s = s.strip()
    if s.startswith("@"):
        with open(s[1:], "r", encoding="utf-8") as f:
            return json.load(f)
    try:
        return json.loads(s)
    except json.JSONDecodeError as e:
        die(f"JSON 解析失败：{e}")


def main() -> None:
    p = argparse.ArgumentParser(description="MIDAS Civil NX Open API CLI")
    p.add_argument("--out")
    p.add_argument("--max", type=int, default=500)
    p.add_argument("--timeout", type=float, default=60.0)
    p.add_argument("--raw", action="store_true", help="回包原样打印，不截断")

    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status")
    sub.add_parser("opt")
    k = sub.add_parser("key")
    k.add_argument("value", nargs="?")

    sub.add_parser("summary")

    g = sub.add_parser("get")
    g.add_argument("table")

    for name in ("post", "put"):
        s = sub.add_parser(name)
        s.add_argument("table")
        s.add_argument("json")

    d = sub.add_parser("del")
    d.add_argument("table")
    d.add_argument("ids")

    for name in ("op", "result", "view", "doc"):
        s = sub.add_parser(name)
        s.add_argument("command")
        s.add_argument("json", nargs="?", default=None)

    r = sub.add_parser("raw")
    r.add_argument("method")
    r.add_argument("path")
    r.add_argument("json", nargs="?", default=None)

    args = p.parse_args()
    if args.max < 1:
        p.error("--max must be a positive integer")
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    if args.cmd == "key":
        cfg = load_config()
        if args.value:
            cfg["mapi_key"] = args.value.strip()
            cfg.setdefault("base_url", "https://moa-engineers.midasit.com:443/civil")
            cfg.setdefault("product", "civil")
            save_config(cfg)
            print("已保存 MAPI-Key 到 " + CONFIG_PATH)
        else:
            print(json.dumps({}, ensure_ascii=False))
        return

    if args.cmd == "opt":
        cfg = load_config()
        key = cfg.get("mapi_key", "")
        masked = "(已设置)" if key else "(空)"
        print(json.dumps({
            "config": CONFIG_PATH,
            "mapi_key": masked,
            "base_url": cfg.get("base_url", "(默认 https://moa-engineers.midasit.com:443/civil)"),
            "product": cfg.get("product", "civil"),
        }, ensure_ascii=False, indent=2))
        return

    client = make_client(args)

    if args.cmd == "status":
        try:
            r = client.verify_connection()
            print(json.dumps(r, ensure_ascii=False, indent=2))
        except Exception as e:
            die(f"{type(e).__name__}: {e}", 1)
        return

    if args.cmd == "summary":
        out = {}
        for t, label in SUMMARY_TABLES:
            try:
                r = client.request("GET", f"/db/{t}", timeout=args.timeout)
                n = count_rows(r, t)
                out[t] = {"label": label, "count": n}
            except Exception as e:
                out[t] = {"label": label, "error": str(e)[:120]}
            time.sleep(0.15)
        dump({"summary": out}, args)
        return

    if args.cmd == "get":
        t = table_name(args.table)
        r = client.request("GET", f"/db/{t}", timeout=args.timeout)
        if not args.raw and not args.out:
            r = trim(r, args.max, t)
        dump(r, args)
        return

    if args.cmd in ("post", "put"):
        t = table_name(args.table)
        body = parse_json_arg(args.json, {})
        r = client.request(args.cmd.upper(), f"/db/{t}", body, timeout=args.timeout)
        dump(r, args)
        return

    if args.cmd == "del":
        t = table_name(args.table)
        res = []
        for one in args.ids.split(","):
            one = one.strip()
            if not one:
                continue
            try:
                r = client.request("DELETE", f"/db/{t}/{one}", timeout=args.timeout)
                if isinstance(r, dict) and r.get("error"):
                    res.append({"id": one, "ok": False, "error": str(r["error"])[:200]})
                else:
                    res.append({"id": one, "ok": True, "resp": r})
            except Exception as e:
                res.append({"id": one, "ok": False, "error": str(e)[:200]})
        failed = any(not row["ok"] for row in res)
        dump({"delete": res}, args, failed=failed)
        if failed:
            raise SystemExit(1)
        return

    if args.cmd in ("op", "result", "view", "doc"):
        prefix = {"op": "/ope/", "result": "/post/", "view": "/view/", "doc": "/doc/"}[args.cmd]
        cmd = args.command.strip().lstrip("/")
        if prefix.strip("/") + "/" in cmd:
            path = "/" + cmd
        else:
            path = prefix + cmd.upper()
        body = parse_json_arg(args.json, {})
        method = "POST"
        r = client.request(method, path, body, timeout=max(args.timeout, 300.0))
        dump(r, args)
        return

    if args.cmd == "raw":
        body = parse_json_arg(args.json, None)
        r = client.request(args.method.upper(), args.path, body, timeout=max(args.timeout, 300.0))
        dump(r, args)
        return


if __name__ == "__main__":
    main()
