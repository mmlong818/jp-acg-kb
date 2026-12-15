"""从 SQLite 导出网页用的 web/data.js（window.DB = {...}）。网页直接双击打开即可，不需要服务器。"""
import json, os, sqlite3, datetime
from collections import defaultdict
from common import ROOT

con = sqlite3.connect(os.path.join(ROOT, "data", "jp_acg.db"))
q = lambda s, *a: con.execute(s, a).fetchall()
YEARS = list(range(2018, 2027))
yi = {y: i for i, y in enumerate(YEARS)}

# ---- 作品：同年同媒介内的全球人气百分位 / 日本维基浏览量百分位 ----
works = q("""SELECT id,medium,title_ja,COALESCE(title_en,title_romaji),year,format,origin,genres,popularity,score,
             jawiki_views,audience,demographic,jawiki_title FROM works""")
gl, jp = {}, {}
cohort = defaultdict(list)
for w in works:
    cohort[(w[1], w[4])].append(w)
for ws in cohort.values():
    for key, store in ((8, gl), (10, jp)):
        vals = sorted(w[key] for w in ws if w[key])
        for w in ws:
            if w[key] and len(vals) >= 10:
                import bisect
                store[w[0]] = round(100 * bisect.bisect_right(vals, w[key]) / len(vals))
wtags = defaultdict(list)
for wid, tid in q("SELECT work_id, tag_id FROM work_tags WHERE rank>=50 ORDER BY rank DESC"):
    wtags[wid].append(tid)
W = [[w[0], w[1], w[2], w[3], w[4], w[5], w[6], w[7], w[8], w[9], w[10], w[11], w[12], gl.get(w[0]), jp.get(w[0]), wtags[w[0]]]
     for w in sorted(works, key=lambda w: -(w[8] or 0))]

# ---- 标签 ----
tags = {}
for i, s, n, z, d, c in q("SELECT id,source,name,name_zh,dim,category FROM tags"):
    tags[i] = {"i": i, "s": s, "n": n, "z": z, "d": d, "c": c, "t": 0, "y": {}, "k": {}}
for tid, scope, aud, year, n, total, share, ws in q("SELECT * FROM tag_year_stats"):
    t = tags.get(tid)
    if not t:
        continue
    if scope == "vn_char":
        t.setdefault("v", {})[aud] = [n, round(share * 100, 1)]
        continue
    if year not in yi:
        continue
    t["y"].setdefault(scope, {}).setdefault(aud, [0] * len(YEARS))[yi[year]] = round(share * 100, 2)
    if aud == "全部":
        t["k"].setdefault(scope, [0] * len(YEARS))[yi[year]] = n
for tid, n in q("SELECT tag_id, COUNT(*) FROM work_tags WHERE rank>=50 GROUP BY 1"):
    tags[tid]["t"] = n
for tid, n in q("SELECT tag_id, COUNT(*) FROM narou_novel_tags GROUP BY 1"):
    if tid in tags:
        tags[tid]["t"] = n
for tid, n in q("SELECT tag_id, COUNT(*) FROM vn_char_tags GROUP BY 1"):
    if tid in tags:
        tags[tid]["t"] = n
# 日本偏好：带该标签的动画，日本维基百分位均值 − 全球人气百分位均值
acc = defaultdict(lambda: [0, 0, 0])
for w in W:
    if w[1] == "anime" and w[13] is not None and w[14] is not None:
        for tid in w[15]:
            a = acc[tid]; a[0] += 1; a[1] += w[13]; a[2] += w[14]
for tid, (n, g, j) in acc.items():
    if n >= 8:
        tags[tid]["jp"] = [n, round(g / n), round(j / n)]
T = [t for t in tags.values() if t["t"] >= (5 if t["s"] != "narou" else 8) and t["d"] != "受众"]

# ---- なろう ----
ntags = defaultdict(list)
for code, tid in q("SELECT ncode, tag_id FROM narou_novel_tags"):
    ntags[code].append(tid)
best = dict(q("SELECT ncode, MIN(rank) FROM narou_rank GROUP BY 1"))
# 作者原文简介不导出（版权归作者），网页改为链接到作品页
N = [[c, t, g, fy, gp, a, ntags[c], best.get(c)]
     for c, t, g, fy, gp, a in q("""SELECT ncode,title,genre_zh,first_year,global_point,audience
                                       FROM narou_novels ORDER BY global_point DESC LIMIT 5000""")]
genre_year = defaultdict(lambda: [0] * len(YEARS))
for g, y, n in q("""SELECT n.genre_zh, r.year, COUNT(*) FROM narou_rank r JOIN narou_novels n ON n.ncode=r.ncode GROUP BY 1,2"""):
    if y in yi:
        genre_year[g][yi[y]] = n

# ---- 角色 ----
seen, C = set(), []
for cid, nj, ne, g, age, role, fav, wt, wid, aud in q("""
    SELECT c.id,c.name_ja,c.name_en,c.gender,c.age,c.role,c.favourites,w.title_ja,w.id,w.audience
    FROM characters c JOIN works w ON w.id=c.work_id ORDER BY c.favourites DESC, w.popularity DESC"""):
    if cid in seen:
        continue
    seen.add(cid)
    if len(C) < 1000:
        C.append([nj, ne, g, age, role, fav, wt, wid, aud])

# ---- VNDB 角色属性 ----
V = {"segments": dict(q("SELECT audience, MAX(total) FROM tag_year_stats WHERE scope='vn_char' GROUP BY 1"))}

# ---- 知识库 ----
etags = defaultdict(list)
for eid, tg in q("SELECT entry_id, tag_id FROM kb_entry_tags"):
    etags[eid].append(tg)
KBE = []
for r in q("""SELECT id,name_zh,name_ja,name_en,aliases,dims,tier,grounding,definition,origin,elements,structure,variants,combos,works,
              appeal,pitfalls,usage_anime,usage_novel,parents,related,sources,pixiv_illust,pixiv_novel,weight,media,
              module,sub,status,merged_into,examples FROM kb_entries ORDER BY weight DESC"""):
    KBE.append({"id": r[0], "zh": r[1], "ja": r[2], "en": r[3], "alias": json.loads(r[4]), "dims": r[5].split("/"), "tier": r[6], "g": r[7],
                "def": r[8], "origin": r[9], "elements": json.loads(r[10]), "structure": json.loads(r[11]), "variants": json.loads(r[12]),
                "combos": json.loads(r[13]), "works": json.loads(r[14]), "appeal": r[15], "pitfalls": r[16], "ua": r[17], "un": r[18],
                "parents": json.loads(r[19]), "related": json.loads(r[20]), "src": json.loads(r[21]), "pi": r[22], "pn": r[23], "media": [m for m in (r[25] or "").split("/") if m],
                "mod": r[26], "sub": r[27], "st": r[28], "merged": r[29], "ex": json.loads(r[30] or "[]"),
                "tags": [t for t in etags[r[0]] if t in tags]})

DB = {
    "meta": {"generated": datetime.date.today().isoformat(), "years": YEARS,
             "counts": {t: q(f"SELECT COUNT(*) FROM {t}")[0][0] for t in
                        ("kb_entries", "works", "narou_novels", "narou_rank", "characters", "vn_chars", "awards", "platform_rankings", "market_facts")},
             "media": dict(q("SELECT medium, COUNT(*) FROM works GROUP BY 1")),
             "jawiki_linked": q("SELECT COUNT(*) FROM works WHERE jawiki_views>0")[0][0]},
    "kb": KBE, "tags": T, "works": W, "novels": N, "chars": C, "vn": V,
    "narouGenreYear": genre_year,
    "awards": q("SELECT award,category,year,rank,title,author,note,source_url FROM awards ORDER BY award,category,year DESC,rank"),
    "platforms": q("SELECT platform,list,segment,year,rank,title,genre_tags,synopsis_hint,source_url FROM platform_rankings ORDER BY platform,year DESC,segment,rank"),
    "facts": q("SELECT topic,fact,year,source_name,source_url FROM market_facts ORDER BY topic, year DESC"),
}
os.makedirs(os.path.join(ROOT, "web"), exist_ok=True)
out = os.path.join(ROOT, "web", "data.js")
with open(out, "w", encoding="utf-8") as f:
    f.write("window.DB=" + json.dumps(DB, ensure_ascii=False, separators=(",", ":")) + ";")
print(out, round(os.path.getsize(out) / 1e6, 2), "MB; tags", len(T), "works", len(W), "novels", len(N))
