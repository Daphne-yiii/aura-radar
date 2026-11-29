"""Category-specific pain points, persona playbooks, and SKU-level matching.

Connects static whitepaper research (`consumer_insights.json` /
`consumer_personas.json`) with live SQLite `trends` and `quarterly_products` so
each research category and every individual product gets differentiated,
evidence-backed pain points and target audience intelligence in both EN & ZH.
"""
import re

from . import workspace

_PRICE_RE = re.compile(r"\d[\d,]*(?:\.\d+)?")

# ---------------------------------------------------------------------------
# Category-specific Pain Points (ranks 1..5 are imported from consumer_insights
# for skincare; ranks 6 + 9..27 cover hair, color-cosmetics, fragrance, body).
# ---------------------------------------------------------------------------
_EXTRA_PAINS = {
    "hair": [
        {
            "rank": 9,
            "label": "Scalp oiliness vs. flat root volume",
            "label_zh": "头皮出油贴头皮，清洁与蓬松难兼顾",
            "evidence": "Shoppers report washing more frequently strips scalp lipids while heavy conditioners weigh down fine roots within 12 hours.",
            "evidence_zh": "高频控油洗发易破坏头皮屏障，而滋润型护发配方又容易让发根 12 小时内扁塌贴头皮。",
            "source": "Allure / Cosmetics Business Scalp & Haircare Synthesis 2026",
            "analysis": "Oily-scalp consumers treat hair roots like facial T-zones, driving demand for salicylic acid pre-wash exfoliants and lightweight micellar cleansers.",
            "analysis_zh": "油性头皮人群正用“面部T区护理”思路打理头皮，推动水杨酸头皮磨砂与微米级轻盈净澈洗护快速增长。",
            "marketing_direction": "Position a microbiome-safe scalp serum or root-lifting pre-cleanse step separate from mid-length hydration.",
            "marketing_direction_zh": "区分“头皮控油净澈 + 发丝轻盈修护”两段式方案，突出不拔干、高颅顶蓬松实感。",
            "keywords": ("scalp", "oily", "volume", "shampoo", "clarifying", "micellar", "hyaluron", "seb"),
        },
        {
            "rank": 10,
            "label": "Bleached & heat-damaged breakage",
            "label_zh": "漂染与高温造型导致的断发干枯",
            "evidence": "Frequent coloring and heat styling leave hair cuticles porous, shifting buyers toward peptide & disulfide bond-building repair.",
            "evidence_zh": "频繁漂染与卷直发工具造成毛鳞片受损空洞，消费者从表面顺滑转向二硫键/多肽结构修护。",
            "source": "Mintel & Retail Best-Seller Evidence (Olaplex / Dyson cycle)",
            "analysis": "Surface silicones mask frizz briefly but cannot restore tensile strength; clinical elasticity and split-end reduction win premium repeat buyers.",
            "analysis_zh": "传统硅油仅能暂时抚平毛躁，具备实测断发减少、抗热防护与内结构修护的产品客单价与复购率更高。",
            "marketing_direction": "Pair heat-protect styling claims (up to 450°F) with pre-shampoo bond builders and amino-acid masks.",
            "marketing_direction_zh": "把洗前修护、氨基酸发膜与 230°C 隔热护发结合成“漂染修护闭环”，并用断发率对照建立信任。",
            "keywords": ("bond", "repair", "damage", "keratin", "olaplex", "protein", "heat", "mask", "breakage"),
        },
        {
            "rank": 11,
            "label": "Silicone buildup vs. dry frizzy ends",
            "label_zh": "无硅油怕干涩打结，有硅油怕闷痘假滑",
            "evidence": "Hair-care reviewers frequently split between 'clean sulfate/silicone-free' formulas that tangle and classic conditioning coats.",
            "evidence_zh": "评论中大量反馈“无硅油洗完像稻草一样打结”，而常规滋润配方又容易导致发际线长痘或假滑。",
            "source": "Category Social & Retail Review Synthesis",
            "analysis": "Consumers want clean rinsability at the scalp alongside water-soluble esters or plant squalane/botanical oils on dry ends.",
            "analysis_zh": "痛点核心在于分区平衡：需用轻质水溶性脂类或植物角鲨烷/蜂蜜油替代厚重矿物蜡，兼顾爽滑与好冲洗。",
            "marketing_direction": "Highlight water-soluble conditioning polymers and lightweight botanical oils that rinse residue-free.",
            "marketing_direction_zh": "主打“水溶性轻润修护 + 无残留好冲洗”，明确标出不闷发际线与梳通顺滑实测。",
            "keywords": ("frizz", "silicone", "sulfate", "honey", "argan", "coconut", "oil", "conditioner", "smooth"),
        },
        {
            "rank": 12,
            "label": "Thinning-hair & hairceutical confusion",
            "label_zh": "防脱生发成分虚标，消费者难辨真伪",
            "evidence": "Overlapping caffeine, biotin, and rosemary claims make it difficult for buyers to separate cosmetic thickening from clinical density support.",
            "evidence_zh": "咖啡因、生物素、迷迭香与胜肽等概念满天飞，消费者难以区分“即时视觉丰盈”与“长期固发养根”。",
            "source": "Proya x CAS Hair/Scalp Brief & Market Evidence",
            "analysis": "Clear expectation setting between immediate root plumping and 8–12 week follicle routines prevents early churn and disappointment.",
            "analysis_zh": "未标注起效周期与适用脱发类型的泛宣传极易导致 1 个月内流失，需清晰拆解短期固发与长期养根机制。",
            "marketing_direction": "Provide a realistic 4-week vs. 12-week scalp diary and transparent active percentages.",
            "marketing_direction_zh": "公开关键活性物添加量与 4 周固发/12 周充盈周期时间线，配合滚珠按摩提升使用坚持率。",
            "keywords": ("thin", "loss", "density", "rosemary", "caffeine", "biotin", "peptide", "tonic", "follicle", "growth"),
        },
    ],
    "color-cosmetics": [
        {
            "rank": 13,
            "label": "Foundation oxidation, creasing & pore caking",
            "label_zh": "底妆暗沉氧化、卡粉浮粉与斑驳脱妆",
            "evidence": "Long-wear complexion reviewers repeatedly complain about bases turning orange by midday or settling into smile lines.",
            "evidence_zh": "粉底与遮瑕高频差评集中在“下午暗沉发黄”、“鼻翼卡纹”以及混油皮 T 区斑驳脱妆。",
            "source": "Color Cosmetics Retail Review & Forecast 2026",
            "analysis": "Skincare-infused serum tints and breathable soft-matte mesh films outperform heavy high-wax coverage formulas.",
            "analysis_zh": "传统高粉体遮瑕厚重易氧化，“养肤微膜持妆 + 抗氧防暗沉”成为复购主力方向。",
            "marketing_direction": "Test 12-hour anti-oxidation delta claims and pair tint drops with hydrating barrier primers.",
            "marketing_direction_zh": "用 12 小时抗暗沉色差对比实测作为核心卖点，并关联“妆前屏障保湿 + 轻薄遮瑕”组合。",
            "keywords": ("foundation", "matte", "pore", "concealer", "primer", "glow", "tint", "coverage", "blur"),
        },
        {
            "rank": 14,
            "label": "Long-wear lip tints drying & settling into lines",
            "label_zh": "持久唇釉拔干起皮、染唇显唇纹",
            "evidence": "Consumers want transfer-proof stain longevity without the cracked-lip dehydration typical of matte liquid lipsticks.",
            "evidence_zh": "消费者既要不沾杯染唇留色，又极其反感传统哑光唇釉涂完两小时后唇部干裂显纹。",
            "source": "TikTok Lip Stain Trend & Sephora Review Synthesis",
            "analysis": "Peptide lip oils, squalane tints, and peel-off lip liners succeed by buffering volatile film formers with humectant peptides.",
            "analysis_zh": "胜肽润唇精华、水光唇蜜和撕拉唇线笔能爆火，关键正是把保湿多肽/角鲨烷与成膜锁色结合。",
            "marketing_direction": "Lead with non-sticky glossy stain + peptide barrier comfort claims and before/after hydration metrics.",
            "marketing_direction_zh": "主打“润而不黏 + 多肽淡纹锁色”，用涂抹 6 小时后唇部含水量数据直击拔干顾虑。",
            "keywords": ("lip", "balm", "stain", "peptide", "gloss", "lipstick", "liner", "plump", "hydra"),
        },
        {
            "rank": 15,
            "label": "Mascara & eyeliner smudging under humidity",
            "label_zh": "眼妆晕染成“熊猫眼”、防水却极难卸除",
            "evidence": "Eye-architecture buyers seek dramatic lash length that resists oil and sweat without tugging lashes during removal.",
            "evidence_zh": "消费者希望睫毛纤长定型、不塌不晕，但同时害怕防水防油产品卸妆拉扯眼周与掉睫毛。",
            "source": "Target / Amazon Top Mascara Evidence",
            "analysis": "Warm-water removable tubing polymers solve both smudge resistance and gentle removal in one mechanism.",
            "analysis_zh": "温水可卸型“导管包裹技术（Tubing）”同时解决出油晕染与难卸伤睫毛两大对立痛点。",
            "marketing_direction": "Feature tubing smudge-proof proof alongside 38°C warm-water effortless slide-off demos.",
            "marketing_direction_zh": "重点演示“防汗抗油零晕染 + 38°C 温水一键溶脱”双体验，降低眼部刺激担心。",
            "keywords": ("mascara", "lash", "eyeliner", "liner", "tubing", "smudge", "waterproof", "brow", "eye"),
        },
        {
            "rank": 16,
            "label": "Online shade-matching guesswork & undertonemiss",
            "label_zh": "线上盲选色号偏冷偏灰，与真实肤色不符",
            "evidence": "High return rates in online blush, bronzer, and base makeup stem from studio-lit swatches misleading buyers across undertones.",
            "evidence_zh": "电商彩妆退货重灾区在于棚拍修图试色失真，橄榄皮、暖黄皮买回来上脸发灰或假面。",
            "source": "Makeup E-commerce Friction Analysis",
            "analysis": "Neutral natural-daylight skin-tone swatches and adaptive sheer pigments dramatically boost first-order conversion.",
            "analysis_zh": "自然光多肤色实拍试色与半透明融肤低门槛色调，能显著降低决策顾虑、拉升首单转化。",
            "marketing_direction": "Ship buildable foolproof shades with natural-light undertone comparison charts.",
            "marketing_direction_zh": "上线按“冷/暖/橄榄调”划分的自然光对比卡，并将低饱和融肤膏状腮红/唇膏作为主推。",
            "keywords": ("shade", "blush", "bronzer", "contour", "tone", "palette", "shadow", "nail", "color"),
        },
        {
            "rank": 17,
            "label": "Clean-beauty pigment payoff & wear-time tradeoff",
            "label_zh": "纯净彩妆/低敏配方的显色度与持妆力不足",
            "evidence": "Cruelty-free & sensitive-eye buyers frequently observe natural mineral pigments fading faster than conventional synthetics.",
            "evidence_zh": "追求纯净配方、可入眼低敏及环保认证的用户，常吐槽纯植物/矿物彩妆不够显色或半天掉色。",
            "source": "Clean Color Cosmetics Catalog Feedback",
            "analysis": "Biotech mica alternatives and skin-conditioning pressed gels bridge high-impact glaze color with clean formulations.",
            "analysis_zh": "植物蜡+包裹矿物色粉微球正在填补“低敏安全与高饱和光泽显色兼得”的市场空白。",
            "marketing_direction": "Back clean-label makeup with full-day wear-test proof and ophthalmologist safety screening.",
            "marketing_direction_zh": "强调纯净安全检测的同时，附上实测显色饱和度与 8 小时持色对比图。",
            "keywords": ("vegan", "cruelty", "mineral", "clean", "gluten", "organic", "palette", "polish", "glaze"),
        },
    ],
    "fragrance": [
        {
            "rank": 18,
            "label": "Weak sillage & 2-hour skin fade on mists",
            "label_zh": "香水/香氛喷雾留香太短，两小时即散味",
            "evidence": "Body mist and clean-perfume shoppers consistently rank weak projection and rapid mid-note fade as their top regret.",
            "evidence_zh": "香氛喷雾与小众清透香调最常见差评为“三调散太快”，往往出门不到两小时就闻不到余香。",
            "source": "Sephora Fragrance Reviews & Category Trend Synthesis",
            "analysis": "Water-based and low-alcohol scents win for skin gentleness, creating room for micro-encapsulated or oil-elixir formats that boost longevity.",
            "analysis_zh": "水基无醇香氛虽温和却难留香，“滚珠香氛油、护肤级精油留香乳+喷雾叠穿”成为破解留香短的主流路径。",
            "marketing_direction": "Bundle matching body cream + mist layering kits rated for 6–8 hour skin adhesion.",
            "marketing_direction_zh": "推出“同香型身体霜+香氛叠涂组合”，以护肤脂质锁住前中后调，延长至 6–8 小时体感留香。",
            "keywords": ("mist", "eau de", "parfum", "toilette", "longevity", "sillage", "oil", "extract", "elixir"),
        },
        {
            "rank": 19,
            "label": "Designer dupe fatigue & wanting signature identity",
            "label_zh": "大牌商业香极易撞香，渴望小众记忆点与情绪共鸣",
            "evidence": "Gen Z buyers increasingly curate 5–10 bottle scent wardrobes around niche gourmands, tea, paper, or skin-musk notes.",
            "evidence_zh": "年轻人越来越反感满大街同款花果商业香，转而追求茶香、木质纸张、烘焙美食调等情绪辨识度。",
            "source": "Mintel Gen Z Fragrance Wardrobe Insights 2026",
            "analysis": "Fragrance shifts from status logo to emotional mood regulation — calm, cozy, focus, or warm pistachio-vanilla comfort.",
            "analysis_zh": "香水从“社交身份标牌”变成“情绪调节仪”：安神松弛、微醺奶香或清冷雨后木质更易制造溢价与复购。",
            "marketing_direction": "Tell a mood-and-occasion story with unexpected contrasting notes instead of generic floral copy.",
            "marketing_direction_zh": "围绕具体生活场景（助眠、专注、假日氛围）命名香气情绪，搭配独特记忆香材减少撞香焦虑。",
            "keywords": ("niche", "gourmand", "musk", "vanilla", "pistachio", "wood", "amber", "floral", "cologne"),
        },
        {
            "rank": 20,
            "label": "Cloying sweetness & headache sensitivity triggers",
            "label_zh": "浓甜美食调易发腻，强刺激香精引发头晕不适",
            "evidence": "Sensory-sensitive buyers avoid ultra-dense synthetic aldehydes and syrupy gourmands that overwhelm shared indoor spaces.",
            "evidence_zh": "对气味敏感或在办公/通勤密闭空间使用的人群，常吐槽重甜糖浆调与浓醛香调令人闷晕头疼。",
            "source": "Multi-Sensory Beauty & Wellness Review Analysis",
            "analysis": "Airy skin scents, salted caramel balanced with sea salt/citrus, and alcohol-free botanical blends minimize olfactory fatigue.",
            "analysis_zh": "用海盐/柑橘中和奶甜厚度、降低浓醛刺激，做贴肤“伪体香”更能覆盖通勤高频场景。",
            "marketing_direction": "Clarify sillage intensity ('Close-to-skin' vs 'Statement') right on product cards and tester strips.",
            "marketing_direction_zh": "在详情页明确标出“扩香半径（贴肤伪体香 / 适中 / 强气场）”，帮助气味敏感者放心下单。",
            "keywords": ("citrus", "fresh", "alcohol", "soft", "skin", "clean", "calm", "tea", "lavender", "bergamot"),
        },
        {
            "rank": 21,
            "label": "Blind-buy risk on full-size $90–$180 bottles",
            "label_zh": "线上无法试香，大瓶正装高单价盲买踩雷成本高",
            "evidence": "Subjective scent descriptions ('woody luminous allure') leave online buyers hesitant to spend $100+ without skin testing.",
            "evidence_zh": "晦涩抽象的香评文字（如“清冽幽微的暮光木质”）难以想象真实味道，高价正装线上转化门槛高。",
            "source": "Online Fragrance Retail Conversion Evidence",
            "analysis": "Discovery sets with redeemable vouchers and plain-language note timelines cut return friction sharply.",
            "analysis_zh": "“2ml 试香小样套装 + 正装满减券”以及直白的生活类比（如“像刚出炉的微咸牛角包/雨后青苔”）是最有效的破冰工具。",
            "marketing_direction": "Pair every flagship bottle with a risk-free travel vial or redeemable 5-scent discovery box.",
            "marketing_direction_zh": "给大瓶正装标配先试后拆体验装与情绪类比描述，大幅降低线上盲买顾虑。",
            "keywords": ("discovery", "gift", "mini", "travel", "spray", "set", "box", "classic", "luxury"),
        },
        {
            "rank": 22,
            "label": "Hair-mist drying & alcohol irritation worry",
            "label_zh": "发香喷雾含高浓度酒精，担心伤发毛躁",
            "evidence": "As hair-fragrance mists surge (Gisou, Chanel, Sol de Janeiro), consumers check whether alcohol content dries colored strands.",
            "evidence_zh": "随发丝香氛爆发，消费者最担忧直接把普通高酒精香水喷在头发上会导致毛鳞片干枯毛躁。",
            "source": "Q4 2026 Hair & Body Fragrance Category Evidence",
            "analysis": "Hybrid honey-oil and panthenol hair mists deliver signature scent plus visible shine and UV/humidity protection.",
            "analysis_zh": "把蜂蜜油、泛醇与无酒精柔顺载体融入发香雾，可一次性满足留香与光泽护理双重诉求。",
            "marketing_direction": "Formulate conditioning hair mists with glossifying botanical lipids and 'Zero alcohol dry-out' messaging.",
            "marketing_direction_zh": "在发香品类重点标注“润发护发油脂体系 + 不干枯不伤染发色”。",
            "keywords": ("hair", "honey", "gisou", "chanel", "body", "hydrat", "shine", "nourish"),
        },
    ],
    "body": [
        {
            "rank": 23,
            "label": "Keratosis pilaris ('strawberry skin') & rough texture",
            "label_zh": "手臂大腿“鸡皮肤”（毛周角化）与粗糙暗沉",
            "evidence": "Body-care shoppers increasingly demand facial-grade AHA, BHA, and urea concentrations to smooth bumpy arms and legs.",
            "evidence_zh": "消费者正把面部酸类与尿素焕肤理念迁移至身体护理，渴望有效改善手臂大腿颗粒感与关节暗沉。",
            "source": "Skinification of Body Care Retail Analysis 2026",
            "analysis": "Gentle daily exfoliating washes and buffered lactic-acid lotions outperform abrasive physical salt scrubs that irritate skin.",
            "analysis_zh": "比起容易划伤皮肤的粗糙颗粒磨砂膏，“温和果酸沐浴+高保湿修护身体乳”刺激性更低且更适合每日坚持。",
            "marketing_direction": "Position multi-acid smoothing body serums/washes paired with ceramide recovery barriers.",
            "marketing_direction_zh": "打造“温和乳酸/水杨酸焕肤 + 神经酰胺修护”身体嫩肤方案，避开强磨砂颗粒损伤。",
            "keywords": ("exfoliat", "smooth", "urea", "aha", "bha", "rough", "scrub", "firm", "caffeine", "butter"),
        },
        {
            "rank": 24,
            "label": "Sticky lotion transfer & greasy clothes feel",
            "label_zh": "身体乳厚重黏腻粘睡衣，夏秋不愿坚持涂抹",
            "evidence": "Top barrier to daily body-lotion compliance is tacky film feel and residue transferring onto sheets and clothing.",
            "evidence_zh": "大多数人买回家涂了两次就闲置身体乳的原因，是涂完粘被子粘睡衣、迟迟吸收不进去的闷黏感。",
            "source": "Consumer Ritual & Body Texture Insights",
            "analysis": "Fast-absorbing sorbet gels, in-shower rinse-off balms, and dry body oils drive far higher repurchase adherence.",
            "analysis_zh": "“一抹化水凝乳、沐浴中快速润肤乳、干爽轻油”吸收时间短于 30 秒，是最容易提升日常使用频率的剂型创新。",
            "marketing_direction": "Benchmark 'dry-touch in 20 seconds — immediate dressing safe' alongside hydration duration.",
            "marketing_direction_zh": "实测强调“20 秒干爽不粘睡衣”，同时保证秋冬季 24 小时不起皮。",
            "keywords": ("absorb", "lightweight", "lotion", "milk", "gel", "cream", "butter", "non-greasy", "hand"),
        },
        {
            "rank": 25,
            "label": "Harsh surfactants triggering dry, itchy body barrier",
            "label_zh": "皂基强清洁沐浴露洗后紧绷干痒脱皮",
            "evidence": "Sulfate-heavy washes strip skin barrier after hot showers, pushing sensitive buyers toward syndet bars and lipid oils.",
            "evidence_zh": "冬季热水澡搭配传统强去脂沐浴露或皂块，洗后小腿常出现干痒起白屑甚至瘙痒泛红。",
            "source": "Shower Gel & Soap Product Telemetry",
            "analysis": "Microbiome-friendly amino-acid washes, colloidal oat, and sweet almond shower oils turn cleansing into first-step hydration.",
            "analysis_zh": "氨基酸表活、沐浴油以及含燕麦/甜杏仁油脂的润养沐浴露正在快速替代传统干涩皂基。",
            "marketing_direction": "Lead with pH-balanced soap-free cleansing + lipid replenishment rather than foam volume alone.",
            "marketing_direction_zh": "突出“弱酸性温和净润 + 洗后不紧绷”，用油包水或沐浴油切入敏感干肌身体护理。",
            "keywords": ("shower", "wash", "soap", "almond", "oat", "sensitive", "gentle", "sooth", "dry", "ph"),
        },
        {
            "rank": 26,
            "label": "Aluminum-free deodorant odor & stain failure",
            "label_zh": "无铝止汗除味产品效力弱、易留黄印白渍",
            "evidence": "Clean deodorant adopters report odor breakthrough by late afternoon or baking-soda armpit rashes and white marks on tees.",
            "evidence_zh": "大量改用天然无铝止汗露的用户吐槽下午依然出汗异味、小苏打刺激腋下泛红，或在深色衣服留白渍。",
            "source": "Open Beauty Facts Body-Deodorant Category Synthesis",
            "analysis": "AHA/zinc-ricinoleate pH-control sticks that block odor bacteria without baking soda or aluminum bridge the gap.",
            "analysis_zh": "采用温和果酸/锌盐抑菌调节微生态（且无小苏打、无白渍残留）的精华滚珠，是该细分核心突破口。",
            "marketing_direction": "Formulate baking-soda-free AHA/prebiotic deodorants tested for 24–48h odor control & zero stain.",
            "marketing_direction_zh": "主打“无铝无小苏打不刺激 + 不染衣 + 24–48 小时净味实测”。",
            "keywords": ("deodorant", "odor", "aluminum", "fresh", "48h", "24h", "stick", "roll", "sweat"),
        },
        {
            "rank": 27,
            "label": "Scented body ritual vs. facial-grade body actives gap",
            "label_zh": "传统身体产品只重香味不重功效，抗老紧致刚需未满足",
            "evidence": "Consumers want both luxurious gourmand/spa rituals and proven ingredients (retinol, niacinamide, peptides) for neck, chest, and hands.",
            "evidence_zh": "年轻与熟龄人群不再满足于“只图香个 10 分钟”，开始要求手霜、颈胸与身体霜含有视黄醇、烟酰胺、咖啡因紧致成分。",
            "source": "Mintel 2026 Longevity & Multi-Sensory Predictions",
            "analysis": "Body care merges indulgence and function: pistachio-warmth or calming spa aromas elevated with clinically dosed actives.",
            "analysis_zh": "“疗愈香氛仪式感 + 面部级功效活性物（咖啡因/A醇/烟酰胺）”双轨并进正带动高客单身体护理增长。",
            "marketing_direction": "Pair unmistakable signature fragrance notes with active percentages for firming, brightening, or hand repair.",
            "marketing_direction_zh": "同时交待香调情绪体验与手/颈/身紧致焕亮有效成分配比，摆脱廉价香精身体乳印象。",
            "keywords": ("scent", "pistachio", "retinol", "niacinamide", "peptide", "hand", "wellness", "arom", "spa"),
        },
    ],
}

# Keywords for skincare ranks 1..5 in consumer_insights.json
_SKINCARE_PAIN_META = {
    1: {
        "label_zh": "成分表过载 / 晦涩难懂",
        "keywords": ("niacinamide", "peptide", "retinol", "hyaluronic", "acid", "serum", "vitamin", "zinc", "complex", "inci"),
    },
    2: {
        "label_zh": "功效与安全的两难抉择",
        "keywords": ("gentle", "sensitive", "retinol", "spf", "peel", "exfoliat", "aha", "bha", "active", "repair"),
    },
    3: {
        "label_zh": "敏感肌 / 皮肤屏障受损",
        "keywords": ("barrier", "ceramide", "calming", "redness", "soothing", "sensitive", "hypochlorous", "cica", "panthenol", "cream"),
    },
    4: {
        "label_zh": "试用装稀缺 / 担心过敏风险",
        "keywords": ("mini", "kit", "sample", "travel", "trial", "fragrance-free", "derm", "hypoallergenic", "sos"),
    },
    5: {
        "label_zh": "宣称与实际效果落差",
        "keywords": ("clinical", "bright", "firming", "wrinkle", "anti-aging", "collagen", "lifting", "pitera", "essence", "test"),
    },
}

_HAIR_RANK6_KW = ("scalp", "loss", "density", "thin", "hair", "follicle", "rosemary", "caffeine", "growth")

# ---------------------------------------------------------------------------
# Category-Tailored Persona Playbooks (`category_group` -> `persona_id`)
# ---------------------------------------------------------------------------
PERSONA_PLAYBOOKS = {
    "skincare": {
        "genz": {
            "focus_en": "3–5 step skinimalism, barrier serums, viral pimple/glass-skin solutions & INCI checking",
            "focus_zh": "3–5 步精简护肤（Skinimalism）、玻璃肌精华、祛痘修护与成分透明度核查",
            "price_band": "$8 – $38",
            "min_p": 4.0, "max_p": 40.0,
            "behaviors_en": [
                "Replaces 10-step routines with hydrating essence + targeted niacinamide/mucin serum + SPF",
                "Discovers viral textures on TikTok / Rednote before verifying INCI lists",
                "Favors budget-friendly drugstore heroes & refillable barrier basics",
            ],
            "behaviors_zh": [
                "用“化妆水/肌底液 + 单一功效精华 + 防晒”替代传统繁琐 10 步叠涂",
                "在 TikTok/小红书被质感种草后，习惯去查成分表安全度与专利浓度",
                "偏好高性价比平价口碑爆品，对过度夸张抗老话术持怀疑态度",
            ],
        },
        "mature": {
            "focus_en": "Skin longevity, peptide/ceramide barrier creams, hormone-shift hydration & dermatologist testing",
            "focus_zh": "围绕“肌肤长寿学”、高机能胜肽抗老面霜、熟龄屏障深润与皮肤学实测背书",
            "price_band": "$42 – $195",
            "min_p": 35.0, "max_p": 250.0,
            "behaviors_en": [
                "Prioritizes pro-age firmness, anti-glycation peptides, and lipid replenishment",
                "Higher basket value ($45–$190+) when clinical efficacy + low irritation are both shown",
                "Relies on trusted department-store / derm-grade icons for daily morning & night routines",
            ],
            "behaviors_zh": [
                "从单一“除皱”转向“抗氧化+抗糖+舒缓抗炎”协同维护熟龄肌健康寿命",
                "只要温和耐受且有临床实证，愿为 ¥300–¥1,300+ 高端面霜/精华稳定复购",
                "更看重皮肤科测试、经典大牌迭代版本与温和不刺激质感",
            ],
        },
        "male": {
            "focus_en": "Oil-control foaming cleansers, weightless daily UV moisturizers & friction-free kits",
            "focus_zh": "控油洁面泡沫、一瓶多效轻薄防晒保湿乳以及不油腻的精简套组",
            "price_band": "$10 – $45",
            "min_p": 8.0, "max_p": 48.0,
            "behaviors_en": [
                "Needs clear 2- or 3-step morning routines without sticky residue",
                "High brand loyalty once a reliable cleanser and mattifying moisturizer work post-shave",
                "Gen Z men actively add niacinamide/pore serums alongside daily SPF",
            ],
            "behaviors_zh": [
                "刚需“2–3步快速搞定、涂完立刻哑光干爽不泛油”的简洁日常流程",
                "极少频繁换牌子，一旦某款洁面或剃须后保湿用着顺手就会长期高频复购",
                "Z 世代男性正快速加购控油缩毛孔精华与日常通勤防晒",
            ],
        },
    },
    "hair": {
        "genz": {
            "focus_en": "Scalp exfoliation & hair gloss oils driven by 'skinification of hair' rituals",
            "focus_zh": "以“头皮护肤化”为核心：微米净澈控油、高颅顶蓬松喷雾与香氛护发油",
            "price_band": "$10 – $36",
            "min_p": 6.0, "max_p": 38.0,
            "behaviors_en": [
                "Uses glycolic/salicylic scalp tonics to boost root lift and extend days between washes",
                "Treats multi-use hair oils as both frizz tamer and signature fragrance layer",
                "Experiment-heavy across viral hair masks and curl/gloss styling sprays",
            ],
            "behaviors_zh": [
                "习惯把水杨酸/果酸头皮精华当面部精华一样使用，追求控油高颅顶",
                "热衷选购带高级蜂蜜/花果调的护发精油，兼顾顺滑光泽与体香氛围",
                "乐于尝鲜社媒爆款发膜与免洗蓬松定型喷雾",
            ],
        },
        "mature": {
            "focus_en": "Hair density restoration, bond-building repair & gentle sulfate-free strengthening",
            "focus_zh": "防脱充盈生发护理、漂染脆弱断发深度键合修护与温和低刺激洗护",
            "price_band": "$26 – $95+",
            "min_p": 24.0, "max_p": 600.0,
            "behaviors_en": [
                "Seeks peptide, caffeine, or bond-repair systems for thinning or brittle age-changed hair",
                "Invests heavily in salon-grade treatments (Olaplex) and low-heat styling tech (Dyson)",
                "Avoids harsh sulfates that fade silver/colored hair and dry sensitive scalps",
            ],
            "behaviors_zh": [
                "关注 30 岁及 50+ 阶段的发量密度保持，偏好多肽/咖啡因/键合防断发方案",
                "愿意为沙龙级修护（如 Olaplex）和低温不伤发吹风造型工具支付高溢价",
                "偏好无硫酸盐温和配方，保护染后/银灰发色并防止头皮干燥发痒",
            ],
        },
        "male": {
            "focus_en": "Anti-hairfall daily thickening shampoos, scalp comfort & clean matte styling",
            "focus_zh": "防脱强韧日常洗发水、净屑舒缓头皮护理与哑光好清洗定型品",
            "price_band": "$12 – $40",
            "min_p": 8.0, "max_p": 42.0,
            "behaviors_en": [
                "Early hair-loss concern drives recurring purchase of caffeine/rosemary shampoos",
                "Prioritizes wash-and-go thickening cleansers that leave zero waxy buildup",
                "Combines daily scalp wash with quick-rinse styling paste or beard oil",
            ],
            "behaviors_zh": [
                "30 岁前脱发焦虑推动对防脱固发洗发水与头皮精华的高频刚性复购",
                "注重“洗护一步到位、不油腻不沾枕头、易冲净不残蜡”的高效体验",
                "习惯连带选购须发护理油与清爽哑光发泥",
            ],
        },
    },
    "color-cosmetics": {
        "genz": {
            "focus_en": "Glazed peptide lip tints, liquid blushes, peel-off lip stains & playful eye looks",
            "focus_zh": "水光胜肽唇蜜、液体膨膨腮红、撕拉染唇线及高性价比潮流眼妆单品",
            "price_band": "$6 – $29",
            "min_p": 4.0, "max_p": 32.0,
            "behaviors_en": [
                "Mixes drugstore viral dupes (e.l.f., ColourPop, Maybelline) with prestige hero tints (Rhode)",
                "Buys cream/liquid cheek-and-lip hybrids for fast 5-minute 'clean girl' glow",
                "Prefers multi-use tubes that clip to bags or fit pockets over bulky palettes",
            ],
            "behaviors_zh": [
                "精明混搭平价宝藏替代品（如 e.l.f./美宝莲/ColourPop）与大热趋势单品（如 Rhode）",
                "青睐 5 分钟快速拍开的液体腮红与唇颊两用，打造通透自然微光妆效",
                "更偏爱小巧随身便携支装彩妆，甚于笨重传统大眼影盘",
            ],
        },
        "mature": {
            "focus_en": "Serum foundations that won't crease, hydrating satin lipsticks & clean smudge-proof lashes",
            "focus_zh": "不卡纹的养肤精华底妆、滋润缎光口红与温水好卸的防晕染睫毛膏",
            "price_band": "$24 – $68",
            "min_p": 20.0, "max_p": 90.0,
            "behaviors_en": [
                "Avoids chalky matte powders that accentuate fine lines; buys luminous cream formulas",
                "Sticks to classic flattering nude/rose satin lips (e.g., Pillow Talk) with peptide care",
                "Requires ophthalmologist-tested mascaras that lift without flaking on sensitive eyes",
            ],
            "behaviors_zh": [
                "回避高粉感拔干定妆，重点选购带精华光泽感、不易积线卡粉的底妆与膏体彩妆",
                "偏爱显气质、不挑皮的经典缎光干枯玫瑰/裸色调，并看重唇部抗干修护",
                "对眼周温和性与零掉渣抗晕染极其挑剔",
            ],
        },
        "male": {
            "focus_en": "Zero-detect tinted moisturizers, natural brow control & colorless hydrating lip balms",
            "focus_zh": "隐形素颜调色保湿、自然定型眉胶以及无色润泽护唇膏",
            "price_band": "$6 – $30",
            "min_p": 4.0, "max_p": 32.0,
            "behaviors_en": [
                "Adopts undetectable blurring primers, matte pore balms, and sheer tone-up creams",
                "Strongly avoids visible shimmer or heavy pigment; looks for 'second-skin' neutral tubes",
                "Lip balms and under-eye concealers are the top entry points for male cosmetics",
            ],
            "behaviors_zh": [
                "核心需求是“别人看不出化妆，但毛孔均匀、黑眼圈淡化、气色更精神”",
                "坚决避开闪粉和粉色系少女外壳，倾向中性极简包装",
                "从无色护唇膏、遮瑕棒与隐形素颜霜开始逐步扩充至底妆单品",
            ],
        },
    },
    "fragrance": {
        "genz": {
            "focus_en": "Mood-scent wardrobes, cozy gourmand mists (pistachio/vanilla) & travel discovery layers",
            "focus_zh": "多支场景化情绪“香水衣橱”、开心果/香草奶甜美食调与便携香氛叠涂",
            "price_band": "$18 – $68",
            "min_p": 12.0, "max_p": 75.0,
            "behaviors_en": [
                "Builds a 5–10 scent rotation across body mists, hair oils, and rollerballs by mood",
                "Flocks to viral gourmand sweetness and crisp skin musks over classic florals",
                "Buys discovery kits & travel sprays before committing to $100+ bottles",
            ],
            "behaviors_zh": [
                "习惯备好 5–10 支不同香调的便携装、身体喷雾和发香油按每天心情换着喷",
                "对温暖开心果焦糖、茶香、牛奶或贴肤麝香等美食/个性香调格外买单",
                "习惯先入小容量滚珠或试香盒，不轻信大瓶盲买",
            ],
        },
        "mature": {
            "focus_en": "Refined signature extraits, understated floral-woody elegance & alcohol-gentle hair mists",
            "focus_zh": "高浓度精致沙龙正装、经典高级花木香调以及温和优雅的发丝沙龙香雾",
            "price_band": "$65 – $185",
            "min_p": 55.0, "max_p": 250.0,
            "behaviors_en": [
                "Values perfumery craftsmanship, long-lasting balanced dry-downs, and iconic heritage houses",
                "Experiments cautiously with luxury hair-perfume versions of signature classics (Chanel, Gisou)",
                "Prefers nuanced botanical amber/floral blends over syrupy teenage mists",
            ],
            "behaviors_zh": [
                "看重前中后调层次质感与高级留香表现，忠诚于精品沙龙香或经典高定香氛线",
                "乐于入手大牌旗舰香水延伸出的发香雾与香氛身体霜等精致仪容品",
                "拒绝甜腻廉价果味喷雾，偏爱优雅花木脂香或沉稳茶韵",
            ],
        },
        "male": {
            "focus_en": "Crisp citrus-woody EDPs, long-lasting workday confidence & clean unisex skin scents",
            "focus_zh": "干净利落柑橘木质香水、全日通勤高留香表现与无性别极简包装",
            "price_band": "$35 – $135",
            "min_p": 28.0, "max_p": 160.0,
            "behaviors_en": [
                "Fragrance is often the #1 gateway SKU bringing men into full grooming routines",
                "Prefers woody, aromatic bergamot, vetiver, and clean unisex glass bottles",
                "Expects crisp all-day longevity from 2 sprays with zero sweet cloyingness",
            ],
            "behaviors_zh": [
                "香水往往是男性从“不护肤”迈向“完整美妆消费”的第一款入门单品",
                "偏爱木质、柑橘香柠檬、岩兰草等干净干练的无性别简约玻璃瓶",
                "看重“早上一喷撑满全天通勤、绝不甜腻发齁”的实用表现",
            ],
        },
    },
    "body": {
        "genz": {
            "focus_en": "Scent-layered firming body creams, AHA smooth washes & aesthetic bath rituals",
            "focus_zh": "同款高级留香体乳、身体果酸去鸡皮沐浴露与沉浸式居家沐浴仪式",
            "price_band": "$10 – $48",
            "min_p": 6.0, "max_p": 52.0,
            "behaviors_en": [
                "Applies facial actives (salicylic/niacinamide/glycolic) to arms, shoulders, and legs",
                "Chases cult scented body creams (Sol de Janeiro) that double as fragrance wear",
                "Shares 'everything shower' multi-step scrub + wash + oil layering routines on social",
            ],
            "behaviors_zh": [
                "把面部酸类与烟酰胺积极用在手肘、膝盖与肩背痘印平滑护理",
                "热衷选购自带热门美食/木质大牌级香味的紧致润肤霜来替日常香水打底",
                "喜欢在社媒跟练“精致洗护日”磨砂+沐浴油+精华乳叠加仪式",
            ],
        },
        "mature": {
            "focus_en": "Lipid-rich eczema/barrier relief, fast-absorbing peptide firming & gentle shower oils",
            "focus_zh": "针对干燥起皮的修护级高脂质体霜、颈胸紧致精华及温和沐浴护理油",
            "price_band": "$18 – $65",
            "min_p": 15.0, "max_p": 85.0,
            "behaviors_en": [
                "Focuses on ceramide/shea barrier repair for thinner mature limb & hand skin",
                "Favors fragrance-free or soft spa-botanical emulsions that soothe tight winter itch",
                "Extends retinol/peptide age care downward to neck, décolleté, and hands",
            ],
            "behaviors_zh": [
                "秋冬季节小腿与手背易因皮脂减少出现干痒起屑，重视神经酰胺与高脂修护",
                "偏好无刺激香精或舒缓植物疗愈精油，强调轻薄不粘被子睡衣",
                "将多肽、胜肽视黄醇抗老重点向下延展至颈部、前胸与手部抗初老",
            ],
        },
        "male": {
            "focus_en": "Long-lasting non-irritating deodorants, crisp cooling body washes & fast dry-touch lotions",
            "focus_zh": "48小时无刺激净味止汗露、清爽去汗味沐浴凝胶与不粘衣快速保湿乳",
            "price_band": "$6 – $28",
            "min_p": 4.0, "max_p": 32.0,
            "behaviors_en": [
                "Top focus on reliable sweat/odor protection without aluminum or white shirt marks",
                "Buys mint/eucalyptus cooling washes & non-greasy daily hand/body moisture",
                "Low patience for sticky oils — picks gel textures that vanish within seconds",
            ],
            "behaviors_zh": [
                "核心刚需是高强度运动与通勤下持久净味、腋下无泛红且不给黑T恤留白印",
                "青睐薄荷、尤加利等瞬间清爽畅快型的沐浴露及无粘腻护手润体乳",
                "对油腻感零容忍，只复购 20 秒内速干型轻盈凝露质地",
            ],
        },
    },
}

_PERSONA_LABELS = {
    "genz": ("Gen Z + Gen Alpha", "Z 世代与 Alpha 世代"),
    "mature": ("Mature 50+", "熟龄群体 50+"),
    "male": ("Men's Grooming", "男性理容消费群"),
}


def group_of(internal_cat: str) -> str:
    for gkey, (_, members, _) in workspace.GROUPS.items():
        if internal_cat in members:
            return gkey
    return "skincare"


def _parse_usd(product: dict) -> float:
    m = _PRICE_RE.search(str(product.get("price") or ""))
    if not m:
        return 24.0
    val = float(m.group().replace(",", ""))
    if (product.get("currency") or "").upper() == "CNY" or str(product.get("price", "")).lstrip().startswith(("¥", "￥")):
        return val / 7.2
    return val


def _sku_slug(p: dict) -> str:
    return re.sub(r"[^a-z0-9]+", "-", f"{p.get('brand', '')}-{p.get('name', '')}".lower()).strip("-")


def category_pain_points(category: str, insights: dict, trends: list[dict], products_list: list[dict]) -> list[dict]:
    """Return 5 category-specific pain points enriched with live SQLite evidence & SKUs."""
    cat = category if category in workspace.GROUPS else "skincare"
    base_list = []
    if cat == "skincare":
        for raw in insights.get("pain_points", []):
            r = raw.get("rank")
            if r in (1, 2, 3, 4, 5):
                meta = _SKINCARE_PAIN_META[r]
                item = dict(raw)
                item["label_zh"] = meta["label_zh"]
                item["keywords"] = meta["keywords"]
                base_list.append(item)
    elif cat == "hair":
        for raw in insights.get("pain_points", []):
            if raw.get("rank") == 6:
                item = dict(raw)
                item["label_zh"] = "头皮问题 / 30岁前脱发焦虑"
                item["keywords"] = _HAIR_RANK6_KW
                base_list.append(item)
        base_list.extend(dict(x, source_ids=[]) for x in _EXTRA_PAINS["hair"])
    else:
        base_list = [dict(x, source_ids=[]) for x in _EXTRA_PAINS.get(cat, [])]

    members = set(workspace.category_members(cat) or ())
    cat_trends = [
        t for t in (trends or [])
        if (set(t.get("categories") or []) & members) and (t.get("evidence") or {}).get("product_image")
    ]
    cat_trends.sort(key=lambda t: (-int(t.get("heat") or 0), t.get("source") in ("Open Beauty Facts", "Makeup Catalog")))
    cat_prods = [p for p in (products_list or []) if p.get("category") in members]

    enriched = []
    for p in base_list[:workspace.PAIN_LIMIT]:
        kws = tuple(k.lower() for k in p.get("keywords") or ())
        matched_t = []
        matched_p = []
        t_hits = 0
        p_hits = 0
        for t in cat_trends:
            blob = f"{t.get('title', '')} {t.get('summary', '')}".lower()
            if any(k in blob for k in kws):
                t_hits += 1
                if len(matched_t) < 3:
                    matched_t.append({
                        "title": t.get("title", ""),
                        "source": t.get("source", ""),
                        "url": t.get("url", ""),
                        "heat": t.get("heat", 60),
                    })
        for pr in cat_prods:
            blob = f"{pr.get('brand', '')} {pr.get('name', '')} {' '.join(pr.get('highlights') or [])} {pr.get('review', '')}".lower()
            if any(k in blob for k in kws):
                p_hits += 1
                if len(matched_p) < 3:
                    matched_p.append({
                        "brand": pr.get("brand", ""),
                        "name": pr.get("name", ""),
                        "price": pr.get("price", ""),
                        "rating": pr.get("rating", 4.5),
                        "slug": _sku_slug(pr),
                    })
        # Graceful context fallback when keyword match is sparse
        if not matched_t and cat_trends:
            matched_t = [
                {"title": t.get("title", ""), "source": t.get("source", ""), "url": t.get("url", ""), "heat": t.get("heat", 60)}
                for t in cat_trends[:2]
            ]
        if not matched_p and cat_prods:
            matched_p = [
                {"brand": pr.get("brand", ""), "name": pr.get("name", ""), "price": pr.get("price", ""), "rating": pr.get("rating", 4.5), "slug": _sku_slug(pr)}
                for pr in cat_prods[:2]
            ]

        out_item = dict(p)
        out_item["live_signal_count"] = t_hits + p_hits
        out_item["matched_trends"] = matched_t
        out_item["matched_products"] = matched_p
        enriched.append(out_item)
    return enriched


def category_personas(category: str, personas_payload: dict, affinity: dict, products_list: list[dict]) -> list[dict]:
    """Return 3 personas deeply tailored to `category`, paired with matching SKUs."""
    cat = category if category in workspace.GROUPS else "skincare"
    playbooks = PERSONA_PLAYBOOKS.get(cat, PERSONA_PLAYBOOKS["skincare"])
    members = set(workspace.category_members(cat) or ())
    cat_prods = [p for p in (products_list or []) if p.get("category") in members]

    cards = []
    for base in personas_payload.get("personas", []):
        pid = base.get("id")
        pb = playbooks.get(pid) or {}
        score = affinity.get(pid, 3)
        min_p = float(pb.get("min_p", 0))
        max_p = float(pb.get("max_p", 999))
        band_hits = [
            pr for pr in cat_prods
            if min_p <= _parse_usd(pr) <= max_p
        ]
        if not band_hits:
            band_hits = cat_prods
        # Spread samples slightly across cohorts so each card features distinct representative SKUs
        offset = 0 if pid == "genz" else (1 if pid == "mature" else 2)
        picks = []
        seen_names = set()
        ordered = band_hits[offset:] + band_hits[:offset]
        for pr in ordered:
            key = (pr.get("brand"), pr.get("name"))
            if key in seen_names:
                continue
            seen_names.add(key)
            picks.append({
                "brand": pr.get("brand", ""),
                "name": pr.get("name", ""),
                "price": pr.get("price", ""),
                "rating": pr.get("rating", 4.5),
                "slug": _sku_slug(pr),
            })
            if len(picks) >= 3:
                break

        cards.append({
            "id": pid,
            "tag_en": base.get("tag_en", ""),
            "tag_zh": base.get("tag_zh", ""),
            "label": base.get("label", ""),
            "age_range": base.get("age_range", ""),
            "source": base.get("source", ""),
            "score": score,
            "price_band": pb.get("price_band", "$15 – $50"),
            "focus_en": pb.get("focus_en") or base.get("definition", ""),
            "focus_zh": pb.get("focus_zh") or "",
            "behaviors_en": pb.get("behaviors_en") or base.get("behaviors", [])[:3],
            "behaviors_zh": pb.get("behaviors_zh") or [],
            "recommended_skus": picks,
        })
    return cards


def analyze_product(product: dict, insights: dict) -> dict:
    """Match an individual retail/map SKU to its top 2 pain points, buyer cohorts, and gap."""
    cat_group = group_of(product.get("category") or "skincare")
    blob = " ".join([
        str(product.get("brand") or ""),
        str(product.get("name") or ""),
        " ".join(str(x) for x in (product.get("highlights") or [])),
        str(product.get("review") or ""),
    ]).lower()

    # Collect lightweight taxonomy items for this group
    if cat_group == "skincare":
        pool = [
            dict(r, label_zh=_SKINCARE_PAIN_META[r["rank"]]["label_zh"], keywords=_SKINCARE_PAIN_META[r["rank"]]["keywords"])
            for r in insights.get("pain_points", []) if r.get("rank") in _SKINCARE_PAIN_META
        ]
    elif cat_group == "hair":
        pool = [
            {"rank": 6, "label": "Scalp / premature hair loss", "label_zh": "头皮问题 / 30岁前脱发焦虑", "keywords": _HAIR_RANK6_KW},
            *_EXTRA_PAINS["hair"],
        ]
    else:
        pool = _EXTRA_PAINS.get(cat_group, _EXTRA_PAINS["body"])

    scored_pains = []
    for idx, pain in enumerate(pool):
        kws = pain.get("keywords") or ()
        hits = [k for k in kws if k in blob]
        # Deterministic slight tie-breaker from SKU hash so similar products diversify cleanly
        tie = (len(blob) + idx * 3) % 2 * 0.05
        scored_pains.append((len(hits) + tie, len(hits), pain, hits[:2]))
    scored_pains.sort(key=lambda x: -x[0])

    matched_pains = []
    for _score, raw_hits, pain, hit_kws in scored_pains[:2]:
        kw_note = ", ".join(hit_kws) if hit_kws else cat_group.replace("-", " ")
        matched_pains.append({
            "rank": pain["rank"],
            "label_en": pain["label"],
            "label_zh": pain.get("label_zh") or pain["label"],
            "hits": raw_hits,
            "reason_en": f"Matched formula/listing signals ({kw_note})" if raw_hits else f"Core {cat_group} category demand driver",
            "reason_zh": f"配方与卖点命中（{kw_note}）" if raw_hits else f"对应{cat_group}品类核心消费顾虑",
        })

    usd = _parse_usd(product)
    rating = float(product.get("rating") or 4.5)
    playbooks = PERSONA_PLAYBOOKS.get(cat_group, PERSONA_PLAYBOOKS["skincare"])

    if usd >= 45:
        tier_en, tier_zh = "Prestige / High-Value", "高端高溢价线"
    elif usd <= 18:
        tier_en, tier_zh = "Mass / Accessible Hero", "大众高性价比线"
    else:
        tier_en, tier_zh = "Masstige Core", "中端核心主流线"

    persona_scores = []
    for pid in ("genz", "mature", "male"):
        pb = playbooks[pid]
        in_band = pb["min_p"] <= usd <= pb["max_p"]
        base_s = 3.5 if pid != "male" else 2.6
        if in_band:
            base_s += 1.2
        if pid == "mature" and (usd >= 40 or any(k in blob for k in ("peptide", "retinol", "ceramide", "repair", "aging", "density", "anti"))):
            base_s += 0.9
        if pid == "genz" and (usd <= 38 or any(k in blob for k in ("glow", "tint", "lip", "mist", "gourmand", "snail", "acne", "viral"))):
            base_s += 0.9
        if pid == "male" and any(k in blob for k in ("foam", "cleanser", "matte", "deodorant", "fresh", "scalp", "cologne", "spf")):
            base_s += 0.8
        fit = min(5, max(2, round(base_s)))
        en_name, zh_name = _PERSONA_LABELS[pid]
        persona_scores.append({
            "score_sort": base_s,
            "id": pid,
            "label_en": en_name,
            "label_zh": zh_name,
            "fit": fit,
            "focus_en": pb["focus_en"],
            "focus_zh": pb["focus_zh"],
        })
    persona_scores.sort(key=lambda x: -x["score_sort"])
    target_personas = [
        {k: v for k, v in item.items() if k != "score_sort"}
        for item in persona_scores[:2]
    ]

    if rating < 4.5:
        gap_en = f"Rating ({rating}/5) leaves room to win on tolerability & faster visible proof within {tier_en}."
        gap_zh = f"当前评分（{rating}/5）尚有优化空间，建议在「{tier_zh}」中强化温和耐受与可见实测周期。"
    elif usd >= 45:
        gap_en = "High price invites clinical trial kits or travel-size entry formats to convert hesitant first-time shoppers."
        gap_zh = "中高定价可配套低门槛小样体验装或 4 周对比报告，降低首次试错门槛。"
    else:
        gap_en = f"Strong {tier_en} fit — differentiate by pairing {matched_pains[0]['label_en'].lower()} relief with simplified routine claims."
        gap_zh = f"处于「{tier_zh}」优势区间，可进一步放大「{matched_pains[0]['label_zh']}」解决方案以提升复购。"

    return {
        "category_group": cat_group,
        "price_tier_en": tier_en,
        "price_tier_zh": tier_zh,
        "matched_pains": matched_pains,
        "target_personas": target_personas,
        "gap_en": gap_en,
        "gap_zh": gap_zh,
    }
