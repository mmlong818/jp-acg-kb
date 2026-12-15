"""给还没有编剧用法（usage_anime / usage_novel）的现役条目准备补写批次 data/kb/batches/U##.json。
每批 20 条，按模块、子类、权重排序。输入只含条目现有内容，补写结果写到 data/kb/entries/U##.json，再由 merge_usage.py 合并回原条目文件。
用法：python -X utf8 prepare_usage_batches.py
"""
import glob, json, os
from common import ROOT
from kb_modules import classify

KB = os.path.join(ROOT, "data", "kb")
SIZE = 20
cmap = {c["id"]: c for c in json.load(open(os.path.join(KB, "concepts.json"), encoding="utf-8"))}
eff = {}
for fn in sorted(os.listdir(os.path.join(KB, "entries"))):
    if fn.startswith("U"):
        continue
    for e in json.load(open(os.path.join(KB, "entries", fn), encoding="utf-8")):
        if e.get("definition"):
            eff[e["id"]] = e
items = []
for i, e in eff.items():
    c = cmap.get(i)
    if not c:
        continue
    mod, sub, st, _ = classify(c)
    an = e.get("analysis") or {}
    if st != "现役" or an.get("usage_anime"):
        continue
    items.append({"id": i, "name_zh": c["name_zh"], "name_ja": e.get("name_ja") or c.get("name_ja"), "module": mod, "sub": sub,
                  "tier": c.get("tier"), "weight": c.get("weight", 0),
                  "entry": {k: e.get(k) for k in ("definition", "elements", "structure", "variants", "combos")},
                  "analysis": {k: an.get(k) for k in ("appeal", "pitfalls", "short_drama")}})
items.sort(key=lambda x: (x["module"], x["sub"], -x["weight"]))
for p in glob.glob(os.path.join(KB, "batches", "U*.json")):
    os.remove(p)
n = 0
for k in range(0, len(items), SIZE):
    n += 1
    json.dump(items[k:k + SIZE], open(os.path.join(KB, "batches", f"U{n:02d}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"{len(items)} 条，{n} 批")
