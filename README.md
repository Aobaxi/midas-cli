# midas-cli

MIDAS Civil NX 的命令行入口。不点界面，也不做 GUI 自动化，直接调官方 Open API。

```bash
python midas_cli.py summary                        # 模型里有什么，每张表多少条
python midas_cli.py get NODE                       # 读节点表
python midas_cli.py post ELEM @elems.json          # 批量建单元
python midas_cli.py result BEAMFORCE @bf.json      # 取梁单元内力
```

建模、查表、跑分析、取结果各是一行命令，所以 AI agent 也能直接拿来用——不用写 Python，不用记 SDK 类名，`--help` 看完就能上手。

## 为什么不点界面

Midas 的界面自动化太脆。控件树经常取不到，弹个模态框能把整条标签条弄失灵，坐标偏一点就点错地方。

从 NX 开始官方带了 Open API（`/db/*`、`/ope/*`、`/post/*`、`/view/*`），一条 HTTP 请求就能读写模型。包成 CLI 比直接用 SDK 又多一层好处：每条命令都是一个自描述的工具。

## 装

```bash
pip install midas-nx
```

`midas_nx` 是第三方 MIT 开源 SDK（[MIDAS-API-NX-SDK](https://github.com/Dennis5882/MIDAS-API-NX-SDK)），不是 MIDAS 官方产品。

把仓库里的 `midas_cli.py` 放到任意位置，然后存 key：

```bash
python midas_cli.py key <你的 MAPI-Key>
```

MAPI-Key 在 Midas 里打开「工具 → API 设置」生成。默认存到 `~/.dsh/midas-agent/config.json`，也可以用环境变量 `MIDAS_MAPI_KEY`。

要连别的环境，改配置文件：

```json
{"mapi_key": "...", "base_url": "https://moa-engineers.midasit.com:443/civil", "product": "civil"}
```

## 一次完整的活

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

JSON 参数写起来烦的话，存成文件用 `@` 引进去，上面第 3、5 步就是这么干的。

## 命令

| 命令 | 作用 |
| --- | --- |
| `status` | 验证连接 |
| `key <KEY>` | 保存 MAPI-Key |
| `opt` | 看当前配置，key 打码 |
| `summary` | 节点 / 单元 / 材料 / 截面 / 荷载 / 施工阶段各多少条 |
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

## 会绊脚的地方

结果表结构随 Midas 版本变，`result` 的 JSON 参数得照当前版本的 API 文档写，别照抄别人的例子。

`summary` 是逐表请求的，每张之间停 150ms，模型大了会慢一点。这是为了不触发限流，不是卡了。

只支持 Civil NX 的 API 路径。Gen NX 得改 `base_url` 和表名。

## License

MIT
