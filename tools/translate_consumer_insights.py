"""Translate consumer_insights.json content to English.

Walks the JSON tree and applies an ordered list of exact-string
substitutions. Keys (rank, value, trajectory, etc.) stay unchanged — only
display strings (labels, taglines, sources, evidence) are rewritten.

Idempotent: re-running this script is a no-op (every Chinese string has
been replaced, so each substitution is a fixed point).
"""
import json
from pathlib import Path

SRC = Path("data/consumer_insights.json")

# Order matters: longer / more specific phrases first to avoid partial matches.
SUBS = [
    # ---------- section header ----------
    ("美妆消费者洞察 · Beauty Consumer Pulse",
     "Beauty Consumer Pulse · 2025-2026 Trend Intelligence"),
    ("消费者在 beauty 领域的痛点与需求演变 · 综合 2024 – 2026 权威报告",
     "Where consumers hurt and where demand is heading — distilled from 2024-2026 industry intelligence"),

    # ---------- methodology ----------
    ("本面板综合 12 份 2025–2026 权威行业报告与消费者调研(Mintel / McKinsey / 珀芙研×中科院《2026 中国皮肤健康白皮书》/ 倩碧《2026 敏肌人群静愈白皮书》/ 炼丹炉《2026 敏感肌消费者洞察》/ Spherical Insights / BeautyMatter / Coptis / Net-a-Porter / Caldic / 行业洞察网 / CNBC)。指标仅选用可被独立来源交叉验证的项;趋势热度由编辑基于多年发布频次与媒体声量评为 1(niche) – 5(mainstream)。",
     "This panel synthesises 12 authoritative 2025-2026 industry reports and consumer surveys (Mintel / McKinsey / Proya x CAS Shanghai Institute of Nutrition & Health 《2026 China Skin Health White Paper》 / Clinique 《2026 Sensitive-Skin Calm-Healing White Paper》 / Liandanlu 《2026 Sensitive-Skin Consumer Insight》 / Spherical Insights / BeautyMatter / Coptis / Net-a-Porter / Caldic / Hangye Insight Net / CNBC). Only metrics cross-validated by independent sources are shown; trend heat is editorially rated 1 (niche) - 5 (mainstream) based on multi-year publishing cadence and media volume."),

    # ---------- hero stats labels ----------
    ("中国敏感肌自报比例", "China sensitive-skin self-reported rate"),
    ("2025 年底突破 2 亿人", "200M+ people by end of 2025"),
    ("功效 vs 安全二选一的中国消费者", "Chinese consumers caught between efficacy vs. safety"),
    ("想抗老却怕刺激", "Want anti-ageing but fear irritation"),
    ("把『成分复杂难懂』列为最大障碍", "Cite 'confusing ingredient lists' as #1 barrier"),
    ("其次:怕过敏 / 宣称不符", "Then: fear of allergy / claim mismatch"),
    ("2030 全球美妆市场规模", "2030 global beauty market size"),
    ("约 5% 复合年增长率", "~5% CAGR"),
    ("功能性护肤品 CAGR", "Functional skincare CAGR"),
    ("2026 规模 ¥2,100 亿", "2026 size ¥210.0B"),

    # ---------- hero_stats sources ----------
    ("珀芙研×中科院《2026 中国皮肤健康白皮书》",
     "Proya x CAS Shanghai Institute of Nutrition & Health, 《2026 China Skin Health White Paper》"),
    ("倩碧《2026 敏肌人群静愈白皮书》",
     "Clinique, 《2026 Sensitive-Skin Calm-Healing White Paper》"),
    ("炼丹炉《2026 敏感肌消费者洞察》",
     "Liandanlu, 《2026 Sensitive-Skin Consumer Insight》"),
    ('McKinsey《Beauty 2025 and beyond》',
     "McKinsey, 《The future of the beauty industry in 2025 and beyond》"),

    # ---------- pain point labels ----------
    ("成分过载 / INCI 列表难懂", "Ingredient overload / hard-to-read INCI"),
    ("功效与安全二选一", "Forced efficacy-vs-safety choice"),
    ("敏感肌 / 屏障受损", "Sensitive skin / barrier damage"),
    ("试用机会少 / 怕过敏", "Few samples / fear of reaction"),
    ("产品宣称与实际效果不符", "Claims vs. results mismatch"),
    ("头皮 / 脱发年轻化", "Scalp / premature hair loss"),
    ("激素变化引发的肌肤问题", "Hormonal skin concerns"),
    ("信任危机 / 社交媒体虚假声量", "Trust crisis / fake social buzz"),

    # ---------- pain point evidence ----------
    ("50% 消费者把『成分过于复杂、难以理解』列为最大选购障碍",
     "50% of consumers cite 'overly complex, hard-to-understand ingredients' as their #1 purchase barrier"),
    ("想抗老却怕刺激、想美白却怕泛红,被迫放弃高阶目标",
     "Want anti-ageing yet fear irritation; want brightening yet fear redness — forced to abandon high-end goals"),
    ("中国敏感肌自报率 36.1%,较上年提升 6.7%;绝对规模 >2 亿",
     "China self-reported sensitive-skin rate 36.1%, up 6.7 ppt YoY; absolute base > 200M people"),
    ("敏感肌选购第二大障碍,推动『少即是多』精简护肤理念",
     "Second-biggest barrier for sensitive-skin buyers, driving the 'less is more' minimalist routine"),
    ("白牌混杂 + 夸大功效催生信任缺口",
     "White-label overload + hyped claims have eroded trust"),
    ("30 岁前脱发人群占比 69.8%,防脱洗护市场高速扩容",
     "69.8% of pre-30 hair-loss sufferers; anti-hairfall care market expanding fast"),
    ("围绝经期、PCOS、青春期后痤疮成为高增长细分赛道",
     "Perimenopause, PCOS, and post-pubertal acne are the fastest-growing sub-segments"),
    ("『说服持怀疑态度的消费者』已成行业新命题",
     "'Persuading sceptical consumers' has become the industry's new mandate"),

    # ---------- pain point sources ----------
    ("炼丹炉 / 行业洞察网《2026 消费选型白皮书》",
     "Liandanlu / Hangye Insight Net, 《2026 Consumer Selection White Paper》"),
    ("McKinsey《State of Consumer 2025》",
     "McKinsey, 《State of the Consumer 2025: When disruption becomes permanent》"),

    # ---------- demand themes ----------
    ("皮肤屏障修护", "Skin barrier repair"),
    ("从舒缓到『主动屏障重建』", "From soothing to 'proactive barrier rebuild'"),
    ("功能性护肤 (Dermocosmetics)", "Functional skincare (Dermocosmetics)"),
    ("临床 + 日常融合,CAGR 18.2%", "Clinical-grade meets daily routine, 18.2% CAGR"),
    ("Skinification 染发彩妆", "Skinification of hair-colour & colour cosmetics"),
    ("护肤成分下沉到彩妆与染发", "Skincare actives cascade into colour and hair colour"),
    ("Microbiome 益生菌后生元", "Microbiome & postbiotics"),
    ("从肠道到皮肤的迁移,2025 进入主流", "From gut to skin — going mainstream in 2025"),
    ("Skin Longevity 皮肤长寿", "Skin longevity"),
    ("抗氧 + 抗糖 + 抗炎,2026 核心叙事", "Antioxidant + anti-glycation + anti-inflammatory — the 2026 core narrative"),
    ("Clean / Transparent", "Clean / Transparent"),
    ("纯净标签信任流失,透明度成新门槛", "Generic 'clean' labels lose trust; transparency is the new bar"),
    ("AI 个性化定制", "AI personalisation"),
    ("从问卷到 DNA + 皮肤图像分析", "From surveys to DNA + skin-imaging analysis"),
    ("男性美妆主流化", "Masculine beauty goes mainstream"),
    ("Z 世代推动,从一次性购买到完整例程", "Gen Z drives the move from one-off buys to complete routines"),
    ("头皮护理 / Hairceuticals", "Scalp care / Hairceuticals"),
    ("精华、防脱、菌群成为新三大件", "Essences, anti-fall, microbiome — the new three pillars"),
    ("Fragrance Wellness", "Fragrance Wellness"),
    ("从香水到 mood-scent 情绪体系", "From perfume to mood-scent systems"),

    # ---------- evidence cards ----------
    ("敏感肌赛道持续扩容", "Sensitive-skin segment keeps expanding"),
    ("中国敏感肌自报人群 36.1%,突破 2 亿",
     "China self-reported sensitive-skin population: 36.1%, exceeds 200M"),
    ("近半成受访者自评敏感肌,但只有 6.71% 能准确说出皮肤屏障构成;70% 消费者在『功效 vs 安全』之间被迫二选一;87% 中国受访者对护肤选择更谨慎。",
     "Nearly half self-rate as sensitive-skin, but only 6.71% can accurately describe the barrier; 70% are forced into an efficacy-vs-safety trade-off; 87% of Chinese respondents are pickier about choice."),
    ("品牌机会:把成分沟通门槛压下来;把『屏障深度修护』而非单一活性成分作为差异化卖点。",
     "Brand opportunity: lower the ingredient-literacy bar; pivot differentiation from single-actives to 'deep barrier repair'."),
    ("珀芙研×中科院《2026 中国皮肤健康白皮书》 + 倩碧《2026 敏肌人群静愈白皮书》",
     "Proya x CAS Shanghai Institute of Nutrition & Health, 《2026 China Skin Health White Paper》 + Clinique, 《2026 Sensitive-Skin Calm-Healing White Paper》"),

    ("从舒缓到『皮肤长寿』", "From soothing to 'skin longevity'"),
    ("Skin Longevity 取代『抗衰』成 2026 核心叙事",
     "'Skin longevity' replaces 'anti-ageing' as the 2026 core narrative"),
    ("抗氧化(虾青素 / 白藜芦醇 / 维 C)、抗糖化(减少弹性蛋白流失)、抗炎成为新一代活性组合;叙事从『抹平痕迹』转向『延长皮肤健康周期』。",
     "Antioxidants (astaxanthin / resveratrol / vitamin C), anti-glycation (preserving elastin) and anti-inflammatory action form the new active trio; the narrative shifts from 'erasing traces' to 'extending the skin's healthy lifespan'."),
    ("品牌机会:抛弃『除皱百分比』,转讲细胞健康、皮肤年龄逆转、长期指标。",
     "Brand opportunity: drop 'wrinkle-reduction %' claims in favour of cellular health, age-reversal, and long-horizon metrics."),

    ("男性美妆从尝鲜到日常", "Men's beauty moves from curiosity to daily ritual"),
    ("Z 世代 + 社交媒体把男性美妆推成主流",
     "Gen Z + social media push men's beauty into the mainstream"),
    ("男性消费者从『一次性购买』走向完整护肤例程,先护肤再延展到彩妆与香氛;CNBC 援引 Sukoshi CEO:『这不再是 niche』。",
     "Male consumers progress from one-off buys to full skincare routines, then expand into colour and fragrance; CNBC quotes the Sukoshi CEO: 'this is no longer niche'."),
    ("品牌机会:开发『简化例程套装』与无性别叙事;渠道向 TikTok Shop / 直播倾斜。",
     "Brand opportunity: launch 'simplified routine kits' with gender-neutral storytelling; lean into TikTok Shop and livestream channels."),

    ("纯净美妆进入下半场", "Clean beauty enters its second half"),
    ("$173B → $426B(2025→2035),CAGR 9.41%",
     "$173B → $426B (2025→2035), 9.41% CAGR"),
    ("笼统的『clean』标签信任流失,消费者要求可验证的功效证据 + 简短透明 INCI;微生态、可持续、抗污染等具体诉求取代抽象标签。",
     "Generic 'clean' labels have lost credibility; consumers demand verifiable efficacy and short, transparent INCI; microbiome, sustainability, and anti-pollution claims replace abstract labels."),
    ("品牌机会:用临床数据 + 简短成分表替代笼统『clean』宣称;碳足迹与包装可回收成为准入门槛。",
     "Brand opportunity: replace vague 'clean' claims with clinical data + short ingredient lists; carbon footprint and recyclable packaging become table stakes."),

    # ---------- sources list ----------
    ("珀芙研 × 中科院上海营养与健康研究所 × 青眼情报《2026 中国皮肤健康白皮书》",
     "Proya x CAS Shanghai Institute of Nutrition & Health x Qingyan Intelligence, 《2026 China Skin Health White Paper》"),
    ("倩碧 × 雅诗兰黛《2026 敏肌人群静愈白皮书》",
     "Clinique x Estée Lauder, 《2026 Sensitive-Skin Calm-Healing White Paper》"),
    ("炼丹炉《2026 敏感肌消费者洞察》",
     "Liandanlu, 《2026 Sensitive-Skin Consumer Insight》"),
    ("Mintel《2026 全球美容与个人护理趋势预测》",
     "Mintel, 《2026 Global Beauty & Personal Care Trend Forecast》"),
    ("行业洞察网《2026 年美妆护肤行业消费选型参考白皮书》",
     "Hangye Insight Net, 《2026 Beauty & Skincare Consumer Selection Reference White Paper》"),
]


def main() -> None:
    text = SRC.read_text(encoding="utf-8")
    misses = []
    for old, new in SUBS:
        if old in text:
            text = text.replace(old, new)
        else:
            misses.append(old[:30])
    if misses:
        print("[WARN] not found (likely already translated):")
        for m in misses:
            print(" -", m)
    parsed = json.loads(text)
    SRC.write_text(text, encoding="utf-8")
    print("hero_stats:", len(parsed["hero_stats"]))
    print("pain_points:", len(parsed["pain_points"]))
    print("demand_themes:", len(parsed["demand_themes"]))
    print("evidence_cards:", len(parsed["evidence_cards"]))
    print("sources:", len(parsed["sources"]))
    cjk_left = sum(1 for ch in text if "一" <= ch <= "鿿")
    print(f"chinese chars left in file: {cjk_left}")


if __name__ == "__main__":
    main()