"""小説家になろう 官方 API：2018Q1~最新 每季度四半期排行榜 Top300 + 各作品详情(关键词/类型/评分/简介)，
外加各类型累计评分 Top500。日本本土 Web 小说读者的题材偏好与时间趋势。"""
import json, time, datetime
from common import http, save

API = "https://api.syosetu.com"
ranks, codes = [], set()
today = datetime.date.today()
for y in range(2018, today.year + 1):
    for m in (1, 4, 7, 10):
        if datetime.date(y, m, 1) > today:
            continue
        body, _ = http(f"{API}/rank/rankget/?out=json&rtype={y}{m:02d}01-q")
        try:
            rows = json.loads(body) if body else []
        except Exception:
            rows = []
        for r in rows:
            ranks.append({"period": f"{y}-{m:02d}", "year": y, **r})
            codes.add(r["ncode"])
        print(f"rank {y}-{m:02d}: {len(rows)}", flush=True)
        time.sleep(1)
save("narou_rank_quarterly.json", ranks)

novels = {}
# 各类型累计 Top500（genre 代码见官方文档）
GENRES = [101, 102, 201, 202, 301, 302, 303, 304, 305, 306, 307, 401, 402, 403, 404, 9901, 9902, 9903, 9904, 9999]
for g in GENRES:
    body, _ = http(f"{API}/novelapi/api/?out=json&lim=500&order=hyoka&genre={g}")
    rows = json.loads(body)[1:]
    for r in rows:
        r["_top_genre"] = True
        novels[r["ncode"].upper()] = r
    print(f"genre {g}: {len(rows)}", flush=True)
    time.sleep(1)

need = sorted(c.upper() for c in codes if c.upper() not in novels)
for i in range(0, len(need), 40):
    chunk = need[i:i + 40]
    body, _ = http(f"{API}/novelapi/api/?out=json&lim=500&ncode={'-'.join(chunk)}")
    for r in json.loads(body)[1:]:
        novels[r["ncode"].upper()] = r
    if (i // 40) % 20 == 0:
        print(f"detail {i}/{len(need)} got {len(novels)}", flush=True)
    time.sleep(0.6)
save("narou_novels.json", list(novels.values()))
print("done", len(ranks), "rank rows;", len(novels), "novels")
