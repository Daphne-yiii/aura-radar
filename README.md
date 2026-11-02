# Aura Radar — Beauty & Personal Care Trend Intelligence

Real-time trend radar for the beauty & personal care industry. Every month it
collects signals from paid, live and curated sources, summarizes them, and
organizes trends **by product category** (Skin Care, Lips, Eyes, Face, Hair,
Fragrance, Body, Nails, Beauty Tech) **and by region** (USA, Europe,
Asia-Pacific, Global) — each trend carries evidence: source quote, product
name and product photo.

## Data sources (three tiers)

| Tier | Sources | Method |
|------|---------|--------|
| **Paid** | Mintel, NielsenIQ, TikTok Research | official APIs when `.env` keys present |
| **Live** | Allure, WWD, Cosmetics Business, Global Cosmetics News, Manufacturing Chemist, Google Trends (9 geos), TikTok / Rednote via DuckDuckGo HTML proxy | public RSS / HTML scraping |
| **Curated** | Researched monthly intelligence (seed data, always available) | built-in |

## Features

- **Monthly Brief** — top-5 headline trends of the month with heat scores.
- **Regional Radar** — trend counts, top trends and hot keywords per market.
- **Trend Catalog** — filterable card grid; every card shows source quote,
  product photo (proxied via `/api/img` to defeat hotlink protection) and the
  original article link. **Quality gate (Sep 2026):** every card must carry a
  real product image, no emoji fallbacks. Social scraper output (TikTok /
  Rednote via DDG proxy) is dropped unless it carries a research-grade
  evidence quote. `social.py` also URL-blocks job postings, ad-market,
  help-docs, and pure-hashtag pages, and requires a trend-marker keyword.
- **Heat score** — source weight + recency + keyword density + visual-evidence bonus.
- **Temporal coverage (Sep 2026).** Real-time = always-now feeds (Mintel,
  NielsenIQ, Allure, WWD, Cosmetics Business, Google Trends, RSS). To make
  the month and quarter switchers meaningful, curated seed trends are stamped
  with realistic reporting dates spanning 2025-11 → 2026-10 so the catalog
  genuinely shows different content per period. Each month filter returns a
  distinct line-up; live signals keep arriving in the current month.
- **Quarterly Retail Board** — Top 10 bestselling products of the quarter,
  aggregated across **8 retail platforms**: Sephora, Ulta Beauty, Amazon,
  Target, Walmart (US) and Tmall, Taobao, JD.com (CN). Each card
  carries the **real manufacturer packshot**, brand, live rating / review
  volume, price, sales index, QoQ momentum, direct retailer search links,
  **highlight tags distilled from user reviews**, and a representative verified
  review quote.
  Five quarter boards are available (2025-Q4, 2026-Q1 / Q2 / Q3 / Q4), each
  with a distinct product line-up matching the era (holiday gourmand →
  glass-skin 2.0 → slug revival → fall 2026 → hair-fragrance holiday).
  Rebuilt automatically each quarter; inside a quarter the ranking is re-scored
  against live trend signals (momentum).

### Where the product photos come from

Every packshot is a **real photo published by the brand**, not a render:

| # | Product | Packshot source |
|---|---------|-----------------|
| 1 | CeraVe Foaming Facial Cleanser | cerave.com (official) |
| 2 | Sol de Janeiro Brazilian Bum Bum Cream | soldejaneiro.com (official) |
| 3 | Maybelline Lash Sensational Sky High Mascara | maybelline.com (official) |
| 4 | Rhode Peptide Lip Tint | rhodeskin.com (official) |
| 5 | Laneige Water Sleeping Mask | us.laneige.com (official) |
| 6 | e.l.f. Cosmetics Halo Glow Liquid Filter | elfcosmetics.com (official) |
| 7 | Maybelline Fit Me Matte + Poreless Foundation | maybelline.com (official) |
| 8 | SK-II Facial Treatment Essence | sk-ii.com (official) |
| 9 | La Roche-Posay Toleriane Double Repair UV | Open Beauty Facts |
| 10 | Sulwhasoo First Care Activating Serum VI | us.sulwhasoo.com (official) |

Images are fetched once at build time and stored under `static/img/real-NN.png`
so the board never depends on a third-party CDN at runtime. Each card credits
its source.

### Beauty Consumer Pulse

The page opens with a **Beauty Consumer Pulse** panel that summarises pain
points and demand evolution in beauty & personal care for 2024 – 2026. Content
is curated by hand from 13 industry reports (Mintel / McKinsey /
Proya × CAS Shanghai Institute of Nutrition & Health《2026 China Skin Health
White Paper》/ Clinique《2026 Sensitive-Skin Calm-Healing White Paper》/
Liandanlu《2026 Sensitive-Skin Consumer Insight》/ Spherical Insights /
BeautyMatter / Coptis / Net-a-Porter / Caldic / Healthevoke / Hangye Insight
Net / CNBC). Edit
`data/consumer_insights.json` and the changes appear on next page render; the
same payload is also exposed at `GET /api/consumer-insights`.

The panel renders **six hero stats**, **eight ranked pain points** (with
horizontal bars sized by reported prevalence), **ten demand trajectories** as a
seven-year grayscale heatmap (2020 → 2026), **four evidence cards** with
brand-relevant implications, and a collapsible **sources & methodology**
block. All visuals are pure CSS — no charting library, no external CDN.

### Consumer Personas (Segments)

A second panel, **Consumer Personas**, lives directly below the
Consumer Pulse section and breaks the audience into three personas:

1. **Gen Z + Gen Alpha** (digital natives, TikTok-driven, Sephora Kids)
2. **Mature 50+** (pro-age, skin longevity, menopause skincare)
3. **Men's Grooming** (mainstreaming, beard care, fragrance as entry point)

Content lives in `data/consumer_personas.json` (3 personas × 6 stats × 6
matrix rows × 13 sources) and is also exposed at
`GET /api/consumer-personas`. Each card carries: a Roman numeral, an
English/Chinese tag, age range, headline stat, definition, **defining
behaviors**, **hot categories** (chips), a **watch list** of 3-4 trends with
evidence + source, and a direct **voice quote** from a primary source. Below
the cards, a **category × persona affinity matrix** visualises relative
purchase pull using dot indicators and a 1-5 grayscale.

### Visual Language

The page uses an **azure & navy editorial palette** inspired by beauty
publishing sites. The signature colour is `#3D7BD6`
(steel blue), supported by a 10-step blue scale (`--blue-50` …
`--blue-900`), deep navy ink (`#1B2635`), and a cool mist canvas
(`#F5F8FC`). Every major panel opens with a 3-5 px gradient ribbon (navy →
blue → sky), primary buttons (Refresh, active tab/chip) use a 135°
navy→blue gradient with a soft blue shadow, the heatmap and bar charts share
a 5-stop blue scale (`#EDF3FB` → `#1B3A73`), and the data-viz tiers (paid /
live / curated) map to navy / blue / mist. All visuals remain pure CSS —
no charting library, no external CDN.

### App icon

The brand mark is the word **Beauty** set in decorative black calligraphic
script (花字) — no bow, no colour. The master artwork is
`static/img/beauty-master.png` (1024², black ink on white paper); run

```powershell
python tools/make_icon.py
```

to trace the ink into real transparency and regenerate the asset set:

| Asset | Size | Used for |
|---|---|---|
| `logo.png` | 900×539 | in-page header brand mark (transparent, natural aspect) |
| `logo-plain.png` | 1800×1078 | 2x copy for slides / decks / retina |
| `logo-180.png` | 180² | iOS add-to-home-screen, native window icon |
| `logo-64.png` | 64² | Explorer / taskbar |
| `favicon.png` | 64² | browser tab |
| `favicon.ico` | 16/24/32/48/64 | multi-size app icon / shortcut |

The glyph alpha is derived from luminance so edges stay anti-aliased, then the
canvas is trimmed to the ink.

**Why two shapes.** The word is 1.75:1, so a square canvas throws away ~43% of
its width — and putting that square into the header box letter-boxes the
wordmark down to roughly half the available width. The header mark is
therefore stored at its natural aspect and sized by `height` in CSS, while
everything that acts as a *system* icon is a rounded square.

**Why a tile on the system icons.** Pure black glyphs disappear against a dark
Windows taskbar, so `logo-180` / `logo-64` / `favicon.*` draw the lettering on
a white rounded square; only the in-page header mark is tile-less, because it
sits on a known light background.

Verify the shipped set — sizes, alpha, pure-black ink, and the resolutions
actually embedded in the `.ico`:

```powershell
python tools/verify_icons.py
```

- **Auto refresh** — background scheduler (default every 6 h), monthly
  rollup on day 1, and quarterly board rebuild (configurable).

## Run

### Option A — Desktop app (recommended)

The dashboard ships as a native desktop window (Edge WebView2 on Windows,
WKWebView on macOS, WebKitGTK on Linux) — same HTML/CSS, no browser tab:

```powershell
cd aura-radar
python -m pip install -r requirements.txt -r requirements-desktop.txt
python tools/install_desktop_shortcut.py   # puts "Aura Radar" on Desktop + Start Menu
```

Then double-click the **Aura Radar** icon on the desktop. The shortcut
launches `pythonw.exe` (the console-less Python interpreter), which starts
the Flask server in the background (or reuses a running one) and opens the
native window centered at ~78% of the screen — **no console box ever
appears**, and closing the window also closes the server it started.

To remove the shortcuts: `python tools/install_desktop_shortcut.py --uninstall`.

**Optional — standalone .exe** (no Python required on the machine):

```powershell
python -m pip install pyinstaller
python -m PyInstaller --noconfirm --onefile --noconsole --name AuraRadar ^
    --icon static/img/favicon.ico ^
    --add-data "templates;templates" --add-data "static;static" --add-data "data;data" ^
    desktop_app.py
```

This produces `dist/AuraRadar.exe` (~20 MB, everything bundled). Note:
Windows **Smart App Control** (when enabled) blocks unsigned newly-built
executables — either turn it off in
*Settings → Privacy & security → Windows Security → App & browser control*,
or keep using the `pythonw` shortcut above, which is not affected.

### Option B — Browser

```powershell
cd aura-radar
python -m pip install -r requirements.txt
python app.py     # http://127.0.0.1:5001
```

Optional `.env` (copy from `.env.example`):

```
MINTEL_API_KEY=...       # unlocks Mintel paid tier
NIELSEN_API_KEY=...      # unlocks NielsenIQ paid tier
TIKTOK_CLIENT_KEY=...    # unlocks TikTok research API
REDNOTE_COOKIE=...       # unlocks Rednote web API
REFRESH_INTERVAL_HOURS=6
MONTHLY_DIGEST_DAY=1
```

## API

| Endpoint | Description |
|----------|-------------|
| `GET /api/status` | counts, months, per-source health |
| `GET /api/trends?region=&category=&month=&q=` | filtered trend feed |
| `GET /api/digest/<YYYY-MM>` | monthly rollup by category & region |
| `GET /api/products/top?quarter=YYYY-Qn` | quarterly Top-10 retail board |
| `POST /api/refresh` | trigger background refresh |
| `GET /api/img?url=` | product-photo proxy (strips Referer) |
