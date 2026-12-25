"""猫叔的日式二次元创作仓库 MCP 服务器（stdio，纯 Python 标准库，Python 3.9+）。

数据：优先读仓库里的 web/data.js；单独拷走本文件使用时，从在线浏览页下载 data.js 并缓存 7 天（环境变量 JP_ACG_KB_DATA 可指定数据文件）。
用法见仓库 docs/mcp.md。许可：CC BY-NC 4.0（不可商用，转载署名）。
"""
import json, os, re, sys, tempfile, time, urllib.request

REMOTE = "https://mmlong818.github.io/jp-acg-kb/data.js"
LOCAL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "web", "data.js")
CACHE = os.path.join(tempfile.gettempdir(), "jp-acg-kb-data.js")
ATTRIBUTION = "来源：猫叔的日式二次元创作仓库 https://github.com/mmlong818/jp-acg-kb （CC BY-NC 4.0，转载请署名，不可商用）"
GL = {"百科": "依据百科原文", "定义": "仅依据属性定义", "通识": "无来源原文，按通识撰写，需核对"}
PROTOCOLS = ("2025-06-18", "2025-03-26", "2024-11-05")


def load():
    path = os.environ.get("JP_ACG_KB_DATA") or (LOCAL if os.path.exists(LOCAL) else CACHE)
    if path == CACHE and (not os.path.exists(CACHE) or time.time() - os.path.getmtime(CACHE) > 7 * 86400):
        req = urllib.request.Request(REMOTE, headers={"User-Agent": "jp-acg-kb-mcp/1.0"})
        with urllib.request.urlopen(req, timeout=60) as r:
            data = r.read()
        with open(CACHE, "wb") as f:
            f.write(data)
    with open(path, encoding="utf-8") as f:
        s = f.read().strip()
    return json.loads(s[s.index("=") + 1:].rstrip(";"))


DB = None


def db():
    global DB
    if DB is None:
        DB = load()
        DB["_byid"] = {e["id"]: e for e in DB["kb"]}
        # 名称 -> 条目，规则与浏览页 web/index.html 的 KBN 相同：中文名最优先，别名、日文名先到先得
        exact, loose = {}, {}
        for e in DB["kb"]:
            exact[e["zh"]] = e
            loose[norm(e["zh"])] = e
            for n in [*e["alias"], e["ja"]]:
                if n:
                    exact.setdefault(n, e)
                    loose.setdefault(norm(n), e)
        for e in DB["kb"]:   # 英文名只用于宽松查找，排在最后
            if e["en"]:
                loose.setdefault(norm(e["en"]), e)
        DB["_byname"], DB["_loose"] = exact, loose
    return DB


def norm(s):
    return re.sub(r"[\s・·、，,。.「」『』()（）\-_/]", "", str(s)).lower()


def lookup(name):
    """名称 -> 条目，与浏览页相同：先整体精确匹配，找不到再去掉第一个括号及其后的部分。"""
    m = db()["_byname"]
    return m.get(name) or m.get(re.sub(r"[（(].*$", "", name))


def resolve(name):
    """条目互链（上位、相关、常见组合）里的名字 -> 条目，与浏览页的 kbLink 相同：对应条目已存档时不算链接。"""
    e = lookup(str(name))
    return e if e and e["st"] != "存档" else None


def find(key):
    """用户给的 id 或名称 -> 条目（含存档条目）。先按 id，再按浏览页的名称规则，最后忽略大小写、空格和标点宽松匹配（含英文名、括号内外分别试）。"""
    d, key = db(), str(key).strip()
    e = d["_byid"].get(key) or lookup(key) or d["_loose"].get(norm(key))
    if e:
        return e
    for n in [re.sub(r"[（(].*?[）)]", "", key), *re.findall(r"[（(](.*?)[）)]", key)]:
        if n.strip() and (e := d["_loose"].get(norm(n))):
            return e
    return None


def score(e, q):
    names = [e["zh"], e["ja"], e["en"], *e["alias"]]
    if any(norm(n) == q for n in names if n):
        return 100
    if any(q in norm(n) for n in names if n):
        return 60
    if q in norm(e["def"]):
        return 30
    body = " ".join([e.get("origin") or "", *e["elements"], *e["structure"], *e["variants"], e.get("appeal") or "", e.get("ua") or "", e.get("un") or ""])
    return 10 if q in norm(body) else 0


def brief(e):
    return {"id": e["id"], "名称": e["zh"], "日文": e["ja"], "模块": e["mod"], "子类": e["sub"], "状态": e["st"], "依据": e["g"], "定义": e["def"]}


def md(e, full=True):
    L = [f"## {e['zh']}（{e['id']}）", " / ".join(x for x in [e["ja"], e["en"]] if x)]
    if e["alias"]:
        L.append("别名：" + "、".join(e["alias"]))
    L.append(f"模块：{e['mod']}" + (f"/{e['sub']}" if e["sub"] else "") + f"　依据：{GL.get(e['g'], e['g'])}" + ("　（已存档）" if e["st"] == "存档" else ""))
    if e["merged"]:
        L.append(f"这条与 {e['merged']} 重复，以那一条为准。")
    L.append("\n**定义**　" + e["def"])
    secs = [("起源与演变", e.get("origin")), ("构成要素", e["elements"]), ("结构 / 用法", e["structure"]), ("变体", e["variants"]), ("示范（自写）", e.get("ex")),
            ("常见组合", e["combos"]), ("代表作", e["works"])] if full else [("构成要素", e["elements"]), ("结构 / 用法", e["structure"]), ("示范（自写）", e.get("ex"))]
    secs += [("受众为什么喜欢（分析）", e.get("appeal")), ("常见雷区（分析）", e.get("pitfalls")),
             ("编剧用法·动画（分析）", e.get("ua")), ("编剧用法·轻小说（分析）", e.get("un"))]
    for title, v in secs:
        if not v:
            continue
        L.append(f"\n**{title}**")
        L.append("\n".join("- " + x for x in v) if isinstance(v, list) else v)
    if full:
        if e["parents"] or e["related"]:
            L.append("\n上位：" + "、".join(e["parents"]) + "　相关：" + "、".join(e["related"]))
        if e["src"]:
            L.append("\n来源：" + "；".join(f"{s['name']}「{s['title']}」{s.get('url', '')}" for s in e["src"]))
    return "\n".join(L)


def t_search(query="", module="", tier="", archived=False, limit=10):
    d, q = db(), norm(query)
    rows = []
    for e in d["kb"]:
        if module and e["mod"] != module or tier and e["tier"] != tier or e["st"] == "存档" and not archived:
            continue
        s = score(e, q) if q else 1
        if s:
            rows.append((s, e))
    rows.sort(key=lambda x: -x[0])
    limit = max(1, min(int(limit or 10), 50))
    return {"total": len(rows), "results": [brief(e) for _, e in rows[:limit]],
            "hint": "用 kb_get 看全文，用 kb_context 打包多个条目给剧本创作"}


def t_get(key):
    e = find(key)
    if not e:
        alt = t_search(key, limit=5)["results"]
        return f"没有找到「{key}」。相近条目：" + "、".join(f"{r['名称']}（{r['id']}）" for r in alt) if alt else f"没有找到「{key}」。"
    return md(e) + "\n\n" + ATTRIBUTION


def t_context(keys, brief_mode=True):
    out, miss = [], []
    for k in keys[:12]:
        e = find(k)
        (out.append(md(e, full=not brief_mode)) if e else miss.append(k))
    head = "# 创作参考（猫叔的日式二次元创作仓库）\n事实项来自所列来源；标「分析」的段落是编者归纳，可作为创作建议。"
    tail = ("\n\n未找到：" + "、".join(miss) if miss else "") + "\n\n" + ATTRIBUTION
    return head + "\n\n" + "\n\n".join(out) + tail


PACK_MODS = ("语言", "行为", "套路")


def t_pack(archetype, modules=None, per_module=4, brief_mode=True):
    """以一个角色原型为中心，按条目之间的互链和提及，挑出相配的语言、行为、套路条目，打包成一份创作参考。"""
    a = find(archetype)
    if not a:
        alt = t_search(archetype, module="角色", limit=5)["results"]
        return f"没有找到角色原型「{archetype}」。" + ("相近条目：" + "、".join(f"{r['名称']}（{r['id']}）" for r in alt) if alt else "")
    mods = [m for m in (modules or PACK_MODS) if m]
    n = max(1, min(int(per_module or 4), 8))
    # 原型的各种叫法：中文名去括号、括号内、日文、英文、别名
    toks = {t for t in [re.sub(r"[（(].*?[）)]", "", a["zh"]), *re.findall(r"[（(](.*?)[）)]", a["zh"]), a["ja"], a["en"], *a["alias"]]
            if t and len(t) >= 2}
    fwd = {}
    for f, label in (("combos", "原型条目列为常见组合"), ("related", "原型条目列为相关")):
        for x in a[f]:
            e = resolve(x)
            if e and e["id"] != a["id"]:
                fwd.setdefault(e["id"], label)
    count = lambda v: sum((" ".join(v) if isinstance(v, list) else (v or "")).count(t) for t in toks)
    names = {"combos": "常见组合", "related": "相关", "parents": "上位"}
    picked = {m: [] for m in mods}
    for e in db()["kb"]:
        if e["st"] != "现役" or e["mod"] not in picked or e["id"] == a["id"]:
            continue
        sc, why = 0, []
        if e["id"] in fwd:
            sc += 5
            why.append(fwd[e["id"]])
        back = [f for f in ("combos", "related", "parents") if any((r := resolve(x)) and r["id"] == a["id"] for x in e[f])]
        if back:
            sc += 4 + (3 if "parents" in back else 0)
            why.append("本条把原型列为" + "/".join(names[f] for f in back))
        if any(t in e["zh"] or t in e["ja"] for t in toks):
            sc += 4
            why.append("名称里带原型名")
        hits = []
        for f, label in (("def", "定义"), ("variants", "变体"), ("ex", "示范"), ("structure", "用法"), ("elements", "要素"),
                         ("ua", "动画用法"), ("un", "轻小说用法")):
            k = count(e.get(f))
            if k:
                sc += min(k, 3)
                hits.append(label)
        if hits:
            why.append("、".join(hits) + "里写到原型")
        if sc:
            picked[e["mod"]].append((sc, e["tier"] == "A", e, why))
    out = [f"# 角色原型创作包：{a['zh']}（猫叔的日式二次元创作仓库）",
           "按条目之间的互链（常见组合、相关）和正文提及挑选，排在前面的关联更直接。事实项来自所列来源；标「分析」的段落是编者归纳。",
           "", md(a, full=False)]
    more = []
    for m in mods:
        rows = sorted(picked[m], key=lambda r: (-r[0], not r[1]))
        if not rows:
            out += ["", f"# {m}", f"没有找到与这个原型直接关联的{m}条目，可以用 kb_search 按关键词找。"]
            continue
        out += ["", f"# {m}（关联 {len(rows)} 条，列前 {min(n, len(rows))} 条）"]
        for _, _, e, why in rows[:n]:
            out += ["", "> 关联：" + "；".join(why), "", md(e, full=not brief_mode)]
        if len(rows) > n:
            more.append(f"{m}：" + "、".join(f"{e['zh']}（{e['id']}）" for _, _, e, _ in rows[n:n + 10]))
    if more:
        out += ["", "其余候选（可用 kb_get 取全文）", *("- " + x for x in more)]
    out += ["", ATTRIBUTION]
    return "\n".join(out)


def t_dims():
    d = db()
    mods = {}
    for e in d["kb"]:
        if e["st"] == "现役":
            k = e["mod"] + (f"/{e['sub']}" if e["sub"] else "")
            mods[k] = mods.get(k, 0) + 1
    return {"条目数": len(d["kb"]), "现役条目数": sum(mods.values()), "模块/子类（现役）": mods,
            "依据等级": GL, "档位": {"A": "深写", "B": "简写"}, "说明": "存档条目默认不出现在 kb_search 结果里，archived=true 时包括"}


def t_trend(name):
    d, q = db(), norm(name)
    hits = [t for t in d["tags"] if q in (norm(t["z"] or ""), norm(t["n"]))] or [t for t in d["tags"] if q in norm(t["z"] or "") or q in norm(t["n"])]
    if not hits:
        return f"没有找到标签「{name}」。"
    years = d["meta"]["years"]
    res = []
    for t in hits[:5]:
        r = {"标签": t["z"], "原名": t["n"], "来源": t["s"], "维度": t["d"], "作品数": t["t"], "说明": "数值为该年带此标签作品占比（%）"}
        for scope, auds in t["y"].items():
            r[scope] = {aud: dict(zip(years, v)) for aud, v in auds.items()}
        if t.get("jp"):
            r["日本偏好"] = {"动画数": t["jp"][0], "全球人气百分位均值": t["jp"][1], "日文维基浏览百分位均值": t["jp"][2]}
        if t.get("v"):
            r["视觉小说角色"] = {aud: {"角色数": v[0], "占比%": v[1]} for aud, v in t["v"].items()}
        res.append(r)
    return res


def t_facts(query="", limit=20):
    d, q = db(), norm(query)
    hit = lambda *xs: not q or any(q in norm(x) for x in xs if x)
    facts = [{"主题": f[0], "事实": f[1], "年": f[2], "来源": f[3], "链接": f[4]} for f in d["facts"] if hit(f[0], f[1])]
    plat = [{"平台": p[0], "榜单": p[1], "分组": p[2], "年": p[3], "名次": p[4], "作品": p[5], "题材提示": p[7], "链接": p[8]}
            for p in d["platforms"] if hit(p[0], p[5], p[7])]
    aw = [{"奖项": a[0], "部门": a[1], "年": a[2], "名次": a[3], "作品": a[4], "作者": a[5]} for a in d["awards"] if hit(a[0], a[4], a[5])]
    n = max(1, min(int(limit or 20), 100))
    return {"市场事实": facts[:n], "平台年榜": plat[:n], "奖项榜单": aw[:n]}


S = lambda **p: {"type": "object", "properties": p}
TOOLS = [
    {"name": "kb_search", "description": "搜索猫叔的日式二次元创作仓库（日番与轻小说编剧知识库）：术语、形式类型、世界观、角色、语言、行为、套路、编剧结构八个模块。query 可用中文、日文或英文；可按模块、档位筛选。返回条目摘要。",
     "inputSchema": S(query={"type": "string", "description": "关键词，如 恶役千金 / 悪役令嬢 / tsundere；留空则按热度列出"},
                      module={"type": "string", "enum": ["", "术语", "形式类型", "世界观", "角色", "语言", "行为", "套路", "编剧结构"]},
                      tier={"type": "string", "enum": ["", "A", "B"]},
                      archived={"type": "boolean", "default": False, "description": "是否包括已存档条目"},
                      limit={"type": "integer", "default": 10, "maximum": 50})},
    {"name": "kb_get", "description": "按 id（如 k001）或名称（中/日/英/别名）读取一个条目全文：定义、起源、构成要素、结构、变体、组合、代表作、受众喜好分析、雷区、编剧用法（动画 / 轻小说）、来源链接。",
     "inputSchema": {**S(key={"type": "string"}), "required": ["key"]}},
    {"name": "kb_context", "description": "把多个条目打包成一份给剧本创作用的参考（最多 12 个），适合直接放进写剧本的上下文。brief=true 时只保留定义、要素、结构、喜好、雷区、编剧用法。",
     "inputSchema": {**S(keys={"type": "array", "items": {"type": "string"}, "description": "条目 id 或名称"},
                         brief={"type": "boolean", "default": True}), "required": ["keys"]}},
    {"name": "kb_pack", "description": "角色原型创作包：给一个角色原型（如 傲娇 / ツンデレ / 恶役千金 / k067），按条目之间的互链和正文提及，挑出与它相配的语言（人称、句尾、口癖）、行为（反应、互动）、套路条目，连同原型本身打包成一份创作参考，每条附关联理由和自写示范。",
     "inputSchema": {**S(archetype={"type": "string", "description": "角色原型的 id 或名称（中/日/英/别名）"},
                         modules={"type": "array", "items": {"type": "string", "enum": ["语言", "行为", "套路", "世界观", "编剧结构", "形式类型", "角色", "术语"]},
                                  "description": "要打包的模块，默认 语言、行为、套路"},
                         per_module={"type": "integer", "default": 4, "maximum": 8, "description": "每个模块最多取几条"},
                         brief={"type": "boolean", "default": True}), "required": ["archetype"]}},
    {"name": "kb_dimensions", "description": "列出知识库的模块、子类、依据等级及各自条目数。", "inputSchema": S()},
    {"name": "trend_tag", "description": "查询某个题材 / 属性标签 2018 年以来在动画、漫画、なろう小说中的逐年占比（分男性向 / 女性向），以及日本本土偏好指标。",
     "inputSchema": {**S(name={"type": "string", "description": "标签中文名或原名，如 异世界 / Isekai / 悪役令嬢"}), "required": ["name"]}},
    {"name": "market_facts", "description": "检索日本短剧 / AI 动画市场事实、各漫画平台年榜、漫画与轻小说奖项榜单，每条带来源链接。",
     "inputSchema": S(query={"type": "string"}, limit={"type": "integer", "default": 20})},
]
CALL = {"kb_search": t_search, "kb_get": t_get, "kb_context": lambda keys, brief=True: t_context(keys, brief),
        "kb_pack": lambda archetype, modules=None, per_module=4, brief=True: t_pack(archetype, modules, per_module, brief),
        "kb_dimensions": t_dims, "trend_tag": t_trend, "market_facts": t_facts}


def handle(m):
    mid, method, p = m.get("id"), m.get("method"), m.get("params") or {}
    if method == "initialize":
        v = p.get("protocolVersion")
        return {"protocolVersion": v if v in PROTOCOLS else PROTOCOLS[0], "capabilities": {"tools": {}},
                "serverInfo": {"name": "jp-acg-kb", "version": "1.0.0"},
                "instructions": "猫叔的日式二次元创作仓库（日番与轻小说编剧知识库）：先 kb_search 找条目（默认不含已存档条目），再 kb_get 或 kb_context 取全文；围绕一个角色原型写戏时用 kb_pack 一次取齐相配的语言、行为、套路条目。标「分析」的段落是编者归纳；依据为「通识」的条目需核对。引用请署名，不可商用。"}
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": TOOLS}
    if method == "tools/call":
        fn = CALL.get(p.get("name"))
        if not fn:
            raise LookupError(f"unknown tool {p.get('name')}")
        try:
            r = fn(**(p.get("arguments") or {}))
            text = r if isinstance(r, str) else json.dumps(r, ensure_ascii=False, indent=1)
            return {"content": [{"type": "text", "text": text}], "isError": False}
        except Exception as ex:
            return {"content": [{"type": "text", "text": f"{type(ex).__name__}: {ex}"}], "isError": True}
    raise LookupError(f"method not found: {method}")


def main():
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    for line in sys.stdin:
        line = line.lstrip("﻿")   # 部分 Windows 管道会在开头加 BOM
        if not line.strip():
            continue
        try:
            m = json.loads(line)
        except ValueError:
            continue
        if "id" not in m:          # 通知，无需回复
            continue
        try:
            resp = {"jsonrpc": "2.0", "id": m["id"], "result": handle(m)}
        except LookupError as ex:
            resp = {"jsonrpc": "2.0", "id": m["id"], "error": {"code": -32601, "message": str(ex)}}
        except Exception as ex:
            resp = {"jsonrpc": "2.0", "id": m["id"], "error": {"code": -32603, "message": f"{type(ex).__name__}: {ex}"}}
        sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
