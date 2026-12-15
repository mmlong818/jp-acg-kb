"""把概念 + 取材原文 + 库内统计打包成给写作 agent 的批次文件 data/kb/batches/{A|B|M|Y|X}NN.json。
用法：python prepare_kb_batches.py            重打全部（会清空 batches/）
      python prepare_kb_batches.py y x        只打 id 以 y / x 开头的概念（语言、行为模块），其他批次文件不动
"""
import json, os, re, sqlite3, sys
from common import ROOT

KB = os.path.join(ROOT, "data", "kb")
con = sqlite3.connect(os.path.join(ROOT, "data", "jp_acg.db"))
concepts = json.load(open(os.path.join(KB, "concepts.json"), encoding="utf-8"))
names = json.load(open(os.path.join(KB, "names.json"), encoding="utf-8"))
tid = {(s, n): i for i, s, n in con.execute("SELECT id, source, name FROM tags")}


def share(tag_id, scope, aud):
    rows = dict(con.execute("SELECT year, share FROM tag_year_stats WHERE tag_id=? AND scope=? AND audience=? AND year BETWEEN 2018 AND 2026", (tag_id, scope, aud)))
    if not rows:
        return None
    e = sum(rows.get(y, 0) for y in (2018, 2019, 2020)) / 3 * 100
    r = sum(rows.get(y, 0) for y in (2024, 2025, 2026)) / 3 * 100
    return f"{e:.1f}%→{r:.1f}%"


def db_facts(c):
    f = {}
    for n in c["narou"][:2]:
        t = tid.get(("narou", n))
        if t:
            f[f"なろう季度榜占比·{n}(2018-20均值→2024-26均值)"] = {a: share(t, "narou_rank", a) for a in ("全部", "女性向", "男性向") if share(t, "narou_rank", a)}
            f[f"なろう代表作·{n}"] = [r[0] for r in con.execute("""SELECT n.title FROM narou_novels n JOIN narou_novel_tags x ON x.ncode=n.ncode
                                     WHERE x.tag_id=? ORDER BY n.global_point DESC LIMIT 5""", (t,))]
    for n in c["anilist"][:2]:
        t = tid.get(("anilist", n))
        if t:
            f[f"新作占比·{n}"] = {m: share(t, m, "全部") for m in ("anime", "manga") if share(t, m, "全部")}
            f[f"动画代表作·{n}"] = [f"{r[0]}({r[1]})" for r in con.execute("""SELECT w.title_ja, w.year FROM works w JOIN work_tags x ON x.work_id=w.id
                                    WHERE x.tag_id=? AND x.rank>=60 AND w.medium='anime' ORDER BY w.popularity DESC LIMIT 6""", (t,))]
    for n in c["vndb"][:1]:
        t = tid.get(("vndb", n))
        if t:
            f[f"视觉小说主要角色带该属性比例·{n}"] = {a: f"{s*100:.1f}%" for a, s in con.execute(
                "SELECT audience, share FROM tag_year_stats WHERE tag_id=? AND scope='vn_char'", (t,))}
    return f

# ---- 段落检索池：类型学总论条目全文 + 已抓到的各概念条目原文 ----
def clean(s):
    s = re.split(r"\n==+\s*(?:脚注|注釈|出典|参考文献|関連項目|外部リンク)\s*==+", s)[0]
    s = re.sub(r"<ref[^>/]*/>|<ref[^>]*>.*?</ref>", "", s, flags=re.S)
    s = re.sub(r"<!--.*?-->", "", s, flags=re.S)
    for _ in range(4):
        s = re.sub(r"\{\{[^{}]*\}\}", "", s)
    s = re.sub(r"\{\|.*?\|\}", "", s, flags=re.S)
    s = re.sub(r"\[\[(ファイル|File|画像|Category|カテゴリ):[^\]]*\]\]", "", s)
    s = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", s)
    return re.sub(r"'{2,}", "", s)

pool = []   # (来源名, 条目名, url, 段落)
ud = os.path.join(KB, "sources", "umbrella")
if os.path.isdir(ud):
    for fn in os.listdir(ud):
        u = json.load(open(os.path.join(ud, fn), encoding="utf-8"))
        sec = ""
        for para in clean(u["raw"]).split("\n"):
            para = para.strip()
            if para.startswith("="):
                sec = para.strip("= ")
            elif 50 <= len(para) <= 900 and not para.startswith(("*", "|", "!", "{", ":")):
                pool.append(("日文维基百科", u["title"] + ("·" + sec if sec else ""), u["url"], para))
print("mention pool paragraphs:", len(pool))


def mentions(ja, own_title):
    if not ja or len(ja) < 2:
        return []
    hits = [p for p in pool if ja in p[3] and not p[1].startswith(own_title or "＃无＃")]
    hits.sort(key=lambda p: -p[3].count(ja))
    out, per = [], {}
    for name, title, url, para in hits:
        art = title.split("·")[0]
        per[art] = per.get(art, 0) + 1
        if per[art] <= 3:
            out.append({"from": f"{name}「{title}」", "url": url, "text": para[:600]})
        if len(out) >= 7:
            break
    return out

ONLY = [a.lower() for a in sys.argv[1:]]
items = {"A": [], "B": [], "M": [], "Y": [], "X": [], "S": [], "W": [], "T": [], "P": []}
# M = 漫画/游戏/日剧/通用技法；Y = 语言；X = 行为；S = 编剧结构；W = 世界观子系统；T = 术语；P = 套路篇章与场景
for c in concepts:
    if ONLY and c["id"][0] not in ONLY:
        continue
    src = {}
    for d in os.listdir(os.path.join(KB, "sources")):
        p = os.path.join(KB, "sources", d, c["id"] + ".json")
        if os.path.isfile(p):
            src.update(json.load(open(p, encoding="utf-8")))
    nm = names.get(c["id"], {})
    key = c["id"][0].upper() if c["id"][0] in "mxyswtp" else c["tier"]
    items[key].append({
        "id": c["id"], "name_zh": c["name_zh"], "name_ja": nm.get("ja") or c["name_ja"], "name_en": c["name_en"], "dims": c["dims"], **({"media": c["media"]} if c.get("media") else {}),
        **({"sub": c["sub"], "tier": c["tier"]} if c.get("sub") else {}),
        "sources": {**{k: src.get(k) for k in ("moegirl", "jawiki", "doujin", "pixiv", "anilist_def", "vndb_def") if src.get(k)},
                    **({"mentions": m} if (m := mentions(nm.get("ja") or c["name_ja"], None if c.get("wiki") else (src.get("jawiki") or {}).get("title"))) else {})},
        "db": db_facts(c)})
os.makedirs(os.path.join(KB, "batches"), exist_ok=True)
for f in os.listdir(os.path.join(KB, "batches")):
    if not ONLY or f[0].lower() in ONLY:
        os.remove(os.path.join(KB, "batches", f))
def trim(v, n):
    """B 档简写，取材原文每段截到 n 字，避免单批超出小模型上下文。"""
    if isinstance(v, str):
        return v[:n]
    if isinstance(v, dict):
        return {k: trim(x, n) for k, x in v.items()}
    if isinstance(v, list):
        return [trim(x, n) for x in v]
    return v


for x in items["B"] + items["Y"] + items["X"] + items["S"] + items["W"] + items["T"] + items["P"]:
    x["sources"] = trim(x["sources"], 2500)
    if "mentions" in x["sources"]:
        x["sources"]["mentions"] = x["sources"]["mentions"][:3]
for tier, size in (("A", 15), ("B", 20), ("M", 13), ("Y", 10), ("X", 10), ("S", 10), ("W", 10), ("T", 11), ("P", 11)):
    xs = items[tier]
    for i in range(0, len(xs), size):
        p = os.path.join(KB, "batches", f"{tier}{i // size + 1:02d}.json")
        json.dump(xs[i:i + size], open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(os.path.basename(p), len(xs[i:i + size]), round(os.path.getsize(p) / 1024), "KB")
cov = lambda k: sum(1 for t in items.values() for x in t if k in x["sources"])
print("coverage:", {k: cov(k) for k in ("moegirl", "jawiki", "doujin", "mentions", "pixiv", "anilist_def", "vndb_def")}, "of", sum(map(len, items.values())))
