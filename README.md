# 猫叔的日式二次元创作仓库

日番与轻小说的**编剧知识库**，供本人写轻小说和动画剧本时查用。主体是 1144 个百科式条目，讲清一个概念是什么、怎么来的、由什么构成、通常怎么用、有哪些变体；统计数据（近几年是热是冷、男性向还是女性向、有哪些先例）作为条目的佐证。

**在线浏览：<https://mmlong818.github.io/jp-acg-kb/>**

## 里面有什么

- **知识库**：八个模块——术语、形式类型、世界观、角色、语言、行为、套路、编剧结构。969 条为现役；175 条与日番、轻小说编剧关系不大、信息量低或重复，标为存档（仍在库里，默认不显示）。条目在 `data/kb/entries/*.json`，撰写规范见 [`data/kb/WRITING_GUIDE.md`](data/kb/WRITING_GUIDE.md)。
- **统计数据**：2018–2026 年动画、漫画、轻小说、なろう榜、视觉小说角色的标签走势，以及日本的奖项榜单、平台年榜和市场事实。
- **浏览页**：`web/index.html`，可以查知识库、趋势、元素库、组合审查、作品、なろう、角色和榜单。
- **MCP 服务器**：`mcp/server.py`，让 Claude 等 AI 客户端直接检索条目、打包创作参考。

## 快速上手

**浏览**：打开上面的在线地址；或克隆仓库后双击 `web/index.html`（数据在同目录的 `data.js`，不需要服务器）。

**接入 AI 客户端**：MCP 服务器只用 Python 3.9+ 标准库，不需要装依赖。

```bash
claude mcp add jp-acg-kb -- python /path/to/jp-acg-kb/mcp/server.py
```

其他客户端的配置和七个工具的用途见 [docs/mcp.md](docs/mcp.md)。

**用 SQL 查**：仓库里不含 SQLite 成品 `data/jp_acg.db`，先按 [docs/rebuild.md](docs/rebuild.md) 生成，然后：

```sql
SELECT name_zh, definition, structure, variants, pitfalls, usage_anime, usage_novel
FROM kb_entries WHERE name_ja='ざまぁ' OR aliases LIKE '%ざまぁ%';
```

## 文档

| 文档 | 内容 |
|---|---|
| [docs/knowledge-base.md](docs/knowledge-base.md) | 条目字段、取材来源、读条目时要知道的 |
| [docs/mcp.md](docs/mcp.md) | MCP 服务器的接入方式与工具 |
| [docs/statistics.md](docs/statistics.md) | 统计数据怎么用、数据来源、表结构、口径与局限 |
| [docs/rebuild.md](docs/rebuild.md) | 重新采集统计数据、重做知识库、更新在线浏览页 |

## 使用前要知道的

- 条目由模型按规范撰写，没有人工逐条校对。81 条依据等级为「通识」的条目没有可用来源，使用前请核对。
- 定义、起源、结构等事实项只依据取材原文；受众诉求、雷点、编剧用法是分析判断，不是来源原文。
- 各来源只用于提炼概念、模式与事实，条目以中文自行撰写，未翻译或改编原文。
- 统计数据回答「日本二次元受众喜欢什么故事元素」，不直接说明某个写法好不好。

## 许可

本仓库全部内容以 [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/deed.zh-hans) 发布：转载、改编须署名「猫叔的日式二次元创作仓库」并附仓库链接，不得用于商业目的（见 [`LICENSE`](LICENSE)）。条目引用的第三方来源、作品名、榜单记录等权利归各自权利人。
