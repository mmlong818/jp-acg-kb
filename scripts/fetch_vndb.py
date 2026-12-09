"""VNDB Kana API：角色属性(trait)词表及使用次数、2018 年以来日本原创视觉小说(含乙女/BL/美少女游戏)及其角色属性。
用于角色原型(性格/身份/外貌)偏好分析，可按 男性向/女性向 拆分。"""
import json, time
from common import http, save

API = "https://api.vndb.org/kana"


def pull(ep, filters, fields, sort="id", cap=100000):
    out, page = [], 1
    while len(out) < cap:
        body, _ = http(f"{API}/{ep}", {"filters": filters, "fields": fields, "sort": sort, "results": 100, "page": page})
        d = json.loads(body)
        out += d["results"]
        if page % 10 == 0:
            print(ep, page, len(out), flush=True)
        if not d.get("more"):
            break
        page += 1
        time.sleep(1.6)
    return out

save("vndb_traits.json", pull("trait", [], "name,description,group_name,char_count,searchable,applicable"))
save("vndb_tags.json", pull("tag", [], "name,category,description,vn_count,searchable,applicable"))
VNF = ["and", ["released", ">=", "2018-01-01"], ["olang", "=", "ja"], ["votecount", ">=", 15]]
save("vndb_vns.json", pull("vn", VNF, "title,alttitle,released,rating,votecount,length,tags{name,category,rating,spoiler}"))
save("vndb_chars.json", pull("character", ["vn", "=", VNF],
     "name,original,sex,age,traits{name,group_name,spoiler},vns{id,role}"))
print("done")
