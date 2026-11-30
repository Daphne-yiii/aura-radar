"""Category-specific pain points, persona playbooks, and SKU-level matching.

Connects static whitepaper research (`consumer_insights.json` /
`consumer_personas.json`) with live SQLite `trends` and `quarterly_products` so
each research category and every individual product gets differentiated,
evidence-backed pain points and target audience intelligence in both EN & ZH.
"""
import html
import re

from . import workspace

_PRICE_RE = re.compile(r"\d[\d,]*(?:\.\d+)?")
_GROUP_ZH = {
    "skincare": "护肤",
    "hair": "护发",
    "color-cosmetics": "彩妆",
    "fragrance": "香氛",
    "body": "身体护理",
}


def _clean_sku_name(brand: str, name: str) -> str:
    """Return unescaped product name without redundant leading brand prefix."""
    clean = html.unescape(str(name or "")).strip()
    b = html.unescape(str(brand or "")).strip()
    if b and clean.lower().startswith(b.lower()):
        tail = clean[len(b):].lstrip(" ·:-–—|")
        if len(tail) >= 3:
            return tail
    return clean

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
            "focus_en": "3–5 step skinimalism, barrier repair serums, acne/glass-skin care & INCI checks",
            "focus_zh": "精简 3–5 步高效护肤、水光屏障精华、祛痘修护与高透明成分配方",
            "price_band": "$20 – $40",
            "min_p": 15.0, "max_p": 40.0,
            "sku_keywords": ("mucin", "snail", "glass", "balm", "serum", "niacinamide", "hydration", "blemish", "tint"),
            "behaviors_en": [
                "Replaces 10-step routines with hydrating essence + targeted serum + daily SPF",
                "Discovers viral textures on TikTok / Rednote before verifying INCI safety lists",
                "Favors high-value hero basics and measurable hydration or blemish relief",
            ],
            "behaviors_zh": [
                "常用「精华水 + 单一功效精华 + 防晒」3 步替代繁琐多层叠涂",
                "先在 TikTok/小红书被肤感种草，下单前习惯核查成分安全度与浓度",
                "偏爱高性价比平价口碑爆品，对夸大概念持保留态度",
            ],
        },
        "mature": {
            "focus_en": "Pro-age firming peptide creams, dry/sensitive barrier replenishment & clinical proof",
            "focus_zh": "紧致抗衰胜肽面霜、熟龄干敏屏障深层润养与温和实证配方",
            "price_band": "$40 – $120+",
            "min_p": 38.0, "max_p": 250.0,
            "sku_keywords": ("peptide", "polypeptide", "firming", "drunk elephant", "leke", "retinol", "anti", "booster", "cream", "vitamin"),
            "behaviors_en": [
                "Prioritizes firmness, antioxidant protection, and gentle lipid replenishment over harsh peeling",
                "Steady repeat buyer in the $40–$120+ tier once tolerability and clinical proof are shown",
                "Values dermatologist-tested heritage and prestige formulations over viral fads",
            ],
            "behaviors_zh": [
                "抗衰诉求更注重「紧致 + 抗氧 + 维稳修护」协同起效，拒绝拔干与刺激",
                "只要肤感温和且有皮肤学实证，愿在 $40–$120+ 中高端线长期稳定复购",
                "看重皮肤科临床测试与经典大牌专业线背书，关注温和长效改善",
            ],
        },
        "male": {
            "focus_en": "Oil-control cleansers, lightweight UV moisturizers & zero-sticky daily kits",
            "focus_zh": "控油洁面、一瓶多效轻薄防晒保湿乳及不粘腻的极简护理套装",
            "price_band": "$15 – $38",
            "min_p": 10.0, "max_p": 39.0,
            "sku_keywords": ("spf", "sun", "aqua", "uv", "foam", "cleanser", "oil", "matte", "nivea", "men", "homme"),
            "behaviors_en": [
                "Needs a fast 2–3 step routine that dries matte with zero tacky residue",
                "High brand loyalty once a reliable cleanser and daily SPF work post-shave",
                "Younger male shoppers increasingly pair pore-care serums with daily UV defense",
            ],
            "behaviors_zh": [
                "刚需「洁面 + 保湿防晒」2–3 步快速搞定，涂后即刻哑光干爽不泛油",
                "很少频繁换品牌，剃须后保湿或防晒一旦用顺手就会长期高频复购",
                "年轻男性群体正逐步把日常防晒与控油收毛孔纳入固定护理习惯",
            ],
        },
    },
    "hair": {
        "genz": {
            "focus_en": "Scalp pre-wash exfoliation, airy root volume & fragrant multi-use hair oils",
            "focus_zh": "以「头皮护肤化」为核心：微米净澈控油、高颅顶蓬松与香氛护发油",
            "price_band": "$18 – $32",
            "min_p": 12.0, "max_p": 32.0,
            "sku_keywords": ("oil", "gloss", "volume", "scalp", "mist", "curl", "honey", "fresh", "moist"),
            "behaviors_en": [
                "Treats oily scalp roots like facial T-zones with gentle exfoliating tonics",
                "Chooses scented hair oils that double as shine enhancer and subtle body fragrance",
                "Experiments actively with trending masks and lightweight root-lift sprays",
            ],
            "behaviors_zh": [
                "用面部精华思路护理头皮，习惯用微酸洗护维持发根蓬松与高颅顶感",
                "青睐自带愉悦香气的多效护发精油，兼顾抚平毛躁与发丝留香",
                "乐于在平价高频复购区间尝鲜社媒爆款发膜与免洗护发喷雾",
            ],
        },
        "mature": {
            "focus_en": "Bond-building breakage repair, hair density support & gentle color-safe care",
            "focus_zh": "深层键合修护断发、发量密度养护及无硫酸盐温和护色洗护",
            "price_band": "$32 – $75+",
            "min_p": 30.0, "max_p": 600.0,
            "sku_keywords": ("repair", "bond", "olaplex", "treatment", "density", "nourriss", "sensitiv", "dermo", "serum"),
            "behaviors_en": [
                "Seeks peptide, caffeine, or bond-repair treatments for thinning and brittle strands",
                "Willing to invest in salon-grade repair systems and gentle heat-care routines",
                "Avoids harsh sulfates that strip color-treated or delicate dry scalps",
            ],
            "behaviors_zh": [
                "重视中长期发丝韧性与发量密度管理，偏好键合修护、多肽/咖啡因体系",
                "愿为沙龙级修护单品（如 Olaplex）与低损伤护理支付更高预算",
                "避开强刺激表活，优先选择呵护染后发色与偏干头皮的温和配方",
            ],
        },
        "male": {
            "focus_en": "Anti-hairfall daily wash, dandruff-relief scalp care & clean matte styling",
            "focus_zh": "防脱强韧日常洗发、净屑舒缓头皮护理与易清洗哑光造型品",
            "price_band": "$18 – $36",
            "min_p": 14.0, "max_p": 38.0,
            "sku_keywords": ("head&shoulders", "pellicule", "gras", "gel", "energy", "3 en 1", "men", "sport", "anti"),
            "behaviors_en": [
                "Early thinning and oiliness drive steady repurchase of scalp-strengthening shampoos",
                "Prefers wash-and-go formulas that rinse clean without waxy residue",
                "Pairs anti-dandruff/thickening washes with light matte paste or grooming gel",
            ],
            "behaviors_zh": [
                "对出油、头屑与发际线后移较敏感，是防脱去屑洗发水的稳定复购主力",
                "注重洗感清爽、一冲即净、不起粘腻假滑的实用型日常洗护体验",
                "常将多效洁面洗发沐浴露与哑光造型凝胶搭配下单",
            ],
        },
    },
    "color-cosmetics": {
        "genz": {
            "focus_en": "Glazed peptide lip tints, liquid blushes & budget-friendly viral dupes",
            "focus_zh": "水光唇釉唇蜜、液态膨膨腮红及高性价比潮流彩妆单品",
            "price_band": "$2 – $18",
            "min_p": 1.5, "max_p": 19.0,
            "sku_keywords": ("lip", "tint", "gloss", "blush", "wet", "maybelline", "colour", "eyeshadow", "shine"),
            "behaviors_en": [
                "Mixes drugstore value heroes with hero peptide lip tints for quick daily looks",
                "Prefers pocket-sized creamy lip-and-cheek sticks over bulky palettes",
                "Chases fresh dewy finishes and viral shade drops from social creators",
            ],
            "behaviors_zh": [
                "善于混搭平价口碑单品与趋势新品，5 分钟搞定日常通透清冷/元气妆",
                "偏爱可随身携带、指腹即可拍匀的膏状/液体唇颊多用产品",
                "对水光镜面唇效、氛围感眼影与当季限定色号响应极快",
            ],
        },
        "mature": {
            "focus_en": "Crease-free serum foundations, satin hydrating lipsticks & gentle mascara",
            "focus_zh": "不卡纹的养肤精华底妆、滋润缎光口红与温水易卸防晕睫毛膏",
            "price_band": "$20 – $60",
            "min_p": 19.0, "max_p": 90.0,
            "sku_keywords": ("foundation", "hauschka", "mineral", "satin", "serum", "palette", "bronze", "mistura", "pacifica"),
            "behaviors_en": [
                "Avoids heavy chalky powders that settle into fine lines; picks radiant cream bases",
                "Favors flattering satin rose/nude lip shades infused with nourishing botanical oils",
                "Prioritizes ophthalmologist-tested eye makeup that removes cleanly without rubbing",
            ],
            "behaviors_zh": [
                "避开高粉感拔干底妆，重点选购轻薄服帖、带精华滋润光泽的底妆单品",
                "钟爱提升气色、不挑肤色的缎光豆沙/裸粉唇色并兼顾唇纹护理",
                "对眼周敏感度高，看重防晕染且温水即可轻松卸净的温和配方",
            ],
        },
        "male": {
            "focus_en": "Undetectable tone-up moisturizers, natural brow gels & matte lip balms",
            "focus_zh": "零妆感隐形素颜调色、自然定型眉胶与哑光润唇单品",
            "price_band": "$5 – $28",
            "min_p": 3.0, "max_p": 32.0,
            "sku_keywords": ("matte", "conceal", "brow", "balm", "primer", "pencil", "sharpener", "translucent", "natural"),
            "behaviors_en": [
                "Wants undetectable pore blurring and under-eye brightening without visible makeup",
                "Avoids shimmer or bright packaging; looks for matte minimalist neutral tubes",
                "Starts with colorless lip care, concealer sticks, and translucent blotting powders",
            ],
            "behaviors_zh": [
                "核心要求是「自然提气色、毛孔均匀、完全看不出化了妆」的素颜修饰效果",
                "坚决避开珠光亮片与花哨外壳，首选极简中性或全黑磨砂管身设计",
                "通常以无色哑光润唇膏、黑眼圈遮瑕与透明吸油散粉作为入门组合",
            ],
        },
    },
    "fragrance": {
        "genz": {
            "focus_en": "Mood-scent wardrobes, cozy gourmand mists & hair-and-body fragrance layers",
            "focus_zh": "按心情轮换的「香水衣橱」、奶甜美食调香氛及发丝身体叠喷喷雾",
            "price_band": "$35 – $65",
            "min_p": 18.0, "max_p": 65.0,
            "sku_keywords": ("mist", "gourmand", "hair", "body", "sol", "gisou", "vanilla", "honey", "breeze"),
            "behaviors_en": [
                "Rotates several body mists, hair oils, and travel sprays to match daily moods",
                "Gravitates toward warm pistachio, vanilla, fruity tea, and cozy skin-musk notes",
                "Prefers approachable $35–$65 layering formats over blind-buying $150+ flacons",
            ],
            "behaviors_zh": [
                "喜欢准备多款不同氛围的身体香雾与发香油，按通勤/约会/宅家心情切换",
                "偏爱暖甜美食调（开心果/香草/蜂蜜茶韵）与清爽体香感小众气息",
                "更倾向 $35–$65 易入手的香雾与随行装，谨慎评估高单价正装盲买风险",
            ],
        },
        "mature": {
            "focus_en": "Refined heritage extraits, classic floral-woody balance & luxury hair perfumes",
            "focus_zh": "高浓度精致沙龙正装、经典高级花木调与优雅发丝沙龙香雾",
            "price_band": "$70 – $150",
            "min_p": 68.0, "max_p": 250.0,
            "sku_keywords": ("chanel", "no. 5", "extrait", "parfum", "lattafa", "floral", "amber", "luxury"),
            "behaviors_en": [
                "Values layered olfactory craftsmanship, smooth dry-down, and iconic fragrance houses",
                "Collects hair-perfume and body-cream extensions of signature classic scents",
                "Prefers poised floral, amber, and sandalwood accords over syrupy mists",
            ],
            "behaviors_zh": [
                "重视前中后调过渡层次与优雅耐闻的尾调，忠诚于高定大牌或沙龙香屋",
                "青睐旗舰经典香水衍生的发香雾与香氛身体护理，减少对秀发与衣物负担",
                "偏好质感花木调、檀香或龙涎香韵，拒绝过于甜腻的廉价果香感",
            ],
        },
        "male": {
            "focus_en": "Crisp citrus-woody EDTs, all-day commuter projection & clean glass bottles",
            "focus_zh": "干练柑橘木质调男香、全日通勤留香表现与简约无性别瓶身",
            "price_band": "$50 – $95",
            "min_p": 45.0, "max_p": 110.0,
            "sku_keywords": ("homme", "bottled", "boss", "issey", "cedre", "men", "hoggar", "wood", "aqua"),
            "behaviors_en": [
                "Fragrance is frequently the #1 entry category bringing men into regular self-care",
                "Favors crisp bergamot, cedarwood, vetiver, and clean masculine/unisex silhouettes",
                "Expects reliable workday longevity from two sprays without cloying sweetness",
            ],
            "behaviors_zh": [
                "香水常是男性消费者建立系统日常理容习惯的第一款高频入手单品",
                "偏爱佛手柑、雪松、岩兰草等干净稳重的木质柑橘或冷冽水生调",
                "讲究实用效率——早间两喷撑足全日通勤不刺鼻，极简质感玻璃瓶加分",
            ],
        },
    },
    "body": {
        "genz": {
            "focus_en": "Perfumed firming body creams, AHA smooth washes & cozy home-spa rituals",
            "focus_zh": "自带高级伪体香的润肤乳、果酸净肤沐浴露与沉浸式居家沐浴仪式",
            "price_band": "$18 – $29",
            "min_p": 14.0, "max_p": 29.0,
            "sku_keywords": ("aloe", "douceur", "hydrat", "cream", "glow", "scrub", "vanilla", "soft", "oil"),
            "behaviors_en": [
                "Applies facial actives (niacinamide/AHA) below the neck for smooth glowing skin",
                "Uses scented body washes & lotions as a subtle fragrance base layer",
                "Shares multi-step scrub + body wash + lotion home-spa routines online",
            ],
            "behaviors_zh": [
                "把烟酰胺、果酸等面部护肤思路延伸到手臂与腿部，改善暗沉与粗糙",
                "偏爱留香持久、吸收不粘腻的香氛沐浴与身体乳搭配，省去额外喷香水",
                "喜欢在社交平台跟练「精致居家沐浴日」磨砂、沐浴油与体乳叠加护理",
            ],
        },
        "mature": {
            "focus_en": "Barrier-soothing sensitive body washes, lipid creams & fast-absorbing neck/hand care",
            "focus_zh": "温和舒缓敏感肌沐浴、高脂修护体霜及颈手部抗皱滋养护理",
            "price_band": "$24 – $45",
            "min_p": 24.0, "max_p": 85.0,
            "sku_keywords": ("sensitive", "nivea", "waterlily", "oil", "ceramide", "repair", "cream", "firming"),
            "behaviors_en": [
                "Targets dry winter itch and moisture loss with ceramide-rich gentle washes",
                "Favors soothing low-irritation formulas that absorb smoothly before sleepwear",
                "Extends peptide & moisturizing age-care routines to neck, chest, and hands",
            ],
            "behaviors_zh": [
                "换季易出现干痒起屑，偏好低敏舒缓沐浴露与含脂质修护成分的滋润霜",
                "要求涂抹后迅速渗透不沾睡衣被褥，同时满足整夜深层保湿",
                "注重将多肽、紧致抗初老护理延伸至颈部、前胸与手部细节部位",
            ],
        },
        "male": {
            "focus_en": "Long-lasting crisp body washes, multi-in-1 gym cleansers & quick-dry deodorants",
            "focus_zh": "清爽净味运动沐浴露、高效多合一洁肤单品与干爽型无痕护理",
            "price_band": "$16 – $35",
            "min_p": 10.0, "max_p": 36.0,
            "sku_keywords": ("men", "sport", "axe", "black", "alaska", "sanex", "5 en 1", "6-in-1", "active", "fresh"),
            "behaviors_en": [
                "Strong focus on post-workout odor control and instant cooling freshness",
                "Repurchases convenient 3-in-1 or 6-in-1 body-hair-face washes for gym & travel",
                "Zero tolerance for heavy grease — wants gel textures that rinse completely clean",
            ],
            "behaviors_zh": [
                "高频刚需运动与通勤后的持久净味、清爽降温肤感以及腋下舒适无刺激",
                "偏爱高效率的「洗发/洁面/沐浴多合一」经典大瓶装，健身出差更省心",
                "讨厌假滑与厚重油感，倾向一冲即净的清爽啫喱与快干轻薄质地",
            ],
        },
    },
}

_PERSONA_LABELS = {
    "genz": ("Gen Z & Young Adults", "Z 世代与年轻消费群"),
    "mature": ("Mature 45+", "熟龄抗衰群体（45+）"),
    "male": ("Men's Grooming", "男士日常理容群"),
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


def _score_persona_sku(product: dict, pb: dict) -> float:
    """Rank SKUs by price-band fit + persona keyword relevance + rating."""
    usd = _parse_usd(product)
    min_p = float(pb.get("min_p", 0))
    max_p = float(pb.get("max_p", 999))
    mid_p = (min_p + min(max_p, min_p + 60.0)) / 2.0
    in_band = min_p <= usd <= max_p
    price_pts = 100.0 if in_band else max(-80.0, -abs(usd - mid_p) * 2.5)
    blob = " ".join([
        str(product.get("brand") or ""),
        str(product.get("name") or ""),
        " ".join(product.get("highlights") or []),
    ]).lower()
    kw_pts = sum(22.0 for kw in pb.get("sku_keywords", ()) if kw in blob)
    rating_pts = float(product.get("rating") or 4.5) * 4.0
    rank_tie = -0.05 * float(product.get("rank") or 50)
    return price_pts + kw_pts + rating_pts + rank_tie


def category_personas(category: str, personas_payload: dict, affinity: dict, products_list: list[dict]) -> list[dict]:
    """Return 3 personas deeply tailored to `category`, paired with distinct matching SKUs."""
    cat = category if category in workspace.GROUPS else "skincare"
    playbooks = PERSONA_PLAYBOOKS.get(cat, PERSONA_PLAYBOOKS["skincare"])
    members = set(workspace.category_members(cat) or ())
    cat_prods = [p for p in (products_list or []) if p.get("category") in members]

    used_keys: set[tuple] = set()
    cards = []
    for base in personas_payload.get("personas", []):
        pid = base.get("id")
        pb = playbooks.get(pid) or {}
        score = affinity.get(pid, 3)

        ranked = sorted(cat_prods, key=lambda pr: -_score_persona_sku(pr, pb))
        picks = []
        seen_names = set()
        for allow_reuse in (False, True):
            for pr in ranked:
                key = (pr.get("brand"), pr.get("name"))
                if key in seen_names or (not allow_reuse and key in used_keys):
                    continue
                seen_names.add(key)
                used_keys.add(key)
                picks.append({
                    "brand": pr.get("brand", ""),
                    "name": pr.get("name", ""),
                    "display_name": _clean_sku_name(pr.get("brand", ""), pr.get("name", "")),
                    "price": pr.get("price", ""),
                    "rating": pr.get("rating", 4.5),
                    "slug": _sku_slug(pr),
                })
                if len(picks) >= 3:
                    break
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
            "reason_zh": f"配方与卖点命中（{kw_note}）" if raw_hits else f"对应{_GROUP_ZH.get(cat_group, '美妆')}品类核心消费痛点",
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
