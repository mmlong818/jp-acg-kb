# 知识库

表 `kb_entries`，每条一个概念；浏览页首页「知识库」可按模块、状态、依据等级筛选和搜索。条目源文件在 `data/kb/entries/*.json`，撰写规范见 [`data/kb/WRITING_GUIDE.md`](../data/kb/WRITING_GUIDE.md)。

## 字段

| 字段 | 内容 |
|---|---|
| `name_zh` / `name_ja` / `name_en` / `aliases` | 中日英名称与别名 |
| `module` / `sub` | 模块（术语 / 形式类型 / 世界观 / 角色 / 语言 / 行为 / 套路 / 编剧结构）与子类（世界观分原型 / 子系统，形式类型分题材类型 / 媒介形式 / 受众分区）。归类规则在 `scripts/kb_modules.py` |
| `status` / `merged_into` | 现役 / 存档；重复条目的 `merged_into` 指向保留的条目 |
| `dims` / `tier` | 原始维度（题材 / 世界观 / 角色 / 套路 / 技法，模块据此归类）；A = 深写（646 条，约 500–900 字），B = 简写（498 条，约 200–400 字） |
| `media` | 取材媒介：漫画（49）/ 游戏（55）/ 日剧（46）/ 通用（64）。按媒介追加的 200 条（id 以 `m` 开头）和 14 条与之重名的原有条目有值；清单在 `scripts/build_concepts_media.py`，人工拟定，没有库内走势数据 |
| `definition` `origin` `elements` `structure` `variants` `combos` `works` `parents` `related` | 事实项：定义、起源演变、构成要素、典型结构、变体、常见搭配、来源点名的代表作、上位与相关概念。只写取材原文里有的内容 |
| `appeal` `pitfalls` `usage_anime` `usage_novel` | 分析项：受众诉求、雷点与疲劳点、编剧用法（动画 / 轻小说）。是结合库内数据做的判断，不是来源原文。现役条目的编剧用法已全部写齐，原先的「短剧适配」已停用 |
| `examples` | 自写示范句或示范片段：语言、行为两个模块必有，其余模块可选。日文示范附中文意思，不写原作台词 |
| `grounding` | 依据等级：`百科`（925 条，有百科正文可依）/ `定义`（138 条，只有标签库的一两句定义）/ `通识`（81 条，没有可用来源，按通行理解写，使用前请核对） |
| `sources` | 实际用到的来源与链接 |
| `pixiv_illust` / `pixiv_novel` | pixiv 同名标签的插画数、小说数 |

`kb_entry_tags` 把条目关联到统计库里的标签，可以连到 `tag_year_stats` 看走势（见 [statistics.md](statistics.md)）。

## 查询示例

要先按 [rebuild.md](rebuild.md) 生成 `data/jp_acg.db`。

给 AI 写剧本时取一个套路的完整说明：

```sql
SELECT name_zh, definition, structure, variants, pitfalls, usage_anime, usage_novel
FROM kb_entries WHERE name_ja='ざまぁ' OR aliases LIKE '%ざまぁ%';
```

取出编剧结构模块的现役条目：

```sql
SELECT name_zh, name_ja, definition, structure FROM kb_entries
WHERE module='编剧结构' AND status='现役' ORDER BY weight DESC;
```

## 取材来源

萌娘百科、同人用語の基礎知識、日文维基百科（概念条目，以及「なろう系」「悪役令嬢」等约 100 个类型学总论条目的相关段落）、pixiv 标签（一句话释义与作品量）、AniList 与 VNDB 的属性定义、All The Tropes（TV Tropes 的社区分支，CC BY-SA 4.0；用 2024-02 的公开整站备份离线匹配，388 条概念据此补充了要素、变体和代表作）。

各来源都只用于提炼概念、模式与事实，条目以中文自行撰写，未翻译或改编原文。

pixiv 百科事典和 TV Tropes 在 robots.txt 里明确禁止 AI 爬虫，niconico 大百科与アニヲタWiki 拒绝脚本访问，均未纳入，也没有绕过。

## 读条目时要知道的

- 条目由模型按 `data/kb/WRITING_GUIDE.md` 撰写，没有人工逐条校对。事实项要求只依据取材原文；入库时把在原文里找不到的代表作名剔除了（共 60 个），但年份、人名等其他细节没有做同样的机检。
- 萌娘百科和日文维基有不少同名异义条目（查「冒险」取到一首歌）。撰写时已要求丢弃，这类概念因此只剩一句定义可依，写得薄。
- 日文名与别名有一部分是离线翻译，冷门概念没有联网核对。
- B 档长尾条目（多为角色性格、运动项目等属性）用较小的模型撰写，质量低于 A 档。
- 概念之间的内部链接只有约一半能对上库内条目，其余以纯文字显示。
