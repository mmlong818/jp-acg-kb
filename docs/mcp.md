# 作为 MCP 使用

`mcp/server.py` 是一个 stdio MCP 服务器，只用 Python 标准库（3.9+），不需要装依赖。在仓库里运行时读 `web/data.js`；把这一个文件单独拷走也能用，首次调用时会从在线浏览页下载数据并缓存 7 天（环境变量 `JP_ACG_KB_DATA` 可指定数据文件）。

## 接入

Claude Code：

```bash
claude mcp add jp-acg-kb -- python /path/to/jp-acg-kb/mcp/server.py
```

Claude Desktop 等用 JSON 配置的客户端：

```json
{"mcpServers": {"jp-acg-kb": {"command": "python", "args": ["/path/to/jp-acg-kb/mcp/server.py"]}}}
```

## 工具

| 工具 | 用途 |
|---|---|
| `kb_search` | 按中 / 日 / 英关键词搜条目，可按模块、档位筛选；默认不含存档条目（`archived=true` 时包括） |
| `kb_get` | 按 id 或名称取一个条目全文（含来源链接） |
| `kb_context` | 把最多 12 个条目打包成一份创作参考，直接放进写剧本的上下文 |
| `kb_pack` | 角色原型创作包：给一个原型（如 傲娇 / ツンデレ），按条目互链和正文提及挑出相配的语言、行为、套路条目，连同原型一起打包，每条附关联理由 |
| `kb_dimensions` | 列出模块、子类、依据等级与条目数 |
| `trend_tag` | 某标签 2018 年以来在动画、漫画、なろう中的逐年占比（分男性向 / 女性向） |
| `market_facts` | 短剧 / AI 动画市场事实、漫画平台年榜、奖项榜单，带来源链接 |

返回内容末尾附署名行；转载请保留。

## 名称解析

`kb_get`、`kb_context`、`kb_pack` 按名称找条目，以及 `kb_pack` 跟随条目互链时，用的是和浏览页同一套规则：中文正式名优先，其次别名、日文名；互链里的名字对应的条目已存档时不算链接。按名称找条目时，这套规则找不到还会忽略大小写、空格和标点再试一次（含英文名）。

页面（`web/index.html` 的 `KBN`、`kbLink`）和服务器（`mcp/server.py` 的 `lookup`、`resolve`、`find`）各有一份实现，改了其中一边之后核对一遍：

```bash
python -X utf8 scripts/check_mcp_resolve.py   # 需要 node；有不一致时退出码为 1
```
