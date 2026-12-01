# midas-cli

![Language](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)
![CI](https://github.com/Aobaxi/midas-cli/actions/workflows/ci.yml/badge.svg)

MIDAS Civil NX 的命令行入口。不走界面，也不做 GUI 自动化，直接调官方 Open API（HTTP）。建模、查表、跑分析、取结果各是一行命令，所以 AI agent 也能直接拿来用。

```
python midas_cli.py summary                       # 模型概览，每张表多少条
python midas_cli.py get NODE                      # 读节点表
python midas_cli.py post ELEM '{"Assign":{...}}'  # 批量建单元
python midas_cli.py result BEAMFORCE '{...}'      # 取梁单元内力
```

## 为什么不是 GUI 自动化

Midas 的界面自动化太脆。控件树经常取不到，弹个模态框能把整条标签条弄失灵，坐标偏一点就点错地方。而 NX 开始官方就带了 Open API（`/db/*`、`/ope/*`、`/post/*`、`/view/*`），一条 HTTP 请求就能读写模型。

包成 CLI 比直接用 SDK 又多一层好处：每条命令都是一个自描述的工具。大模型不用写 Python，也不用记 SDK 的类名，`--help` 看完就能用。

## 安装

```bash
pip install midas-nx
```

`midas_nx` 是第三方的 MIT 开源 SDK（[MIDAS-API-NX-SDK](https://github.com/Dennis5882/MIDAS-API-NX-SDK)），不是 MIDAS 官方产品。

然后把仓库里的 `midas_cli.py` 放到任意位置，存一下 key：

```bash
python midas_cli.py key <你的 MAPI-Key>
```

MAPI-Key 在 Midas 里打开「工具 → API 设置」就能生成。key 默认落在 `~/.dsh/midas-agent/config.json`，也可以用环境变量 `MIDAS_MAPI_KEY`。

想连别的环境：

```json
{"mapi_key": "...", "base_url": "https://moa-engineers.midasit.com:443/civil", "product": "civil"}
```

## 命令

| 命令 | 作用 |
| --- | --- |
| `status` | 验证连接 |
| `key <KEY>` | 保存 MAPI-Key |
| `opt` | 看当前配置，key 打码 |
| `summary` | 节点 / 单元 / 材料 / 截面 / 荷载 / 施工阶段各有多少条 |
| `get <TABLE>` | 读任意 `/db/<TABLE>` |
| `post <TABLE> <JSON>` | 新增 |
| `put <TABLE> <JSON>` | 修改 |
| `del <TABLE> 3,4` | 按 id 删除 |
| `op <CMD> <JSON>` | 走 `/ope/*`，比如 `ANALYSIS` |
| `result <CMD> <JSON>` | 走 `/post/*`，比如 `BEAMFORCE` |
| `view <CMD> <JSON>` | 走 `/view/*` |
| `raw <METHOD> <PATH> [JSON]` | 任意请求 |
| `--out out.json` | 结果写文件，中文多的时候更稳 |
| `--max N` | 返回行数上限，默认 500 |
| `--raw` | 原样打印，不截断 |

JSON 参数支持 `@file.json` 从文件读：

```bash
python midas_cli.py post ELEM @elems.json
```

## 一个完整流程

```bash
# 1. 看模型里有什么
python midas_cli.py summary --out model.json

# 2. 读节点，对一下坐标
python midas_cli.py get NODE --max 20

# 3. 建单元
python midas_cli.py post ELEM '{"Assign":{"1":{"ID":1,"TYPE":"BEAM","MATL":1,"SECT":1,"NODE":[1,2]}}}'

# 4. 跑分析
python midas_cli.py op ANALYSIS '{"ANALYSIS":{"CASE":["STL1"],"EXECUTE":true}}'

# 5. 取结果
python midas_cli.py result BEAMFORCE '{"Argument":{"BEAMFORCE":[{"ELEM":1,"LCNAME":"STL1"}]}}'
```

## 限制

结果表结构会随 Midas 版本变，`result` 的 JSON 参数得照着当前版本的 API 文档写。

`summary` 是逐表请求的，每张表之间停 150ms，模型大了会慢一些。这是为了不触发限流。

只支持 Civil NX 的 API 路径。Gen NX 得改 `base_url` 和表名。

## License

MIT
