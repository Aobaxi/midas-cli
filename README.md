# midas-cli

![Language](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)
![CI](https://github.com/Aobaxi/midas-cli/actions/workflows/ci.yml/badge.svg)
![Status](https://img.shields.io/badge/status-active-brightgreen)

MIDAS Civil NX 的命令行桥。**不点界面、不开 GUI 自动化**，直接走官方 Open API（HTTP），把建模、查表、跑分析、取结果变成一条条命令——所以它能被 AI agent 直接调。

```
python midas_cli.py summary                       # 模型概览：每张表多少条
python midas_cli.py get NODE                      # 读节点表
python midas_cli.py post ELEM '{"Assign":{...}}'  # 批量建单元
python midas_cli.py result BEAMFORCE '{...}'      # 取梁单元内力
```

## 为什么做成 CLI

Midas 的 GUI 自动化很脆：控件树经常取不到、模态框会卡住整条标签条、坐标点偏一点就点错。而 Midas 官方从 NX 开始提供 Open API（`/db/*`、`/ope/*`、`/post/*`、`/view/*`），一条 HTTP 请求就能读写模型。

CLI 比 SDK 多一层的价值：**每一条命令都是一个自描述的工具**，大模型不用写 Python、不用记 SDK 的类名，`--help` 看完就能用。

## 安装

```bash
pip install midas-nx
```

`midas_nx` 是第三方 MIT 开源 SDK（[MIDAS-API-NX-SDK](https://github.com/Dennis5882/MIDAS-API-NX-SDK)），不是 MIDAS 官方产品。

然后把这个仓库的 `midas_cli.py` 放到任意位置。

```bash
python midas_cli.py key <你的 MAPI-Key>
```

MAPI-Key 在 Midas 里开 **工具 → API 设置** 生成。key 存到 `~/.dsh/midas-agent/config.json`（Windows），也可以用环境变量 `MIDAS_MAPI_KEY`。

想连本地或别的环境的 Midas：

```bash
# config.json
{"mapi_key": "...", "base_url": "https://moa-engineers.midasit.com:443/civil", "product": "civil"}
```

## 命令

| 命令 | 作用 |
| --- | --- |
| `status` | 验证连接 |
| `key <KEY>` | 保存 MAPI-Key |
| `opt` | 看当前配置（key 打码） |
| `summary` | 模型概览：节点/单元/材料/截面/荷载/施工阶段各有多少条 |
| `get <TABLE>` | 读任意 `/db/<TABLE>` |
| `post <TABLE> <JSON>` | 新增 |
| `put <TABLE> <JSON>` | 修改 |
| `del <TABLE> 3,4` | 按 id 删除 |
| `op <CMD> <JSON>` | `/ope/*`，如 `ANALYSIS` |
| `result <CMD> <JSON>` | `/post/*`，如 `BEAMFORCE` |
| `view <CMD> <JSON>` | `/view/*` |
| `raw <METHOD> <PATH> [JSON]` | 任意请求 |
| `--out out.json` | 结果写文件（中文多时更稳） |
| `--max N` | 返回行数上限，默认 500 |
| `--raw` | 原样打印，不截断 |

JSON 参数支持 `@file.json` 从文件读：

```bash
python midas_cli.py post ELEM @elems.json
```

## 典型流程

```bash
# 1. 看模型里有什么
python midas_cli.py summary --out model.json

# 2. 读节点，确认坐标
python midas_cli.py get NODE --max 20

# 3. 建单元
python midas_cli.py post ELEM '{"Assign":{"1":{"ID":1,"TYPE":"BEAM","MATL":1,"SECT":1,"NODE":[1,2]}}}'

# 4. 跑分析
python midas_cli.py op ANALYSIS '{"ANALYSIS":{"CASE":["STL1"],"EXECUTE":true}}'

# 5. 取结果
python midas_cli.py result BEAMFORCE '{"Argument":{"BEAMFORCE":[{"ELEM":1,"LCNAME":"STL1"}]}}'
```

## 已知限制

- 结果表结构随 Midas 版本变，`result` 的 JSON 参数得按当前版本的 API 文档写。
- `summary` 逐表请求、每张间隔 150ms，模型大时会慢一点——这是为了避免触发限流。
- 只支持 Civil NX 的 API 路径；Gen NX 要改 `base_url` 和表名。

## License

MIT
