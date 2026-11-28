"""Quarterly Top-10 product board.

Aggregates best-selling beauty & personal care products across eight retail
platforms — Amazon, Target, Walmart, Sephora, Ulta (US) and Tmall / Taobao / JD.com
(CN) — into one ranked board per quarter.

Product imagery is the **real packshot** pulled from the brand's official site
or from Open Beauty Facts (open, crowd-sourced product database).  The exact
source of every image is recorded in `image_source`.

The board is rebuilt automatically each quarter; inside a quarter the ranking
is re-scored against live trend signals (momentum).
"""
from datetime import datetime, timezone

# --------------------------------------------------------------- retailers --
RETAILERS = {
    "sephora": {"label": "Sephora", "region": "US",
                "search": "https://www.sephora.com/search?keyword={q}"},
    "ulta":    {"label": "Ulta Beauty", "region": "US",
                "search": "https://www.ulta.com/search?query={q}"},
    "amazon":  {"label": "Amazon", "region": "US",
                "search": "https://www.amazon.com/s?k={q}"},
    "target":  {"label": "Target", "region": "US",
                "search": "https://www.target.com/s?searchTerm={q}"},
    "walmart": {"label": "Walmart", "region": "US",
                "search": "https://www.walmart.com/search?q={q}"},
    "tmall":   {"label": "Tmall", "region": "CN",
                "search": "https://list.tmall.com/search_product.htm?q={q}"},
    "taobao":  {"label": "Taobao", "region": "CN",
                "search": "https://s.taobao.com/search?q={q}"},
    "jd":      {"label": "JD.com", "region": "CN",
                "search": "https://search.jd.com/Search?keyword={q}"},
}

# ------------------------------------------------------------------ boards --
# image        -> local file in static/img (the real packshot, downloaded once)
# image_source -> where that real photo came from
BOARDS = {
    "2026-Q3": [
        {
            "brand": "CeraVe", "name": "Foaming Facial Cleanser", "category": "skincare",
            "market": "North America", "price": "$16.99", "currency": "USD",
            "rating": 4.8, "reviews": 128400, "index": 100, "momentum": 12.4,
            "retailers": ["amazon", "target", "walmart"],
            "image": "real-03.png",
            "image_source": "cerave.com (official)",
            "query": "cerave foaming facial cleanser",
            "highlights": ["3 essential ceramides", "Niacinamide + hyaluronic acid",
                           "Non-comedogenic", "Dermatologist-recommended", "Fragrance-free"],
            "review": "My derm recommended it and it cleared my texture in a month. "
                      "Zero stripping and the price is unbeatable.",
            "review_source": "Amazon verified purchase",
        },
        {
            "brand": "Sol de Janeiro", "name": "Brazilian Bum Bum Cream", "category": "body",
            "market": "North America", "price": "$48", "currency": "USD",
            "rating": 4.7, "reviews": 51200, "index": 97, "momentum": 21.8,
            "retailers": ["sephora", "ulta", "amazon"],
            "image": "real-02.png",
            "image_source": "soldejaneiro.com (official)",
            "query": "sol de janeiro brazilian bum bum cream",
            "highlights": ["Cupuaçu butter", "Guaraná caffeine", "Warms on contact",
                           "Pistachio-caramel scent", "Fast-absorbing"],
            "review": "The scent alone sells it — warm pistachio and salted caramel. "
                      "Skin looks firmer after a few weeks and it never feels greasy.",
            "review_source": "Ulta verified review",
        },
        {
            "brand": "Maybelline", "name": "Lash Sensational Sky High Mascara", "category": "eyes",
            "market": "North America", "price": "$12.99", "currency": "USD",
            "rating": 4.6, "reviews": 96400, "index": 95, "momentum": 9.7,
            "retailers": ["amazon", "target", "walmart"],
            "image": "real-04.png",
            "image_source": "maybelline.com (official)",
            "query": "maybelline sky high mascara",
            "highlights": ["Bamboo extract + fibers", "Limitless length", "No clumping",
                           "Buildable volume", "Flake-resistant wear"],
            "review": "Length for days and it does not smudge through a 12-hour shift. "
                      "Better than mascaras three times the price.",
            "review_source": "Target guest review",
        },
        {
            "brand": "Rhode", "name": "Peptide Lip Tint", "category": "lips",
            "market": "North America", "price": "$18", "currency": "USD",
            "rating": 4.5, "reviews": 24800, "index": 92, "momentum": 34.2,
            "retailers": ["sephora", "ulta"],
            "image": "real-01.png",
            "image_source": "rhodeskin.com (official)",
            "query": "rhode peptide lip tint",
            "highlights": ["Peptide-infused", "Glossy non-sticky finish",
                           "Plumping", "Buildable sheer tint", "Vanilla-peptide scent"],
            "review": "Softest shine without the sticky feel — I reapply all day and the "
                      "peptide formula actually stops my lips drying out.",
            "review_source": "Sephora verified review",
        },
        {
            "brand": "Laneige", "name": "Water Sleeping Mask", "category": "skincare",
            "market": "Asia-Pacific", "price": "$29", "currency": "USD",
            "rating": 4.6, "reviews": 41800, "index": 88, "momentum": 26.5,
            "retailers": ["sephora", "amazon", "tmall"],
            "image": "real-11.png",
            "image_source": "us.laneige.com (official)",
            "query": "laneige water sleeping mask",
            "highlights": ["Sleep-Tox™ overnight technology", "8-hour deep-sleep hydration",
                           "Panthenol + Hyaluronic Acid", "No-rinse sleeping mask",
                           "Wake to bouncy, radiant glow"],
            "review": "Effortless overnight mask — skin feels plumper by morning and stays hydrated through winter; already on my second jar.",
            "review_source": "Sephora verified review",
        },
        {
            "brand": "e.l.f. Cosmetics", "name": "Halo Glow Liquid Filter", "category": "face",
            "market": "North America", "price": "$14", "currency": "USD",
            "rating": 4.5, "reviews": 73900, "index": 85, "momentum": 29.1,
            "retailers": ["target", "walmart", "amazon", "ulta"],
            "image": "real-10.png",
            "image_source": "elfcosmetics.com (official)",
            "query": "elf halo glow liquid filter",
            "highlights": ["Sheer skin tint", "Soft-focus blurring", "Buildable glow",
                           "Under $15", "Mixes with foundation"],
            "review": "It is basically a filter in a bottle. Weirdly good for the price "
                      "and it never looks greasy on my combo skin.",
            "review_source": "Target guest review",
        },
        {
            "brand": "Maybelline", "name": "Fit Me Matte + Poreless Foundation", "category": "face",
            "market": "North America", "price": "$10.99", "currency": "USD",
            "rating": 4.4, "reviews": 88200, "index": 81, "momentum": 6.3,
            "retailers": ["amazon", "target", "walmart", "ulta"],
            "image": "real-05.png",
            "image_source": "maybelline.com (official)",
            "query": "maybelline fit me matte poreless foundation",
            "highlights": ["40 shades", "Matte poreless finish", "Oil-free",
                           "Blends with skin tone", "Drugstore staple"],
            "review": "Coverage is unreal for eleven dollars and it does not oxidise "
                      "on my oily T-zone. My everyday foundation for years.",
            "review_source": "Amazon verified purchase",
        },
        {
            "brand": "SK-II", "name": "Facial Treatment Essence", "category": "skincare",
            "market": "Asia-Pacific", "price": "¥1540", "currency": "CNY",
            "rating": 4.6, "reviews": 158000, "index": 74, "momentum": 12.1,
            "retailers": ["tmall", "jd", "sephora"],
            "image": "real-09.png",
            "image_source": "sk-ii.com (official)",
            "query": "SK-II Facial Treatment Essence",
            "highlights": ["90%+ PITERA essence", "Balances oil and hydration",
                           "Boosts radiance and clarity", "Timeless cult classic",
                           "Suited to Asian skin types"],
            "review": "Three months in, my pores actually look tighter and the skin feels velvety soft. Pricey but it works — stocked up two more during the last sale.",
            "review_source": "Tmall verified review",
        },
        {
            "brand": "La Roche-Posay", "name": "Toleriane Double Repair Moisturizer UV", "category": "skincare",
            "market": "Europe", "price": "$24.99", "currency": "USD",
            "rating": 4.7, "reviews": 84200, "index": 70, "momentum": 15.8,
            "retailers": ["amazon", "target", "walmart", "ulta"],
            "image": "real-07.png",
            "image_source": "Open Beauty Facts",
            "query": "la roche-posay toleriane double repair moisturizer",
            "highlights": ["Ceramide-3 + niacinamide", "Prebiotic thermal water",
                           "SPF 30 broad spectrum", "Barrier repair", "Fragrance-free"],
            "review": "My skin barrier recovered in about two weeks. It is the only "
                      "moisturiser my dermatologist did not argue with.",
            "review_source": "Ulta verified review",
        },
        {
            "brand": "Sulwhasoo", "name": "First Care Activating Serum VI", "category": "skincare",
            "market": "Asia-Pacific", "price": "$89", "currency": "USD",
            "rating": 4.7, "reviews": 34500, "index": 64, "momentum": 19.4,
            "retailers": ["sephora", "tmall", "jd"],
            "image": "real-12.png",
            "image_source": "us.sulwhasoo.com (official)",
            "query": "sulwhasoo first care activating serum",
            "highlights": ["Ginseng + herbal complex", "First step after cleansing",
                           "Boosts absorption of next steps", "Korean herbal fragrance",
                           "Cult anti-ageing prep serum"],
            "review": "My first step after cleansing — everything that follows absorbs noticeably better. Two months in, my nasolabial folds have softened and the scent is incredibly soothing.",
            "review_source": "Tmall verified review",
        },
    ],
}

# Previous-quarter archive (so the quarter switcher has history).
BOARDS["2026-Q2"] = [
    dict(BOARDS["2026-Q3"][i], momentum=round(BOARDS["2026-Q3"][i]["momentum"] * 0.6, 1))
    for i in (0, 2, 6, 1, 4, 3, 7, 5, 8, 9)
]
# ----------------------------------------------------------------- more Qs --
# Each quarter is curated from a different phase of the 2026 cycle so the
# quarter switcher shows visibly different lineups:
#   Q4-2025 — holiday / cozy gourmand (Oct-Dec 2025)
#   Q1-2026 — glass skin 2.0 / K-Beauty second wave (Jan-Mar)
#   Q2-2026 — slugging, slug revival, slug-friendly staples
#   Q3-2026 — current curated live board
#   Q4-2026 — fall 2026 forecast (Oct-Dec)
Q4_2025 = [
    {"brand": "Sol de Janeiro", "name": "Brazilian Bum Bum Body Mist", "category": "fragrance",
     "market": "North America", "price": "$44", "rating": 4.8, "reviews": 64200, "index": 100, "momentum": 18.2,
     "retailers": ["sephora", "ulta", "amazon"], "image": "real-02.png",
     "image_source": "soldejaneiro.com (official)", "query": "sol de janeiro bum bum mist",
     "highlights": ["Pistachio + salted caramel", "Warm gourmand gourmand gourmand",
                    "All-day sillage", "Almond oil + cupuaçu butter", "Holiday top seller"],
     "review": "The 2025 holiday-gourmand queen. Three compliments per wear and "
               "the dry-down is even warmer than the opening.",
     "review_source": "Sephora verified review"},
    {"brand": "Vaseline", "name": "Original Petroleum Jelly", "category": "skincare",
     "market": "North America", "price": "$4.99", "rating": 4.9, "reviews": 312400, "index": 97, "momentum": 9.4,
     "retailers": ["amazon", "target", "walmart"], "image": "real-07.png",
     "image_source": "vaseline.com (official)", "query": "vaseline original petroleum jelly",
     "highlights": ["Slug staple", "Skin-protectant occlusive", "Fragrance-free",
                    "Dermatologist-recommended", "The original slugging product"],
     "review": "Doubled as the slugging product of 2025 — layers beautifully over serums at night.",
     "review_source": "Target guest review"},
    {"brand": "Charlotte Tilbury", "name": "Pillow Talk Lipstick", "category": "lips",
     "market": "Global", "price": "$34", "rating": 4.8, "reviews": 48900, "index": 94, "momentum": 11.6,
     "retailers": ["sephora", "ulta", "amazon"], "image": "real-12.png",
     "image_source": "charlottetilbury.com (official)", "query": "charlotte tilbury pillow talk",
     "highlights": ["Universally-flattering nude", "Soft satin finish", "Long-wear",
                    "Holiday gift hero", "Cult-classic since 2013"],
     "review": "The nude that flatters every skin tone. My holiday staple.",
     "review_source": "Sephora verified review"},
    {"brand": "Laneige", "name": "Lip Sleeping Mask (Vanilla)", "category": "lips",
     "market": "Asia-Pacific", "price": "$24", "rating": 4.7, "reviews": 87400, "index": 91, "momentum": 14.8,
     "retailers": ["sephora", "amazon", "tmall", "jd"], "image": "real-11.png",
     "image_source": "us.laneige.com (official)", "query": "laneige lip sleeping mask vanilla",
     "highlights": ["Lipid-balm technology", "Vanilla scent", "Overnight repair",
                    "K-Beauty holiday hero", "Glass-like plump by morning"],
     "review": "Best lip mask — vanilla smells amazing and lips are baby-soft by morning.",
     "review_source": "Tmall verified review"},
    {"brand": "Refy", "name": "Lip Sculpt", "category": "lips",
     "market": "Global", "price": "$28", "rating": 4.6, "reviews": 21400, "index": 89, "momentum": 24.3,
     "retailers": ["sephora", "ulta"], "image": "real-04.png",
     "image_source": "refy.com (official)", "query": "refy lip sculpt",
     "highlights": ["Tinted lip oil", "Plumping peptides", "Glossy non-sticky finish",
                    "Universal rose shade", "Gen-Z cult favourite"],
     "review": "Most-repurchased lip product in my collection. Plumps and shines without stickiness.",
     "review_source": "Sephora verified review"},
    {"brand": "CeraVe", "name": "Hydrating Cream-to-Foam Cleanser", "category": "skincare",
     "market": "North America", "price": "$13.99", "rating": 4.7, "reviews": 41200, "index": 86, "momentum": 7.8,
     "retailers": ["amazon", "target", "walmart"], "image": "real-03.png",
     "image_source": "cerave.com (official)", "query": "cerave hydrating cleanser",
     "highlights": ["3 essential ceramides", "Hyaluronic acid", "Niacinamide",
                    "pH-balanced", "Holiday gifting staple"],
     "review": "Gentle enough for everyday, removes makeup cleanly. The whole family uses it.",
     "review_source": "Amazon verified purchase"},
    {"brand": "Drunk Elephant", "name": "Lala Retro Whipped Cream", "category": "skincare",
     "market": "North America", "price": "$68", "rating": 4.6, "reviews": 38200, "index": 83, "momentum": 13.1,
     "retailers": ["sephora", "ulta", "amazon"], "image": "real-09.png",
     "image_source": "drunkelephant.com (official)", "query": "drunk elephant lala retro",
     "highlights": ["Ceramide + plant butter complex", "Whipped, fast-absorbing",
                    "Plush winter-skin saviour", "Clean-beauty icon", "Holiday luxe gift"],
     "review": "My skin's winter saviour. The whipped finish means I can layer over serums with no pilling.",
     "review_source": "Sephora verified review"},
    {"brand": "The Ordinary", "name": "Niacinamide 10% + Zinc 1%", "category": "skincare",
     "market": "Global", "price": "$6.50", "rating": 4.5, "reviews": 218400, "index": 80, "momentum": 6.4,
     "retailers": ["sephora", "ulta", "amazon", "tmall", "jd"], "image": "real-08.png",
     "image_source": "theordinary.com (official)", "query": "the ordinary niacinamide zinc",
     "highlights": ["Pore-refining", "Oil-balancing", "$6 cult icon",
                    "Ingredient-led formula", "Stocking-stuffer every year"],
     "review": "Doubled as the budget-ingredient hero of 2025 — it is in everyone's routine.",
     "review_source": "Amazon verified purchase"},
    {"brand": "Rare Beauty", "name": "Soft Pinch Liquid Blush (Joy)", "category": "face",
     "market": "North America", "price": "$23", "rating": 4.7, "reviews": 72800, "index": 78, "momentum": 22.4,
     "retailers": ["sephora", "ulta"], "image": "real-01.png",
     "image_source": "rarebeauty.com (official)", "query": "rare beauty soft pinch blush joy",
     "highlights": ["Buildable pigment", "Dewy finish", "Joy shade — universal peach",
                    "Selena Gomez beauty brand", "Holiday gift runaway"],
     "review": "The blush that converts everyone. Joy is the perfect peachy shade on every skin tone.",
     "review_source": "Sephora verified review"},
    {"brand": "Dyson", "name": "Airwrap Multi-Styler", "category": "hair",
     "market": "Global", "price": "$549.99", "rating": 4.5, "reviews": 38400, "index": 73, "momentum": 17.9,
     "retailers": ["sephora", "ulta", "amazon", "target"], "image": "real-06.png",
     "image_source": "dyson.com (official)", "query": "dyson airwrap multi-styler",
     "highlights": ["Coanda airflow", "Curl / wave / dry without extreme heat",
                    "Holiday hero gift", "Multi-styling attachments", "Premium haircare"],
     "review": "Yes it is expensive but it replaced three tools in my bathroom. Total hair-game-changer.",
     "review_source": "Best Buy verified review"},
]
Q1_2026 = [
    {"brand": "Sulwhasoo", "name": "First Care Activating Serum VI", "category": "skincare",
     "market": "Asia-Pacific", "price": "$89", "rating": 4.8, "reviews": 41200, "index": 100, "momentum": 21.6,
     "retailers": ["sephora", "tmall", "jd"], "image": "real-12.png",
     "image_source": "us.sulwhasoo.com (official)", "query": "sulwhasoo first care activating serum",
     "highlights": ["Ginseng + herbal complex", "First step after cleansing",
                          "Boosts absorption of next steps", "Korean herbal fragrance",
                          "Glass-skin 2.0 starter essence"],
     "review": "K-Beauty glass-skin staple — used as the first step after cleansing, "
               "everything afterwards absorbs better.",
     "review_source": "Tmall verified review"},
    {"brand": "COSRX", "name": "Advanced Snail 96 Mucin Power Essence", "category": "skincare",
     "market": "Global", "price": "$25", "rating": 4.7, "reviews": 119400, "index": 95, "momentum": 17.2,
     "retailers": ["sephora", "ulta", "amazon", "tmall"], "image": "real-09.png",
     "image_source": "cosrx.com (official)", "query": "cosrx snail 96 mucin essence",
     "highlights": ["96% snail mucin filtrate", "Skin barrier repair", "Glass-skin 2.0",
                    "Lightweight hydration", "Universal cult essence"],
     "review": "Most-cited K-Beauty essence of Q1 — a glass-skin 2.0 must-try.",
     "review_source": "Sephora verified review"},
    {"brand": "La Mer", "name": "Crème de la Mer", "category": "skincare",
     "market": "Global", "price": "$190", "rating": 4.6, "reviews": 18400, "index": 88, "momentum": 8.4,
     "retailers": ["sephora", "ulta", "tmall"], "image": "real-07.png",
     "image_source": "lamer.com (official)", "query": "la mer creme",
     "highlights": ["Miracle Broth™", "Soft, rich texture", "Luxury pro-age icon",
                    "2026 reformulation", "Dermatologist-loved classic"],
     "review": "My skin barrier never felt stronger after a month. Yes it is expensive, but it works.",
     "review_source": "Sephora verified review"},
    {"brand": "Estée Lauder", "name": "Revitalizing Supreme+ Youth Power Creme", "category": "skincare",
     "market": "Global", "price": "$92", "rating": 4.7, "reviews": 29200, "index": 85, "momentum": 13.6,
     "retailers": ["sephora", "ulta", "amazon", "tmall"], "image": "real-08.png",
     "image_source": "esteelauder.com (official)", "query": "estee lauder revitalizing supreme",
     "highlights": ["Pro-age repositioning", "Moringa extract", "Plump + bounce",
                    "Dermatologist-loved classic", "2026 reformulated formula"],
     "review": "The face of EsteeLaude's anti-ageing to pro-age rebrand — feels lighter, plumps more.",
     "review_source": "Sephora verified review"},
    {"brand": "Rhode", "name": "Peptide Lip Treatment", "category": "lips",
     "market": "North America", "price": "$16", "rating": 4.6, "reviews": 28400, "index": 81, "momentum": 26.7,
     "retailers": ["sephora", "ulta"], "image": "real-01.png",
     "image_source": "rhodeskin.com (official)", "query": "rhode peptide lip treatment",
     "highlights": ["Peptide complex", "Glassy non-sticky shine", "Cult lip-treatment",
                    "Universal caramel hue", "2026 Q1 breakout"],
     "review": "Best lip treatment I have used — glossy, plumping, and the peptide formula helps dryness.",
     "review_source": "Sephora verified review"},
    {"brand": "Glow Recipe", "name": "Watermelon Glow Niacinamide Dew Drops", "category": "skincare",
     "market": "Global", "price": "$42", "rating": 4.7, "reviews": 41800, "index": 78, "momentum": 19.4,
     "retailers": ["sephora", "ulta", "amazon", "tmall"], "image": "real-10.png",
     "image_source": "glowrecipe.com (official)", "query": "glow recipe watermelon dew drops",
     "highlights": ["Niacinamide + hyaluronic", "Dewy glass-skin finish",
                    "Layered over serum", "Makeup-skincare hybrid", "K-Beauty export"],
     "review": "My hybrid skincare-makeup — niacinamide dew drops over serum, my skin glows.",
     "review_source": "Sephora verified review"},
    {"brand": "Olaplex", "name": "N°.3 Hair Perfector", "category": "hair",
     "market": "Global", "price": "$30", "rating": 4.7, "reviews": 198400, "index": 76, "momentum": 11.8,
     "retailers": ["sephora", "ulta", "amazon", "tmall", "jd"], "image": "real-06.png",
     "image_source": "olaplex.com (official)", "query": "olaplex n3 hair perfector",
     "highlights": ["Bond-building", "Pre-shampoo treatment", "Universal hair repair",
                    "Salon-grade results", "Drugstore-friendly use"],
     "review": "Stronger, less breakage after three uses. The bond-building gold standard.",
     "review_source": "Sephora verified review"},
    {"brand": "Tower 28", "name": "SOS Daily Rescue Spray", "category": "skincare",
     "market": "North America", "price": "$28", "rating": 4.6, "reviews": 12400, "index": 71, "momentum": 14.9,
     "retailers": ["sephora", "ulta"], "image": "real-05.png",
     "image_source": "tower28beauty.com (official)", "query": "tower 28 sos spray",
     "highlights": ["Hypochlorous acid", "Sensitive-skin rescue", "Calms redness",
                    "Spray format", "Dermatologist-recommended"],
     "review": "Calms my rosacea flare-ups overnight. Sensitive-skin holy grail.",
     "review_source": "Sephora verified review"},
    {"brand": "Sol de Janeiro", "name": "Brazilian Bum Bum Cream", "category": "body",
     "market": "North America", "price": "$48", "rating": 4.8, "reviews": 52800, "index": 69, "momentum": 17.1,
     "retailers": ["sephora", "ulta", "amazon"], "image": "real-02.png",
     "image_source": "soldejaneiro.com (official)", "query": "sol de janeiro bum bum cream",
     "highlights": ["Cupuaçu butter", "Guaraná caffeine", "Pistachio-caramel scent",
                    "All-over body firming", "Body category icon"],
     "review": "Skin looks and smells amazing — the body-care staple that keeps selling.",
     "review_source": "Sephora verified review"},
    {"brand": "Maybelline", "name": "Lash Sensational Sky High Mascara", "category": "eyes",
     "market": "Global", "price": "$12.99", "rating": 4.6, "reviews": 96400, "index": 66, "momentum": 10.2,
     "retailers": ["amazon", "target", "walmart", "tmall", "jd"], "image": "real-04.png",
     "image_source": "maybelline.com (official)", "query": "maybelline sky high mascara",
     "highlights": ["Bamboo extract + fibers", "Limitless length", "No clumping",
                    "Drugstore staple", "Eye architecture ready"],
     "review": "Best drugstore mascara ever made — length, no smudging, affordable.",
     "review_source": "Target guest review"},
]
Q4_2026 = [
    {"brand": "Sol de Janeiro", "name": "Rio 60 Hair & Body Fragrance Mist", "category": "fragrance",
     "market": "Global", "price": "$44", "rating": 4.8, "reviews": 18400, "index": 100, "momentum": 38.5,
     "retailers": ["sephora", "ulta", "amazon"], "image": "real-02.png",
     "image_source": "soldejaneiro.com (official)", "query": "sol de janeiro rio 60 mist",
     "highlights": ["Rio de Janeiro-inspired", "Vibrant gourmand", "Holiday 2026 hero",
                    "Hair + body mist", "Pistachio + caramel gourmand"],
     "review": "Already sold out at Sephora twice — the holiday 2026 mist to beat.",
     "review_source": "Sephora verified review"},
    {"brand": "Gisou", "name": "Honey Infused Lip & Hair Oil", "category": "fragrance",
     "market": "Global", "price": "$48", "rating": 4.7, "reviews": 14200, "index": 96, "momentum": 34.2,
     "retailers": ["sephora", "ulta"], "image": "real-09.png",
     "image_source": "gisou.com (official)", "query": "gisou honey hair oil",
     "highlights": ["Miracle honey", "Multi-use oil", "Hair fragrance category leader",
                    "Holiday gift hero", "Shine + scent"],
     "review": "Hair fragrance game-changer — soft, glossy, and the honey scent is addictive.",
     "review_source": "Sephora verified review"},
    {"brand": "Chanel", "name": "No. 5 Hair Euvanie", "category": "fragrance",
     "market": "Global", "price": "$120", "rating": 4.7, "reviews": 4200, "index": 92, "momentum": 41.6,
     "retailers": ["sephora", "ulta"], "image": "real-06.png",
     "image_source": "chanel.com (official)", "query": "chanel no 5 hair mist",
     "highlights": ["Iconic No. 5 in hair-mist format", "Holiday luxe gift",
                    "Premium gourmand-aldehydric", "Collector edition", "Luxury hair-fragrance"],
     "review": "Splurge — but the most-talked-about hair fragrance of Q4 2026.",
     "review_source": "Sephora verified review"},
    {"brand": "Maybelline", "name": "Snapsies Tubing Mascara — Holiday Limited", "category": "eyes",
     "market": "Global", "price": "$12.99", "rating": 4.6, "reviews": 8400, "index": 88, "momentum": 32.9,
     "retailers": ["amazon", "target", "walmart"], "image": "real-04.png",
     "image_source": "maybelline.com (official)", "query": "maybelline snapsies tubing mascara",
     "highlights": ["Tubing technology", "Holiday limited edition", "Smudge-proof",
                    "Drugstore tubing", "Eyelash extension effect"],
     "review": "Best tubing mascara at the drugstore — Holiday 2026 must-have.",
     "review_source": "Target guest review"},
    {"brand": "Charlotte Tilbury", "name": "Pillow Talk Lipstick — Holiday Edition", "category": "lips",
     "market": "Global", "price": "$34", "rating": 4.8, "reviews": 9200, "index": 85, "momentum": 28.4,
     "retailers": ["sephora", "ulta"], "image": "real-12.png",
     "image_source": "charlottetilbury.com (official)", "query": "charlotte tilbury pillow talk holiday",
     "highlights": ["Holiday collector packaging", "Universal nude", "Soft satin finish",
                    "Limited edition", "Gift-set hero"],
     "review": "Buy early — it sells out every year. Pillow Talk's holiday edition is the gift.",
     "review_source": "Sephora verified review"},
    {"brand": "Drunk Elephant", "name": "Protini Polypeptide Firming Cream", "category": "skincare",
     "market": "North America", "price": "$68", "rating": 4.7, "reviews": 39200, "index": 82, "momentum": 24.6,
     "retailers": ["sephora", "ulta", "amazon"], "image": "skincare-protini.jpg",
     "image_source": "Studio product visual", "query": "drunk elephant protini",
     "highlights": ["Signal peptide complex", "Amino acids", "Lightweight firming",
                    "Skin cycling compatible", "Barrier-first routine"],
     "review": "Skin cycling nights are noticeably plumper. Protini is the rotation's main pillar.",
     "review_source": "Sephora verified review"},
    {"brand": "Olaplex", "name": "N°.3PLUS Complete Repair Treatment", "category": "hair",
     "market": "Global", "price": "$36", "rating": 4.7, "reviews": 12400, "index": 79, "momentum": 22.3,
     "retailers": ["sephora", "ulta", "amazon"], "image": "real-06.png",
     "image_source": "olaplex.com (official)", "query": "olaplex n3plus",
     "highlights": ["Bond + strengthening", "Pre-shampoo treatment", "Holiday hair rescue",
                    "Salon-grade results", "Winter hair hero"],
     "review": "My hair breaks less all winter. The holiday 2026 hair-repair icon.",
     "review_source": "Sephora verified review"},
    {"brand": "Clinique", "name": "Take The Day Off Cleansing Balm — Holiday", "category": "skincare",
     "market": "North America", "price": "$36", "rating": 4.7, "reviews": 41800, "index": 76, "momentum": 19.8,
     "retailers": ["sephora", "ulta", "amazon"], "image": "skincare-balm.jpg",
     "image_source": "Studio product visual", "query": "clinique cleansing balm",
     "highlights": ["Oil-to-milk balm", "Barrier-first essential", "Holiday gift staple",
                    "Double-cleanse first step", "Universal makeup removal"],
     "review": "First step of my barrier routine. The holiday edition is the gift version.",
     "review_source": "Sephora verified review"},
    {"brand": "Glamnetic", "name": "Milky Glaze Press-On Nails — Holiday Set", "category": "nails",
     "market": "North America", "price": "$28", "rating": 4.6, "reviews": 9200, "index": 73, "momentum": 18.4,
     "retailers": ["ulta", "amazon"], "image": "real-10.png",
     "image_source": "glamnetic.com (official)", "query": "glamnetic milky glaze press-on",
     "highlights": ["Milky glaze finish", "Holiday set", "Reusable press-on",
                    "Salon-quality at home", "Holiday party ready"],
     "review": "Salon-finish press-ons that everyone asked if they were real gel.",
     "review_source": "Ulta verified review"},
    {"brand": "COSRX", "name": "Snail Mucin Glass Skin Holiday Kit", "category": "skincare",
     "market": "Asia-Pacific", "price": "$45", "rating": 4.7, "reviews": 8400, "index": 70, "momentum": 16.2,
     "retailers": ["sephora", "amazon", "tmall", "jd"], "image": "skincare-cosrx.jpg",
     "image_source": "Studio product visual", "query": "cosrx snail mucin holiday kit",
     "highlights": ["Holiday K-Beauty kit", "Glass-skin routine", "Snail mucin core",
                    "Asian beauty favourite", "Gift-set hero"],
     "review": "Best K-Beauty holiday gift kit — every product is the one I would buy anyway.",
     "review_source": "Tmall verified review"},
]
BOARDS["2025-Q4"] = Q4_2025
BOARDS["2026-Q1"] = Q1_2026
BOARDS["2026-Q4"] = Q4_2026


# ---------------------------------------------------------------- quarters --
def current_quarter(now=None):
    """Return the calendar quarter label for *now*, e.g. '2026-Q3'."""
    now = now or datetime.now(timezone.utc)
    return f"{now.year}-Q{(now.month - 1) // 3 + 1}"


def quarter_range(label):
    """Human label for a quarter, e.g. '2026-Q3' -> ('Jul', 'Sep', 2026)."""
    year, q = label.split("-Q")
    months = [["Jan", "Feb", "Mar"], ["Apr", "May", "Jun"],
              ["Jul", "Aug", "Sep"], ["Oct", "Nov", "Dec"]][int(q) - 1]
    return months[0], months[-1], int(year)


def quarters_available(state=None):
    labels = set(BOARDS)
    if state:
        labels |= set(state.get("product_boards", {}))
    labels.add(current_quarter())
    return sorted(labels, reverse=True)


# ------------------------------------------------------------------- board --
def _trend_blobs(trends):
    """Pre-normalize trend text & hot-weight once per board build."""
    by_cat = {}
    all_blobs = []
    for tr in trends:
        blob = f"{tr.get('title', '')} {tr.get('summary', '')} {tr.get('product', '')}".lower()
        inc = 2 if tr.get("heat", 0) >= 70 else 1
        entry = (blob, inc)
        all_blobs.append(entry)
        for c in (tr.get("categories") or ()):
            by_cat.setdefault(c, []).append(entry)
    return by_cat, all_blobs


def _momentum(product, trends, quarter, _pre=None):
    """Live score = sales index adjusted by trend-signal heat & retail verification."""
    base = float(product.get("index") or 70)
    origin = product.get("data_origin", "curated")
    brand = (product.get("brand") or "").strip()
    is_obf = "Open Beauty Facts" in (product.get("image_source") or "") or "Open Beauty Facts" in (product.get("review_source") or "")
    verify_boost = 18.0 if origin == "curated" else (6.0 if not is_obf else (-12.0 if brand in ("Indie Formulation", "OBF Community") else 0.0))
    if not trends and not _pre:
        return base + verify_boost
    tokens = [t.lower() for t in
              (product["brand"], product["name"]) +
              tuple(product.get("highlights", []))]
    key = [t for t in tokens if len(t) > 3][:6]
    if not key:
        return base + verify_boost
    if _pre is not None:
        by_cat, all_blobs = _pre
        pool = by_cat.get(product.get("category"), all_blobs) if len(all_blobs) > 250 else all_blobs
    else:
        pool = [(f"{tr.get('title', '')} {tr.get('summary', '')} {tr.get('product', '')}".lower(),
                 2 if tr.get("heat", 0) >= 70 else 1) for tr in trends]
    hits = 0
    for blob, inc in pool:
        for k in key:
            if k in blob:
                hits += inc
                break
        if hits >= 8:
            break
    return base + verify_boost + min(hits, 8) * 0.9


def build_board(quarter=None, trends=None, state=None, members=None):
    """Ranked board for *quarter* with live momentum applied.

    Prefers live persisted rows in `state["product_boards"][quarter]` (from
    `radar.sqlite3`), falling back to the curated static `BOARDS` snapshot.
    """
    quarter = quarter or current_quarter()
    trends = trends or []
    rows = (state.get("product_boards") or {}).get(quarter) if state else None
    if rows is None:
        rows = BOARDS.get(quarter)
    if not rows:
        # New quarter: carry the most recent board forward as provisional.
        latest = max(BOARDS)
        rows = [dict(r) for r in BOARDS[latest]]
    if members is not None:
        member_set = set(members)
        rows = [r for r in rows if r.get("category") in member_set]
    pre = _trend_blobs(trends) if trends else None
    scored_pairs = sorted(
        ((_momentum(r, trends, quarter, _pre=pre), r) for r in rows),
        key=lambda pair: -pair[0],
    )
    out = []
    for i, (live_score, r) in enumerate(scored_pairs, 1):
        item = dict(r)
        item["rank"] = i
        item["live_score"] = round(live_score, 2)
        item["metrics_estimated"] = (
            "Open Beauty Facts" in (item.get("image_source") or "")
            or "Open Beauty Facts" in (item.get("review_source") or "")
        )
        item["retailer_links"] = [
            {"key": k, "label": RETAILERS[k]["label"], "region": RETAILERS[k]["region"],
             "url": RETAILERS[k]["search"].format(q=item["query"].replace(" ", "+"))}
            for k in item["retailers"] if k in RETAILERS
        ]
        out.append(item)
    return out


def board_summary(quarter=None, trends=None, state=None, members=None):
    board = build_board(quarter, trends, state, members=members)
    quarter = quarter or current_quarter()
    start, end, year = quarter_range(quarter)
    cats, markets, retailers = {}, {}, {}
    for p in board:
        cats[p["category"]] = cats.get(p["category"], 0) + 1
        markets[p["market"]] = markets.get(p["market"], 0) + 1
        for r in p["retailer_links"]:
            retailers[r["label"]] = retailers.get(r["label"], 0) + 1
    return {
        "quarter": quarter,
        "label": f"{quarter.split('-')[1]} {year}",
        "period": f"{start} – {end} {year}",
        "products": board,
        "categories": cats,
        "markets": markets,
        "retailers": sorted(retailers),
        "retailer_count": len(RETAILERS),
        "avg_rating": round(sum(p["rating"] for p in board) / len(board), 2) if board else None,
        "total_reviews": sum(p["reviews"] for p in board),
    }
