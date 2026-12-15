"""把 data/raw 下的原始采集结果建成 SQLite：data/jp_acg.db。可重复运行（每次重建）。"""
import json, os, re, sqlite3, urllib.parse
from collections import defaultdict
from common import ROOT, RAW, load
from taxonomy_anilist import classify, GENRE_ZH
from taxonomy_narou import narou_classify, NAROU_GENRE
from taxonomy_vndb import TRAIT_GROUP_DIM, TRAIT_ZH, TRAIT_DROP
from kb_modules import classify as kb_classify

DB = os.path.join(ROOT, "data", "jp_acg.db")
if os.path.exists(DB):
    os.remove(DB)
con = sqlite3.connect(DB)
cur = con.cursor()
cur.executescript("""
CREATE TABLE works(            -- AniList：2018 年以来日本原产 动画/漫画/轻小说
  id TEXT PRIMARY KEY,         -- 'anime:123' / 'manga:123' / 'novel:123'（数字为 AniList ID）
  medium TEXT,                 -- anime / manga / novel
  title_ja TEXT, title_romaji TEXT, title_en TEXT,
  format TEXT, status TEXT, origin TEXT,   -- origin=原作类型(MANGA/LIGHT_NOVEL/ORIGINAL…)
  year INTEGER, season TEXT, episodes INTEGER, chapters INTEGER, volumes INTEGER,
  genres TEXT,                 -- 中文，用 / 分隔
  popularity INTEGER,          -- AniList 收藏人数（全球用户）
  score INTEGER, favourites INTEGER, studio TEXT,
  demographic TEXT,            -- 少年向/青年向/少女向/女性向(成年)/儿童向，来自 AniList 标签
  audience TEXT,               -- 男性向/女性向/未标注（规则推断，见 README）
  jawiki_title TEXT,           -- 对应日文维基条目（系列级）
  jawiki_views INTEGER         -- 该条目 2018 年以来累计浏览量（日本本土关注度）
);
CREATE TABLE tags(             -- 各来源的标签/关键词/属性，统一分到四个维度
  id INTEGER PRIMARY KEY, source TEXT,     -- anilist / narou / vndb
  name TEXT, name_zh TEXT,
  dim TEXT,                    -- 题材 / 世界观 / 角色 / 套路 / 受众 / 未分类
  category TEXT, description TEXT,
  UNIQUE(source, name)
);
CREATE TABLE work_tags(work_id TEXT, tag_id INTEGER, rank INTEGER, PRIMARY KEY(work_id, tag_id));  -- rank=相关度 0-100
CREATE TABLE characters(       -- 每部作品收藏数最高的 5 个角色
  id INTEGER, work_id TEXT, name_ja TEXT, name_en TEXT, gender TEXT, age TEXT, role TEXT, favourites INTEGER,
  PRIMARY KEY(id, work_id));
CREATE TABLE wiki_views(jawiki_title TEXT, year INTEGER, views INTEGER, PRIMARY KEY(jawiki_title, year));
CREATE TABLE narou_novels(     -- 小説家になろう：季度榜上榜作 + 各类型累计 Top500
  ncode TEXT PRIMARY KEY, title TEXT, writer TEXT, synopsis TEXT,
  genre TEXT, genre_zh TEXT, first_year INTEGER, last_year INTEGER, completed INTEGER,
  length INTEGER, episodes INTEGER, global_point INTEGER, bookmarks INTEGER,
  is_tensei INTEGER, is_teni INTEGER, is_r15 INTEGER, audience TEXT, keywords TEXT);
CREATE TABLE narou_novel_tags(ncode TEXT, tag_id INTEGER, PRIMARY KEY(ncode, tag_id));
CREATE TABLE narou_rank(period TEXT, year INTEGER, rank INTEGER, ncode TEXT, pt INTEGER, PRIMARY KEY(period, rank));
CREATE TABLE vns(id TEXT PRIMARY KEY, title TEXT, title_ja TEXT, released TEXT, year INTEGER, rating REAL, votecount INTEGER, audience TEXT);
CREATE TABLE vn_chars(id TEXT PRIMARY KEY, vn_id TEXT, name TEXT, name_ja TEXT, sex TEXT, age INTEGER, role TEXT);
CREATE TABLE vn_char_tags(char_id TEXT, tag_id INTEGER, PRIMARY KEY(char_id, tag_id));
CREATE TABLE awards(award TEXT, category TEXT, year INTEGER, rank INTEGER, title TEXT, author TEXT, note TEXT, source_url TEXT);
CREATE TABLE platform_rankings(platform TEXT, list TEXT, segment TEXT, year INTEGER, rank INTEGER, title TEXT, genre_tags TEXT, synopsis_hint TEXT, source_url TEXT);
CREATE TABLE market_facts(topic TEXT, fact TEXT, year INTEGER, source_name TEXT, source_url TEXT);
CREATE TABLE kb_entries(        -- 知识库条目：编剧知识库 8 个模块的百科式说明
  id TEXT PRIMARY KEY, name_zh TEXT, name_ja TEXT, name_en TEXT, aliases TEXT, dims TEXT,
  tier TEXT,                   -- A=深写 B=简写
  grounding TEXT,              -- 百科=有百科原文依据 / 定义=只有属性定义 / 通识=无来源、按通识写
  definition TEXT, origin TEXT,
  elements TEXT, structure TEXT, variants TEXT, combos TEXT, works TEXT,   -- JSON 数组
  appeal TEXT, pitfalls TEXT, usage_anime TEXT, usage_novel TEXT,         -- 分析项（非来源原文）；usage_* = 编剧用法（动画 / 轻小说）
  parents TEXT, related TEXT, sources TEXT,                                -- JSON
  pixiv_illust INTEGER, pixiv_novel INTEGER, weight INTEGER,
  media TEXT,                  -- 取材媒介：漫画 / 游戏 / 日剧 / 通用（只有按媒介追加的条目有值）
  module TEXT, sub TEXT,       -- 模块与子类，见 scripts/kb_modules.py
  status TEXT,                 -- 现役 / 存档
  merged_into TEXT,            -- 重复条目指向保留的条目 id
  examples TEXT);              -- JSON 数组：语言、行为模块的自写示范
CREATE TABLE kb_entry_tags(entry_id TEXT, tag_id INTEGER, PRIMARY KEY(entry_id, tag_id));  -- 条目 ↔ 统计标签
CREATE TABLE tag_year_stats(   -- 预计算：标签 × 年 × 受众 的作品数与占比
  tag_id INTEGER, scope TEXT,  -- anime / manga / novel / narou_rank(季度榜上榜席位) / vn_char
  audience TEXT,               -- 全部 / 男性向 / 女性向
  year INTEGER, n INTEGER, total INTEGER, share REAL,
  weight_share REAL,           -- 热度加权占比：AniList 用 popularity，なろう 用榜单 pt
  PRIMARY KEY(tag_id, scope, audience, year));
""")

DEMO_ZH = {"Shounen": "少年向", "Seinen": "青年向", "Shoujo": "少女向", "Josei": "女性向(成年)", "Kids": "儿童向"}
tag_ids = {}


def tag_id(source, name, name_zh, dim, category=None, desc=None):
    k = (source, name)
    if k not in tag_ids:
        cur.execute("INSERT INTO tags(source,name,name_zh,dim,category,description) VALUES(?,?,?,?,?,?)",
                    (source, name, name_zh, dim, category, desc))
        tag_ids[k] = cur.lastrowid
    return tag_ids[k]


# ---------- AniList ----------
links = load("wiki_links.json") if os.path.exists(os.path.join(RAW, "wiki_links.json")) else {}
pv = load("wiki_pageviews.json") if os.path.exists(os.path.join(RAW, "wiki_pageviews.json")) else {}
for t, ys in pv.items():
    for y, v in ys.items():
        cur.execute("INSERT INTO wiki_views VALUES(?,?,?)", (t, int(y), v))

MIN_RANK = 50  # 相关度低于 50 的标签视为"沾边"，不计入统计
seen = set()
for medium in ("anime", "novel", "manga"):
    path = os.path.join(RAW, f"anilist_{medium}.json")
    if not os.path.exists(path):
        continue
    for m in load(f"anilist_{medium}.json"):
        wid = f"{medium}:{m['id']}"
        if wid in seen or not m["startDate"]["year"]:
            continue
        seen.add(wid)
        names = {t["name"] for t in m["tags"] if t["rank"] >= MIN_RANK}
        demo = next((DEMO_ZH[d] for d in DEMO_ZH if d in names), None)
        if names & {"Shoujo", "Josei", "Boys' Love", "Male Harem", "Teens' Love", "Villainess"}:
            aud = "女性向"
        elif names & {"Shounen", "Seinen", "Female Harem"} or "Ecchi" in m["genres"]:
            aud = "男性向"
        else:
            aud = "未标注"
        jt = links.get(wid)
        cur.execute("INSERT INTO works VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (
            wid, medium, m["title"]["native"], m["title"]["romaji"], m["title"]["english"], m["format"], m["status"],
            m["source"], m["startDate"]["year"], m["season"], m["episodes"], m["chapters"], m["volumes"],
            "/".join(GENRE_ZH.get(g, g) for g in m["genres"]), m["popularity"], m["averageScore"] or m["meanScore"],
            m["favourites"], (m["studios"]["nodes"] or [{}])[0].get("name"), demo, aud, jt,
            sum(pv.get(jt, {}).values()) if jt else None))
        for g in m["genres"]:
            if g != "Hentai":
                cur.execute("INSERT OR IGNORE INTO work_tags VALUES(?,?,?)",
                            (wid, tag_id("anilist", g, GENRE_ZH.get(g, g), "题材", "Genre"), 100))
        for t in m["tags"]:
            dim, zh = classify(t["name"], t["category"])
            if dim is None or t["rank"] < 20:
                continue
            cur.execute("INSERT OR IGNORE INTO work_tags VALUES(?,?,?)",
                        (wid, tag_id("anilist", t["name"], zh, dim, t["category"]), t["rank"]))
        for e in m["characters"]["edges"]:
            c = e["node"]
            cur.execute("INSERT OR IGNORE INTO characters VALUES(?,?,?,?,?,?,?,?)",
                        (c["id"], wid, c["name"]["native"], c["name"]["full"], c["gender"], c["age"], e["role"], c["favourites"]))

for medium in ("anime", "manga", "novel"):
    for aud in ("全部", "男性向", "女性向"):
        w = "" if aud == "全部" else f"AND w.audience='{aud}'"
        cur.execute(f"""
        INSERT INTO tag_year_stats
        SELECT wt.tag_id, '{medium}', '{aud}', w.year, COUNT(*), t.total, 1.0*COUNT(*)/t.total, 1.0*SUM(w.popularity)/t.pop
        FROM work_tags wt JOIN works w ON w.id=wt.work_id
        JOIN (SELECT year, COUNT(*) total, SUM(popularity) pop FROM works w WHERE medium='{medium}' {w} GROUP BY year) t ON t.year=w.year
        WHERE w.medium='{medium}' AND wt.rank>={MIN_RANK} {w} GROUP BY wt.tag_id, w.year""")

# ---------- なろう ----------
if os.path.exists(os.path.join(RAW, "narou_novels.json")):
    novels = {}
    for n in load("narou_novels.json"):
        code = n["ncode"].upper()
        kws = [k for k in dict.fromkeys(n["keyword"].split())]
        ks = set(kws)
        if "女主人公" in ks or (n["genre"] == 101 and "男主人公" not in ks) or n.get("isbl"):
            aud = "女性向"
        elif "男主人公" in ks or "ハーレム" in ks:
            aud = "男性向"
        else:
            aud = "未标注"
        novels[code] = (aud, [])
        cur.execute("INSERT OR IGNORE INTO narou_novels VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (
            code, n["title"], n["writer"], n["story"], str(n["genre"]), NAROU_GENRE.get(n["genre"], str(n["genre"])),
            int(n["general_firstup"][:4]), int(n["general_lastup"][:4]), 1 - n["end"] if n["novel_type"] == 1 else 1,
            n["length"], n["general_all_no"], n["global_point"], n["fav_novel_cnt"], n["istensei"], n["istenni"],
            n["isr15"], aud, " ".join(kws)))
        for k in kws:
            r = narou_classify(k)
            if r is None:
                continue
            tid = tag_id("narou", r[0], r[2], r[1])
            if tid not in novels[code][1]:
                novels[code][1].append(tid)
                cur.execute("INSERT OR IGNORE INTO narou_novel_tags VALUES(?,?)", (code, tid))
    agg = defaultdict(lambda: [0, 0])   # (tag, aud, year) -> [n, pt]
    tot = defaultdict(lambda: [0, 0])   # (aud, year)
    for r in load("narou_rank_quarterly.json"):
        code = r["ncode"].upper()
        cur.execute("INSERT OR IGNORE INTO narou_rank VALUES(?,?,?,?,?)", (r["period"], r["year"], r["rank"], code, r["pt"]))
        if code not in novels:
            continue  # 已删除作品，取不到详情
        aud, tids = novels[code]
        for a in ("全部", aud):
            tot[(a, r["year"])][0] += 1
            tot[(a, r["year"])][1] += r["pt"]
            for tid in tids:
                agg[(tid, a, r["year"])][0] += 1
                agg[(tid, a, r["year"])][1] += r["pt"]
    for (tid, a, y), (n, pt) in agg.items():
        if a == "未标注":
            continue
        T = tot[(a, y)]
        cur.execute("INSERT INTO tag_year_stats VALUES(?,?,?,?,?,?,?,?)", (tid, "narou_rank", a, y, n, T[0], n / T[0], pt / T[1]))

# ---------- VNDB ----------
if os.path.exists(os.path.join(RAW, "vndb_chars.json")):
    vaud = {}
    for v in load("vndb_vns.json"):
        tn = {t["name"] for t in v["tags"] if t["rating"] >= 1.5}
        aud = "女性向" if tn & {"Otome Game", "Boy x Boy Romance Only", "Boy x Boy Romance"} else "男性向"
        vaud[v["id"]] = (aud, int(v["released"][:4]) if v.get("released") and v["released"][:4].isdigit() else None)
        cur.execute("INSERT INTO vns VALUES(?,?,?,?,?,?,?,?)", (v["id"], v["title"], v.get("alttitle"), v.get("released"),
                    vaud[v["id"]][1], v.get("rating"), v.get("votecount"), aud))
    tdesc = {t["name"]: t for t in load("vndb_traits.json")}
    agg = defaultdict(int)
    tot = defaultdict(int)
    for c in load("vndb_chars.json"):
        vv = [x for x in c["vns"] if x["id"] in vaud]
        if not vv:
            continue
        order = {"main": 0, "primary": 1, "side": 2, "appears": 3}
        vv.sort(key=lambda x: order.get(x["role"], 9))
        vn, role = vv[0]["id"], vv[0]["role"]
        sex = (c.get("sex") or [None])[0]
        cur.execute("INSERT OR IGNORE INTO vn_chars VALUES(?,?,?,?,?,?,?)", (c["id"], vn, c["name"], c.get("original"), sex, c.get("age"), role))
        aud, year = vaud[vn]
        counted = role in ("main", "primary") and sex in ("m", "f")
        seg = f"{aud}·{'男' if sex == 'm' else '女'}角色"
        if counted:
            tot[seg] += 1
        for t in c["traits"]:
            dim = TRAIT_GROUP_DIM.get(t["group_name"])
            if dim is None or t["spoiler"] > 0 or t["name"] in TRAIT_DROP:
                continue
            tid = tag_id("vndb", t["name"], TRAIT_ZH.get(t["name"], t["name"]), dim, t["group_name"],
                         (tdesc.get(t["name"], {}).get("description") or "")[:300])
            cur.execute("INSERT OR IGNORE INTO vn_char_tags VALUES(?,?)", (c["id"], tid))
            if counted:
                agg[(tid, seg)] += 1
    for (tid, seg), n in agg.items():   # year=0 表示 2018 年以来合计
        cur.execute("INSERT INTO tag_year_stats VALUES(?,?,?,?,?,?,?,?)", (tid, "vn_char", seg, 0, n, tot[seg], n / tot[seg], None))

# ---------- 榜单 / 平台 / 市场事实 ----------
def rows(name):
    p = os.path.join(RAW, name)
    return load(name) if os.path.exists(p) else []

for a in rows("jp_awards.json"):
    cur.execute("INSERT INTO awards VALUES(?,?,?,?,?,?,?,?)", (a["award"], a.get("category"), a.get("year"), a.get("rank"),
                a["title"], a.get("author"), a.get("note"), a.get("source_url")))
for a in rows("jp_platform_rankings.json"):
    cur.execute("INSERT INTO platform_rankings VALUES(?,?,?,?,?,?,?,?,?)", (a["platform"], a.get("list"), a.get("segment"), a.get("year"),
                a.get("rank"), a["title"], " / ".join(a.get("genre_tags") or []), a.get("synopsis_hint"), a.get("source_url")))
for a in rows("jp_market_facts.json"):
    cur.execute("INSERT INTO market_facts VALUES(?,?,?,?,?)", (a["topic"], a["fact"], a.get("year"), a.get("source_name"), a.get("source_url")))

# ---------- 知识库条目 ----------
KBD = os.path.join(ROOT, "data", "kb")
if os.path.isdir(os.path.join(KBD, "entries")):
    J = lambda v: json.dumps(v or [], ensure_ascii=False)
    cmap = {c["id"]: c for c in json.load(open(os.path.join(KBD, "concepts.json"), encoding="utf-8"))}
    nmap = json.load(open(os.path.join(KBD, "names.json"), encoding="utf-8")) if os.path.exists(os.path.join(KBD, "names.json")) else {}
    kb_norm = lambda s: re.sub(r"[\s　!！?？~〜～・\-—:：、,。.「」『』（）()\[\]<>…|']", "", s).lower()
    ud = os.path.join(KBD, "sources", "umbrella")   # 类型学总论条目全文，撰写时按段落检索给过
    umb = kb_norm("".join(json.load(open(os.path.join(ud, f), encoding="utf-8"))["raw"] for f in os.listdir(ud))) if os.path.isdir(ud) else ""
    ap = os.path.join(KBD, "works_alias.json")   # 核对后改了写法的代表作 → 原文写法
    walias = json.load(open(ap, encoding="utf-8")) if os.path.exists(ap) else {}
    dropped = []
    for fn in sorted(os.listdir(os.path.join(KBD, "entries"))):
        try:
            arr = json.load(open(os.path.join(KBD, "entries", fn), encoding="utf-8"))
        except Exception as e:
            print("  bad entries file", fn, e); continue
        batch_src = ""
        for e in arr:
            for d in os.listdir(os.path.join(KBD, "sources")):
                fp = os.path.join(KBD, "sources", d, str(e.get("id")) + ".json")
                if os.path.isfile(fp):
                    batch_src += json.dumps(json.load(open(fp, encoding="utf-8")), ensure_ascii=False)
        batch_src = kb_norm(batch_src)
        for e in arr:
            c = cmap.get(e.get("id"))
            if not c or not e.get("definition"):
                continue
            sp = os.path.join(KBD, "sources", "pixiv", c["id"] + ".json")
            px = (json.load(open(sp, encoding="utf-8")).get("pixiv") or {}) if os.path.exists(sp) else {}
            an = e.get("analysis") or {}
            # 规范化：依据等级的异体字；pixiv 来源链接统一成标签页（撰写时输入里没有 url）
            e["grounding"] = {"通識": "通识", "定義": "定义"}.get(e.get("grounding"), e.get("grounding"))
            for s in e.get("sources") or []:
                if "pixiv" in (s.get("name") or "").lower():
                    t = re.sub(r"^[「『]|[」』]$", "", s.get("title") or "")
                    s["url"] = "https://www.pixiv.net/tags/" + urllib.parse.quote(t) if t else ""
            # 代表作只保留能在取材原文里找到的，找不到的视为撰写时凭记忆补的，剔除
            # 取材范围：本条来源 + 同批其他概念的来源（允许借用同批来源）
            hay = umb + batch_src
            kept = []
            for w in e.get("works") or []:
                # 写法「日文原名（中文译名）」：原名或括号里的译名任一能在原文里找到即可
                names = [re.sub(r"[（(].*?[）)]", "", w)] + re.findall(r"[（(](.*?)[）)]", w) + [walias.get(w, "")]
                ks = [kb_norm(n) for n in names if kb_norm(n)]
                (kept if any(k in hay or k[:6] in hay for k in ks) else dropped).append(w)
            e["works"] = kept
            cur.execute("INSERT OR REPLACE INTO kb_entries VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (
                c["id"], c["name_zh"], e.get("name_ja") or nmap.get(c["id"], {}).get("ja") or c["name_ja"], c["name_en"], J(e.get("aliases")),
                "/".join(c["dims"]), c["tier"], e.get("grounding"), e.get("definition"), e.get("origin"), J(e.get("elements")),
                J(e.get("structure")), J(e.get("variants")), J(e.get("combos")), J(e.get("works")), an.get("appeal"), an.get("pitfalls"),
                an.get("usage_anime"), an.get("usage_novel"), J(e.get("parents")), J(e.get("related")), J(e.get("sources")),
                px.get("illustManga_total"), px.get("novel_total"), c["weight"], "/".join(c.get("media") or []), *kb_classify(c), J(e.get("examples"))))
            for src in ("anilist", "narou", "vndb"):
                for n in c[src]:
                    if (src, n) in tag_ids:
                        cur.execute("INSERT OR IGNORE INTO kb_entry_tags VALUES(?,?)", (c["id"], tag_ids[(src, n)]))

# 只保留至少 5 部作品使用的なろう关键词（长尾自由词太多）
cur.executescript("""
DELETE FROM narou_novel_tags WHERE tag_id IN (SELECT tag_id FROM narou_novel_tags GROUP BY tag_id HAVING COUNT(*)<5);
DELETE FROM tags WHERE source='narou' AND id NOT IN (SELECT DISTINCT tag_id FROM narou_novel_tags);
DELETE FROM tag_year_stats WHERE tag_id NOT IN (SELECT id FROM tags);
""")
cur.executescript("""
CREATE INDEX ix_wt_tag ON work_tags(tag_id); CREATE INDEX ix_works_year ON works(medium, year);
CREATE INDEX ix_nnt_tag ON narou_novel_tags(tag_id); CREATE INDEX ix_tys ON tag_year_stats(scope, audience, year);
""")
con.commit()
if os.path.isdir(os.path.join(KBD, "entries")):
    print("kb works dropped (not found in source text):", len(dropped))
for t in ("kb_entries", "works", "tags", "work_tags", "characters", "wiki_views", "narou_novels", "narou_rank", "vns", "vn_chars",
          "vn_char_tags", "awards", "platform_rankings", "market_facts", "tag_year_stats"):
    print(f"{t:20s}", cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0])
con.close()
print("->", DB)
