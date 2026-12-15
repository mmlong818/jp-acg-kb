"""把补链结果合并回各条目当前生效的条目文件（同一 id 以文件名排序最后的为准）。
补链文件是 JSON 数组，每项 {"id": "...", "combos_add": [...], "related_add": [...]}；名称追加到该条的 combos / related 末尾，已有的跳过。
只替换这两个数组的文本，条目其余部分保持原格式。
用法：python -X utf8 merge_links.py <补链文件> [...]
"""
import json, os, re, sys
from common import ROOT

ED = os.path.join(ROOT, "data", "kb", "entries")
patch = {}
for p in sys.argv[1:]:
    for x in json.load(open(p, encoding="utf-8")):
        patch[x["id"]] = x
owner = {}
for fn in sorted(os.listdir(ED)):
    for e in json.load(open(os.path.join(ED, fn), encoding="utf-8")):
        if e.get("definition"):
            owner[e["id"]] = fn
missing = [i for i in patch if i not in owner]
assert not missing, f"找不到条目文件：{missing}"
dec = json.JSONDecoder()
added = 0
for fn in sorted(set(owner[i] for i in patch)):
    p = os.path.join(ED, fn)
    raw = open(p, encoding="utf-8", newline="").read()
    for i in [i for i in patch if owner[i] == fn]:
        for field in ("combos", "related"):
            new = patch[i].get(field + "_add") or []
            start = re.search(rf'"id"\s*:\s*"{i}"', raw).start()
            nxt = re.compile(r'"id"\s*:\s*"').search(raw, start + 1)
            end = nxt.start() if nxt else len(raw)
            m = re.compile(rf'"{field}"\s*:\s*').search(raw, start, end)
            assert m, f"{fn}/{i}: 没有 {field}"
            old, j = dec.raw_decode(raw, m.end())
            add = [x for x in new if x not in old]
            if add:
                seg = raw[m.end():j]
                im = re.search(r"\[(\r?\n)([ \t]*)", seg)
                if im:   # 原数组是一项一行，沿用原来的换行与缩进
                    nl, ind = im.group(1), im.group(2)
                    close = re.search(r"(\r?\n)([ \t]*)\]$", seg).group(2)
                    txt = "[" + nl + ("," + nl).join(ind + json.dumps(x, ensure_ascii=False) for x in old + add) + nl + close + "]"
                else:
                    txt = json.dumps(old + add, ensure_ascii=False)
                raw = raw[:m.end()] + txt + raw[j:]
                added += len(add)
    json.loads(raw)   # 确认仍是合法 JSON
    open(p, "w", encoding="utf-8", newline="").write(raw)
print(f"{len(patch)} 条，追加 {added} 个名称")
