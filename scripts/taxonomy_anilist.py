"""AniList 标签 -> 四大维度(题材/世界观/角色/套路) + 中文名。人工整理，未收录的标签回退为英文原名。"""

# AniList 分类 -> 维度；个别标签在 DIM_OVERRIDE 里单独指定
CAT_DIM = {
    "Cast-Main Cast": "角色", "Cast-Traits": "角色", "Demographic": "受众",
    "Setting-Scene": "世界观", "Setting-Time": "世界观", "Setting-Universe": "世界观",
    "Theme-Action": "题材", "Theme-Arts": "题材", "Theme-Arts-Music": "题材", "Theme-Comedy": "题材",
    "Theme-Drama": "套路", "Theme-Fantasy": "世界观", "Theme-Game": "题材",
    "Theme-Game-Card & Board Game": "题材", "Theme-Game-Sport": "题材", "Theme-Other": "题材",
    "Theme-Other-Organisations": "世界观", "Theme-Other-Vehicle": "题材", "Theme-Romance": "套路",
    "Theme-Sci-Fi": "世界观", "Theme-Sci-Fi-Mecha": "题材", "Theme-Slice of Life": "题材",
    "Technical": None, "Sexual Content": None,  # 不入库：制作技术、成人向内容
}
DIM_OVERRIDE = {
    # 套路（情节装置）
    "Reincarnation": "套路", "Death Game": "套路", "Exiled": "套路", "Memory Manipulation": "套路",
    "Body Swapping": "套路", "Time Loop": "套路", "Time Manipulation": "套路", "Gender Bending": "套路",
    "Survival": "套路", "Found Family": "套路", "Adoption": "套路", "Marriage": "套路", "Pregnancy": "套路",
    "Blackmail": "套路", "Proxy Battle": "套路", "Prophecy": "套路", "Brainwashing": "套路",
    "Human Experimentation": "套路", "Rescue": "套路", "Travel": "套路", "Fugitive": "套路",
    "Battle Royale": "套路", "Espionage": "套路", "Amnesia": "套路", "Age Regression": "套路",
    "Arranged Marriage": "套路", "Time Skip": "套路", "Achronological Order": "套路", "Creature Taming": "套路",
    "Kingdom Management": "套路", "Curses": "套路", "Shapeshifting": "套路", "Henshin": "套路",
    "Estranged Family": "套路", "Language Barrier": "套路", "Torture": "套路", "Slavery": "套路",
    # 题材
    "Isekai": "题材", "Reverse Isekai": "题材", "Super Power": "题材", "Superhero": "题材", "Magic": "题材",
    "Cultivation": "题材", "Kaiju": "题材", "Exorcism": "题材", "Tokusatsu": "题材", "Cyberpunk": "世界观",
    "Tragedy": "题材", "Coming of Age": "题材", "Bullying": "题材", "Suicide": "题材", "Conspiracy": "题材",
    "Class Struggle": "题材", "Rehabilitation": "题材", "Eco-Horror": "题材",
    "Yuri": "题材", "Boys' Love": "题材",
    # 世界观
    "Politics": "世界观", "War": "世界观", "Religion": "世界观", "Royal Affairs": "世界观",
    "Lost Civilization": "世界观", "Matriarchy": "世界观", "Pandemic": "世界观", "Economics": "世界观",
    "Indigenous Cultures": "世界观",
    # 角色
    "Anti-Hero": "角色",
}

ZH = {
    # 主角/阵容
    "Male Protagonist": "男主角", "Female Protagonist": "女主角", "Ensemble Cast": "群像", "Primarily Teen Cast": "青少年为主",
    "Primarily Female Cast": "女性角色为主", "Primarily Adult Cast": "成年人为主", "Primarily Male Cast": "男性角色为主",
    "Anti-Hero": "反英雄主角", "Primarily Child Cast": "儿童为主", "Estranged Family": "家人疏离", "Primarily Animal Cast": "动物为主",
    "Elderly Protagonist": "老年主角",
    # 角色属性
    "Demons": "恶魔/魔族", "Tsundere": "傲娇", "Nudity": "裸露", "Kuudere": "冷娇(无口冷淡)", "Gods": "神明", "Monster Girl": "魔物娘",
    "Kemonomimi": "兽耳", "Elf": "精灵", "Tomboy": "假小子", "Dragons": "龙", "Orphan": "孤儿", "Amnesia": "失忆",
    "Anthropomorphism": "拟人化", "Maids": "女仆", "Yandere": "病娇", "Ojou-sama": "大小姐", "Ghost": "幽灵",
    "Artificial Intelligence": "人工智能", "Detective": "侦探", "Disability": "残障", "Robots": "机器人", "Idol": "偶像", "Twins": "双胞胎",
    "Aliens": "外星人", "Vampire": "吸血鬼", "Witch": "魔女", "Age Regression": "返老还童/变小", "Dissociative Identities": "多重人格",
    "Monster Boy": "魔物男", "Hikikomori": "家里蹲", "Gyaru": "辣妹", "Crossdressing": "异装", "Nekomimi": "猫耳", "Bisexual": "双性恋",
    "Chuunibyou": "中二病", "Tanned Skin": "褐色皮肤", "Teacher": "教师", "Ninja": "忍者", "Samurai": "武士", "Delinquents": "不良少年",
    "Villainess": "恶役千金", "Arranged Marriage": "包办婚姻/政治联姻", "Angels": "天使", "Femboy": "伪娘", "Fairy": "妖精", "Goblin": "哥布林",
    "Cyborg": "改造人", "Office Lady": "OL", "Skeleton": "骷髅", "Zombie": "丧尸", "Clone": "克隆人", "Aromantic": "无浪漫倾向",
    "Agender": "无性别", "Transgender": "跨性别", "Shrine Maiden": "巫女", "Butler": "执事", "Cosplay": "Cosplay", "Werewolf": "狼人",
    "Chimera": "合成兽", "Succubus": "魅魔", "Pirates": "海盗", "Asexual": "无性恋", "Nun": "修女", "VTuber": "VTuber", "Mermaid": "人鱼",
    "Homeless": "无家可归", "Oiran": "花魁", "Vikings": "维京人", "Centaur": "半人马", "Cowboys": "牛仔", "Dullahan": "无头骑士",
    "Dinosaurs": "恐龙", "Veterinarian": "兽医", "Kemonomimi ": "兽耳", "Bodyguard": "保镖", "Heterochromia": "异色瞳", "Shota": "正太",
    "Loli": "萝莉", "Bishounen": "美少年", "Bishoujo": "美少女", "Megane": "眼镜", "Onee-san": "御姐", "Kimono": "和服",
    # 受众
    "Shounen": "少年向", "Seinen": "青年向", "Shoujo": "少女向", "Josei": "女性向(成年)", "Kids": "儿童向",
    # 场景
    "School": "学校", "Urban": "都市", "Work": "职场", "Foreign": "海外", "School Club": "社团", "Rural": "乡村", "Dungeon": "迷宫/地下城",
    "Outdoor Activities": "户外活动", "College": "大学", "Coastal": "海边", "Boarding School": "寄宿学校", "Restaurant": "餐厅",
    "Desert": "沙漠", "Snowscape": "雪国", "Prison": "监狱", "Bar": "酒吧", "Office": "办公室", "Wilderness": "荒野", "Camping": "露营",
    "Konbini": "便利店", "Natural Disaster": "自然灾害", "Circus": "马戏团", "Inn": "旅馆", "Middle East": "中东",
    "Medieval": "中世纪风", "Time Skip": "时间跳跃", "Historical": "历史", "Dystopian": "反乌托邦", "Anachronism": "时代错置",
    "Achronological Order": "非线性叙事", "Ancient China": "中国古风",
    "Urban Fantasy": "都市奇幻", "Post-Apocalyptic": "末日后", "Alternate Universe": "平行世界", "Virtual World": "虚拟世界",
    "Space": "太空", "Afterlife": "死后世界", "Augmented Reality": "增强现实",
    # 动作
    "Swordplay": "剑斗", "Guns": "枪战", "Martial Arts": "武术", "Fugitive": "逃亡", "Espionage": "间谍", "Archery": "弓箭",
    "Battle Royale": "大逃杀", "Spearplay": "枪术(长枪)",
    # 艺术
    "Food": "美食", "Acting": "演艺", "Drawing": "绘画/漫画创作", "Writing": "写作", "Classic Literature": "古典文学", "Photography": "摄影",
    "Fashion": "时尚", "Modeling": "模特", "Makeup": "化妆", "Manzai": "漫才", "Rakugo": "落语", "Calligraphy": "书法", "Crafts": "手工艺",
    "Ballet": "芭蕾", "Kabuki": "歌舞伎", "Band": "乐队", "Dancing": "舞蹈", "Musical Theater": "音乐剧", "Rock Music": "摇滚",
    "Classical Music": "古典音乐", "Hip-hop Music": "嘻哈", "Metal Music": "金属乐", "Jazz Music": "爵士",
    # 喜剧
    "Slapstick": "闹剧", "Surreal Comedy": "超现实搞笑", "Parody": "恶搞/戏仿", "Satire": "讽刺",
    # 戏剧
    "Tragedy": "悲剧", "Coming of Age": "成长", "Revenge": "复仇", "Conspiracy": "阴谋", "Bullying": "霸凌", "Rehabilitation": "重新振作/救赎",
    "Suicide": "自杀", "Class Struggle": "阶级对立", "Kingdom Management": "领地/国家经营", "Fake Relationship": "假扮情侣/契约关系",
    "Eco-Horror": "生态恐怖",
    # 奇幻
    "Magic": "魔法", "Isekai": "异世界", "Super Power": "超能力", "Shapeshifting": "变身(形态变化)", "Henshin": "变身(英雄/魔法少女)",
    "Mythology": "神话", "Curses": "诅咒", "Kaiju": "怪兽", "Youkai": "妖怪", "Superhero": "超级英雄", "Exorcism": "驱魔/除灵",
    "Body Swapping": "身体互换", "Steampunk": "蒸汽朋克", "Cultivation": "修仙", "Necromancy": "死灵术", "Fairy Tale": "童话",
    "Reverse Isekai": "逆异世界(异世界人来现代)", "Alchemy": "炼金术",
    # 游戏/运动
    "Video Games": "电子游戏", "Board Game": "桌游", "E-Sports": "电竞", "Card Battle": "卡牌对战", "Shogi": "将棋", "Karuta": "歌牌",
    "Poker": "扑克", "Mahjong": "麻将", "Athletics": "田径/竞技", "Fitness": "健身", "Swimming": "游泳", "Football": "足球",
    "Volleyball": "排球", "Fishing": "钓鱼", "Basketball": "篮球", "Baseball": "棒球", "Boxing": "拳击", "Badminton": "羽毛球",
    "Scuba Diving": "潜水", "Acrobatics": "杂技", "Parkour": "跑酷", "Skateboarding": "滑板", "Judo": "柔道", "Sumo": "相扑",
    "Tennis": "网球", "Wrestling": "摔跤", "Ice Sports": "冰上运动", "Surfing": "冲浪", "Cheerleading": "啦啦队", "Golf": "高尔夫",
    "Fencing": "击剑", "Rugby": "橄榄球", "Table Tennis": "乒乓球", "Cycling": "自行车", "Airsoft": "生存游戏(气枪)", "American Football": "美式橄榄球",
    "Go": "围棋", "Lacrosse": "长曲棍球", "Handball": "手球", "Kendo": "剑道", "Kyudo": "弓道", "Horse Racing": "赛马", "Bowling": "保龄球",
    # 其他主题
    "Gore": "血腥", "Found Family": "非血缘家人", "Politics": "政治", "War": "战争", "Philosophy": "哲学", "LGBTQ+ Themes": "LGBTQ+",
    "Reincarnation": "转生", "Wuxia": "武侠", "Poverty": "贫困", "Travel": "旅行", "Crime": "犯罪", "Animals": "动物", "Survival": "生存", "Meta": "元叙事",
    "Body Horror": "肉体恐怖", "Memory Manipulation": "记忆操纵", "Religion": "宗教", "Royal Affairs": "王室/宫廷", "Educational": "科普",
    "Otaku Culture": "宅文化", "Adoption": "收养", "Terrorism": "恐怖主义", "Chibi": "Q版", "Slavery": "奴隶", "Lost Civilization": "失落文明",
    "Marriage": "婚姻", "Creature Taming": "驯兽/从魔", "Economics": "经济", "Cosmic Horror": "克苏鲁式恐怖", "Drugs": "毒品",
    "Gender Bending": "性转", "Environmental": "环境", "Language Barrier": "语言不通", "Death Game": "死亡游戏", "Denpa": "电波系",
    "Medicine": "医疗", "Psychosexual": "性心理", "Torture": "拷问", "Body Image": "身材焦虑", "Rescue": "救援", "Cannibalism": "食人",
    "Exiled": "被流放/追放", "Software Development": "软件开发", "Gambling": "赌博", "Crossover": "联动", "Pregnancy": "怀孕",
    "Filmmaking": "电影制作", "Proxy Battle": "代理战(召唤/使役对战)", "Pandemic": "瘟疫", "Indigenous Cultures": "原住民文化", "Noir": "黑色电影风",
    "Astronomy": "天文", "Matriarchy": "女尊社会", "Blackmail": "胁迫", "Human Experimentation": "人体实验", "Brainwashing": "洗脑",
    "Prophecy": "预言", "Autobiographical": "自传", "Vocal Synth": "虚拟歌手", "Biographical": "传记", "Mountaineering": "登山", "Ero Guro": "猎奇",
    "Archaeology": "考古", "Vore": "吞食", "Dementia": "认知障碍", "Journalism": "新闻", "Philanthropy": "慈善", "Surreal": "超现实",
    # 组织
    "Military": "军队", "Assassins": "杀手/暗杀者", "Police": "警察", "Cult": "邪教", "Gangs": "帮派", "Mafia": "黑手党", "Yakuza": "极道",
    "Criminal Organization": "犯罪组织", "Firefighters": "消防员", "Triads": "三合会",
    # 载具
    "Ships": "船", "Trains": "火车", "Motorcycles": "摩托", "Aviation": "航空", "Cars": "汽车", "Mopeds": "小摩托", "Tanks": "坦克",
    # 恋爱
    "Heterosexual": "异性恋爱线", "Female Harem": "后宫(多女主)", "Love Triangle": "三角恋", "Age Gap": "年龄差", "Yuri": "百合",
    "Unrequited Love": "单恋", "Cohabitation": "同居", "Boys' Love": "BL", "Interspecies": "异种族恋", "Polyamorous": "多角关系",
    "Incest": "骨科(近亲)", "Male Harem": "逆后宫(多男主)", "Mixed Gender Harem": "混合后宫", "Inseki": "姻亲恋(无血缘亲属)", "Cheating": "出轨/不伦",
    "Matchmaking": "相亲/撮合", "Teens' Love": "TL(女性向恋爱)", "Office Romance": "职场恋爱",
    # 科幻
    "Time Manipulation": "时间操纵/穿越", "Cyberpunk": "赛博朋克", "Tokusatsu": "特摄", "Time Loop": "时间循环", "Space Opera": "太空歌剧",
    "Super Robot": "超级系机器人", "Real Robot": "真实系机器人",
    # 日常
    "Cute Girls Doing Cute Things": "萌系日常(美少女)", "Iyashikei": "治愈系", "Family Life": "家庭生活", "Parenthood": "育儿",
    "Cute Boys Doing Cute Things": "萌系日常(美少年)", "Agriculture": "农业", "Horticulture": "园艺",
}

GENRE_ZH = {
    "Action": "动作", "Adventure": "冒险", "Comedy": "喜剧", "Drama": "剧情", "Ecchi": "卖肉", "Fantasy": "奇幻", "Horror": "恐怖",
    "Mahou Shoujo": "魔法少女", "Mecha": "机甲", "Music": "音乐", "Mystery": "悬疑", "Psychological": "心理", "Romance": "恋爱",
    "Sci-Fi": "科幻", "Slice of Life": "日常", "Sports": "运动", "Supernatural": "超自然", "Thriller": "惊悚", "Hentai": "成人",
}


def classify(name, category):
    """返回 (维度, 中文名)；维度为 None 表示不入库。"""
    dim = DIM_OVERRIDE.get(name, CAT_DIM.get(category, "题材"))
    return dim, ZH.get(name, name)
