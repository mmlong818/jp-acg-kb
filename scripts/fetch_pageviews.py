"""日文维基百科浏览量（Wikimedia Pageviews API）：把 AniList 作品对到日文维基条目，取 2018 年起每年浏览量。
这是库里代表"日本本土关注度"的指标（AniList 的人气是全球用户）。条目是系列级：多季动画共用同一条目。"""
import json, os, re, time, urllib.parse, datetime
from concurrent.futures import ThreadPoolExecutor
from common import http, save, load, RAW

wd = {k: load(f"wikidata_{k}.json") for k in ("anilist_anime", "anilist_manga", "mal_anime", "mal_manga")}
works = []
for kind in ("anime", "novel", "manga"):
    if os.path.exists(os.path.join(RAW, f"anilist_{kind}.json")):
        for m in load(f"anilist_{kind}.json"):
            works.append((kind, m))

link, need = {}, {}
for kind, m in works:
    k = "anime" if kind == "anime" else "manga"
    t = wd[f"anilist_{k}"].get(str(m["id"])) or wd[f"mal_{k}"].get(str(m.get("idMal")))
    if t:
        link[f"{kind}:{m['id']}"] = t
    elif m["title"].get("native"):
        # 去掉季数/篇章后缀再按标题精确匹配
        base = re.split(r"\s*(第\s*[0-9０-９一二三四五六七八九十]+\s*(期|シーズン|クール|部|章)|[0-9]+(st|nd|rd|th) Season|Season\s*[0-9]+|[２-９2-9]$|Ⅱ|Ⅲ|続編|劇場版)", m["title"]["native"])[0].strip()
        base = re.sub(r"^(劇場版|映画)\s*", "", base).strip()
        if base:
            need[f"{kind}:{m['id']}"] = base
print("wikidata matched", len(link), "title-lookup", len(need), flush=True)

import unicodedata
def norm(t):
    t = unicodedata.normalize("NFKC", t)
    t = re.sub(r"\s*\((漫画|アニメ|テレビアニメ|小説|ライトノベル|映画|アニメ映画|[0-9]{4}年の[^)]*|[^)]*の漫画|[^)]*の小説)\)$", "", t)
    return re.sub(r"[\s　・!！?？~〜～\-－—:：、,。.「」『』\"'’]", "", t).lower()
idx = {}
for t in load("wikidata_jawiki_titles.json"):
    idx.setdefault(norm(t), t)
for t in list(wd["anilist_anime"].values()) + list(wd["anilist_manga"].values()) + list(wd["mal_anime"].values()) + list(wd["mal_manga"].values()):
    idx.setdefault(norm(t), t)
def find(n):
    """精确 -> '○○シリーズ' -> 最长前缀(至少 4 字，多季/剧场版归到系列条目)。"""
    if n in idx:
        return idx[n]
    if n + "シリーズ" in idx:
        return idx[n + "シリーズ"]
    for L in range(len(n) - 1, 3, -1):
        if n[:L] in idx:
            return idx[n[:L]]
    return None
need = {k: m["title"]["native"] for kind, m in works if (k := f"{kind}:{m['id']}") not in link and m["title"].get("native")}
resolved = {}
for base in set(need.values()):
    r = find(norm(base))
    if r:
        resolved[base] = r
for k, base in need.items():
    if base in resolved:
        link[k] = resolved[base]
print("total linked", len(link), "of", len(works), flush=True)
save("wiki_links.json", link)

end = datetime.date.today().replace(day=1).strftime("%Y%m%d00")


def pv(title):
    url = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/ja.wikipedia/all-access/user/"
           + urllib.parse.quote(title.replace(" ", "_"), safe="") + f"/monthly/2018010100/{end}")
    time.sleep(0.6)
    try:
        body, _ = http(url, retries=8)
    except Exception:
        return title, None
    if not body:
        return title, {}
    y = {}
    for it in json.loads(body).get("items", []):
        y[it["timestamp"][:4]] = y.get(it["timestamp"][:4], 0) + it["views"]
    return title, y

# 按关联作品的最高人气排序，先取重要的；每 50 条存盘一次，可中断后续跑（已取的跳过）
prio = {}
for kind, m in works:
    t = link.get(f"{kind}:{m['id']}")
    if t:
        prio[t] = max(prio.get(t, 0), m["popularity"] or 0)
arts = sorted(prio, key=lambda t: -prio[t])
out = load("wiki_pageviews.json") if os.path.exists(os.path.join(RAW, "wiki_pageviews.json")) else {}
todo = [t for t in arts if t not in out]
print("articles", len(arts), "todo", len(todo), flush=True)
for n, t in enumerate(todo, 1):
    _, y = pv(t)
    if y is not None:
        out[t] = y
    if n % 50 == 0 or n == len(todo):
        save("wiki_pageviews.json", out)
        print("pv", n, len(todo), time.strftime("%H:%M:%S"), flush=True)
print("done", len(out))
