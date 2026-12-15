# 猫叔的日式二次元创作仓库

日番与轻小说的**编剧知识库**，供本人写轻小说和动画剧本时查用。主体是 828 个百科式条目，分为八个模块：术语、形式类型、世界观、角色、语言、行为、套路、编剧结构；讲清一个概念是什么、怎么来的、由什么构成、通常怎么用、有哪些变体。其中 653 条为现役，175 条与日番、轻小说编剧关系不大、信息量低或重复，标为存档（仍在库里，默认不显示）。统计数据（近几年是热是冷、男性向还是女性向、有哪些先例）作为条目的佐证。语言、行为两个模块和其余模块的缺口按 `data/kb/WRITING_GUIDE.md` 的规划分批补写。

- **数据库**：`data/jp_acg.db`（SQLite，人和程序都能查）
- **浏览页**：`web/index.html`，双击打开即可（数据在同目录的 `data.js`）
- **统计时间范围**：2018–2026
- **MCP 服务器**：`mcp/server.py`，让 Claude 等 AI 客户端直接检索条目、打包创作参考（见下文「作为 MCP 使用」）
- **许可**：CC BY-NC 4.0——转载、改编须署名，不可商用（见 `LICENSE`）

> 仓库里**不含** `data/jp_acg.db`、`data/raw/` 的 API 原始数据和 `data/kb/sources/` 的百科原文（体积大，且是他站内容）。知识库条目在 `data/kb/entries/*.json`，可直接读；要得到 SQLite 成品，按文末「重新采集」跑一遍。仓库为私有，浏览页只在本地打开。

## 知识库

表 `kb_entries`，每条一个概念；浏览页首页「知识库」可按模块、状态、依据等级筛选和搜索。

| 字段 | 内容 |
|---|---|
| `name_zh` / `name_ja` / `name_en` / `aliases` | 中日英名称与别名 |
| `module` / `sub` | 模块（术语 / 形式类型 / 世界观 / 角色 / 语言 / 行为 / 套路 / 编剧结构）与子类（世界观分原型 / 子系统，形式类型分题材类型 / 媒介形式 / 受众分区）。归类规则在 `scripts/kb_modules.py` |
| `status` / `merged_into` | 现役 / 存档；重复条目的 `merged_into` 指向保留的条目 |
| `dims` / `tier` | 原始维度（题材 / 世界观 / 角色 / 套路 / 技法，模块据此归类）；A = 深写（497 条，约 500–900 字），B = 简写（331 条，约 200–400 字） |
| `media` | 取材媒介：漫画（49）/ 游戏（55）/ 日剧（46）/ 通用（64）。按媒介追加的 200 条（id 以 `m` 开头）和 14 条与之重名的原有条目有值；清单在 `scripts/build_concepts_media.py`，人工拟定，没有库内走势数据 |
| `definition` `origin` `elements` `structure` `variants` `combos` `works` `parents` `related` | 事实项：定义、起源演变、构成要素、典型结构、变体、常见搭配、来源点名的代表作、上位与相关概念。只写取材原文里有的内容 |
| `appeal` `pitfalls` `usage_anime` `usage_novel` | 分析项：受众诉求、雷点与疲劳点、编剧用法（动画 / 轻小说）。是结合库内数据做的判断，不是来源原文。编剧用法尚待补写，原先的「短剧适配」已停用 |
| `grounding` | 依据等级：`百科`（738 条，有百科正文可依）/ `定义`（76 条，只有标签库的一两句定义）/ `通识`（14 条，没有可用来源，按通行理解写，使用前请核对） |
| `sources` | 实际用到的来源与链接 |
| `pixiv_illust` / `pixiv_novel` | pixiv 同名标签的插画数、小说数 |

`kb_entry_tags` 把条目关联到统计库里的标签，可以连到 `tag_year_stats` 看走势。

示例：给 AI 写剧本时取一个套路的完整说明

```sql
SELECT name_zh, definition, structure, variants, pitfalls, short_drama
FROM kb_entries WHERE name_ja='ざまぁ' OR aliases LIKE '%ざまぁ%';
```

**取材来源**：萌娘百科、同人用語の基礎知識、日文维基百科（概念条目，以及「なろう系」「悪役令嬢」等约 100 个类型学总论条目的相关段落）、pixiv 标签（一句话释义与作品量）、AniList 与 VNDB 的属性定义、All The Tropes（TV Tropes 的社区分支，CC BY-SA 4.0；用 2024-02 的公开整站备份离线匹配，388 条概念据此补充了要素、变体和代表作）。各来源都只用于提炼概念、模式与事实，条目以中文自行撰写，未翻译或改编原文。pixiv 百科事典和 TV Tropes 在 robots.txt 里明确禁止 AI 爬虫，niconico 大百科与アニヲタWiki 拒绝脚本访问，均未纳入，也没有绕过。

**读条目时要知道的**

- 条目由模型按 `data/kb/WRITING_GUIDE.md` 撰写，没有人工逐条校对。事实项要求只依据取材原文；入库时把在原文里找不到的代表作名剔除了（共 60 个），但年份、人名等其他细节没有做同样的机检。
- 萌娘百科和日文维基有不少同名异义条目（查「冒险」取到一首歌）。撰写时已要求丢弃，这类概念因此只剩一句定义可依，写得薄。
- 日文名与别名有一部分是离线翻译，冷门概念没有联网核对。
- B 档长尾条目（多为角色性格、运动项目等属性）用较小的模型撰写，质量低于 A 档。
- 概念之间的内部链接只有约一半能对上库内条目，其余以纯文字显示。

## 作为 MCP 使用

`mcp/server.py` 是一个 stdio MCP 服务器，只用 Python 标准库（3.9+），不需要装依赖。在仓库里运行时读 `web/data.js`；把这一个文件单独拷走使用时，用环境变量 `JP_ACG_KB_DATA` 指定 `data.js` 的路径。

Claude Code：

```bash
claude mcp add jp-acg-kb -- python /path/to/jp-acg-kb/mcp/server.py
```

Claude Desktop 等用 JSON 配置的客户端：

```json
{"mcpServers": {"jp-acg-kb": {"command": "python", "args": ["/path/to/jp-acg-kb/mcp/server.py"]}}}
```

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

## 许可

本仓库全部内容以 [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/deed.zh-hans) 发布：转载、改编须署名「猫叔的日式二次元创作仓库」并附仓库链接，不得用于商业目的。条目引用的第三方来源、作品名、榜单记录等权利归各自权利人。

## 统计数据怎么用

| 想知道 | 去哪看 |
|---|---|
| 最近什么在涨、什么在退 | 浏览页「趋势」，可切换 なろう榜 / 动画 / 漫画 / 轻小说、男性向 / 女性向 |
| 某个元素的历年走势、性别倾向、代表作 | 「元素库」，点开一行 |
| 一个「题材 + 世界观 + 角色 + 套路」的组合有没有先例、表现如何、通常还搭什么 | 「组合审查」 |
| 男性向 / 女性向作品里常见的人设 | 「元素库 → 视觉小说角色」 |
| 日本读者自己投出来的榜、付费平台的年榜、短剧市场事实 | 「榜单」 |
| 让 AI 写剧本时检索 | 直接查 SQLite，见下方表结构与示例 |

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

示例：女性向なろう榜里近三年占比最高的套路

```sql
SELECT t.name_zh, t.name, ROUND(AVG(s.share)*100,1) AS pct
FROM tag_year_stats s JOIN tags t ON t.id = s.tag_id
WHERE s.scope='narou_rank' AND s.audience='女性向' AND s.year>=2024 AND t.dim='套路'
GROUP BY t.id ORDER BY pct DESC LIMIT 20;
```

示例：同时带「恶役千金」和「复仇」的动画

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

## 重新采集

只依赖 Python 3 标准库，无第三方包。

```bash
cd scripts
python fetch_anilist.py ANIME 200 && python fetch_anilist.py NOVEL 40 && python fetch_anilist.py MANGA 100
python fetch_narou.py
python fetch_vndb.py
python fetch_wikidata.py
python fetch_pageviews.py      # Wikimedia 对脚本限流，较慢
python build_db.py             # data/raw/*.json + data/kb/entries/*.json -> data/jp_acg.db
python export_web.py           # data/jp_acg.db -> web/data.js
```

知识库的重做步骤（概念表 → 取材 → 打包 → 撰写 → 入库）：

```bash
python build_concepts.py                       # 从库内标签合并出 data/kb/concepts.json（日文名在 names.json）
python build_concepts_media.py                 # 追加漫画/游戏/日剧/通用技法的概念（m001…），要增删就改这个文件里的清单
for s in defs moegirl doujin pixiv jawiki umbrella; do python fetch_kb_sources.py $s; done   # jawiki 与 umbrella 同主机，不要并发
python prepare_kb_batches.py                   # 打包成 data/kb/batches/A01.. B01.. M01..
# 每个批次交给模型按 data/kb/WRITING_GUIDE.md 撰写，输出到 data/kb/entries/<批次>.json
python build_db.py && python export_web.py
```

用 All The Tropes 补充条目（修订批次 R01..，入库时覆盖同 id 的旧条目）：

```bash
# 先从 https://huggingface.co/datasets/UBC-SLIME/allthetropes 下载 wikiteam/allthetropesorg.tar.gz（约 650MB，放在仓库外）
python att_index.py <allthetropesorg.tar.gz> <att.db>   # 解析成本地 SQLite 索引
python att_match.py propose <att.db>      # 生成 data/kb/att/prop_in_*.json；交给模型按 TV Tropes 命名提候选标题，输出 prop_out_*.json
python att_match.py candidates <att.db>   # 核对标题是否存在，生成 cand_*.json；交给模型判断是否同一概念，输出 ok_*.json
python att_match.py extract <att.db>      # 抽取正文到 data/kb/sources/att/
python att_match.py batches <att.db>      # 生成 data/kb/batches/R*.json，按 WRITING_GUIDE.md「修订条目」一节撰写
python build_db.py && python export_web.py
```

只改某个条目：直接编辑 `data/kb/entries/` 里对应的 JSON，再跑最后一行。

`data/raw/jp_awards.json`、`jp_platform_rankings.json`、`jp_market_facts.json` 是转录结果，没有对应的采集脚本，更新需重新转录。

标签的维度归类与中文名在 `scripts/taxonomy_anilist.py`、`taxonomy_narou.py`、`taxonomy_vndb.py`，可直接改后重跑 `build_db.py`。

示例：取出编剧结构模块的现役条目

```sql
SELECT name_zh, name_ja, definition, structure FROM kb_entries
WHERE module='编剧结构' AND status='现役' ORDER BY weight DESC;
```
