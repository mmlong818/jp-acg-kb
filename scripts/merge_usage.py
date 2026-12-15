"""把 data/kb/entries/U##.json 里补写的编剧用法合并回各条目当前生效的条目文件（同一 id 以文件名排序最后的为准）：
把该条 analysis 里的 "short_drama": "…" 原地换成 "usage_anime" 和 "usage_novel" 两行。只做文本替换，不重排原文件格式。
合并完删除 U 文件。用法：python -X utf8 merge_usage.py
"""
import glob, json, os, re
from common import ROOT

ED = os.path.join(ROOT, "data", "kb", "entries")
SD = re.compile(r'([ \t]*)"short_drama"\s*:\s*"(?:[^"\\]|\\.)*"')
patch = {}
ufiles = sorted(glob.glob(os.path.join(ED, "U*.json")))
for p in ufiles:
    for x in json.load(open(p, encoding="utf-8")):
        patch[x["id"]] = x
owner = {}
for fn in sorted(os.listdir(ED)):
    if fn.startswith("U"):
        continue
    for e in json.load(open(os.path.join(ED, fn), encoding="utf-8")):
        if e.get("definition"):
            owner[e["id"]] = fn
missing = [i for i in patch if i not in owner]
assert not missing, f"找不到条目文件：{missing}"
done = 0
for fn in sorted(set(owner[i] for i in patch)):
    p = os.path.join(ED, fn)
    raw = open(p, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in raw else "\n"
    for i in [i for i in patch if owner[i] == fn]:
        start = re.search(rf'"id"\s*:\s*"{i}"', raw).start()
        nxt = re.compile(r'"id"\s*:\s*"').search(raw, start + 1)
        end = nxt.start() if nxt else len(raw)
        m = SD.search(raw, start, end)
        assert m, f"{fn}/{i}: 没有 short_drama 可替换"
        ind, x = m.group(1), patch[i]
        rep = (f'{ind}"usage_anime": {json.dumps(x["usage_anime"], ensure_ascii=False)},{nl}'
               f'{ind}"usage_novel": {json.dumps(x["usage_novel"], ensure_ascii=False)}')
        raw = raw[:m.start()] + rep + raw[m.end():]
        done += 1
    json.loads(raw)   # 确认仍是合法 JSON
    open(p, "w", encoding="utf-8", newline="").write(raw)
for p in ufiles:
    os.remove(p)
print(f"合并 {done} 条，删除 {len(ufiles)} 个 U 文件")
