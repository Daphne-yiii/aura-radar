"""Translate data/consumer_personas.json to English.

Keeps the JSON schema identical (field names untouched) so templates and
the /api/consumer-personas contract keep working. Only display strings are
rewritten. Idempotent.
"""
import json
from pathlib import Path

SRC = Path("data/consumer_personas.json")

SUBS = [
    # ---------- header ----------
    ("分人群画像 · Consumer Personas", "Consumer Personas"),
    ("三类核心人群在 beauty 领域的真实趋势 · 数据基线 2025–2026",
     "How three core segments actually behave in beauty — baseline 2025-2026"),
    ("本面板综合 10 份 2024–2026 行业报告与消费者调研(Grand View Research / Future Market Insights / Cosmetics Business / Cosmetics China Agency / Razorfish Gen Alpha / Attest Gen Z Beauty 2026 / Tinuiti Beauty Marketing 2025 / NielsenIQ Beauty Across Generations / CNBC / The Kit Sephora Kids / Clinique 2026)。矩阵热度为编辑综合购买频次、客单价、品牌声量、社交讨论度评分(1=低 · 5=核心购买力)。",
     "This panel synthesises 10 industry reports and consumer studies from 2024-2026 (Grand View Research / Future Market Insights / Cosmetics Business / Cosmetics China Agency / Razorfish Gen Alpha / Attest Gen Z Beauty 2026 / Tinuiti Beauty Marketing 2025 / NielsenIQ Beauty Across Generations / CNBC / The Kit Sephora Kids / Clinique 2026). Matrix heat is editorially scored from purchase frequency, basket size, brand volume and social buzz (1 = low · 5 = core buying power)."),

    # ---------- persona stats ----------
    ("Gen Alpha 美妆护肤渗透", "Gen Alpha beauty & skincare penetration"),
    ("Razorfish 研究:10 后美妆/护肤使用率", "Razorfish study: Gen Alpha beauty/skincare usage"),
    ("Menopause 护肤 2026 规模", "Menopause skincare 2026 market size"),
    ("较 2025 ($1.3B) 增长 ~15%", "~15% growth vs. 2025 ($1.3B)"),
    ("全球男士护肤 2026", "Global men's skincare 2026"),
    ("2036 预计 $52.1B · CAGR 10.5%", "Projected $52.1B by 2036 · 10.5% CAGR"),
    ("中国男士护肤 2025", "China men's skincare 2025"),
    ("¥213亿", "¥21.3B"),
    ("Gen Z + KOL 推动进入主流增长期", "Gen Z + KOLs push it into mainstream growth"),
    ("全球男士美容 2026", "Global men's grooming 2026"),
    (">7% 同比增长 · 剃须 + 护肤 + 香氛", ">7% YoY · shaving + skincare + fragrance"),
    ("中国 30 岁前脱发占比", "China hair loss before age 30"),
    ("头皮/防脱成为 50+ 与 30+ 共同刚需", "Scalp & anti-hairfall now core for both 30+ and 50+"),
    ("珀芙研×中科院《2026 中国皮肤健康白皮书》",
     "Proya x CAS Shanghai Institute of Nutrition & Health, 《2026 China Skin Health White Paper》"),

    # ---------- persona 1: Gen Z / Gen Alpha ----------
    ("数字原住民 · TikTok 原生", "Digital natives · TikTok-first"),
    ("年轻一代", "Younger generation"),
    ("Gen Z 14-29 岁 · Gen Alpha 1-15 岁", "Gen Z 14-29 · Gen Alpha 1-15"),
    ("Gen Alpha 美妆护肤渗透率", "Gen Alpha beauty & skincare penetration"),
    ("完全在 TikTok / 小红书 / Instagram Reels 中成长的第一代美妆消费者。Gen Z 主导『精简护肤』『成分党』『香味人格』;Gen Alpha 在 8-10 岁即开始完整护肤例程,Sephora Kids 现象席卷北美与亚太。",
     "The first beauty-consumer cohort raised entirely inside TikTok / Rednote / Instagram Reels. Gen Z drives 'skinimalism', the ingredient-savvy mindset, and 'fragrance as personality'; Gen Alpha starts full routines at 8-10, as the Sephora Kids phenomenon sweeps North America and APAC."),
    ("TikTok / 小红书驱动 discovery,viral 产品 24-48h 内引爆销售",
     "TikTok / Rednote drive discovery — viral products sell out within 24-48h"),
    ("Skinimalism 精简例程:3-5 步替代传统 10+ 步韩式叠涂",
     "Skinimalism: a 3-5 step routine replaces the classic 10+ step K-beauty layering"),
    ("成分党:读 INCI、查专利来源、看原料产地与浓度",
     "Ingredient-savvy: reads INCI, checks patent origin, ingredient source and concentration"),
    ("Fragrance as mood:一人多香,vanilla girl / strawberry / coffee / bookish",
     "Fragrance as mood: multiple scents per person — vanilla girl / strawberry / coffee / bookish"),
    ("对『clean』标签持怀疑,要求可验证的临床数据",
     "Sceptical of 'clean' labels; demands verifiable clinical data"),
    ("Gen Alpha 入场早:8-10 岁开始护肤,『Sephora Kids』消费抗老产品",
     "Gen Alpha starts early: skincare at 8-10, with 'Sephora Kids' buying anti-ageing products"),

    ("Skinimalism · 少即是多", "Skinimalism · less is more"),
    ("传统 10+ 步韩式护肤被简化为 3-5 步,Gen Z 主导",
     "The 10+ step K-beauty routine collapses to 3-5 steps, led by Gen Z"),
    ("Sephora Kids · 提前抗老", "Sephora Kids · premature anti-ageing"),
    ("10 岁以下购买视黄醇 / 维 A 醇,皮肤科医生公开警告",
     "Under-10s buying retinoids — dermatologists issue public warnings"),
    ("De-influencing · 反向种草", "De-influencing · anti-haul"),
    ("TikTok『不要买』反向带货,部分产品声量翻 3 倍",
     "TikTok 'do not buy' videos triple the buzz on some products"),
    ("Attest Gen Z Beauty 2026", "Attest Gen Z Beauty 2026"),
    ("Fragrance wardrobe · 多香", "Fragrance wardrobe · scent rotation"),
    ("一人 5-10 瓶香水,按情绪 / 场景切换",
     "5-10 bottles per person, rotated by mood and occasion"),
    ("Mintel Gen Z 2026", "Mintel Gen Z 2026"),

    # ---------- persona 2: mature 50+ ----------
    ("Pro-age · Skin Longevity", "Pro-age · Skin Longevity"),
    ("银发族 / 熟龄", "Mature 50+"),
    ("50+ 岁 · 部分细分 40+ (围绝经期)", "50+ · with a 40+ perimenopausal sub-segment"),
    ("Menopause 护肤 2026 规模", "Menopause skincare 2026 market size"),
    ("婴儿潮 + X 世代尾部。经历围绝经期 / 更年期激素变化,推动『menopause skincare』独立赛道。从『抗老』转向『皮肤长寿』叙事,偏好医研共创与多肽 / 生物科技。",
     "Late boomers and the tail of Gen X. Navigating perimenopausal and menopausal hormonal shifts, they have spun up menopause skincare as its own category. The narrative moves from 'anti-ageing' to 'skin longevity', favouring derm-cosmetics and peptide/biotech actives."),
    ("Pro-age 取代 anti-age:接受衰老、追求『皮肤健康寿命』",
     "Pro-age replaces anti-age: embrace ageing, pursue 'healthy skin lifespan'"),
    ("高客单价:每笔 $50-200,但购买频次低于年轻人",
     "High basket size: $50-200 per order, though less frequent than younger cohorts"),
    ("重视临床证据:偏好『dermatologist-tested』与医研共创标签",
     "Values clinical evidence: prefers 'dermatologist-tested' and derm co-created labels"),
    ("叠加诉求:屏障 + 抗氧 + 抗糖 + 抗炎四件套",
     "Layered needs: barrier + antioxidant + anti-glycation + anti-inflammatory"),
    ("头皮 / 防脱成为新刚需(中国 30 岁前脱发 69.8%)",
     "Scalp and anti-hairfall become core needs (69.8% of Chinese hair loss starts before 30)"),
    ("线下零售仍重要:实体试用 + 专柜讲解胜过纯电商",
     "Physical retail still matters: in-store testing and counter advice beat pure e-commerce"),

    ("Skin Longevity 主流化", "Skin longevity goes mainstream"),
    ("抗氧 + 抗糖 + 抗炎三件套替代『抹平皱纹』叙事",
     "Antioxidant + anti-glycation + anti-inflammatory replace the 'erase wrinkles' story"),
    ("Coptis Longevity Beauty 2026", "Coptis Longevity Beauty 2026"),
    ("Menopause 专项赛道", "Menopause as a dedicated category"),
    ("$1.3B (2025) → $1.5B (2026),Grand View 报告",
     "$1.3B (2025) → $1.5B (2026), per Grand View"),
    ("Grand View Research 2026", "Grand View Research 2026"),
    ("Quiet Beauty · 低调奢华", "Quiet Beauty · understated luxury"),
    ("哑光包装、克制宣语、低饱和色彩取代张扬 anti-aging",
     "Matte packaging, restrained claims and desaturated palettes replace loud anti-ageing"),
    ("Future Market Insights 2026", "Future Market Insights 2026"),
    ("Peptide 与生物科技", "Peptides & biotech"),
    ("多肽、生长因子、外泌体在 50+ 群体接受度最高",
     "Peptides, growth factors and exosomes see peak acceptance among 50+"),
    ("Net-a-Porter 2026 / Clinique 2026", "Net-a-Porter 2026 / Clinique 2026"),
    ("Clinique《2026 敏肌人群静愈白皮书》",
     "Clinique, 《2026 Sensitive-Skin Calm-Healing White Paper》"),

    # ---------- persona 3: men ----------
    ("Mainstreaming · Simplified", "Mainstreaming · Simplified"),
    ("全年龄 · Gen Z 男性增速最快", "All ages · Gen Z men growing fastest"),
    ("全球男士美容 2026 规模", "Global men's grooming 2026 market size"),
    ("Z 世代男性成为转折,从一次性购买走向完整例程(洁面 + 精华 + 保湿 + 防晒 + 香氛)。中国 Tier 1/2 城市领跑,¥213 亿市场(2025)。Fragrance 常作为『入场券』,扩品到护肤。",
     "Gen Z men are the inflection point, moving from one-off purchases to a full routine (cleanser + serum + moisturiser + SPF + fragrance). Tier 1/2 Chinese cities lead a ¥21.3B market (2025). Fragrance is often the entry ticket that expands into skincare."),
    ("从一次性购买转向完整例程(洁面+精华+保湿+防晒)",
     "One-off buys become a full routine (cleanser + serum + moisturiser + SPF)"),
    ("Gen Z 男性最激进:护肤 + 底妆 + 香水一站式",
     "Gen Z men are the most aggressive: skincare + base makeup + fragrance in one basket"),
    ("简化叙事:3-step kit,无性别包装",
     "Simplified story: 3-step kits with gender-neutral packaging"),
    ("高复购:剃须 / 洁面每日使用,品牌忠诚度高于女性",
     "High repeat rate: daily shaving and cleansing drive stronger brand loyalty than women's"),
    ("中国 Tier 1/2 城市引领:¥213 亿市场(2025)",
     "Tier 1/2 Chinese cities lead a ¥21.3B market (2025)"),
    ("Fragrance 成为入场券:第一瓶香水后扩品到护肤",
     "Fragrance as the entry ticket: the first bottle leads into skincare"),
    ("全球男士美容 $67.8B", "Global men's grooming at $67.8B"),
    ("2026 同比 >7% 增长,香氛 + 护肤 + 剃须三驾马车",
     ">7% YoY in 2026, powered by fragrance + skincare + shaving"),
    ("Cosmetics Business 2026", "Cosmetics Business 2026"),
    ("Beard Care 独立成赛道", "Beard care becomes its own category"),
    ("$4.2B (2026) → $5.7B (2030),CAGR 7.7%",
     "$4.2B (2026) → $5.7B (2030), 7.7% CAGR"),
    ("Grand View Research 2024-2030", "Grand View Research 2024-2030"),
    ("中国男士美妆主流化", "Men's beauty goes mainstream in China"),
    ("¥213 亿 (2025),Gen Z + KOL 推动进入主流增长期",
     "¥21.3B (2025); Gen Z + KOLs push it into mainstream growth"),
    ("Cosmetics China Agency 2026", "Cosmetics China Agency 2026"),
    ("Gender-fluid / 无性别包装", "Gender-fluid · unisex packaging"),
    ("男女通用成分 + 中性视觉取代粉 / 蓝二分",
     "Unisex formulas and neutral design replace the pink/blue split"),
    ("Mintel / McKinsey 2025", "Mintel / McKinsey 2025"),

    # ---------- affinity matrix ----------
    ("品类 × 人群热度矩阵", "Category x persona heat matrix"),
    ("每个品类对各人群的相对购买吸引力 · 1=低 · 5=核心购买力",
     "Relative purchase appeal of each category by persona · 1 = low · 5 = core buying power"),

    # ---------- sources ----------
    ("Clinique × 雅诗兰黛《2026 敏肌人群静愈白皮书》",
     "Clinique x Estée Lauder, 《2026 Sensitive-Skin Calm-Healing White Paper》"),
]


def main() -> None:
    text = SRC.read_text(encoding="utf-8")
    misses = []
    for old, new in SUBS:
        if old in text:
            text = text.replace(old, new)
        else:
            misses.append(old[:40])
    if misses:
        print("[WARN] not found (already translated?):")
        for m in misses:
            print("  -", m)
    parsed = json.loads(text)
    SRC.write_text(text, encoding="utf-8")
    print("personas:", len(parsed["personas"]))
    print("persona_stats:", len(parsed["persona_stats"]))
    print("sources:", len(parsed["sources"]))
    print("CJK left:", sum(1 for ch in text if "一" <= ch <= "鿿"))


if __name__ == "__main__":
    main()