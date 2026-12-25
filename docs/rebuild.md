# 重新采集与重建

仓库里**不含** `data/jp_acg.db`、`data/raw/` 的 API 原始数据和 `data/kb/sources/` 的百科原文（体积大，且是他站内容）。知识库条目在 `data/kb/entries/*.json`，可直接读；要得到 SQLite 成品，按本页跑一遍。

只依赖 Python 3 标准库，无第三方包。

## 统计数据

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

`data/raw/jp_awards.json`、`jp_platform_rankings.json`、`jp_market_facts.json` 是转录结果，没有对应的采集脚本，更新需重新转录。

标签的维度归类与中文名在 `scripts/taxonomy_anilist.py`、`taxonomy_narou.py`、`taxonomy_vndb.py`，可直接改后重跑 `build_db.py`。

## 知识库

重做步骤（概念表 → 取材 → 打包 → 撰写 → 入库）：

```bash
python build_concepts.py                       # 从库内标签合并出 data/kb/concepts.json（日文名在 names.json）
python build_concepts_media.py                 # 追加漫画/游戏/日剧/通用技法的概念（m001…），要增删就改这个文件里的清单
python build_concepts_writing.py               # 追加人工拟定的语言 y、行为 x、编剧结构 s、世界观子系统 w、术语 t、套路篇章与场景 p 概念，清单同样在文件里
for s in defs moegirl doujin pixiv jawiki umbrella; do python fetch_kb_sources.py $s; done   # jawiki 与 umbrella 同主机，不要并发
python prepare_kb_batches.py                   # 打包成 data/kb/batches/A01.. B01.. M01..；带参数（如 y x）时只打 id 以这些字母开头的概念
# 每个批次交给模型按 data/kb/WRITING_GUIDE.md 撰写，输出到 data/kb/entries/<批次>.json
python -X utf8 check_kb_entries.py <批次名>    # 校验写好的条目是否符合 WRITING_GUIDE.md，有问题时退出码为 1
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

给已有条目批量补内容的辅助脚本（同一 id 以文件名排序最后的条目文件为准，只替换相关文本，不重排原文件）：

| 脚本 | 用途 |
|---|---|
| `merge_links.py <补链文件>` | 把补链结果（每项含 `id`、`combos_add`、`related_add`）追加到对应条目的 `combos` / `related` |
| `prepare_usage_batches.py` | 给还没有编剧用法的现役条目准备补写批次 `data/kb/batches/U##.json`，每批 20 条 |
| `merge_usage.py` | 把 `data/kb/entries/U##.json` 里补写的 `usage_anime` / `usage_novel` 合并回原条目文件，合并完删除 U 文件 |

## 更新在线浏览页

`web/` 由 `.github/workflows/pages.yml` 部署到 GitHub Pages。跑完 `export_web.py` 后提交 `web/data.js` 并推送到 `main`，线上页面随之更新。
