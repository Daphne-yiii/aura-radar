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
    "skincare": "面部护肤",
    "suncare": "防晒隔离",
    "face": "面部底妆",
    "lips": "唇部彩妆",
    "eyes": "眼眉彩妆",
    "nails": "美甲护甲",
    "hair": "护发头皮",
    "fragrance": "香氛香水",
    "body": "身体洗护",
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
    "suncare": [
        {
            "rank": 28,
            "label": "White cast, pilling & greasy sunscreen film",
            "label_zh": "防晒霜泛白假面、搓泥以及成膜黏腻闷痘",
            "evidence": "Daily SPF buyers cite chalky mineral cast on medium-to-deep skin and pilling under foundation as the #1 reason they skip reapplication.",
            "evidence_zh": "日常防晒最高频差评集中在“上脸死白”、“后续跟妆搓泥”以及油痘肌涂后闷热泛油光。",
            "source": "Sun Care & Daily SPF Consumer Feedback 2026",
            "analysis": "Invisible serum-like UV fluids and matte gel-cream textures convert anti-aging and daily-commuter users into 365-day SPF repeaters.",
            "analysis_zh": "像精华乳一样轻薄、10 秒成膜且零泛白的透明水感防晒正在取代传统厚重防晒霜。",
            "marketing_direction": "Show zero-cast application across diverse skin tones and layer-testing under liquid foundation.",
            "marketing_direction_zh": "实拍深浅肤色零泛白上脸对比，并演示与粉底液叠涂不搓泥实测。",
            "keywords": ("spf", "sun", "sunscreen", "uv", "aqua", "fluid", "matte", "invisible", "pa++++"),
        },
        {
            "rank": 29,
            "label": "Eye stinging from chemical UV filters",
            "label_zh": "化学防晒剂熏眼流泪与敏感肌刺痛泛红",
            "evidence": "Sensitive-eye shoppers frequently report burning tears during humid commutes or workouts when chemical filters migrate.",
            "evidence_zh": "出汗或揉眼后防晒霜流进眼睛引发辣眼流泪，以及酒精/高刺激防晒剂导致两颊泛红刺痛。",
            "source": "Ophthalmologist & Sensitive SPF Review Synthesis",
            "analysis": "Encapsulated next-gen UV filters and hybrid zinc-barrier formulas command higher loyalty without stinging.",
            "analysis_zh": "微囊包裹防晒剂与温和纯物理/物化结合体系能兼顾高倍防护与眼周零刺激。",
            "marketing_direction": "Highlight 'no-sting around eyes' testing and alcohol-free soothing barrier actives (ectoin, centella).",
            "marketing_direction_zh": "主打“眼周实测不熏眼 + 依克多因/积雪草舒缓”，直击敏肌夏日痛点。",
            "keywords": ("sensitive", "mineral", "zinc", "eye", "sting", "gentle", "soothing", "spf", "uv"),
        },
        {
            "rank": 30,
            "label": "Midday reapplication ruining finished makeup",
            "label_zh": "外出补涂防晒花妆、便携度差导致漏涂",
            "evidence": "Commuters rarely reapply liquid lotion over blush and foundation, creating a midday UV protection gap.",
            "evidence_zh": "化完妆出门后不敢用液体防晒补涂，担心把底妆蹭花，导致下午防护力断档。",
            "source": "Allure / WWD Sun-Care Format Report",
            "analysis": "Sheer SPF sticks, setting mists, and tinted SPF cushions bridge protection with makeup-friendly touch-ups.",
            "analysis_zh": "透明防晒棒、定妆防晒喷雾与润色防晒气垫正在把“补涂”变成补妆动作。",
            "marketing_direction": "Position pocket SPF sticks or mists explicitly as over-makeup midday touch-up tools.",
            "marketing_direction_zh": "将便携防晒棒/喷雾定位为“带妆补防晒不花妆神器”，绑定通勤户外场景。",
            "keywords": ("stick", "mist", "spray", "reapply", "cushion", "compact", "pocket", "spf"),
        },
        {
            "rank": 31,
            "label": "Body sunscreen stickiness & sand/cloth transfer",
            "label_zh": "身体防晒粘衣领、留白印与难清洗残留",
            "evidence": "Outdoor & sport shoppers dislike sticky body lotions that stain dark shirts or require harsh scrubbing in the shower.",
            "evidence_zh": "户外防晒涂完胳膊粘衣服、给深色 T 恤留黄白印，且晚上洗澡沐浴露一遍洗不干净。",
            "source": "Body & Outdoor SPF Buyer Insights",
            "analysis": "Dry-touch gel sunscreens removable with standard body wash solve both wear comfort and shower friction.",
            "analysis_zh": "清爽速干凝胶质地搭配“普通沐浴露温水即净”卖点，能大幅提升身体防晒复购。",
            "marketing_direction": "Demonstrate fabric stain-free dry-down and single-wash body cleanser removal.",
            "marketing_direction_zh": "展示涂后纸巾不粘腻、不蹭脏深色衣领及日常沐浴轻松洗净体验。",
            "keywords": ("body", "sport", "water", "dry", "gel", "lotion", "stain", "spf", "50+"),
        },
        {
            "rank": 32,
            "label": "Confusing SPF / PA / broad-spectrum ratings",
            "label_zh": "UVA/UVB 防护标识晦涩，室内蓝光防晒需求不明",
            "evidence": "Buyers struggle to tell whether high-SPF products protect against UVA aging rays (PA++++) or only UVB sunburn.",
            "evidence_zh": "许多消费者只看 SPF50+ 数值，却分不清防晒黑/防光老化的 PA++++ 与长波 UVA 防护区别。",
            "source": "Global Sun-Care Consumer Literacy Study",
            "analysis": "Clear visual icons separating 'anti-burn UVB' from 'anti-photoaging UVA' increase trust in premium daily SPFs.",
            "analysis_zh": "用通俗图示区分“防晒伤”与“防晒老抗光损”，能明显拉高日常通勤防晒客单价。",
            "marketing_direction": "Pair SPF50+ PA++++ badges with plain-language indoor-window vs. beach protection guides.",
            "marketing_direction_zh": "在主图直观标注“全波段防晒伤+防光老”，给出通勤与暴晒场景用量指引。",
            "keywords": ("uva", "uvb", "pa", "broad", "spectrum", "photoaging", "50+", "protect", "uvmune"),
        },
    ],
    "face": [
        {
            "rank": 33,
            "label": "Foundation oxidation, creasing & pore caking",
            "label_zh": "底妆暗沉氧化、鼻翼卡粉与斑驳脱妆",
            "evidence": "Long-wear complexion reviewers repeatedly complain about bases turning orange by midday or settling into smile lines.",
            "evidence_zh": "粉底与遮瑕高频差评集中在“下午暗沉发黄”、“鼻翼法令纹卡纹”以及混油皮 T 区斑驳脱妆。",
            "source": "Complexion Retail Review & Forecast 2026",
            "analysis": "Skincare-infused serum tints and breathable soft-matte mesh films outperform heavy high-wax coverage formulas.",
            "analysis_zh": "传统高粉体厚重遮瑕易氧化，“养肤微膜持妆 + 抗氧防暗沉”成为复购主力方向。",
            "marketing_direction": "Test 12-hour anti-oxidation delta claims and pair tint drops with hydrating barrier primers.",
            "marketing_direction_zh": "用 12 小时抗暗沉色差实测作为核心卖点，关联“妆前保湿 + 轻薄遮瑕”组合。",
            "keywords": ("foundation", "matte", "pore", "concealer", "primer", "glow", "tint", "coverage", "blur"),
        },
        {
            "rank": 34,
            "label": "Online foundation & blush shade-matching guesswork",
            "label_zh": "线上盲选色号偏冷偏灰，与真实肤色脱节",
            "evidence": "High return rates in online foundation, blush, and bronzer stem from studio-lit swatches misleading buyers across undertones.",
            "evidence_zh": "电商底妆腮红退货重灾区在于棚拍修图试色失真，橄榄皮、暖黄皮买回来上脸发灰或假面。",
            "source": "Base Makeup E-commerce Friction Analysis",
            "analysis": "Natural-daylight skin-tone swatches and adaptive sheer pigments dramatically boost first-order conversion.",
            "analysis_zh": "自然光多肤色实拍试色与半透明融肤低门槛色调，能显著降低决策顾虑、拉升首单转化。",
            "marketing_direction": "Ship buildable foolproof shades with natural-light cool/warm/olive undertone charts.",
            "marketing_direction_zh": "上线按“冷/暖/橄榄调”划分的自然光对比卡，并将融肤液体腮红作为主推。",
            "keywords": ("shade", "blush", "bronzer", "contour", "tone", "undertone", "foundation", "color", "cheek"),
        },
        {
            "rank": 35,
            "label": "Patchy liquid blush & streaky setting over base",
            "label_zh": "液体腮红拍不开、带走底妆导致脸颊斑驳",
            "evidence": "Consumers love dewy cheek color but struggle when fast-drying liquids lift foundation underneath.",
            "evidence_zh": "液态/膏状腮红爆火，但新手常抱怨干得太快拍不匀，甚至把底层粉底搓花。",
            "source": "Social Blush & Cheek-Tint Feedback",
            "analysis": "Slow-set serum blushes with squalane slip blend effortlessly with fingertips without disturbing base makeup.",
            "analysis_zh": "添加角鲨烷缓干体系的精华腮红能用手指轻松拍匀、不破坏底妆完整度。",
            "marketing_direction": "Highlight 'finger-blendable over powder or liquid' 5-second application demos.",
            "marketing_direction_zh": "突出“手指轻拍 5 秒融肤、不蹭花底妆”的懒人上妆体验。",
            "keywords": ("blush", "cheek", "liquid", "cream", "dewy", "blend", "serum", "flush"),
        },
        {
            "rank": 36,
            "label": "Acne-prone & sensitive skin breaking out from base makeup",
            "label_zh": "痘痘肌/敏感肌担心底妆闷痘、致粉刺闭口",
            "evidence": "Non-comedogenic and mineral-based complexion searches grow fastest among acne-prone Gen Z and adult-acne buyers.",
            "evidence_zh": "带妆一整天后下巴/两颊易长闭口粉刺，推动“养肤底妆、无致痘成分、轻矿物”需求激增。",
            "source": "Non-Comedogenic Complexion Trend Report",
            "analysis": "Breathable non-comedogenic foundations with niacinamide or centella convert cautious skincare-first shoppers.",
            "analysis_zh": "主打“不致痘测试 + 舒缓养肤”的轻薄底妆最容易转化护肤重度用户。",
            "marketing_direction": "Lead with non-comedogenic testing, breathable pore claims, and clean mineral pigments.",
            "marketing_direction_zh": "明确标注无致痘测试结果与透气不闷肤特性，消除油痘肌带妆顾虑。",
            "keywords": ("mineral", "acne", "clean", "vegan", "breathable", "powder", "tinted", "natural"),
        },
        {
            "rank": 37,
            "label": "Chalky setting powders accentuating fine lines",
            "label_zh": "控油定妆散粉拔干卡纹、破坏水光肌光泽",
            "evidence": "Mature and dry-skin users complain that mattifying powders create crepey texture under eyes and around cheeks.",
            "evidence_zh": "干皮与熟龄肌抱怨传统散粉扫完像糊了一层白灰，眼下细纹瞬间明显且失去皮肤光泽。",
            "source": "Complexion Finish & Texture Research",
            "analysis": "Micro-milled silk-blurring powders with hyaluronic-coated talc-free spheres set T-zones without flattening glow.",
            "analysis_zh": "无滑石粉超微柔焦蜜粉兼顾局部控油柔焦与苹果肌自然微光，全肤质通吃。",
            "marketing_direction": "Show close-up under-eye creasing comparisons between standard matte powder and micro-blurring balm/powder.",
            "marketing_direction_zh": "对比展示“眼下零卡纹柔焦”微距实拍，主攻干皮/混干痛点。",
            "keywords": ("powder", "setting", "blur", "smooth", "fine", "matte", "glow", "finish"),
        },
    ],
    "lips": [
        {
            "rank": 38,
            "label": "Long-wear lip tints drying & peeling lips",
            "label_zh": "持久染唇釉拔干起皮、涂完显深唇纹",
            "evidence": "Consumers want transfer-proof stain longevity without the cracked-lip dehydration typical of matte liquid lipsticks.",
            "evidence_zh": "消费者既要不沾杯留色，又极其反感传统哑光唇釉涂完两小时后嘴唇干裂起死皮。",
            "source": "TikTok Lip Stain & Sephora Review Synthesis",
            "analysis": "Peptide lip oils, squalane tints, and peel-off lip liners buffer volatile film formers with barrier humectants.",
            "analysis_zh": "胜肽护唇精华与水光成膜唇釉能爆火，关键正是把保湿多肽/角鲨烷与锁色结合。",
            "marketing_direction": "Lead with non-sticky glossy stain + peptide barrier comfort claims and 6-hour hydration proof.",
            "marketing_direction_zh": "主打“水润不拔干 + 多肽淡化唇纹”，用 6 小时含水量数据直击拔干顾虑。",
            "keywords": ("lip", "balm", "stain", "peptide", "gloss", "lipstick", "liner", "plump", "hydra"),
        },
        {
            "rank": 39,
            "label": "Cup transfer & messy lip gloss hair-stickiness",
            "label_zh": "镜面唇蜜粘头发沾杯、喝水即掉色尴尬",
            "evidence": "Gloss buyers love glass-like shine yet hate windblown hair sticking to lips or thick lipstick marks on coffee cups.",
            "evidence_zh": "玻璃唇妆效好看但经常黏头发、粘口罩，喝口咖啡就掉光需要频繁补涂。",
            "source": "Lip Format & Comfort Consumer Audit",
            "analysis": "Double-phase serum-to-glaze films lock pigment underneath a featherlight non-tacky shine coat.",
            "analysis_zh": "水油双相锁色成膜技术让内层锁色不沾杯、外层轻盈玻璃感不粘腻。",
            "marketing_direction": "Feature coffee-cup transfer tests alongside 'zero-hair-stick' gloss wear clips.",
            "marketing_direction_zh": "实拍纸巾/咖啡杯不沾杯测试与“风吹不粘发丝”轻盈镜面效果。",
            "keywords": ("gloss", "glaze", "transfer", "shine", "tint", "vinyl", "oil", "lip"),
        },
        {
            "rank": 40,
            "label": "Deep-lip & uneven lip tone poor coverage",
            "label_zh": "深唇/唇周暗沉遮不住、清透色号上嘴发紫",
            "evidence": "Buyers with pigmented lips find sheer nude glosses turn muddy or fail to neutralize natural lip tone.",
            "evidence_zh": "深唇人群买热门伪素颜裸色唇釉常翻车，上嘴不显色或泛灰泛紫。",
            "source": "Inclusive Lip Shade Swatch Feedback",
            "analysis": "Buildable neutral-peach base lip liners and peel-off lip stains even out lip borders before gloss.",
            "analysis_zh": "“打底唇线笔/撕拉染唇 + 润泽唇蜜”叠涂组合能精准解决深唇显色失真问题。",
            "marketing_direction": "Show unretouched swatches on both pale and deep pigmented lips.",
            "marketing_direction_zh": "主图必须包含深唇与浅唇双模特无滤镜试色，提供打底叠涂公式。",
            "keywords": ("lipstick", "liner", "ombré", "ombre", "nude", "pigment", "rose", "pillow"),
        },
        {
            "rank": 41,
            "label": "Lip plumper stinging & barrier irritation",
            "label_zh": "丰唇产品辣椒素过辣刺痛，引发唇炎红肿",
            "evidence": "Shoppers seek fuller, smoother lips without harsh capsaicin/menthol burning or peeling lip dermatitis.",
            "evidence_zh": "传统丰唇蜜靠强刺激发热产生短暂肿胀，容易诱发敏感唇炎与脱皮。",
            "source": "Peptide Lip Care Trend Analysis 2026",
            "analysis": "Tripeptide + hyaluronic filling spheres deliver natural cushiony volume with zero burning.",
            "analysis_zh": "胜肽 + 透明质酸微球物理滋润丰盈取代刺激性辣感成分，更适合天天涂。",
            "marketing_direction": "Position 'tingle-free peptide plumping' as a daily treatment + tint hybrid.",
            "marketing_direction_zh": "明确主打“0 刺痛胜肽润泽丰唇”，兼具夜间修护与日间提气色。",
            "keywords": ("plump", "peptide", "butter", "balm", "repair", "sensitive", "moisture", "lip"),
        },
        {
            "rank": 42,
            "label": "Difficult tint removal leaving patchy dye stains",
            "label_zh": "染唇液色素沉着难卸除，边缘残留斑驳",
            "evidence": "Strong long-wear stains sometimes leave uneven neon pink residue around dry lip cracks at night.",
            "evidence_zh": "强染唇产品晚上用普通卸妆水很难擦净，色素容易卡在干裂纹路里显得斑驳。",
            "source": "Lip Stain Usage & Removal Feedback",
            "analysis": "Water-oil micellar-friendly dye complexes hold 8 hours yet wipe clean effortlessly with oil balm.",
            "analysis_zh": "均衡成膜锁色力与温和可卸性，配套卸妆油膏一键融卸成为加分项。",
            "marketing_direction": "Pair long-wear stain claims with quick cleansing-balm removal proof.",
            "marketing_direction_zh": "展示持色一整天后配合温和卸妆膏 10 秒卸净零残留的对比。",
            "keywords": ("stain", "tattoo", "peel", "tint", "lip", "clean", "balm"),
        },
    ],
    "eyes": [
        {
            "rank": 43,
            "label": "Mascara smudging into panda eyes yet hard to remove",
            "label_zh": "睫毛膏晕染成“熊猫眼”、防水款却极难卸除伤睫毛",
            "evidence": "Eye-architecture buyers seek dramatic lash length that resists oil and sweat without tugging lashes during removal.",
            "evidence_zh": "消费者希望睫毛纤长定型、不塌不晕，但同时害怕防水防油产品卸妆拉扯眼周与掉睫毛。",
            "source": "Target / Amazon Top Mascara Evidence",
            "analysis": "Warm-water removable tubing polymers solve both smudge resistance and gentle removal in one mechanism.",
            "analysis_zh": "温水可卸型“导管包裹技术（Tubing）”同时解决出油晕染与难卸伤睫毛两大对立痛点。",
            "marketing_direction": "Feature tubing smudge-proof proof alongside 38°C warm-water effortless slide-off demos.",
            "marketing_direction_zh": "重点演示“防汗抗油零晕染 + 38°C 温水一键溶脱”双体验，降低眼部刺激担心。",
            "keywords": ("mascara", "lash", "tubing", "smudge", "waterproof", "curl", "volume", "lengthen"),
        },
        {
            "rank": 44,
            "label": "Eyeshadow fallout & poor blendability on beginners",
            "label_zh": "眼影飞粉掉渣进眼睛、新手叠加易显脏",
            "evidence": "Palette reviews frequently cite powdery fallout under the eyes and muddy dark shades that skip on eyelids.",
            "evidence_zh": "眼影盘高发差评为“粉质粗糙飞粉掉到脸上”，以及哑光深色结块晕不开、眼妆显脏。",
            "source": "Color Cosmetics Palette Audit 2026",
            "analysis": "Cream-to-powder baked textures and 4-pan daily curated edits outperform oversized 18-pan palettes.",
            "analysis_zh": "软糯土豆泥/烤粉质地搭配“4 色日常消肿通勤盘”比超大 18 色盘复购率更高。",
            "marketing_direction": "Launch compact 4-shade foolproof palettes with step-by-step crease-proof placement guides.",
            "marketing_direction_zh": "主推零飞粉四色消肿盘，附赠新手 3 步上眼位置示意图。",
            "keywords": ("eyeshadow", "shadow", "palette", "pigment", "shimmer", "matte", "blend"),
        },
        {
            "rank": 45,
            "label": "Eyeliner skipping, drying out & hooded-lid transfer",
            "label_zh": "眼线笔出墨断断续续、内双/肿眼泡眨眼即印到下眼睑",
            "evidence": "Hooded-eye users report liquid liners stamping onto upper creases within 30 minutes or brush tips gumming up over shimmer.",
            "evidence_zh": "内双和油眼皮用户常抱怨眼线液刚画完眨眼就印花，或者刷头遇上珠光眼影就堵笔不出水。",
            "source": "Eyeliner Precision & Wear Research",
            "analysis": "Fast-dry elastomer ink pens with precision micro-brushes resist sebum transfer on hooded lids.",
            "analysis_zh": "抗皮脂速干成膜液搭配弹性极细毛刷头，能稳稳适配内双与新手描线。",
            "marketing_direction": "Demonstrate hooded-lid wear after 8 hours and clean glide over shimmer eyeshadow.",
            "marketing_direction_zh": "实测内双 8 小时不印染及在珠光眼影上顺滑不断水的一笔成型效果。",
            "keywords": ("eyeliner", "liner", "liquid", "waterproof", "precision", "eye"),
        },
        {
            "rank": 46,
            "label": "Brow gel white flaking & stiff crunchy hold",
            "label_zh": "定型眉胶发白起屑、眉毛僵硬结块不自然",
            "evidence": "Laminated-brow fans dislike clear gels that dry into flaky white crust over brow pencils.",
            "evidence_zh": "流行野生眉定型，但很多透明眉胶干后泛白起皮屑，或者把眉毛黏成一坨生硬铁丝。",
            "source": "Brow Architecture Consumer Reviews",
            "analysis": "Flexible peptide brow waxes lock hairs upright all day while keeping a soft, flake-free finish.",
            "analysis_zh": "透明柔韧凝蜡配合滋养肽成分，定型野生眉的同时不泛白、不发硬。",
            "marketing_direction": "Highlight 'zero white flake' close-ups and 12-hour featherlight brow lift.",
            "marketing_direction_zh": "用微距特写对比“零白屑野生眉定型”及洗护级养眉卖点。",
            "keywords": ("brow", "eyebrow", "gel", "wax", "lamination", "pencil"),
        },
        {
            "rank": 47,
            "label": "Sensitive eyes & contact-lens irritation",
            "label_zh": "戴隐形眼镜与敏感眼周易流泪刺痒",
            "evidence": "Contact-lens wearers avoid heavily fragranced or flaking eye formulas that scratch or cloud lenses.",
            "evidence_zh": "近视戴隐形眼镜和敏感眼人群最怕纤维掉进眼里磨镜片，或含刺激性防腐剂/香精熏眼。",
            "source": "Sensitive Eye-Area Cosmetics Benchmark",
            "analysis": "Ophthalmologist-tested, fiber-free serum mascaras and mineral liners earn strong niche loyalty.",
            "analysis_zh": "无纤维防掉渣 + 眼科安全实测配方正在成为敏感眼人群的刚需首选。",
            "marketing_direction": "Badge ophthalmologist-tested & contact-lens-safe claims right on the front hero card.",
            "marketing_direction_zh": "在商品主视觉显著标出“隐形眼镜友好 / 眼科实测低敏 / 零纤维掉渣”。",
            "keywords": ("sensitive", "clean", "vegan", "mineral", "gentle", "ophthalmologist", "eye"),
        },
    ],
    "nails": [
        {
            "rank": 48,
            "label": "Nail polish chipping within 48 hours & long dry time",
            "label_zh": "指甲油 2 天就斑驳掉漆、涂完等干太慢易蹭花",
            "evidence": "At-home manicure shoppers abandon traditional lacquers because edge wear appears within 2 days and smudges ruin wet nails.",
            "evidence_zh": "DIY 美甲用户最大痛点是普通甲油干得慢、睡觉容易压出被子印，且洗两次碗指尖就掉色。",
            "source": "At-Home Nail Care & Polish Review Audit",
            "analysis": "60-second quick-dry gel-effect top coats and breathable polymer lacquers deliver 7-day chip resistance without UV lamps.",
            "analysis_zh": "免照灯 60 秒速干类光疗甲油与高韧性封层技术兼顾效率与 7 天抗刮耐磨。",
            "marketing_direction": "Lead with '60-second touch-dry + 7-day salon shine without UV lamp' wear proofs.",
            "marketing_direction_zh": "主打“免烤灯 60 秒速干 + 7 天抗刮光泽”，对比普通甲油 48 小时掉漆测试。",
            "keywords": ("nail", "polish", "chip", "dry", "gel", "shine", "lacquer", "top coat"),
        },
        {
            "rank": 49,
            "label": "UV/gel removal damaging & thinning natural nail beds",
            "label_zh": "频繁光疗/卸甲打磨导致本甲变薄发软、分层断甲",
            "evidence": "Repeat salon gel clients increasingly seek keratin/biotin strengtheners and gentle peel-off bases to recover brittle nails.",
            "evidence_zh": "做完几轮光疗美甲后指甲薄如纸、一碰就劈裂分层，催生“甲床修护精华 + 可剥底胶”刚需。",
            "source": "Nail Health & Recovery Trend Report 2026",
            "analysis": "Serum-first nail strengtheners and peel-off base coats bridge beauty color with nail-bed recovery.",
            "analysis_zh": "含角蛋白/维生素E的护甲亮油与免打磨可剥卸底胶成为高频复购组合。",
            "marketing_direction": "Bundle sheer jelly recovery tints with nail-strengthening cuticle oils.",
            "marketing_direction_zh": "推出“透亮裸粉养甲油 + 指缘修护油”套装，主打边美甲边养厚本甲。",
            "keywords": ("repair", "strength", "base", "peel", "cuticle", "oil", "keratin", "care", "nail"),
        },
        {
            "rank": 50,
            "label": "Harsh chemical odor & 10-free clean formula demand",
            "label_zh": "传统甲油刺鼻有机溶剂味重，担心甲醛/甲苯刺激",
            "evidence": "Pregnant shoppers and indoor DIY users strongly prefer low-odor, 10-free plant-based or water-based nail formulas.",
            "evidence_zh": "居家涂甲油时刺鼻气味劝退家人，10-Free（无甲醛/甲苯/DBP）低味或水性配方搜索量大增。",
            "source": "Clean Nail & Safe Formulation Insights",
            "analysis": "Bio-sourced 10-free and water-based peelable polishes unlock gifting and sensitive-user segments.",
            "analysis_zh": "植物基 10-Free 温和低味配方大幅降低了居家涂甲的心理与健康顾虑。",
            "marketing_direction": "Highlight '10-Free & low-odor indoor-friendly' right beside shade swatches.",
            "marketing_direction_zh": "突出“低刺激气味 + 无有害溶剂 10-Free”，抢占居家安心美甲场景。",
            "keywords": ("vegan", "clean", "natural", "plant", "water", "free", "non-toxic", "sinful", "wet"),
        },
        {
            "rank": 51,
            "label": "Press-on nail sizing mismatch & weak adhesive pop-offs",
            "label_zh": "穿戴甲甲片弧度不贴合本甲、果冻胶粘不牢易脱落",
            "evidence": "Press-on buyers love 5-minute salon art yet complain about flat nail curves pinching sides or popping off mid-day.",
            "evidence_zh": "穿戴甲虽然方便，但甲型偏扁平压得两侧甲沟疼，或洗完头果冻胶就松动翘边。",
            "source": "Press-On & DIY Nail Art Insights",
            "analysis": "Soft-gel flexible tapered tips with 30-size assortments and waterproof gel tabs deliver custom fit.",
            "analysis_zh": "超薄软胶可塑甲片（多尺寸配比）搭配高粘防水果冻胶大幅提升舒适度和牢固度。",
            "marketing_direction": "Emphasize flexible ultra-thin cuticle taper and waterproof 14-day hold.",
            "marketing_direction_zh": "展示“后缘 0.15mm 超薄无缝贴合甲床 + 防水洗头不掉”实测体验。",
            "keywords": ("press", "glue", "tab", "fit", "manicure", "art", "tips", "nail"),
        },
        {
            "rank": 52,
            "label": "Streaky sheer shades & uneven brush strokes",
            "label_zh": "奶白/果冻裸色甲油刷痕重、涂不均匀显廉价",
            "evidence": "Sheer milk-bath and glazed-donut nail fans complain about streaky lines after two coats.",
            "evidence_zh": "流行的冰透奶白色、裸粉色甲油极易刷出一条条深浅不一的笔触印。",
            "source": "Makeup Catalog Nail Color Feedback",
            "analysis": "Self-leveling wide rounded fan brushes coat the nail plate smoothly in 2 strokes.",
            "analysis_zh": "自流平配方搭配宽扁扇形圆头刷毛，新手两刷即可刷出玻璃感均匀透色。",
            "marketing_direction": "Showcase wide fan-brush one-stroke coverage and self-leveling sheer jelly finish.",
            "marketing_direction_zh": "重点演示“宽扇形刷头一笔覆盖、自流平零刷痕”的冰透高级感。",
            "keywords": ("sheer", "jelly", "brush", "streak", "nude", "white", "pink", "color"),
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
                "Discovers viral textures on TikTok / Instagram before verifying INCI safety lists",
                "Favors high-value hero basics and measurable hydration or blemish relief",
            ],
            "behaviors_zh": [
                "常用「精华水 + 单一功效精华 + 防晒」3 步替代繁琐多层叠涂",
                "先在 TikTok/Instagram 被肤感种草，下单前习惯核查成分安全度与浓度",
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
    "suncare": {
        "genz": {
            "focus_en": "Zero-cast serum sunscreens, SPF setting mists & makeup-friendly daily UV gel",
            "focus_zh": "零泛白水感精华防晒、不花妆补涂喷雾及清爽控油抗痘防晒乳",
            "price_band": "$16 – $35",
            "min_p": 12.0, "max_p": 36.0,
            "sku_keywords": ("aqua", "fluid", "matte", "invisible", "gel", "stick", "mist", "spf", "uv"),
            "behaviors_en": [
                "Rejects heavy white-cast creams; treats daily SPF like a hydrating serum step",
                "Carries portable SPF sticks or mists to reapply over base makeup outdoors",
                "Checks non-comedogenic & zero-stinging feedback before summer restocks",
            ],
            "behaviors_zh": [
                "坚决拒绝假白厚重感，把高倍防晒当成轻薄保湿精华乳天天涂",
                "户外或通勤随身带防晒棒/喷雾，满足带妆状态下无损补涂需求",
                "买前重点核查是否闷痘搓泥、是否辣眼熏眼",
            ],
        },
        "mature": {
            "focus_en": "Broad-spectrum PA++++ photoaging defense, barrier-soothing mineral & hybrid SPF",
            "focus_zh": "全波段 UVA 防光老防晒、敏肌低刺激屏障防晒及养肤抗氧防护乳",
            "price_band": "$28 – $65",
            "min_p": 25.0, "max_p": 120.0,
            "sku_keywords": ("anthelios", "uvmune", "pro-aging", "protect", "sensitive", "mineral", "50+", "spf"),
            "behaviors_en": [
                "Prioritizes long-wave UVA protection to prevent dark spots and collagen loss",
                "Favors derm-backed fluid SPFs infused with niacinamide, vitamin E, or ectoin",
                "Needs zero eye stinging and smooth slip under cream foundations",
            ],
            "behaviors_zh": [
                "不只看 SPF，更在意全波段长波 UVA 防黑防光老化与淡斑协同防护",
                "偏好皮肤学背书、含维E/烟酰胺/玻色因的养肤防晒流体",
                "要求眼周零熏辣且与抗老面霜、粉底叠涂不搓泥",
            ],
        },
        "male": {
            "focus_en": "10-second dry-touch matte SPF, sweat-resistant outdoor gel & 2-in-1 UV moisturizers",
            "focus_zh": "10 秒速干哑光通勤防晒、耐汗户外凝胶与防晒保湿二合一乳液",
            "price_band": "$15 – $35",
            "min_p": 10.0, "max_p": 38.0,
            "sku_keywords": ("shine control", "matte", "sport", "dry", "men", "aqua", "uv", "50+"),
            "behaviors_en": [
                "Will only wear daily SPF if it dries completely invisible with zero shine",
                "Uses 2-in-1 UV moisturizers after shaving instead of separate lotion + sunscreen",
                "Needs sweat-resistant body/face formulas that wash off cleanly in one shower",
            ],
            "behaviors_zh": [
                "只有在涂后完全隐形、不泛油光不粘胡茬的情况下才会坚持每天防晒",
                "喜欢剃须后直接涂「保湿+防晒二合一」省去多步叠加",
                "户外运动看重耐汗不流白汤且晚间普通洁面/沐浴即可洗净",
            ],
        },
    },
    "face": {
        "genz": {
            "focus_en": "Dewy liquid blushes, blurring skin tints & pocket cream bronzers",
            "focus_zh": "膨胀色液体腮红、零妆感伪素颜粉底液及便携修容棒",
            "price_band": "$4 – $24",
            "min_p": 2.0, "max_p": 26.0,
            "sku_keywords": ("blush", "tint", "glow", "blur", "primer", "maybelline", "colour", "wet"),
            "behaviors_en": [
                "Mixes affordable drugstore tints with viral dewy cheek blushes for 5-minute looks",
                "Prefers finger-blendable liquid/cream textures over heavy matte foundations",
                "Checks natural-light undertone swatches before picking shades online",
            ],
            "behaviors_zh": [
                "偏好 5 分钟手指拍匀的轻薄粉底液与液体腮红，追求清透融肤妆效",
                "习惯对比自然光黄皮/橄榄皮试色再下单，拒绝假白面具感",
                "热衷平价宝藏粉底液与高颜值单色腮红混搭",
            ],
        },
        "mature": {
            "focus_en": "Crease-free serum foundations, luminous mineral powders & skin-caring concealers",
            "focus_zh": "不卡纹养肤精华粉底、细腻柔和矿物质粉饼及高保湿眼下遮瑕",
            "price_band": "$24 – $65",
            "min_p": 20.0, "max_p": 110.0,
            "sku_keywords": ("foundation", "hauschka", "mineral", "serum", "silk", "dalish", "mistura", "pacifica"),
            "behaviors_en": [
                "Avoids chalky high-powder bases that settle into smile lines and pores",
                "Seeks serum foundations with botanical oils or peptides for luminous finish",
                "Values shade stability with zero afternoon orange oxidation",
            ],
            "behaviors_zh": [
                "避开高粉感拔干定妆，重点挑选带精华滋润光泽、不卡法令纹的底妆",
                "青睐温和矿物质或植物精华底妆，卸妆后皮肤不暗沉不干燥",
                "对 8–12 小时抗氧防暗沉色准稳定性要求极高",
            ],
        },
        "male": {
            "focus_en": "Zero-detect tone-up balms, matte pore primers & under-eye dark-circle concealers",
            "focus_zh": "零妆感隐形素颜霜、哑光隐形毛孔妆前乳与黑眼圈遮瑕棒",
            "price_band": "$6 – $30",
            "min_p": 4.0, "max_p": 35.0,
            "sku_keywords": ("matte", "primer", "conceal", "translucent", "blur", "natural", "tint"),
            "behaviors_en": [
                "Demands invisible pore smoothing and redness balancing with zero shimmer",
                "Picks minimalist matte neutral tubes over bright cosmetic packaging",
                "Starts with matte oil-control primers and quick under-eye concealer sticks",
            ],
            "behaviors_zh": [
                "核心诉求是「毛孔隐形、暗沉提亮但完全看不出化了妆」",
                "坚决避开珠光亮片，偏爱极简纯黑/中性管身",
                "多从控油柔焦妆前乳与点涂遮瑕棒入手",
            ],
        },
    },
    "lips": {
        "genz": {
            "focus_en": "Glazed peptide lip oils, peel-off lip stains & viral butter balms",
            "focus_zh": "镜面胜肽润唇油、不沾杯染唇釉及网红黄油唇膏",
            "price_band": "$3 – $22",
            "min_p": 1.5, "max_p": 24.0,
            "sku_keywords": ("gloss", "balm", "oil", "stain", "tint", "wet", "maybelline", "nyx", "butter"),
            "behaviors_en": [
                "Collects multiple everyday lip tints & glossy peptide balms clipped to bags",
                "Demands mirror shine without hair-sticking tackiness or lip peeling",
                "Loves peel-off lip liners paired with sheer hydrating lip oils",
            ],
            "behaviors_zh": [
                "习惯包里常备 3–4 支不同色号润唇油与染唇釉，随时补涂提气色",
                "追求玻璃镜面光泽但拒绝黏头发和拔干显唇纹",
                "喜爱打底唇线笔+透明镜面唇蜜叠涂玩法",
            ],
        },
        "mature": {
            "focus_en": "Nourishing satin lipsticks, line-smoothing peptide treatments & non-bleeding liners",
            "focus_zh": "高滋润缎光口红、淡化唇纹胜肽唇精华及防溢色唇线笔",
            "price_band": "$18 – $45",
            "min_p": 15.0, "max_p": 85.0,
            "sku_keywords": ("satin", "hauschka", "lipstick", "rose", "nude", "moisture", "care", "treatment"),
            "behaviors_en": [
                "Prefers flattering rose/nude satin creams that prevent vertical lip-line feathering",
                "Values botanical oils, shea, and peptides over dry matte liquid stains",
                "Looks for rich one-swipe color that keeps lips cushiony all day",
            ],
            "behaviors_zh": [
                "偏好显气质的干枯玫瑰/裸粉缎光唇膏，防止口红卡进唇纹或边缘溢色",
                "看重乳木果/胜肽/植物油滋养，兼顾护唇与提气色",
                "偏爱一抹顺滑饱和、无需反复来回摩擦嘴唇的润泽质地",
            ],
        },
        "male": {
            "focus_en": "Colorless matte hydrating balms, SPF lip defense & subtle healthy-tint sticks",
            "focus_zh": "无色哑光保湿护唇膏、带 SPF 防晒润唇及极微弱自然润色棒",
            "price_band": "$4 – $18",
            "min_p": 1.5, "max_p": 20.0,
            "sku_keywords": ("balm", "matte", "spf", "care", "chap", "mint", "unscented", "natural"),
            "behaviors_en": [
                "Strictly avoids glossy shine or bright red tints; wants natural matte moisture",
                "Repurchases pocket-friendly unscented or mint lip balms year-round",
                "Increasingly adopts subtle sheer-neutral balms for dry winter lips",
            ],
            "behaviors_zh": [
                "绝不接受油亮猪油嘴感，首选纯哑光无色长效保湿护唇膏",
                "偏向无香或清凉薄荷味极简便携管装",
                "部分年轻男性会选用几乎看不出颜色的微润色护唇改善唇色苍白",
            ],
        },
    },
    "eyes": {
        "genz": {
            "focus_en": "Warm-water tubing mascaras, 4-pan dewy eyeshadows & graphic waterproof liners",
            "focus_zh": "温水可卸纤长睫毛膏、日常消肿四色眼影及极细防水眼线笔",
            "price_band": "$3 – $22",
            "min_p": 1.5, "max_p": 24.0,
            "sku_keywords": ("mascara", "lash", "eyeliner", "liner", "shadow", "wet", "maybelline", "colour"),
            "behaviors_en": [
                "Prefers curling/lengthening tubing mascaras that never leave panda smudges",
                "Buys compact 4-shade daily quads and liquid glitter toppers over huge palettes",
                "Tests lash-lift & micro-fine brow pens trending on TikTok",
            ],
            "behaviors_zh": [
                "青睐根根分明且 38°C 温水即可卸净的抗晕染睫毛膏",
                "偏爱小巧四色日常盘与碎钻液体眼影提亮卧蚕",
                "高频回购极细防抖眼线液笔与野生眉定型胶",
            ],
        },
        "mature": {
            "focus_en": "Ophthalmologist-safe lash serums/mascaras, crease-proof cream shadows & soft brow pencils",
            "focus_zh": "敏感眼友好养睫睫毛膏、不卡褶细闪膏状眼影及柔和填色眉笔",
            "price_band": "$16 – $45",
            "min_p": 15.0, "max_p": 85.0,
            "sku_keywords": ("sensitive", "hauschka", "mineral", "cream", "lash", "brow", "soft", "gentle"),
            "behaviors_en": [
                "Requires flake-free, fragrance-free formulas safe for dry or sensitive eyes",
                "Uses fine cream-to-powder shadows that glide without tugging delicate eyelids",
                "Favors natural soft-taupe/espresso tones over harsh jet-black lines",
            ],
            "behaviors_zh": [
                "眼周敏弱，优先选择零纤维掉渣、眼科测试友好的温和睫毛膏",
                "偏好丝滑贴合、不拉扯眼皮也不卡进双眼皮褶皱的微光膏状眼影",
                "偏爱柔和灰棕/深咖色眼线与眉笔，比纯黑更显自然年轻",
            ],
        },
        "male": {
            "focus_en": "Clear flake-free brow grooming gels & natural gap-filling brow pencils",
            "focus_zh": "零白屑透明定型眉胶与极自然填补眉缝眉笔",
            "price_band": "$5 – $22",
            "min_p": 2.0, "max_p": 25.0,
            "sku_keywords": ("brow", "eyebrow", "gel", "clear", "pencil", "matte", "natural"),
            "behaviors_en": [
                "Focuses almost exclusively on neatening eyebrows without visible makeup",
                "Demands clear brow gels that dry invisibly with zero white crust",
                "Occasional fine-tip brow pencils to fill sparse tail ends",
            ],
            "behaviors_zh": [
                "男性眼眉需求高度集中于「整理杂乱眉毛、提升眼神利落感」",
                "需要干后完全隐形不起白屑的透明定型眉胶",
                "部分眉毛稀疏者会用细头灰黑眉笔自然填补眉尾空缺",
            ],
        },
    },
    "nails": {
        "genz": {
            "focus_en": "60-second quick-dry gel-look polish, milky jelly tints & soft-gel press-ons",
            "focus_zh": "60 秒速干类光疗甲油、冰透果冻裸色及软胶贴合穿戴甲",
            "price_band": "$2 – $16",
            "min_p": 1.5, "max_p": 18.0,
            "sku_keywords": ("sinful", "wet", "shine", "gel", "jelly", "quick", "nail", "color"),
            "behaviors_en": [
                "Swaps salon visits for $2–$15 quick-dry glossy shades and press-on nail sets",
                "Chases sheer 'milk bath', chrome glaze, and seasonal trend colors",
                "Looks for wide-fan brushes that coat smoothly in two strokes",
            ],
            "behaviors_zh": [
                "用平价速干甲油和穿戴甲替代高频线下美甲消费，每周换新色",
                "偏爱冰透奶白、清冷猫眼亮泽及显白果冻色调",
                "看重宽刷头一笔上色均匀、免烤灯也能撑 5–7 天不掉漆",
            ],
        },
        "mature": {
            "focus_en": "Keratin nail strengtheners, 10-free low-odor polishes & nourishing cuticle oils",
            "focus_zh": "角蛋白强韧养甲油、低刺激 10-Free 植物甲油与指缘修护精华油",
            "price_band": "$10 – $32",
            "min_p": 8.0, "max_p": 65.0,
            "sku_keywords": ("mineral", "vegan", "pacifica", "repair", "care", "strengthen", "base", "oil"),
            "behaviors_en": [
                "Prioritizes repairing brittle, peeling nails weakened by aging or gel removal",
                "Strongly prefers 10-free, low-odor formulas without harsh solvents",
                "Sticks to classic sheer pinks, soft mauves, and glossy strengthening top coats",
            ],
            "behaviors_zh": [
                "重点改善指甲变薄、竖纹和分层断甲，偏好边上色边养甲的修护底油",
                "注重 10-Free 无刺鼻气味与植物安全配方，居家涂抹更安心",
                "偏爱显手白、优雅低调的经典裸粉与透明提亮护甲油",
            ],
        },
        "male": {
            "focus_en": "Invisible matte nail strengtheners, cuticle repair balms & tidy nail-care kits",
            "focus_zh": "隐形哑光防咬护甲油、无油感指缘修护膏及极简修甲护理",
            "price_band": "$5 – $20",
            "min_p": 2.0, "max_p": 25.0,
            "sku_keywords": ("matte", "base", "clear", "care", "cuticle", "strengthen", "oil"),
            "behaviors_en": [
                "Buys clear matte strengtheners to protect brittle nails without glossy shine",
                "Uses quick-absorb cuticle balms to tidy dry hangnails and rough nail beds",
                "Occasionally picks sheer clear top coats or matte protective base coats",
            ],
            "behaviors_zh": [
                "需要完全不反光的透明哑光护甲打底油，改善甲面粗糙易断与倒刺",
                "偏爱快速吸收不油腻的指缘修护笔，保持手部整洁得体",
                "只接受无色透明、无香精、极简护理定位的护甲单品",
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


_SPENDING_META = {
    "prestige": {
        "tag_en": "Top Price Tier · Clinical & Luxury",
        "tag_zh": "高消费客群 · 功效奢护",
        "label_en": "Prestige & High-Spend",
        "label_zh": "高消费奢护人群",
        "short_en": "High Spend",
        "short_zh": "高消费人群",
        "focus_en": "Pays for patented biotech actives, prestige heritage, sensorial packaging & dermatologist clinical data.",
        "focus_zh": "愿为专利活性成分、皮肤学实证报告、高定香调质感与仪式感包装支付高溢价。",
        "behaviors_en": [
            "Prioritizes visible clinical efficacy and gentle skin/hair tolerance over unit price",
            "High loyalty to flagship hero SKUs & prestige icons; buys gift sets and travel sizes first",
            "Sensitive to cheap plastic packaging, harsh fragrance, or unverified viral claims",
        ],
        "behaviors_zh": [
            "最看重专利背书、温和低刺激实测与长期肤质/发质改善，对单价相对不敏感",
            "品牌忠诚度高，常先入小样/礼盒试错，认准体验后稳定复购高端正装",
            "极度反感廉价塑料感包材与过度夸张的网红话术",
        ],
    },
    "masstige": {
        "tag_en": "Core Price Tier · Proven Value",
        "tag_zh": "中端消费客群 · 成分品质派",
        "label_en": "Masstige & Quality-Driven",
        "label_zh": "中消费品质进阶人群",
        "short_en": "Mid Spend",
        "short_zh": "中消费人群",
        "focus_en": "Seeks the sweet spot between clinical-grade actives and rational everyday pricing across specialty retail.",
        "focus_zh": "追求“专业有效成分 + 合理日用定价”的黄金平衡点，是专研品牌与美妆集合店主力。",
        "behaviors_en": [
            "Compares active concentration, reviews (4.5★+), and cost-per-use before checking out",
            "Mixes prestige heroes with reliable derm-tested mid-tier daily staples",
            "Responds strongly to transparent before/after metrics and routine bundles",
        ],
        "behaviors_zh": [
            "习惯横向对比成分浓度、4.5★ 以上真实口碑与单次使用成本后再下单",
            "常将高端功效精华与中端口碑基础洁面/防晒搭配组合使用",
            "对实测周期数据、成分透明度与日常超值套组转化率最高",
        ],
    },
    "budget": {
        "tag_en": "Entry Price Tier · Everyday Value",
        "tag_zh": "平价消费客群 · 实用高性价比",
        "label_en": "Budget & High-Frequency",
        "label_zh": "低消费 / 平价刚需人群",
        "short_en": "Entry Spend",
        "short_zh": "平价消费人群",
        "focus_en": "Wants reliable daily staples, viral drugstore dupes, multi-use convenience & zero-risk trial cost.",
        "focus_zh": "讲究平价大碗、零试错门槛、开架平替或一瓶多效的日常高频刚需体验。",
        "behaviors_en": [
            "Fast impulse conversion on sub-$20 viral hits and proven drugstore classics",
            "Heavily influenced by TikTok dupe comparisons, large family sizes, and multi-in-1 packs",
            "High repeat volume on essentials (cleansers, lip balms, body wash, quick-dry polish)",
        ],
        "behaviors_zh": [
            "对低门槛高口碑单品转化极快，乐于尝试社媒高赞平价替代款",
            "偏爱大容量家庭装、多合一洗护或便携单支装，讨厌为冗余包装溢价买单",
            "日常基础消耗品（洁面、润唇、防晒、沐浴、甲油）复购频次最高",
        ],
    },
}


def spending_tier_personas(category: str, products_list: list[dict]) -> list[dict]:
    """Segment category shoppers into Prestige / Masstige / Budget tiers with real DB SKU cuts."""
    cat = category if category in workspace.GROUPS else "skincare"
    members = set(workspace.category_members(cat) or ())
    cat_prods = [p for p in (products_list or []) if p.get("category") in members]
    prices = sorted(_parse_usd(p) for p in cat_prods)
    if len(prices) >= 6:
        low_cut = round(prices[int(len(prices) * 0.34)], 1)
        mid_cut = round(prices[int(len(prices) * 0.68)], 1)
        if mid_cut <= low_cut:
            mid_cut = round(low_cut + 4.0, 1)
        min_all, max_all = round(prices[0], 1), round(prices[-1], 1)
    else:
        min_all, low_cut, mid_cut, max_all = 10.0, 22.0, 42.0, 95.0

    tiers = [
        ("prestige", [p for p in cat_prods if _parse_usd(p) >= mid_cut], f"${mid_cut:g} – ${max_all:g}+" if max_all > mid_cut else f"${mid_cut:g}+"),
        ("masstige", [p for p in cat_prods if low_cut <= _parse_usd(p) < mid_cut], f"${low_cut:g} – ${mid_cut:g}"),
        ("budget", [p for p in cat_prods if _parse_usd(p) < low_cut], f"${min_all:g} – ${low_cut:g}"),
    ]

    total = max(len(cat_prods), 1)
    cat_zh = _GROUP_ZH.get(cat, "美妆")
    cards = []
    for tid, bucket, band in tiers:
        meta = _SPENDING_META[tid]
        # Fallback if a flat-price catalog left one bucket empty
        if not bucket and cat_prods:
            sorted_all = sorted(cat_prods, key=_parse_usd, reverse=(tid == "prestige"))
            bucket = sorted_all[:max(1, len(sorted_all) // 3)]
        pct = round((len(bucket) / total) * 100) if cat_prods else (30 if tid == "prestige" else 35)
        avg_rating = round(sum(float(p.get("rating") or 4.5) for p in bucket) / len(bucket), 2) if bucket else 4.6
        # Pick top 3 distinct SKUs sorted by rating + rank (highest price first for prestige, lowest for budget)
        ordered = sorted(
            bucket,
            key=lambda p: (-float(p.get("rating") or 4.5), -_parse_usd(p) if tid == "prestige" else _parse_usd(p), int(p.get("rank") or 99)),
        )
        picks, seen = [], set()
        for pr in ordered:
            key = (pr.get("brand"), pr.get("name"))
            if key in seen:
                continue
            seen.add(key)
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

        cards.append({
            "id": tid,
            "tag_en": meta["tag_en"],
            "tag_zh": meta["tag_zh"],
            "label_en": meta["label_en"],
            "label_zh": meta["label_zh"],
            "short_en": meta["short_en"],
            "short_zh": meta["short_zh"],
            "price_band": band,
            "sku_count": len(bucket),
            "share_pct": pct,
            "avg_rating": avg_rating,
            "focus_en": meta["focus_en"],
            "focus_zh": f"在「{cat_zh}」品类：{meta['focus_zh']}",
            "behaviors_en": meta["behaviors_en"],
            "behaviors_zh": meta["behaviors_zh"],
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
