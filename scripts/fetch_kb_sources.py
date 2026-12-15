"""知识库取材：按概念总表逐条抓百科原文，清洗裁剪后存 data/kb/sources/{id}.json。可中断续跑。
来源：萌娘百科(API extracts)、日文维基概念条目(原始 wikitext)、同人用語の基礎知識、pixiv 标签信息、AniList / VNDB 的属性定义。
用法: python fetch_kb_sources.py <defs|moegirl|doujin|pixiv|jawiki|umbrella>   一次跑一个来源，可并行开多个
"""
import json, os, re, sys, time, urllib.parse
from common import http, load, ROOT, RAW

KB = os.path.join(ROOT, "data", "kb")

concepts = json.load(open(os.path.join(KB, "concepts.json"), encoding="utf-8"))
names = json.load(open(os.path.join(KB, "names.json"), encoding="utf-8")) if os.path.exists(os.path.join(KB, "names.json")) else {}
steps = sys.argv[1:] or ["defs", "moegirl", "doujin", "pixiv", "jawiki"]
# 每个来源写各自的子目录，便于几个来源并行抓取互不覆盖
SRC = os.path.join(KB, "sources", "+".join(steps))
os.makedirs(SRC, exist_ok=True)
quote = lambda s: urllib.parse.quote(s, safe="")


def rec(c):
    p = os.path.join(SRC, c["id"] + ".json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {"id": c["id"]}


def put(r):
    json.dump(r, open(os.path.join(SRC, r["id"] + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def get(url, **kw):
    try:
        r = http(url, retries=kw.pop("retries", 4), **kw)
        return b"" if r[0] is None else r[0]     # http() 对 404 返回 (None, {})：页面不存在，不算网络失败
    except Exception as e:
        print("  give up:", url[:80], e, flush=True)
        return None


def ja_of(c):
    return (names.get(c["id"], {}).get("ja") or c.get("name_ja") or "").strip()


def zh_cands(c):
    base = c["name_zh"]
    out = [re.sub(r"[(（].*?[)）]", "", base).split("/")[0].strip()] + names.get(c["id"], {}).get("zh_alias", [])
    out += [p.strip() for p in re.sub(r"[(（].*?[)）]", "", base).split("/")[1:]]
    return [x for x in dict.fromkeys(out) if x]

# ---------- 属性定义（AniList 标签说明、VNDB trait 说明）----------
if "defs" in steps:
    body = get("https://graphql.anilist.co", data={"query": "{MediaTagCollection{name description category}}"})
    al = {t["name"]: t["description"] for t in json.loads(body)["data"]["MediaTagCollection"]} if body else {}
    vn = {t["name"]: t.get("description") or "" for t in load("vndb_traits.json")}
    for c in concepts:
        r = rec(c)
        r["anilist_def"] = [f"{n}: {al[n]}" for n in c["anilist"] if al.get(n)]
        r["vndb_def"] = [f"{n}: {re.sub(r'\\[/?[^\\]]*\\]', '', vn[n])[:500]}" for n in c["vndb"] if vn.get(n)]
        put(r)
    print("defs done", flush=True)

# ---------- 萌娘百科 ----------
def clean_moe(t):
    t = re.split(r"\n==\s*(注释|外部链接|参考资料|注釋|脚注)", t)[0]
    out, n_list = [], 0
    for line in t.split("\n"):
        if line.startswith("=="):
            n_list = 0
        short = len(line) < 40 and "——" in line
        n_list += short
        if short and n_list > 12:   # 角色/作品清单只留前 12 行
            continue
        out.append(line)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out))[:4000]

if "moegirl" in steps:
    API = "https://mzh.moegirl.org.cn/api.php?format=json&action=query&redirects=1&converttitles=1"
    for i, c in enumerate(concepts):
        r = rec(c)
        if "moegirl" in r:
            continue
        r["moegirl"] = None
        cands = zh_cands(c)[:4]
        body = get(API + "&prop=info&titles=" + quote("|".join(cands)))
        time.sleep(1.0)
        if body:
            q = json.loads(body).get("query", {})
            trans = {}
            for k in ("converted", "normalized", "redirects"):
                for m in q.get(k, []):
                    trans[m["from"]] = m["to"]
            def final(t):
                for _ in range(3):
                    t = trans.get(t, t)
                return t
            exist = {p["title"] for p in q.get("pages", {}).values() if "missing" not in p and "invalid" not in p}
            hit = next((final(t) for t in cands if final(t) in exist), None)
            if hit:
                b2 = get(API + "&prop=extracts&explaintext=1&titles=" + quote(hit))
                time.sleep(1.0)
                if b2:
                    for p in json.loads(b2).get("query", {}).get("pages", {}).values():
                        if p.get("extract") and len(p["extract"]) > 150:
                            r["moegirl"] = {"title": p["title"], "url": "https://zh.moegirl.org.cn/" + quote(p["title"]), "text": clean_moe(p["extract"])}
        put(r)
        if i % 40 == 0:
            print("moegirl", i, len(concepts), flush=True)
    print("moegirl done", flush=True)

# ---------- 同人用語の基礎知識 ----------
if "doujin" in steps:
    idx_path = os.path.join(KB, "doujin_index.json")
    if not os.path.exists(idx_path):
        idx, pages, seen = {}, ["pasok11.htm"], set()
        while pages:                      # 项目一览按 あ/か/さ… 行分页
            pg = pages.pop(0)
            if pg in seen:
                continue
            seen.add(pg)
            body = get("https://www.paradisearmy.com/doujin/" + pg)
            time.sleep(1.2)
            if not body:
                continue
            s = body.decode("cp932", "replace")
            for href, txt in re.findall(r"""href=["']?([^"' >]+\.htm)["']?[^>]*>([^<]{1,40})<""", s, flags=re.I):
                txt = txt.strip()
                if re.fullmatch(r".{1,4}\s*行", txt):
                    pages.append(href)
                elif txt.startswith("■"):
                    for name in re.split(r"\s*/\s*", txt.lstrip("■ ").strip()):
                        idx.setdefault(name.strip(), href)
        json.dump(idx, open(idx_path, "w", encoding="utf-8"), ensure_ascii=False)
    idx = json.load(open(idx_path, encoding="utf-8"))
    print("doujin index", len(idx), flush=True)
    for c in concepts:
        r = rec(c)
        if "doujin" in r:
            continue
        r["doujin"] = None
        ja = ja_of(c)
        key = next((k for k in (ja, ja + "もの", ja.replace("もの", "")) if k and k in idx), None)
        if key:
            body = get("https://www.paradisearmy.com/doujin/" + idx[key])
            time.sleep(1.2)
            if body:
                s = body.decode("cp932", "replace")
                s = re.sub(r"<script.*?</script>|<style.*?</style>", "", s, flags=re.S | re.I)
                t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s))
                i0 = t.find(key)
                r["doujin"] = {"title": key, "url": "https://www.paradisearmy.com/doujin/" + idx[key], "text": t[max(0, i0 - 50):][:3500]}
        put(r)
    print("doujin done", flush=True)

# ---------- pixiv 标签信息 ----------
if "pixiv" in steps:
    for i, c in enumerate(concepts):
        r = rec(c)
        ja = ja_of(c)
        if "pixiv" in r or not ja:
            continue
        r["pixiv"] = None
        body = get("https://www.pixiv.net/ajax/search/tags/" + quote(ja), retries=2)
        time.sleep(0.8)
        if body:
            b = json.loads(body).get("body") or {}
            px = b.get("pixpedia") or {}
            out = {"tag": ja, "abstract": px.get("abstract"), "parent": px.get("parentTag"),
                   "path": [x["tag"] for x in (b.get("breadcrumbs") or {}).get("successor", [])]}
            for kind, key in (("artworks", "illustManga"), ("novels", "novel")):
                b2 = get(f"https://www.pixiv.net/ajax/search/{kind}/{quote(ja)}?word={quote(ja)}&s_mode=s_tag_full&p=1", retries=2)
                time.sleep(0.8)
                if b2:
                    out[key + "_total"] = ((json.loads(b2).get("body") or {}).get(key) or {}).get("total")
            r["pixiv"] = out
        put(r)
        if i % 40 == 0:
            print("pixiv", i, len(concepts), flush=True)
    print("pixiv done", flush=True)

# ---------- 日文维基概念条目（原始 wikitext）----------
def clean_wiki(s, cap=5000, max_bullets=10):
    s = re.split(r"\n==+\s*(脚注|注釈|出典|参考文献|関連項目|外部リンク)\s*==+", s)[0]
    s = re.sub(r"<ref[^>/]*/>|<ref[^>]*>.*?</ref>", "", s, flags=re.S)
    s = re.sub(r"<!--.*?-->", "", s, flags=re.S)
    for _ in range(4):
        s = re.sub(r"\{\{[^{}]*\}\}", "", s)
    s = re.sub(r"\{\|.*?\|\}", "", s, flags=re.S)
    s = re.sub(r"\[\[(ファイル|File|画像|Category|カテゴリ):[^\]]*\]\]", "", s)
    s = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"'{2,}", "", s)
    out, bullets = [], 0
    for line in s.split("\n"):
        if line.startswith("="):
            bullets = 0
        if line.startswith("*"):
            bullets += 1
            if bullets > max_bullets:      # 作品清单只留前 10 项
                continue
        out.append(line)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip()[:5000]

if "jawiki" in steps:
    fails = 0
    for i, c in enumerate(concepts):
        r = rec(c)
        ja = ja_of(c)
        if "jawiki" in r or not ja:
            continue
        title, text = c.get("wiki") or ja, None     # 概念表可用 wiki 字段指定条目名
        for _ in range(2):
            body = get("https://ja.wikipedia.org/w/index.php?action=raw&title=" + quote(title), retries=3)
            time.sleep(1.5)
            if body is None:
                break
            text = body.decode("utf-8", "replace")
            m = re.match(r"#(?:REDIRECT|転送)\s*\[\[([^\]#|]+)", text, flags=re.I)
            if not m:
                break
            title, text = m.group(1), None
        if text is None and body is None:
            fails += 1
            if fails > 8:
                print("jawiki: too many failures, stop (rerun later to resume)", flush=True)
                break
            continue      # 不落盘，下次续跑重试
        fails = 0
        ok = text and len(text) > 600 and "曖昧さ回避" not in text[:400] and "{{Aimai" not in text and "{{aimai" not in text
        r["jawiki"] = {"title": title, "url": "https://ja.wikipedia.org/wiki/" + quote(title), "text": clean_wiki(text)} if ok else None
        put(r)
        if i % 40 == 0:
            print("jawiki", i, len(concepts), flush=True)
    print("jawiki done", flush=True)

# ---------- 日文维基的类型学/总论条目（全文），供按段落检索各概念的论述 ----------
UMBRELLA = """なろう系 異世界転生 異世界 悪役令嬢 ライトノベル 萌え 萌え属性 ハーレムもの ラブコメディ 日常系 空気系 セカイ系 デスゲーム ループもの
乙女ゲーム ボーイズラブ 百合_(ジャンル) 夢小説 ヤンデレ ツンデレ 美少女ゲーム 恋愛ゲーム 少女漫画 少年漫画 青年漫画 女性漫画 ティーンズラブ
オメガバース 魔法少女 ロボットアニメ 学園もの 異能バトル バトル漫画 ダーク・ファンタジー ハイ・ファンタジー ロー・ファンタジー サイバーパンク
スチームパンク 終末もの 架空戦記 ホラー漫画 推理漫画 スポーツ漫画 料理・グルメ漫画 4コマ漫画 おたく 腐女子 二次創作 やおい 男の娘 メイド喫茶
妹萌え 幼馴染 ウェブトゥーン ショートドラマ バーチャルYouTuber スローライフ 復讐劇 ピカレスク 転生 タイムリープ 小説家になろう カクヨム
オンライン小説 中二病 ストックキャラクター お約束 ヒロイン 主人公 悪役 ライバル ファンタジー サイエンス・フィクション ギャグ漫画 恋愛漫画
アイドルアニメ 美少女 ロリコン ショタコン 眼鏡っ娘 ツインテール 猫耳 巫女 メイド 執事 お嬢様 姫 勇者 魔王 騎士 エルフ 吸血鬼 ゾンビ
人工知能を題材とした作品 仮想世界 パラレルワールド ディストピア タイムトラベル 超能力 忍者 侍 探偵 怪盗 アンチヒーロー 三角関係 記憶喪失
漫画 日本の漫画 週刊少年ジャンプ 漫画家 同人誌 コミックマーケット 劇画 スポ根 コマ割り 脚本 物語 伏線 起承転結
テレビドラマ 日本のテレビドラマ トレンディドラマ 連続テレビ小説 大河ドラマ 刑事ドラマ 医療ドラマ 学園ドラマ 時代劇 特撮 2時間ドラマ 昼ドラマ
アドベンチャーゲーム 恋愛シミュレーションゲーム ビジュアルノベル コンピュータRPG ロールプレイングゲーム ソーシャルゲーム 泣きゲー
マルチエンディング サウンドノベル ギャルゲー 育成シミュレーションゲーム ガチャ テーブルトークRPG ゲーム実況 メディアミックス 実写化 恋愛ゲーム_(ゲームジャンル) ボスキャラクター クリフハンガー_(プロット) 次回予告 巡礼_(通俗)
役割語 日本語の一人称代名詞 女性語 方言 ルビ ボケとツッコミ ステレオタイプ""".split()
if "umbrella" in steps:
    for t in UMBRELLA:
        t = t.replace("_", " ")
        p = os.path.join(SRC, t.replace("/", "_") + ".json")
        if os.path.exists(p):
            continue
        title, text = t, None
        for _ in range(2):
            body = get("https://ja.wikipedia.org/w/index.php?action=raw&title=" + quote(title), retries=3)
            time.sleep(1.5)
            if body is None:
                break
            text = body.decode("utf-8", "replace")
            m = re.match(r"#(?:REDIRECT|転送)\s*\[\[([^\]#|]+)", text, flags=re.I)
            if not m:
                break
            title, text = m.group(1), None
        if text and len(text) > 800:
            json.dump({"title": title, "url": "https://ja.wikipedia.org/wiki/" + quote(title), "raw": text},
                      open(p, "w", encoding="utf-8"), ensure_ascii=False)
            print("umbrella", title, len(text), flush=True)
    print("umbrella done", flush=True)
