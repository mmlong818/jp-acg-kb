"""为每个知识库概念在 All The Tropes 里找候选条目，或按确认结果抽取正文。

python att_match.py candidates <att.db>          → data/kb/att/cand_NN.json（给核对 agent）
python att_match.py extract <att.db>             → 读 data/kb/att/ok_*.json，写 data/kb/sources/att/<id>.json
"""
import glob, json, os, re, sqlite3, sys
from common import ROOT

KB = os.path.join(ROOT, "data", "kb")
OUT = os.path.join(KB, "att")
mode, dbp = sys.argv[1], sys.argv[2]
con = sqlite3.connect(dbp)
norm = lambda s: re.sub(r"[^0-9a-z]", "", s.lower())

# ---- 假名 → 罗马字（够用来匹配 Tsundere / Yandere / Isekai / Ojou 这类标题） ----
K = dict(zip("あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわをん"
             "がぎぐげござじずぜぞだぢづでどばびぶべぼぱぴぷぺぽ",
             "a i u e o ka ki ku ke ko sa shi su se so ta chi tsu te to na ni nu ne no ha hi fu he ho ma mi mu me mo ya yu yo "
             "ra ri ru re ro wa o n ga gi gu ge go za ji zu ze zo da ji zu de do ba bi bu be bo pa pi pu pe po".split()))
Y = {"ゃ": "ya", "ゅ": "yu", "ょ": "yo"}


def romaji(s):
    s = "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in s)
    out, i = "", 0
    while i < len(s):
        c = s[i]
        if c in Y and out:
            # しゃ→sha、ちゅ→chu、じょ→jo；きゃ→kya
            out = out[:-1] + (Y[c][1:] if out.endswith(("shi", "chi", "ji")) else Y[c])
        elif c == "っ":
            nxt = K.get(s[i + 1], "") if i + 1 < len(s) else ""
            out += nxt[:1]
        elif c == "ー":
            out += out[-1:] if out else ""
        elif c in K:
            out += K[c]
        elif c.isascii() and c.isalnum():
            out += c.lower()
        else:
            return ""          # 含汉字等，放弃
        i += 1
    return out


def resolve(title):
    for _ in range(3):
        r = con.execute("SELECT redirect FROM pages WHERE title=?", (title,)).fetchone()
        if not r or not r[0]:
            return title if r else None
        title = r[0]
    return None


def lookup(name):
    n = norm(name)
    if len(n) < 3:
        return []
    return [t for t in (resolve(t) for (t,) in con.execute("SELECT title FROM pages WHERE norm=?", (n,))) if t and "/" not in t]


def clean(t):
    t = re.sub(r"<!--.*?-->|<ref[^>]*/>|<ref.*?</ref>", "", t, flags=re.S)
    for _ in range(4):
        t = re.sub(r"\{\{[^{}]*\}\}", "", t)
    t = re.sub(r"\[\[(?:File|Image|Category):[^\]]*\]\]", "", t, flags=re.I)
    t = re.sub(r"\[\[([^\]|]*\|)?([^\]]*)\]\]", r"\2", t)
    t = re.sub(r"\[https?://\S+ ([^\]]*)\]", r"\1", t)
    t = re.sub(r"'{2,}", "", t)
    t = re.sub(r"<[^>]+>", "", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()


def intro(title, n=500):
    r = con.execute("SELECT text FROM pages WHERE title=?", (title,)).fetchone()
    return clean((r[0] or "").split("\n==")[0])[:n] if r else ""


concepts = json.load(open(os.path.join(KB, "concepts.json"), encoding="utf-8"))
names = json.load(open(os.path.join(KB, "names.json"), encoding="utf-8"))

proposed = {}
for f in glob.glob(os.path.join(OUT, "prop_out_*.json")):
    for k, v in json.load(open(f, encoding="utf-8")).items():
        proposed.setdefault(k, []).extend(v)

if mode == "propose":
    os.makedirs(OUT, exist_ok=True)
    kb = sqlite3.connect(os.path.join(ROOT, "data", "jp_acg.db"))
    defs = dict(kb.execute("SELECT id, definition FROM kb_entries"))
    rows = [{"id": c["id"], "zh": c["name_zh"], "ja": names.get(c["id"], {}).get("ja") or c.get("name_ja") or "", "en": c.get("name_en") or "",
             "def": (defs.get(c["id"]) or "")[:120]} for c in concepts]
    for i in range(0, len(rows), 140):
        json.dump(rows[i:i + 140], open(os.path.join(OUT, f"prop_in_{i // 140 + 1:02d}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("propose files", (len(rows) + 139) // 140)

if mode == "candidates":
    os.makedirs(OUT, exist_ok=True)
    rows = []
    for c in concepts:
        ja = names.get(c["id"], {}).get("ja") or c.get("name_ja") or ""
        keys = [c.get("name_en") or "", *c.get("anilist", []), *c.get("vndb", []), romaji(ja), romaji(re.sub(r"(もの|系)$", "", ja))]
        cand = []
        keys = proposed.get(c["id"], []) + keys
        for k in keys:
            for t in lookup(k) if k else []:
                if t and t not in cand:
                    cand.append(t)
        # 英文名逐词：标题包含全部词的条目（最多 4 个）
        words = [w for w in re.findall(r"[A-Za-z]{3,}", c.get("name_en") or "")]
        if words:
            q = " AND ".join("norm LIKE ?" for _ in words)
            for (t,) in con.execute(f"SELECT title FROM pages WHERE redirect IS NULL AND title NOT LIKE '%/%' AND {q} ORDER BY length(title) LIMIT 3", [f"%{norm(w)}%" for w in words]):
                if t not in cand:
                    cand.append(t)
        cand = cand[:6]
        if cand:
            rows.append({"id": c["id"], "zh": c["name_zh"], "ja": ja, "en": c.get("name_en") or "", "dims": c["dims"],
                         "candidates": [{"title": t, "intro": intro(t)} for t in cand]})
    for f in glob.glob(os.path.join(OUT, "cand_*.json")):
        os.remove(f)
    for i in range(0, len(rows), 60):
        json.dump(rows[i:i + 60], open(os.path.join(OUT, f"cand_{i // 60 + 1:02d}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("concepts with candidates", len(rows), "of", len(concepts), "files", (len(rows) + 59) // 60)

elif mode == "extract":
    ok = {}
    for f in sorted(glob.glob(os.path.join(OUT, "ok_*.json"))):
        ok.update(json.load(open(f, encoding="utf-8")))
    d = os.path.join(KB, "sources", "att")
    os.makedirs(d, exist_ok=True)
    keep = re.compile(r"anime|manga|video game|visual novel|light novel|live.action|tv|web|real life|general", re.I)
    n = 0
    for cid, titles in ok.items():
        parts = []
        for t in titles[:2]:
            r = con.execute("SELECT text FROM pages WHERE title=?", (t,)).fetchone()
            if not r or not r[0]:
                continue
            secs = re.split(r"\n(==+[^=\n]+==+)\s*\n", "\n" + r[0])
            body = clean(secs[0])
            for h, s in zip(secs[1::2], secs[2::2]):
                if keep.search(h):
                    body += f"\n\n{h.strip('= ')}\n" + clean(s)
            parts.append({"title": t, "url": "https://allthetropes.org/wiki/" + t.replace(" ", "_"), "text": body[:6000]})
        if parts:
            json.dump({"att": parts}, open(os.path.join(d, cid + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            n += 1
    print("extracted", n)

if mode == "batches":
    # 修订批次：已有条目 + All The Tropes 原文 → data/kb/batches/RNN.json
    ent = {}
    ed = os.path.join(KB, "entries")
    for f in sorted(os.listdir(ed)):
        for e in json.load(open(os.path.join(ed, f), encoding="utf-8")):
            ent[e["id"]] = e
    cmap = {c["id"]: c for c in concepts}
    bd = os.path.join(KB, "batches")
    os.makedirs(bd, exist_ok=True)
    for f in glob.glob(os.path.join(bd, "R*.json")):
        os.remove(f)
    items = []
    for fn in sorted(os.listdir(os.path.join(KB, "sources", "att"))):
        cid = fn[:-5]
        c = cmap.get(cid)
        if not c or cid not in ent:
            continue
        att = json.load(open(os.path.join(KB, "sources", "att", fn), encoding="utf-8"))["att"]
        items.append({"id": cid, "name_zh": c["name_zh"], "name_ja": ent[cid].get("name_ja") or c.get("name_ja"), "name_en": c.get("name_en") or "",
                      "dims": c["dims"], "tier": c["tier"], "entry": ent[cid], "att": att})
    items.sort(key=lambda x: x["id"])
    n = 0
    for i in range(0, len(items), 12):
        n += 1
        json.dump(items[i:i + 12], open(os.path.join(bd, f"R{n:02d}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("revise items", len(items), "batches", n)
