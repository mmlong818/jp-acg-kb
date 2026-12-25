# 统计数据

统计时间范围 2018–2026。统计数据是知识库条目的佐证：某个元素近几年是热是冷、偏男性向还是女性向、有哪些先例。

## 怎么用

| 想知道 | 去哪看 |
|---|---|
| 最近什么在涨、什么在退 | 浏览页「趋势」，可切换 なろう榜 / 动画 / 漫画 / 轻小说、男性向 / 女性向 |
| 某个元素的历年走势、性别倾向、代表作 | 「元素库」，点开一行 |
| 一个「题材 + 世界观 + 角色 + 套路」的组合有没有先例、表现如何、通常还搭什么 | 「组合审查」 |
| 男性向 / 女性向作品里常见的人设 | 「元素库 → 视觉小说角色」 |
| 日本读者自己投出来的榜、付费平台的年榜、短剧市场事实 | 「榜单」 |
| 让 AI 写剧本时检索 | 直接查 SQLite，见下方表结构与示例；或接 MCP（见 [mcp.md](mcp.md)） |

## 数据来源

| 来源 | 取了什么 | 代表谁的口味 |
|---|---|---|
| AniList GraphQL API | 2018 年以来日本原产动画、漫画（人气前 5000）、轻小说（前 500）；社区标注的题材标签（带 0–100 相关度）、评分、收藏人数、每部作品收藏数前 5 的角色 | 全球动画观众；标签描述的是作品内容本身 |
| 小説家になろう 官方 API | 2018Q1 至今每个季度榜前 300 名 + 各类型累计评分前 500；作者自填关键词、评分（作者简介只在本地库里用于标签统计，不公开展示） | 日本本土 Web 小说读者（「なろう系」原作的源头） |
| Wikimedia Pageviews API | 作品对应的日文维基条目 2018 年以来每年浏览量 | 日本本土关注度 |
| VNDB API | 2018 年以来日本原创视觉小说（美少女 / 乙女 / BL 游戏）的角色与人设属性 | 核心向玩家；用来看分性别受众的角色人设 |
| 日文维基百科榜单条目 | このライトノベルがすごい!、次にくるマンガ大賞、このマンガがすごい!、マンガ大賞、電子コミック大賞、ネット流行語100、アニメ流行語大賞、全国書店員が選んだおすすめコミック | 日本读者、书店店员、网民投票 |
| 平台年榜与行业报道 | LINEマンガ、ピッコマ、めちゃコミック、コミックシーモア、ebookjapan、まんが王国 年榜；日本短剧 / AI 动画短剧 / 市场规模 / 用户调查的事实条目，每条带来源链接 | 日本付费用户 |

pixiv 百科事典、TV Tropes 禁止 AI 爬虫，niconico 大百科、アニヲタWiki 拒绝脚本访问，未纳入。

## 表结构

数据库 `data/jp_acg.db`（SQLite）不随仓库分发，按 [rebuild.md](rebuild.md) 生成。知识库的 `kb_entries`、`kb_entry_tags` 两张表见 [knowledge-base.md](knowledge-base.md)。

| 表 | 内容 |
|---|---|
| `works` | AniList 作品：标题、媒介、年份、原作类型、人气、评分、受众、日文维基条目与累计浏览量 |
| `tags` | 所有来源的标签 / 关键词 / 属性，统一归到 `dim`：题材 / 世界观 / 角色 / 套路（另有 受众、未分类），带中文名 |
| `work_tags` | 作品 × 标签，`rank` 为相关度 |
| `characters` | 每部作品收藏数最高的 5 个角色 |
| `wiki_views` | 日文维基条目 × 年 浏览量 |
| `narou_novels` / `narou_novel_tags` / `narou_rank` | なろう作品、关键词、季度榜席位 |
| `vns` / `vn_chars` / `vn_char_tags` | 视觉小说、角色、角色属性 |
| `awards` / `platform_rankings` / `market_facts` | 榜单、平台年榜、市场事实 |
| `tag_year_stats` | 预计算：标签 × 范围（anime / manga / novel / narou_rank / vn_char）× 受众 × 年 的数量与占比 |

## 查询示例

女性向なろう榜里近三年占比最高的套路：

```sql
SELECT t.name_zh, t.name, ROUND(AVG(s.share)*100,1) AS pct
FROM tag_year_stats s JOIN tags t ON t.id = s.tag_id
WHERE s.scope='narou_rank' AND s.audience='女性向' AND s.year>=2024 AND t.dim='套路'
GROUP BY t.id ORDER BY pct DESC LIMIT 20;
```

同时带「恶役千金」和「复仇」的动画：

```sql
SELECT w.title_ja, w.year, w.popularity, w.jawiki_views FROM works w
WHERE w.medium='anime'
  AND w.id IN (SELECT work_id FROM work_tags wt JOIN tags t ON t.id=wt.tag_id WHERE t.name='Villainess' AND wt.rank>=50)
  AND w.id IN (SELECT work_id FROM work_tags wt JOIN tags t ON t.id=wt.tag_id WHERE t.name='Revenge' AND wt.rank>=50)
ORDER BY w.popularity DESC;
```

## 口径与局限

- **AniList 的人气是全球用户**，偏海外。看日本本土反应用日文维基浏览量、なろう、榜单。
- **日文维基浏览量是系列级**：多季动画、剧场版归到同一个系列条目；按标题匹配，冷门作品匹配率低。
- **男性向 / 女性向是规则推断**，不是来源自带字段。AniList：带 Shoujo / Josei / Boys' Love / Male Harem / Villainess 标签记女性向；带 Shounen / Seinen / Female Harem 标签或 Ecchi 类型记男性向；其余未标注（超过一半）。なろう：关键词含「女主人公」或属于异世界〔恋爱〕类型记女性向；含「男主人公」「ハーレム」记男性向。规则在 `scripts/build_db.py`。
- **占比的分母是抓到的作品**，不是全部作品。漫画受 AniList 接口上限只取人气前 5000；近两年的漫画、轻小说数量偏少（新作人气还没积累起来）。
- **相关度低于 50 的 AniList 标签不计入统计**（视为沾边）。成人向标签分类与制作技术类标签不入库。
- **なろう关键词是作者自填**，写法不统一；高频词已人工合并同义写法并归类，低频词保留在「未分类」。已删除的作品取不到详情。
- **平台年榜与市场事实由子 agent 从公开报道转录**，各平台各年份覆盖不齐；少数条目只有搜索摘要、没读到原文，使用前请点来源核对。
- **统计数据回答「日本二次元受众喜欢什么故事元素」**，不直接说明某个写法好不好；编剧用法是分析判断。
