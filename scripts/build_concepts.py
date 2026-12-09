"""把三个来源的标签合并成知识库的概念总表 data/kb/concepts.json。
合并规则：中文名规范化后相同视为同一概念；ALIAS 里手工指定的近义词并到同一概念。"""
import json, os, re, sqlite3
from common import ROOT

con = sqlite3.connect(os.path.join(ROOT, "data", "jp_acg.db"))
DIMS = ("题材", "世界观", "角色", "套路")

# 近义并入：左边(规范化后的中文名) -> 右边(概念名)
ALIAS = {
    "后宫": "后宫", "逆后宫": "逆后宫", "学园": "学校", "中世纪风": "中世纪", "被流放": "追放(被逐出/流放)", "被逐出队伍": "追放(被逐出/流放)",
    "包办婚姻": "政治联姻", "领地": "内政/领地经营", "内政": "内政/领地经营", "驯兽": "驯兽师/从魔", "驯兽师": "驯兽师/从魔",
    "时间回溯": "时间循环/死亡回归", "时间循环": "时间循环/死亡回归", "恶魔": "恶魔/魔族", "打脸": "打脸(ざまぁ)", "温馨": "治愈系",
    "重生回到过去": "重生回到过去(逆行)", "异世界穿越": "异世界穿越(转移)", "外挂": "外挂/金手指", "主角最强": "主角最强/无双",
    "溺爱": "溺爱", "身份差距恋": "身份差距恋", "兽耳": "兽耳", "猫耳": "兽耳", "魔法师": "魔法师", "大小姐": "大小姐", "贵族千金": "大小姐",
    "恋爱喜剧": "恋爱喜剧", "搞笑": "喜剧", "闹剧": "喜剧", "悬疑推理": "悬疑", "推理": "悬疑", "迷宫": "迷宫/地下城",
    "冷娇": "冷娇", "假小子": "假小子", "孤儿": "孤儿", "双胞胎": "双胞胎", "双胞胎姐妹": "双胞胎", "精灵": "精灵", "公主": "公主",
    "王子": "王子", "骑士": "骑士", "女仆": "女仆", "教师": "教师", "偶像": "偶像", "侦探": "侦探", "巫女": "巫女", "执事": "执事",
    "高中生": "高中生", "女高中生": "高中生", "妹妹": "妹妹", "义妹": "义妹/继妹", "无血缘姐妹": "义妹/继妹", "魔法少女": "魔法少女",
    "家里蹲": "家里蹲", "中二病": "中二病", "百合": "百合", "BL": "BL", "性转": "性转(TS)", "战记": "战记", "原创战记": "战记",
    "架空战记": "架空战记", "游戏世界": "游戏世界/游戏化", "VR网游": "VR网游", "虚拟世界": "VR网游", "电子游戏": "游戏世界/游戏化",
    "赌博": "赌博", "美食": "美食", "料理": "美食", "职场": "职场", "职场工作": "职场", "职业题材": "职场", "OL": "OL", "上班族": "OL",
    "优雅有教养": "大和抚子/优雅", "大和抚子": "大和抚子/优雅", "天然呆": "天然呆", "毒舌": "毒舌", "兄控": "兄控/妹控", "妹控": "兄控/妹控",
    "姐": "兄控/妹控", "成长": "成长", "复仇": "复仇", "转生": "转生", "异世界": "异世界", "生存": "生存", "诅咒": "诅咒",
}
EXTRA = [  # 标签体系之外、但做选题绕不开的类型学术语：(概念名, 日文, 维度)
    ("なろう系", "なろう系", "题材"), ("世界系(セカイ系)", "セカイ系", "题材"), ("日常系/空气系", "日常系", "题材"),
    
    ("乙女游戏", "乙女ゲーム", "题材"), ("梦小说", "夢小説", "题材"), ("ABO(欧米伽宇宙)", "オメガバース", "世界观"),
    ("轻小说", "ライトノベル", "题材"), ("萌与萌属性", "萌え", "角色"), ("完美男友(スパダリ)", "スパダリ", "角色"),
    ("腹黑", "腹黒", "角色"), ("俺样(霸道)", "俺様", "角色"), ("弱气(ヘタレ)", "ヘタレ", "角色"), ("地雷系", "地雷系", "角色"),
    ("雌小鬼(メスガキ)", "メスガキ", "角色"), ("对宅友善的辣妹", "オタクに優しいギャル", "角色"), ("无口", "無口", "角色"),
    ("残念系", "残念な美人", "角色"), ("当马(炮灰情敌)", "当て馬", "角色"),
    ("负犬女主(败犬)", "負けヒロイン", "角色"), ("主人公补正", "主人公補正", "套路"), ("死亡flag", "死亡フラグ", "套路"),
    ("幸运色狼", "ラッキースケベ", "套路"), ("泳装回/温泉回", "水着回", "套路"), 
    ("现代pa/学园pa", "現代パロ", "套路"), ("纵向漫画(Webtoon)", "ウェブトゥーン", "题材"),
    ("竖屏短剧", "ショートドラマ", "题材"), ("2.5次元", "2.5次元", "题材"), 
    
    
]


def norm(zh):
    z = re.sub(r"[(（].*?[)）]", "", zh)
    z = z.split("/")[0].strip()
    return ALIAS.get(z, ALIAS.get(zh, z))

concepts = {}
def add(name, dim, **kw):
    c = concepts.setdefault(name, {"name_zh": name, "dims": [], "name_ja": None, "name_en": None, "anilist": [], "narou": [], "vndb": [], "weight": 0})
    if dim not in c["dims"]:
        c["dims"].append(dim)
    for k, v in kw.items():
        if k in ("anilist", "narou", "vndb"):
            c[k].append(v)
        elif v and not c[k]:
            c[k] = v
    return c

for name, zh, dim, cat, n in con.execute("""SELECT t.name,t.name_zh,t.dim,t.category,(SELECT COUNT(*) FROM work_tags w WHERE w.tag_id=t.id AND w.rank>=50)
                                           FROM tags t WHERE source='anilist'"""):
    if dim in DIMS and name not in ("Nudity",):
        add(norm(zh), dim, anilist=name, name_en=name)["weight"] += n
for name, zh, dim, n in con.execute("""SELECT t.name,t.name_zh,t.dim,(SELECT COUNT(*) FROM narou_novel_tags w WHERE w.tag_id=t.id) FROM tags t WHERE source='narou'"""):
    if dim in DIMS:
        c = add(norm(zh), dim, narou=name, name_ja=name); c["weight"] += n; c["core"] = True
for name, zh, cat, n in con.execute("""SELECT t.name,t.name_zh,t.category,(SELECT COUNT(*) FROM vn_char_tags w WHERE w.tag_id=t.id) FROM tags t
                                       WHERE source='vndb' AND category IN ('Personality','Role')"""):
    if n >= 150 and zh != name and not zh.startswith("自称"):
        c = add(norm(zh), "角色", vndb=name, name_en=name); c["weight"] += n // 5; c["core"] = True
for zh, ja, dim in EXTRA:
    c = add(zh, dim, name_ja=ja); c["core"] = True; c["weight"] += 500

CORE_CAT = ("Cast-Traits", "Theme-Drama", "Theme-Romance", "Theme-Fantasy", "Setting-Universe", "Genre", "Theme-Slice of Life")
cats = dict(con.execute("SELECT name, category FROM tags WHERE source='anilist'"))
out = []
for i, c in enumerate(sorted(concepts.values(), key=lambda c: -c["weight"]), 1):
    c["id"] = f"k{i:03d}"
    if not c.get("core") and any(cats.get(a) in CORE_CAT for a in c["anilist"]):
        c["core"] = True
    c["core"] = bool(c.get("core"))
    out.append(c)
os.makedirs(os.path.join(ROOT, "data", "kb"), exist_ok=True)
json.dump(out, open(os.path.join(ROOT, "data", "kb", "concepts.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
# 分档：A=深写(类型学术语、なろう高频词、人设与套路类标签)，B=简写
A_CAT = ("Cast-Traits", "Theme-Drama", "Theme-Romance", "Genre")
for c in out:
    a = c["name_zh"] in {e[0] for e in EXTRA} or (c["narou"] and c["weight"] >= 60) or any(cats.get(x) in A_CAT for x in c["anilist"]) and c["weight"] >= 25         or (c["vndb"] and c["weight"] >= 120)
    c["tier"] = "A" if a else "B"
json.dump(out, open(os.path.join(ROOT, "data", "kb", "concepts.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("tier A", sum(c["tier"] == "A" for c in out), "B", sum(c["tier"] == "B" for c in out))
print(len(out), "concepts; core", sum(c["core"] for c in out), "; multi-source", sum(1 for c in out if (bool(c["anilist"]) + bool(c["narou"]) + bool(c["vndb"])) > 1))
print("no ja name:", sum(1 for c in out if not c["name_ja"]))
print(" | ".join(f"{c['name_zh']}" for c in out[:140]))
