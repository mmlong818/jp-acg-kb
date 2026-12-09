"""Wikidata SPARQL：AniList ID(P8729/P8731) 与 MAL ID(P4086/P4087) -> 日文维基条目名。"""
import json, urllib.parse
from common import http, save

for prop, name in (("P8729", "anilist_anime"), ("P8731", "anilist_manga"), ("P4086", "mal_anime"), ("P4087", "mal_manga")):
    q = f"""SELECT ?al ?title WHERE {{ ?item wdt:{prop} ?al .
      ?art schema:about ?item ; schema:isPartOf <https://ja.wikipedia.org/> ; schema:name ?title . }}"""
    body, _ = http("https://query.wikidata.org/sparql?format=json&query=" + urllib.parse.quote(q), timeout=120)
    rows = json.loads(body)["results"]["bindings"]
    m = {r["al"]["value"]: r["title"]["value"] for r in rows}
    save(f"wikidata_{name}.json", m)
    print(name, len(m))

# 按作品类别取"有日文维基条目的 ACG 作品"标题全集，供按标题匹配（日文维基自身的查询接口对脚本限流）
CLASSES = {"Q21198342": "manga series", "Q63952888": "anime tv series", "Q104213567": "light novel series", "Q20650540": "anime film",
           "Q8274": "manga", "Q747381": "light novel", "Q1107": "anime", "Q117467246": "animated tv series", "Q220898": "OVA",
           "Q100269041": "web novel?", "Q58483083": "dramatic work?", "Q1047299": "ONA"}
titles = {}
for qid in CLASSES:
    q = f"""SELECT ?title WHERE {{ ?item wdt:P31 wd:{qid} .
      ?art schema:about ?item ; schema:isPartOf <https://ja.wikipedia.org/> ; schema:name ?title . }}"""
    try:
        body, _ = http("https://query.wikidata.org/sparql?format=json&query=" + urllib.parse.quote(q), timeout=180, retries=3)
        rows = json.loads(body)["results"]["bindings"]
    except Exception as e:
        print(qid, "failed", e); continue
    for r in rows:
        titles[r["title"]["value"]] = CLASSES[qid]
    print(qid, CLASSES[qid], len(rows), flush=True)
save("wikidata_jawiki_titles.json", titles)
print("jawiki work titles", len(titles))
