"""AniList GraphQL：2018 年以来日本原产的动画 / 漫画 / 轻小说，含题材标签(带相关度 rank)、热度、主要角色。
用法: python fetch_anilist.py ANIME|MANGA|NOVEL [max_pages]
"""
import json, sys, time
from common import http, save

Q = """
query($page:Int,$type:MediaType,$fin:[MediaFormat],$fnin:[MediaFormat]){
 Page(page:$page,perPage:50){
  pageInfo{hasNextPage}
  media(type:$type,countryOfOrigin:JP,startDate_greater:20171231,sort:POPULARITY_DESC,format_in:$fin,format_not_in:$fnin,isAdult:false){
   id idMal title{native romaji english} format status source season seasonYear
   startDate{year month} episodes duration chapters volumes
   genres popularity averageScore meanScore favourites
   tags{name category rank isMediaSpoiler}
   studios(isMain:true){nodes{name}}
   characters(sort:FAVOURITES_DESC,perPage:5){edges{role node{id name{native full} gender age favourites}}}
  }
 }
}"""

kind = sys.argv[1]
max_pages = int(sys.argv[2]) if len(sys.argv) > 2 else 400
var = {"ANIME": {"type": "ANIME", "fnin": ["MUSIC"]},
       "MANGA": {"type": "MANGA", "fnin": ["NOVEL", "ONE_SHOT"]},
       "NOVEL": {"type": "MANGA", "fin": ["NOVEL"]}}[kind]
out, page = [], 1
while page <= max_pages:
    body, hdr = http("https://graphql.anilist.co", {"query": Q, "variables": {**var, "page": page}})
    d = json.loads(body)
    if d.get("errors"):
        print("ERR", d["errors"]); break
    pg = d["data"]["Page"]
    out += pg["media"]
    if page % 10 == 0 or not pg["pageInfo"]["hasNextPage"]:
        print(f"{kind} page {page} total {len(out)} minpop {pg['media'][-1]['popularity'] if pg['media'] else '-'}", flush=True)
        save(f"anilist_{kind.lower()}.json", out)
    if not pg["pageInfo"]["hasNextPage"] or (pg["media"] and pg["media"][-1]["popularity"] < 300):
        break
    page += 1
    time.sleep(2.2)  # 限流 30 次/分钟
save(f"anilist_{kind.lower()}.json", out)
print("done", kind, len(out))
