"""校验撰写好的条目文件 data/kb/entries/<批次>.json 是否符合 WRITING_GUIDE.md。
用法：python -X utf8 check_kb_entries.py Y01 [Y02 …]；不带参数时校验全部 Y、X、S、W、T、P 批次和尚未合并的 U 批次。有问题时退出码为 1。
"""
import glob, json, os, re, sys
from common import ROOT

KB = os.path.join(ROOT, "data", "kb")
LIST_FIELDS = ("aliases", "parents", "related", "elements", "structure", "variants", "combos", "works", "examples", "sources")
CJK = re.compile(r"[一-鿿぀-ヿ]")
LEN = {"A": (400, 1100), "B": (200, 600)}     # 汉字与假名数（不含 examples），比指南略宽


def body_len(e):
    parts = [e.get("definition") or "", e.get("origin") or ""]
    for k in ("elements", "structure", "variants"):
        parts += [str(x) for x in e.get(k) or []]
    parts += [str(v) for v in (e.get("analysis") or {}).values()]
    return len(CJK.findall("".join(parts)))


def check_usage(batch, out, inp):
    """U 批次：只含 id、usage_anime、usage_novel 三个键。"""
    errs = []
    got = [e.get("id") for e in out]
    if sorted(got) != sorted(inp):
        errs.append(f"{batch}: id 不一致，缺 {sorted(set(inp) - set(got))}，多 {sorted(set(got) - set(inp))}")
    for e in out:
        tag = f"{batch}/{e.get('id')}"
        if set(e) != {"id", "usage_anime", "usage_novel"}:
            errs.append(f"{tag}: 只能有 id、usage_anime、usage_novel 三个键，现有 {sorted(e)}")
        for k in ("usage_anime", "usage_novel"):
            n = len(CJK.findall(e.get(k) or ""))
            if not 70 <= n <= 260:
                errs.append(f"{tag}: {k} {n} 字，应在 70–260")
            if re.search(r"短剧|竖屏|[1-3]\s*分钟一集", e.get(k) or ""):
                errs.append(f"{tag}: {k} 还在写短剧")
        if e.get("usage_anime") and e.get("usage_anime") == e.get("usage_novel"):
            errs.append(f"{tag}: 两种用法写成了同一段")
    return errs


def check(batch):
    errs = []
    bp, ep = os.path.join(KB, "batches", batch + ".json"), os.path.join(KB, "entries", batch + ".json")
    if not os.path.exists(ep):
        return [f"{batch}: 没有输出文件"]
    try:
        out = json.load(open(ep, encoding="utf-8"))
    except Exception as ex:
        return [f"{batch}: JSON 解析失败 {ex}"]
    inp = {x["id"]: x for x in json.load(open(bp, encoding="utf-8"))}
    if batch[0] == "U":
        return check_usage(batch, out, inp)
    got = [e.get("id") for e in out]
    if sorted(got) != sorted(inp):
        errs.append(f"{batch}: id 不一致，缺 {sorted(set(inp) - set(got))}，多 {sorted(set(got) - set(inp))}")
    for e in out:
        i, src = e.get("id"), inp.get(e.get("id"), {})
        tag = f"{batch}/{i}"
        if not e.get("definition"):
            errs.append(f"{tag}: definition 为空")
        if e.get("grounding") not in ("百科", "定义", "通识"):
            errs.append(f"{tag}: grounding 不合法 {e.get('grounding')!r}")
        for k in LIST_FIELDS:
            if not isinstance(e.get(k, []), list):
                errs.append(f"{tag}: {k} 不是数组")
        an = e.get("analysis") or {}
        if "short_drama" in an:
            errs.append(f"{tag}: 还在写 short_drama")
        if batch[0] in "YXSWTP":
            ex = e.get("examples") or []
            if batch[0] in "YX" and not 3 <= len(ex) <= 6:
                errs.append(f"{tag}: examples 应为 3–6 项，现有 {len(ex)}")
            for x in ex:   # 日文示范句要带中文意思：至少两组括号（中文意思）（说话人）
                if len(re.findall(r"[ぁ-ゖ]", x)) >= 3 and not re.search(r"（[^（）]+）\s*（[^（）]+）\s*$", x):
                    errs.append(f"{tag}: 日文示范句缺中文意思：{x[:40]}")
            for k in ("usage_anime", "usage_novel"):
                if not an.get(k):
                    errs.append(f"{tag}: analysis.{k} 为空")
            for k in ("elements", "structure"):
                if len(e.get(k) or []) < 2:
                    errs.append(f"{tag}: {k} 少于 2 项")
            lo, hi = LEN.get(src.get("tier", "A"), LEN["A"])
            n = body_len(e)
            if not lo <= n <= hi:
                errs.append(f"{tag}: 正文 {n} 字，{src.get('tier', 'A')} 档应在 {lo}–{hi}")
        if e.get("grounding") == "通识" and e.get("works"):
            errs.append(f"{tag}: 通识条目不应列代表作")
    return errs


batches = sys.argv[1:] or sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(KB, "batches", "[YXSWTP]*.json")) + glob.glob(os.path.join(KB, "entries", "U*.json")))
allerr = [x for b in batches for x in check(b)]
print("\n".join(allerr) if allerr else f"OK：{len(batches)} 个批次全部通过")
sys.exit(1 if allerr else 0)
