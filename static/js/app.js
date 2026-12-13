/* Aura Radar — dashboard logic */
"use strict";

const CAT_COLORS = {
  skincare: "#BD5678", suncare: "#D97B48", lips: "#A8496B", eyes: "#C96D8C",
  face: "#8F3D5E", hair: "#B25374", fragrance: "#9B4A68", body: "#C26A88",
  nails: "#7A3A54", "beauty-tech": "#6E4E5E",
};
const CAT_EMOJI = {
  skincare: "🧴", suncare: "☀️", lips: "💄", eyes: "👁", face: "🌺",
  hair: "💇", fragrance: "🌸", body: "🛁", nails: "💅", "beauty-tech": "⚡",
};
const T = (key, fallback, params) => (window.AuraI18n ? window.AuraI18n.t(key, fallback, params) : (fallback || key));
const REGION_LABELS = { USA: "United States", EU: "Europe", APAC: "Asia-Pacific", GLOBAL: "Global" };
const regionLabel = (r) => (window.AuraI18n ? window.AuraI18n.region(r, REGION_LABELS[r] || r) : (REGION_LABELS[r] || r));
const wsCatLabel = () => (window.AuraI18n ? window.AuraI18n.cat(state.category, workspaceLabel) : workspaceLabel);

function fuzzyMatch(haystack, query) {
  const q = String(query || "").trim().toLowerCase();
  if (!q) return true;
  const hay = String(haystack || "").toLowerCase();
  const tokens = q.split(/\s+/).filter(Boolean);
  return tokens.every((tok) => {
    if (hay.includes(tok)) return true;
    let hi = 0;
    for (let ti = 0; ti < tok.length; ti++) {
      hi = hay.indexOf(tok[ti], hi);
      if (hi === -1) return false;
      hi += 1;
    }
    return true;
  });
}

const urlParams = new URLSearchParams(window.location.search);
const state = {
  month: urlParams.get("month") || "ALL",
  region: urlParams.get("region") || "ALL",
  category: document.body.dataset.workspaceCategory,
  q: (urlParams.get("q") || "").trim(),
  signalType: urlParams.get("signal_type") || "all",
  trendsLimit: 24,
  productsLimit: 24,
};
const workspaceLabel = document.body.dataset.workspaceLabel;
let CATEGORIES = {};
let digestCache = {};
let evidenceLastUpdated = null;
let selectedRetailer = "ALL";
let lastQuarterlyData = null;
let lastTrendsList = null;
let lastTrendsMeta = { count: 0, editorial: null, catalog: null };
let activeSku = (urlParams.get("sku") || "").trim();
const evidenceItems = new Map();
const productItems = new Map();

function skuSlug(p) {
  return `${p.brand || ""}-${p.name || ""}`
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");
}

function syncUrlParam(updates) {
  const url = new URL(window.location.href);
  for (const [k, v] of Object.entries(updates)) {
    if (!v || v === "ALL") url.searchParams.delete(k);
    else url.searchParams.set(k, v);
  }
  history.replaceState(null, "", url.toString());
}
const SAVED_KEY = "aura-radar-saved-v1";
let savedState;
try {
  savedState = JSON.parse(localStorage.getItem(SAVED_KEY) || '{"favorites":[],"history":[]}');
} catch {
  savedState = { favorites: [], history: [] };
}
if (!Array.isArray(savedState.favorites)) savedState.favorites = [];
if (!Array.isArray(savedState.history)) savedState.history = [];

function persistSaved() {
  try {
    localStorage.setItem(SAVED_KEY, JSON.stringify(savedState));
    $("savedCount").textContent = String(savedState.favorites.length);
  } catch {
    $("savedCount").textContent = "!";
  }
}

function rememberTrend(trend, collection = "history") {
  const items = savedState[collection];
  savedState[collection] = [trend, ...items.filter((item) => item.id !== trend.id)].slice(0, 50);
  persistSaved();
}

const $ = (id) => document.getElementById(id);

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
function proxyImg(url) {
  return url ? `/api/img?url=${encodeURIComponent(url)}` : "";
}
function productImgUrl(img, imageBase = "/static/img/") {
  if (!img) return "";
  if (img.startsWith("http://") || img.startsWith("https://")) return proxyImg(img);
  return `${imageBase}${img}?v=8`;
}
function fmtDate(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  return isNaN(d) ? "" : d.toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
}
function handleImgFallback(img) {
  if (!img || img.dataset.fallbackDone) return;
  img.dataset.fallbackDone = "1";
  const label = img.dataset.brand || img.alt || "A";
  const box = img.parentElement;
  img.hidden = true;
  if (box && !box.querySelector(".q-photo-fallback")) {
    const fb = document.createElement("div");
    fb.className = "q-photo-fallback";
    fb.textContent = label.trim().slice(0, 2).toUpperCase();
    box.appendChild(fb);
  }
}
function catLabel(c) {
  const en = CATEGORIES[c] || c;
  return window.AuraI18n ? window.AuraI18n.cat(c, en) : en;
}

/* ------------------------------------------------ data loading ---------- */
async function loadStatus() {
  const response = await fetch("/api/status");
  if (!response.ok) throw new Error("Could not load source status.");
  const st = await response.json();
  evidenceLastUpdated = st.last_refresh;
  CATEGORIES = st.categories || {};
  const sel = $("monthSelect");
  if (sel) {
    const cur = state.month || sel.value;
    sel.innerHTML = `<option value="ALL">${esc(T("trends.all_months", "All months"))}</option>` +
      (st.months || []).map((m) => `<option value="${m}">${m}</option>`).join("");
    if ((st.months || []).includes(cur) || cur === "ALL") sel.value = cur;
    else if (st.months?.length) { sel.value = st.months[0]; state.month = st.months[0]; }
  }

  const qProds = st.stats?.quarter_products_count ?? 0;
  const qLabel = st.active_quarter || "Current";
  $("refreshMeta").innerHTML = st.last_refresh
    ? esc(T("refresh.meta", "{count} signals · {quarter} ({q_prods} SKUs) · updated {time}", {
      count: st.total_trends,
      quarter: qLabel,
      q_prods: qProds,
      time: new Date(st.last_refresh).toLocaleString(),
    }))
    : esc(T("refresh.first_harvest", "first harvest running…"));
  renderRefreshStatus(st.refresh);

  const legend = Object.entries(st.tier_colors || {})
    .map(([t, c]) => `<span><i style="background:${c}"></i>${t}</span>`).join("");
  if ($("tierLegend")) {
    $("tierLegend").innerHTML = legend +
      `<span><i style="background:#CC7E99"></i>${esc(T("trends.heat_legend", "heat = source weight + recency + keyword density"))}</span>`;
    $("sourcesNote").textContent = T("trends.sources_note",
      "Live sources: {sources} + curated research intelligence.",
      { sources: Object.keys(st.sources || {}).join(" · ") });
  }
  return st;
}

async function loadTrends() {
  const p = new URLSearchParams({
    region: state.region,
    category: state.category,
    q: state.q,
    signal_type: state.signalType,
    limit: "500",
  });
  if (state.month !== "ALL") p.set("month", state.month);
  const response = await fetch(`/api/trends?${p}`);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Could not load trends.");
  lastTrendsMeta = {
    count: data.count ?? (data.trends || []).length,
    editorial: data.editorial_count ?? null,
    catalog: data.catalog_count ?? null,
  };
  return data.trends;
}

async function loadDigest() {
  if (state.month === "ALL") {
    const st = await (await fetch("/api/status")).json();
    const m = (st.months || [])[0];
    if (!m) return null;
    return fetchDigest(m);
  }
  return fetchDigest(state.month);
}

async function fetchDigest(month) {
  if (digestCache[month]) return digestCache[month];
  const r = await fetch(`/api/digest/${month}?category=${encodeURIComponent(state.category)}`);
  if (r.status === 404) return null;
  if (!r.ok) throw new Error("Could not load the monthly brief.");
  const d = await r.json();
  digestCache[month] = d;
  return d;
}

/* ------------------------------------------------ rendering ------------- */
function renderBrief(digest) {
  if (!digest) {
    $("briefTitle").textContent = T("trends.brief_title", "{cat} Trends", { cat: wsCatLabel() });
    $("briefStats").replaceChildren();
    $("headlineList").replaceChildren();
    $("briefEmpty").hidden = false;
    return;
  }
  $("briefEmpty").hidden = true;
  $("briefEyebrow").textContent = T("trends.brief_eyebrow", "Monthly Brief · {month}", { month: digest.month });
  $("briefTitle").textContent = T("trends.brief_title", "{cat} Trends", { cat: wsCatLabel() });
  $("briefStats").innerHTML = `
    <div class="stat"><div class="n">${digest.total_signals}</div><div class="l">${esc(T("trends.stat_signals", "Trend signals"))}</div></div>
    <div class="stat"><div class="n">${digest.total_sources.length}</div><div class="l">${esc(T("trends.stat_sources", "Sources"))}</div></div>
    <div class="stat"><div class="n">${Object.keys(digest.categories).length}</div><div class="l">${esc(T("trends.stat_cats", "Categories"))}</div></div>
    <div class="stat"><div class="n">${digest.top_category ? catLabel(digest.top_category) : "—"}</div><div class="l">${esc(T("trends.stat_hottest", "Hottest category"))}</div></div>`;

  $("headlineList").innerHTML = digest.headline_trends.filter((t) => t.product_image).map((t, i) => `
    <a class="headline-item" href="${esc(t.url)}" target="_blank" rel="noopener noreferrer">
      <div class="h-rank">${String(i + 1).padStart(2, "0")}</div>
      <img class="h-thumb" src="${proxyImg(t.product_image)}" alt="" onerror="this.replaceWith(Object.assign(document.createElement('div'),{className:'h-thumb ph ph-broken',textContent:'img unavailable'}))">
      <div class="h-body">
        <div class="h-title">${esc(t.title)}</div>
        <div class="h-sub">${esc(t.source)} · ${esc(catLabel(t.categories[0]))} · ${esc((t.regions || []).map(r => regionLabel(r)).join(" / "))}</div>
      </div>
      <div class="h-heat"><div class="v">${t.heat}</div><div class="bar"><i style="width:${t.heat}%"></i></div></div>
    </a>`).join("");
}

function renderRegions(digest) {
  const grid = $("regionGrid");
  if (!digest) { grid.innerHTML = ""; return; }
  const order = ["USA", "EU", "APAC", "GLOBAL"];
  const blocks = order.filter((r) => digest.regions[r]);
  grid.innerHTML = blocks.map((r) => {
    const b = digest.regions[r];
    const tops = (b.top_trends || []).slice(0, 2).map((t) =>
      `<div class="r-top">
         <a href="${esc(t.url)}" target="_blank" rel="noopener noreferrer">${esc(t.title)}</a>
         <span class="src">${esc(t.source)} · heat ${t.heat}</span>
       </div>`).join("");
    const kws = (b.keywords || []).slice(0, 4).map((k) => `<span class="kw">${esc(k)}</span>`).join("");
    return `<div class="region-card" data-region="${r}" style="cursor:pointer">
      <h3>${esc(regionLabel(r))}</h3>
      <div class="r-count">${esc(T("trends.region_count", "{count} trend signals · {sources} sources", { count: b.count, sources: b.sources.length }))}</div>
      ${tops}<div class="kw-row">${kws}</div>
    </div>`;
  }).join("");
  grid.querySelectorAll(".region-card").forEach((el) =>
    el.addEventListener("click", () => setRegion(el.dataset.region)));
}


function renderTrends(trends) {
  lastTrendsList = trends;
  const grid = $("trendGrid");
  const empty = $("emptyState");
  const moreWrap = $("trendsMoreWrap");
  const moreBtn = $("trendsMoreBtn");
  document.querySelectorAll("#trendTypeTabs button").forEach((b) => {
    const type = b.dataset.signalType;
    b.classList.toggle("active", type === state.signalType);
    if (lastTrendsMeta.editorial !== null && lastTrendsMeta.catalog !== null) {
      const base = T(`trends.type_${type}`, type === "all" ? "All Signals" : type === "editorial" ? "Editorial & Press" : "Retail & Shelf SKUs");
      const cnt = type === "all" ? (lastTrendsMeta.editorial + lastTrendsMeta.catalog) : type === "editorial" ? lastTrendsMeta.editorial : lastTrendsMeta.catalog;
      b.innerHTML = `${esc(base)} <em>${cnt}</em>`;
    }
  });
  if (!trends.length) {
    grid.innerHTML = "";
    empty.hidden = false;
    if (moreWrap) moreWrap.hidden = true;
    return;
  }
  empty.hidden = true;
  // Catalog quality gate: every card must show a real product photo.
  const visible = trends.filter((t) => (t.evidence || {}).product_image);
  if (!visible.length) {
    grid.innerHTML = "";
    empty.hidden = false;
    if (moreWrap) moreWrap.hidden = true;
    return;
  }
  empty.hidden = true;
  const shown = visible.slice(0, state.trendsLimit);
  if (moreWrap && moreBtn) {
    moreWrap.hidden = visible.length <= shown.length;
    if (!moreWrap.hidden) {
      moreBtn.textContent = T("trends.load_more", "Show more trends · {shown} / {total}", {
        shown: shown.length,
        total: visible.length,
      });
    }
  }
  grid.innerHTML = shown.map((t) => {
    const ev = t.evidence || {};
    evidenceItems.set(String(t.id), t);
    const cats = t.categories.map((c) =>
      `<span class="tag cat" style="background:${(CAT_COLORS[c] || "#BD5678")}1F;color:${CAT_COLORS[c] || "#BD5678"}">${esc(catLabel(c))}</span>`).join("");
    const regs = t.regions.map((r) =>
      `<span class="tag reg">${esc(regionLabel(r))}</span>`).join("");
    const photo = `<img src="${proxyImg(ev.product_image)}" alt="${esc(ev.product || "")}" loading="lazy"
             onerror="this.parentElement.classList.add('t-photo-broken');this.replaceWith(Object.assign(document.createElement('div'),{className:'ph ph-broken',textContent:'Image unavailable'}))">`
      || `<div class="ph ph-broken">Image unavailable</div>`;
    const evidence = ev.quote || ev.product ? `
      <div class="t-evidence">
        <div class="q">“</div>
        <div>
          <blockquote>${esc(ev.quote)}</blockquote>
          ${ev.product ? `<span class="prod">📦 ${esc(ev.product)}</span>` : ""}
        </div>
      </div>` : "";
    return `
    <article class="trend-card">
      <div class="t-photo" data-evidence-trend="${esc(t.id)}" title="Click to preview evidence">${photo}<span class="t-heat">🔥 ${t.heat}</span></div>
      <div class="t-body">
        <div class="t-meta">
          <span class="badge ${esc(t.tier)}">${esc(t.tier)}</span>
          <span class="src">${esc(t.source)}</span>
          <span class="date">${fmtDate(t.published)}</span>
        </div>
        <div class="t-title"><a data-history-trend="${esc(t.id)}" href="${esc(t.url)}" target="_blank" rel="noopener noreferrer">${esc(t.title)}</a></div>
        <div class="t-summary">${esc(t.summary)}</div>
        ${evidence}
        <div class="t-tags">${cats}${regs}</div>
        <div class="t-evidence-actions">
          <a class="t-link" href="${esc(t.url)}" target="_blank" rel="noopener noreferrer">${esc(T("trends.view_source", "View source ↗"))}</a>
          <button class="evidence-button" type="button" data-evidence-trend="${esc(t.id)}">${esc(T("trends.view_evidence", "View Evidence"))}</button>
          <button class="favorite-toggle" type="button" data-favorite-trend="${esc(t.id)}"
            aria-pressed="${savedState.favorites.some((item) => item.id === t.id)}">
            ${esc(savedState.favorites.some((item) => item.id === t.id) ? T("trends.saved", "Saved") : T("trends.save", "Save"))}
          </button>
        </div>
      </div>
    </article>`;
  }).join("");
}

/* ------------------------------------------ quarterly retail board ------ */
function stars(rating) {
  const full = Math.round(rating);
  return `<i>${"★".repeat(full)}${"☆".repeat(5 - full)}</i>`;
}
function compactNum(n) {
  if (n >= 1000000) return (n / 1000000).toFixed(1).replace(/\.0$/, "") + "M";
  if (n >= 1000) return (n / 1000).toFixed(n >= 10000 ? 0 : 1).replace(/\.0$/, "") + "k";
  return String(n);
}

function renderProductDetail(product, data) {
  const panel = $("productDetailView");
  if (!panel) return;
  if (!product) {
    panel.hidden = true;
    panel.replaceChildren();
    return;
  }
  const q = product.quarter || data.quarter;
  const prodId = `prod-${q}-${product.brand}-${product.name}`.toLowerCase().replace(/[^a-z0-9]+/g, "-");
  const isSaved = savedState.favorites.some((item) => item.id === prodId);
  const mom = product.momentum >= 0 ? `▲ ${product.momentum}% QoQ` : `▼ ${Math.abs(product.momentum)}% QoQ`;
  const ratingPct = Math.round((product.rating / 5) * 100);
  const idxPct = Math.min(product.index, 100);
  const hl = (product.highlights || []).map((h) => `<span>${esc(h)}</span>`).join("");
  const rets = (product.retailer_links || []).map((r) =>
    `<a class="q-ret" href="${esc(r.url)}" target="_blank" rel="noopener noreferrer">${esc(r.label)} ↗</a>`).join("");

  panel.hidden = false;
  panel.innerHTML = `
    <div class="detail-back-row">
      <button type="button" class="workspace-back" data-close-sku="1">${esc(T("detail.back", "← Back to all retail products"))}</button>
      <span class="crumb-meta">${esc(T("detail.rank_in", "#{rank} in {quarter} · {market}", { rank: product.rank, quarter: q, market: product.market }))}</span>
    </div>
    <div class="detail-hero-grid">
      <div class="detail-packshot">
        <img src="${esc(productImgUrl(product.image, data.image_base || "/static/img/"))}" alt="${esc(product.brand + " " + product.name)}" data-brand="${esc(product.brand)}" onerror="handleImgFallback(this)">
        <span class="detail-rank-pill">#${product.rank}</span>
        <span class="detail-mom-pill">${mom}</span>
      </div>
      <div class="detail-info">
        <p class="eyebrow">${esc(T("detail.snapshot", "{cat} · {quarter} Retail Snapshot", { cat: catLabel(product.category), quarter: q }))}</p>
        <div class="q-brand-row">
          <span class="q-brand-tag">${esc(T("retail.brand", "Brand"))}</span>
          <h3 class="detail-brand">${esc(product.brand || T("retail.brand_unknown", "Unknown Brand"))}</h3>
        </div>
        <p class="detail-name">${esc(product.name)}</p>
        <p class="detail-credit">${esc(T("retail.packshot", "Visual:"))} ${esc(product.image_source || "studio packshot")}${product.metrics_estimated ? `<span class="q-est-badge">${esc(T("retail.est_badge", "Estimated retail metrics"))}</span>` : ""}</p>

        <div class="detail-kpi-grid">
          <div class="detail-kpi"><span>${esc(T("detail.price", "Price"))}</span><strong>${esc(product.price)}</strong></div>
          <div class="detail-kpi"><span>${esc(T("detail.rating", "Rating"))}</span><strong>★ ${product.rating} / 5</strong></div>
          <div class="detail-kpi"><span>${esc(T("detail.reviews", "Reviews"))}</span><strong>${new Intl.NumberFormat().format(product.reviews)}</strong></div>
          <div class="detail-kpi"><span>${esc(T("detail.sales_index", "Sales Index"))}</span><strong>${product.index} / 100</strong></div>
          <div class="detail-kpi"><span>${esc(T("detail.qoq", "QoQ Growth"))}</span><strong>${mom}</strong></div>
          <div class="detail-kpi"><span>${esc(T("detail.live_score", "Live Score"))}</span><strong>${product.live_score ?? product.index}</strong></div>
        </div>

        <div class="q-bars detail-bars">
          <div class="q-bar-row"><span class="bl">${esc(T("detail.sales_index", "Sales index"))}</span><span class="bt"><i style="width:${idxPct}%"></i></span>${product.index}</div>
          <div class="q-bar-row"><span class="bl">${esc(T("detail.satisfaction", "Satisfaction"))}</span><span class="bt"><i style="width:${ratingPct}%"></i></span>${ratingPct}%</div>
        </div>

        <div class="detail-block">
          <span class="detail-subhead">${esc(T("detail.highlights", "Product Brief & Key Highlights"))}</span>
          <div class="q-hl">${hl}</div>
        </div>

        ${(() => {
          const intel = product.intel;
          if (!intel) return "";
          const isZh = (window.AuraI18n?.getLang() === "zh");
          const tier = isZh ? intel.price_tier_zh : intel.price_tier_en;
          const painsHtml = (intel.matched_pains || []).map((mp) => `
            <li>
              <strong>${esc(isZh ? mp.label_zh : mp.label_en)}</strong>
              <small>${esc(isZh ? mp.reason_zh : mp.reason_en)}</small>
            </li>`).join("");
          const persHtml = (intel.target_personas || []).map((tp) => `
            <li>
              <strong>${esc(isZh ? tp.label_zh : tp.label_en)} <span class="sku-fit-pill">${esc(T("detail.fit_score", "Fit {fit}/5", { fit: tp.fit }))}</span></strong>
              <small>${esc(isZh ? tp.focus_zh : tp.focus_en)}</small>
            </li>`).join("");
          const gap = isZh ? intel.gap_zh : intel.gap_en;
          return `
          <div class="detail-block sku-intel-panel">
            <div class="sku-intel-head">
              <span class="detail-subhead">${esc(T("detail.intel_heading", "Matched Pain Points & Target Audience"))}</span>
              <span class="sku-tier-pill">${esc(tier)}</span>
            </div>
            <div class="sku-intel-grid">
              <div class="sku-intel-card">
                <em>${esc(T("detail.solved_pains", "Solved Pain Points"))}</em>
                <ul>${painsHtml}</ul>
              </div>
              <div class="sku-intel-card">
                <em>${esc(T("detail.target_personas", "Target Buyer Cohorts"))}</em>
                <ul>${persHtml}</ul>
              </div>
            </div>
            <p class="sku-gap-note"><strong>${esc(T("detail.positioning_gap", "Positioning Angle"))}:</strong> ${esc(gap)}</p>
          </div>`;
        })()}

        ${product.review ? `
        <div class="q-quote detail-quote">
          <div class="qm">“</div>
          <div><p>${esc(product.review)}<span class="qs">— ${esc(product.review_source || "Verified consumer review")}</span></p></div>
        </div>` : ""}

        <div class="detail-block">
          <span class="detail-subhead">${esc(T("detail.retailers", "Check Retail Listings (Opens in New Tab)"))}</span>
          <div class="q-ret-row">${rets}</div>
        </div>

        <div class="detail-actions">
          <button class="favorite-toggle" type="button" data-favorite-product="${esc(prodId)}" aria-pressed="${isSaved}">
            ${esc(isSaved ? T("trends.saved", "Saved") : T("retail.save_product", "Save Product"))}
          </button>
          <a class="nav-pill-link is-primary" href="/competitive-tool?category=${encodeURIComponent(state.category)}&sku=${encodeURIComponent(skuSlug(product))}&q=${encodeURIComponent(product.brand + " " + product.name)}" target="_blank" rel="noopener noreferrer">${esc(T("detail.compare_map", "Compare in Competitive Map →"))}</a>
        </div>
      </div>
    </div>`;
}

function renderQuarterly(data) {
  lastQuarterlyData = data;
  const q = data.quarter;
  const allProducts = data.products || [];
  const counts = {};
  for (const p of allProducts) {
    for (const r of (p.retailer_links || [])) {
      counts[r.label] = (counts[r.label] || 0) + 1;
    }
  }
  if (selectedRetailer !== "ALL" && !counts[selectedRetailer]) {
    selectedRetailer = "ALL";
  }

  const prodQuery = ($("productSearchInput")?.value ?? state.q ?? "").trim();
  const visibleProducts = allProducts.filter((p) => {
    const retOk = selectedRetailer === "ALL" || (p.retailer_links || []).some((r) => r.label === selectedRetailer);
    if (!retOk) return false;
    if (!prodQuery) return true;
    const hay = `${p.brand || ""} ${p.name || ""} ${(p.highlights || []).join(" ")} ${p.review || ""}`;
    return fuzzyMatch(hay, prodQuery);
  });

  $("qSub").textContent = T("retail.sub", "{period} · {visible} of {total} products shown", {
    period: data.period, visible: visibleProducts.length, total: allProducts.length,
  });
  $("qEmpty").hidden = visibleProducts.length > 0;

  const retailerButtons = [
    `<button type="button" class="rl rl-btn${selectedRetailer === "ALL" ? " is-active" : ""}" data-retailer="ALL">${esc(T("retail.all_retailers", "All Retailers"))} <em>${allProducts.length}</em></button>`,
    ...(data.all_retailers || []).map((r) => {
      const cnt = counts[r.label] || 0;
      const active = selectedRetailer === r.label ? " is-active" : "";
      const disabled = cnt === 0 ? " disabled" : "";
      return `<button type="button" class="rl rl-btn ${r.region === "CN" ? "cn" : ""}${active}" data-retailer="${esc(r.label)}" title="${esc(r.region)}"${disabled}>${esc(r.label)} <em>${cnt}</em></button>`;
    }),
  ];
  $("qRetailers").innerHTML = retailerButtons.join("");

  $("qMeta").innerHTML =
    `${esc(T("retail.avg_rating", "Avg rating"))} <strong>${data.avg_rating ?? "—"}</strong><br>` +
    `${compactNum(data.total_reviews)} ${esc(T("retail.reviews_analysed", "reviews analysed"))}<br>` +
    `${esc(T("retail.updated", "Updated"))} ${data.updated_at ? new Date(data.updated_at).toLocaleString() : "—"}`;

  let matchedProduct = null;
  if (activeSku) {
    matchedProduct = visibleProducts.find((p) => skuSlug(p) === activeSku) || null;
  }
  const pagedProducts = visibleProducts.slice(0, state.productsLimit);
  const prodMoreWrap = $("productsMoreWrap");
  const prodMoreBtn = $("productsMoreBtn");
  if (prodMoreWrap && prodMoreBtn) {
    prodMoreWrap.hidden = visibleProducts.length <= pagedProducts.length;
    if (!prodMoreWrap.hidden) {
      prodMoreBtn.textContent = T("retail.load_more", "Show more products · {shown} / {total}", {
        shown: pagedProducts.length,
        total: visibleProducts.length,
      });
    }
  }
  $("qGrid").innerHTML = pagedProducts.map((p) => {
    const slug = skuSlug(p);
    if (activeSku && slug === activeSku) matchedProduct = p;
    const prodId = `prod-${q}-${p.brand}-${p.name}`.toLowerCase().replace(/[^a-z0-9]+/g, "-");
    productItems.set(prodId, {
      id: prodId,
      title: `${p.brand} — ${p.name}`,
      source: `${p.market} · ${p.price} · ${p.rating}★`,
      published: data.updated_at,
      url: `/research/products?category=${encodeURIComponent(state.category)}&quarter=${encodeURIComponent(q)}&sku=${encodeURIComponent(slug)}`,
    });
    const isSaved = savedState.favorites.some((item) => item.id === prodId);
    const rets = p.retailer_links.map((r) =>
      `<a class="q-ret" href="${esc(r.url)}" target="_blank" rel="noopener noreferrer">${esc(r.label)} ↗</a>`).join("");
    const hl = (p.highlights || []).slice(0, 4).map((h) => `<span>${esc(h)}</span>`).join("");
    const mom = p.momentum >= 0 ? `▲ ${p.momentum}%` : `▼ ${Math.abs(p.momentum)}%`;
    const ratingPct = Math.round((p.rating / 5) * 100);
    const idxPct = Math.min(p.index, 100);
    return `
    <article class="q-card${activeSku === slug ? " is-highlighted" : ""}">
      <div class="q-photo" data-open-sku="${esc(slug)}" role="button" tabindex="0" title="View full product details">
        <img src="${esc(productImgUrl(p.image, data.image_base || "/static/img/"))}" alt="${esc(p.brand + " " + p.name)}"
             data-brand="${esc(p.brand)}" loading="lazy" onerror="handleImgFallback(this)">
        <div class="q-rank">${p.rank}</div>
        <div class="q-mom">${mom} QoQ</div>
        <div class="q-market">${esc(p.market)}</div>
      </div>
      <div class="q-body">
        <div class="q-body-top">
          <div class="q-title-click" data-open-sku="${esc(slug)}" role="button" tabindex="0">
            <div class="q-brand-row">
              <span class="q-brand-tag">${esc(T("retail.brand", "Brand"))}</span>
              <div class="q-brand">${esc(p.brand || T("retail.brand_unknown", "Unknown Brand"))}</div>
            </div>
            <div class="q-name">${esc(p.name)}</div>
          </div>
          <div class="q-card-btns">
            <a class="q-map-link" href="/competitive-tool?category=${encodeURIComponent(state.category)}&sku=${encodeURIComponent(slug)}&q=${encodeURIComponent(p.brand + " " + p.name)}" target="_blank" rel="noopener noreferrer">${esc(T("retail.comp_btn", "Map ↗"))}</a>
            <button class="favorite-toggle q-save-btn" type="button" data-favorite-product="${esc(prodId)}" aria-pressed="${isSaved}">
              ${esc(isSaved ? T("trends.saved", "Saved") : T("trends.save", "Save"))}
            </button>
          </div>
        </div>
        <div class="q-credit">${esc(T("retail.packshot", "Packshot:"))} ${esc(p.image_source || "official brand site")}${p.metrics_estimated ? `<span class="q-est-badge">${esc(T("retail.est_short", "Est."))}</span>` : ""}</div>
        <div class="q-stats">
          <span class="q-stars">${stars(p.rating)} ${p.rating}</span>
          <span class="q-reviews">${compactNum(p.reviews)} ${esc(T("retail.reviews", "reviews"))}</span>
          <span class="q-price">${esc(p.price)}</span>
        </div>
        <div class="q-bars">
          <div class="q-bar-row"><span class="bl">${esc(T("retail.sales_index", "Sales index"))}</span>
            <span class="bt"><i style="width:${idxPct}%"></i></span>${p.index}</div>
          <div class="q-bar-row"><span class="bl">${esc(T("retail.rating", "Rating"))}</span>
            <span class="bt"><i style="width:${ratingPct}%"></i></span>${ratingPct}%</div>
        </div>
        <div class="q-ret-row">${rets}</div>
        <div class="q-hl">${hl}</div>
        <div class="q-quote">
          <div class="qm">“</div>
          <div><p>${esc(p.review)}<span class="qs">— ${esc(p.review_source)}</span></p></div>
        </div>
      </div>
    </article>`;
  }).join("");

  if (!matchedProduct && activeSku) {
    matchedProduct = allProducts.find((p) => skuSlug(p) === activeSku) || null;
  }
  renderProductDetail(matchedProduct, data);
}

async function loadQuarterly(quarter) {
  const targetQuarter = quarter || urlParams.get("quarter") || "";
  const params = new URLSearchParams({ category: state.category });
  if (targetQuarter) params.set("quarter", targetQuarter);
  const response = await fetch(`/api/products/top?${params}`);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Could not load retail products.");
  selectedRetailer = "ALL";
  const sel = $("qSelect");
  if (!sel.dataset.filled) {
    sel.innerHTML = (data.quarters || []).map((q) =>
      `<option value="${q}"${q === data.quarter ? " selected" : ""}>${q}</option>`).join("");
    sel.dataset.filled = "1";
  }
  sel.value = data.quarter;
  renderQuarterly(data);
}

/* ------------------------------------------------ overview spotlight ---- */
let spotlightMode = "product";
let spotlightData = { products: [], trends: [], imageBase: "/static/img/", quarter: "" };
let spotlightSelectedProductIdx = 0;

function renderSpotlightCard() {
  const stage = $("spotlightStage");
  if (!stage) return;
  const titleEl = $("spotlightTitle");
  const subEl = $("spotlightSub");
  const linkEl = $("spotlightLink");
  const metaEl = $("spotlightMeta");

  document.querySelectorAll("[data-spotlight-tab]").forEach((btn) =>
    btn.setAttribute("aria-selected", String(btn.dataset.spotlightTab === spotlightMode)));

  if (spotlightMode === "product") {
    const p = spotlightData.products[spotlightSelectedProductIdx];
    if (p) {
      titleEl.textContent = p.brand;
      subEl.textContent = T("hero.spot_sku_sub", "#{rank} Retail Leader · {quarter}", {
        rank: p.rank, quarter: p.quarter || spotlightData.quarter,
      });
      linkEl.href = `/research/products?category=${encodeURIComponent(state.category)}`;
      const mom = p.momentum >= 0 ? `▲ ${p.momentum}% QoQ` : `▼ ${Math.abs(p.momentum)}% QoQ`;
      stage.innerHTML = `
        <div class="spotlight-sku">
          <div class="spotlight-sku-img">
            <img src="${esc(productImgUrl(p.image, spotlightData.imageBase || "/static/img/"))}" alt="${esc(p.brand + " " + p.name)}" onerror="this.hidden=true">
          </div>
          <div class="spotlight-sku-info">
            <strong>${esc(p.name)}</strong>
            <div class="spotlight-sku-stats">
              <span>${esc(p.price)}</span>
              <span>★ ${p.rating}</span>
              <span class="mom">${mom}</span>
            </div>
            <p class="hero-glass-copy">${esc((p.highlights || []).slice(0, 3).join(" · ") || p.review || "")}</p>
          </div>
        </div>`;
      metaEl.textContent = T("hero.spot_meta", "{reviews} reviews · {market}", {
        reviews: compactNum(p.reviews), market: p.market,
      });
      return;
    }
  }

  const t = spotlightData.trends[0];
  if (t) {
    titleEl.textContent = t.source || wsCatLabel();
    subEl.textContent = T("hero.spot_sig_sub", "Heat {heat} · {date}", {
      heat: t.heat, date: fmtDate(t.published) || "Live signal",
    });
    linkEl.href = `/research/trends?category=${encodeURIComponent(state.category)}`;
    const quote = (t.evidence && t.evidence.quote) || t.summary || t.title;
    stage.innerHTML = `
      <div class="spotlight-signal">
        <strong>${esc(t.title)}</strong>
        <p class="hero-glass-copy">${esc(quote)}</p>
      </div>`;
    metaEl.textContent = `${(t.regions || []).map(r => regionLabel(r)).join(" / ") || regionLabel("GLOBAL")} · ${(t.keywords || []).slice(0, 3).join(", ")}`;
    return;
  }

  titleEl.textContent = wsCatLabel();
  subEl.textContent = T("hero.subtitle", "Live Intelligence Workspace");
  linkEl.href = `/research/trends?category=${encodeURIComponent(state.category)}`;
  stage.innerHTML = `<p class="hero-glass-copy">${esc(T("hero.default_spot", "Select a research module below or search signals above to explore {cat}.", { cat: wsCatLabel() }))}</p>`;
}

async function loadHeroSpotlight() {
  if (!$("heroSpotlight")) return;
  const [trendsData, boardData] = await Promise.all([
    fetch(`/api/trends?category=${encodeURIComponent(state.category)}&limit=500`).then((r) => r.ok ? r.json() : { trends: [] }).catch(() => ({ trends: [] })),
    fetch(`/api/products/top?category=${encodeURIComponent(state.category)}`).then((r) => r.ok ? r.json() : { products: [] }).catch(() => ({ products: [] })),
  ]);
  const trends = (trendsData.trends || []).filter((t) => (t.evidence || {}).product_image);
  const products = boardData.products || [];
  spotlightData = { products, trends, imageBase: boardData.image_base || "/static/img/", quarter: boardData.quarter || "" };
  spotlightMode = products.length ? "product" : "signal";
  spotlightSelectedProductIdx = 0;

  if ($("heroSignalCount")) $("heroSignalCount").textContent = String(trends.length);
  if ($("heroProductCount")) $("heroProductCount").textContent = String(products.length);
  if ($("heroQuarterLabel")) $("heroQuarterLabel").textContent = boardData.quarter || "Latest";

  const shelf = $("heroProducts");
  if (shelf) {
    if (products.length) {
      shelf.innerHTML = products.slice(0, 3).map((p, idx) => {
        const slug = skuSlug(p);
        const detailHref = `/research/products?category=${encodeURIComponent(state.category)}&quarter=${encodeURIComponent(boardData.quarter || "")}&sku=${encodeURIComponent(slug)}`;
        return `
        <a class="hero-prod-card${idx === 0 ? " is-selected" : ""}" href="${detailHref}" target="_blank" rel="noopener noreferrer" data-hero-sku="${idx}">
          <span class="hero-prod-rank">#${p.rank}</span>
          <div class="hero-prod-thumb"><img src="${esc(productImgUrl(p.image, boardData.image_base || "/static/img/"))}" alt="${esc(p.brand + " " + p.name)}" onerror="this.hidden=true"></div>
          <div class="hero-prod-meta">
            <div class="hero-prod-brand-line">
              <span class="q-brand-tag is-compact">${esc(T("retail.brand", "Brand"))}</span>
              <strong>${esc(p.brand || T("retail.brand_unknown", "Unknown Brand"))}</strong>
            </div>
            <small>${esc(p.name)}</small>
            <span>${esc(p.price)} · ★${p.rating}</span>
          </div>
        </a>`;
      }).join("");
    } else {
      shelf.innerHTML = trends.slice(0, 3).map((t) => `
        <a class="hero-prod-card" href="/research/trends?category=${encodeURIComponent(state.category)}" target="_blank" rel="noopener noreferrer">
          <span class="hero-prod-rank">${t.heat}</span>
          <div class="hero-prod-thumb"><img src="${proxyImg(t.evidence.product_image)}" alt=""></div>
          <div class="hero-prod-meta">
            <strong>${esc(t.source)}</strong>
            <small>${esc(t.title)}</small>
            <span>Heat ${t.heat} · ${esc((t.regions || [])[0] || "Global")}</span>
          </div>
        </a>`).join("") || `<p class="hero-empty-note">No live items for ${esc(workspaceLabel)} yet.</p>`;
    }
  }

  const kwBox = $("heroKeywords");
  if (kwBox) {
    const freq = new Map();
    for (const t of trends) {
      for (const kw of (t.keywords || [])) {
        const clean = String(kw).trim();
        if (clean) freq.set(clean, (freq.get(clean) || 0) + 1);
      }
    }
    const topKws = [...freq.entries()].sort((a, b) => b[1] - a[1]).slice(0, 6).map(([k]) => k);
    kwBox.innerHTML = topKws.map((kw) =>
      `<a class="hero-kw-chip" href="/research/trends?category=${encodeURIComponent(state.category)}&q=${encodeURIComponent(kw)}" target="_blank" rel="noopener noreferrer"># ${esc(kw)}</a>`).join("");
  }

  renderSpotlightCard();
}

/* ------------------------------------------------ filters --------------- */
function setRegion(r) {
  state.region = r;
  syncUrlParam({ region: r });
  document.querySelectorAll("#regionTabs button").forEach((b) =>
    b.classList.toggle("active", b.dataset.region === r));
  refreshViews(false).catch(showLoadError);
}
async function refreshViews(reloadStatus = true) {
  if (reloadStatus) await loadStatus();
  if (!$("trendGrid")) return;
  const [digest, trends] = await Promise.all([loadDigest(), loadTrends()]);
  renderBrief(digest);
  renderRegions(digest);
  renderTrends(trends);
}

async function loadPage() {
  if ($("qSelect")) {
    await Promise.all([loadStatus(), loadQuarterly($("qSelect").value)]);
    return;
  }
  if ($("heroSpotlight")) {
    await Promise.all([loadStatus(), loadHeroSpotlight()]);
    return;
  }
  await refreshViews();
}

/* ------------------------------------------------ wiring ---------------- */
const evidenceDialog = $("evidenceDialog");
const evidenceBody = $("evidenceBody");

function evidenceField(parent, label, value) {
  const row = document.createElement("div");
  row.className = "evidence-field";
  const key = document.createElement("dt");
  key.textContent = label;
  const detail = document.createElement("dd");
  detail.textContent = value || "Not provided by the source.";
  row.append(key, detail);
  parent.append(row);
}

function evidenceLink(parent, label, url) {
  const row = document.createElement("div");
  row.className = "evidence-field";
  const key = document.createElement("dt");
  key.textContent = label;
  const detail = document.createElement("dd");
  if (url && /^https?:\/\//i.test(url)) {
    const link = document.createElement("a");
    link.href = url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = "Open source ↗";
    detail.append(link);
  } else {
    detail.textContent = "No source URL available.";
  }
  row.append(key, detail);
  parent.append(row);
}

function openTrendEvidence(trend) {
  $("evidenceTitle").textContent = trend.title || "Trend evidence";
  evidenceBody.replaceChildren();
  const list = document.createElement("dl");
  list.className = "evidence-fields";
  evidenceField(list, "Source", trend.source);
  evidenceField(list, "Published", trend.published || "Not provided by publisher");
  evidenceField(list, "Last updated", evidenceLastUpdated
    ? new Date(evidenceLastUpdated).toLocaleString() : "Not recorded");
  evidenceField(list, "Sample size", "Not included in this source record.");
  const methodology = trend.tier === "paid"
    ? "Market-data signal. Underlying panel size and collection method are not included in this record."
    : trend.tier === "curated"
      ? "Curated source content. Underlying research sample and methodology are not included in this record."
      : "Publisher article or editorial signal. Any underlying study sample and methodology are not included in this record.";
  evidenceField(list, "Methodology", methodology);
  evidenceLink(list, "Source URL", trend.url);
  evidenceBody.append(list);
  const ev = trend.evidence || {};
  if (ev.quote || trend.summary) {
    const section = document.createElement("section");
    section.className = "evidence-raw";
    const heading = document.createElement("h3");
    heading.textContent = "Source text";
    section.append(heading);
    const summary = document.createElement("p");
    summary.textContent = trend.summary || "";
    section.append(summary);
    if (ev.quote) {
      const quote = document.createElement("blockquote");
      quote.textContent = ev.quote;
      section.append(quote);
    }
    if (ev.product) {
      const product = document.createElement("p");
      product.textContent = `Related product: ${ev.product}`;
      section.append(product);
    }
    evidenceBody.append(section);
  }
  evidenceDialog.showModal();
}

document.querySelectorAll("[data-evidence-scope]").forEach((button) => {
  button.addEventListener("click", async () => {
    const previousFocus = button;
    $("evidenceTitle").textContent = "Loading evidence…";
    evidenceBody.replaceChildren();
    const loading = document.createElement("p");
    loading.textContent = "Loading source records…";
    evidenceBody.append(loading);
    evidenceDialog.showModal();
    try {
      const response = await fetch(`/api/evidence/${encodeURIComponent(button.dataset.evidenceScope)}`);
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.error || "Could not load evidence.");
      $("evidenceTitle").textContent = payload.title;
      evidenceBody.replaceChildren();
      const meta = document.createElement("dl");
      meta.className = "evidence-fields";
      evidenceField(meta, "Data updated", payload.updated_at || "Not provided");
      evidenceField(meta, "Last source refresh", payload.last_updated
        ? new Date(payload.last_updated).toLocaleString() : "Not recorded");
      evidenceField(meta, "Sample size", "Varies by report; see report publication. Values are not available in this dataset.");
      evidenceField(meta, "Methodology", payload.methodology);
      evidenceBody.append(meta);
      const heading = document.createElement("h3");
      heading.textContent = `Source records · ${payload.records.length}`;
      evidenceBody.append(heading);
      const list = document.createElement("ol");
      list.className = "evidence-records";
      for (const record of payload.records) {
        const item = document.createElement("li");
        const title = document.createElement("strong");
        title.textContent = record.name;
        item.append(title);
        const fields = document.createElement("dl");
        fields.className = "evidence-fields";
        evidenceField(fields, "Source type", record.type);
        evidenceField(fields, "Sample size", record.sample_size || "Not available in the dataset");
        evidenceField(fields, "Publication date", record.published_at || "Not verified");
        evidenceLink(fields, "Source URL", record.url);
        item.append(fields);
        list.append(item);
      }
      evidenceBody.append(list);
    } catch (error) {
      evidenceBody.replaceChildren();
      const message = document.createElement("p");
      message.textContent = `${error.message} `;
      const retry = document.createElement("button");
      retry.type = "button";
      retry.className = "evidence-button";
      retry.textContent = "Retry";
      retry.addEventListener("click", () => previousFocus.click());
      message.append(retry);
      evidenceBody.append(message);
    }
  });
});

document.addEventListener("click", (event) => {
  const button = event.target.closest("[data-evidence-trend]");
  if (button) {
    const trend = evidenceItems.get(button.dataset.evidenceTrend);
    if (trend) openTrendEvidence(trend);
  }
});
evidenceDialog.addEventListener("close", () => {
  const focused = document.activeElement;
  if (focused instanceof HTMLElement) focused.focus({ preventScroll: true });
});

document.querySelectorAll("[data-pain-dialog]").forEach((button) => {
  const dialog = document.getElementById(button.dataset.painDialog);
  button.addEventListener("click", () => dialog.showModal());
  dialog.addEventListener("close", () => button.focus({ preventScroll: true }));
});

$("regionTabs")?.addEventListener("click", (e) => {
  const b = e.target.closest("button[data-region]");
  if (b) setRegion(b.dataset.region);
});

function renderSavedItems(view = document.querySelector('[data-saved-tab][aria-selected="true"]')?.dataset.savedTab || "favorites") {
  const container = $("savedItems");
  const items = savedState[view] || [];
  container.replaceChildren();
  if (!items.length) {
    container.textContent = view === "favorites"
      ? T("dialog.no_fav", "No favorites saved in this browser.")
      : T("dialog.no_hist", "No viewed trends in this browser.");
    return;
  }
  for (const item of items) {
    const row = document.createElement("div");
    row.className = "saved-entry";
    const details = document.createElement("div");
    const link = document.createElement("a");
    link.href = item.url || "#";
    if (item.url) {
      link.target = "_blank";
      link.rel = "noopener noreferrer";
    }
    link.textContent = item.title || "Untitled trend";
    details.append(link);
    const meta = document.createElement("small");
    meta.textContent = [item.source, fmtDate(item.published)].filter(Boolean).join(" · ");
    details.append(meta);
    row.append(details);
    if (view === "favorites") {
      const remove = document.createElement("button");
      remove.className = "saved-remove";
      remove.type = "button";
      remove.textContent = T("dialog.remove", "Remove");
      remove.addEventListener("click", () => {
        savedState.favorites = savedState.favorites.filter((entry) => entry.id !== item.id);
        persistSaved();
        const cardButton = [...document.querySelectorAll("[data-favorite-trend]")].find((el) => el.dataset.favoriteTrend === item.id);
        if (cardButton) {
          cardButton.setAttribute("aria-pressed", "false");
          cardButton.textContent = T("trends.save", "Save");
        }
        renderSavedItems(view);
      });
      row.append(remove);
    }
    container.append(row);
  }
}

document.addEventListener("mouseover", (event) => {
  const skuCard = event.target.closest("[data-hero-sku]");
  if (skuCard) {
    spotlightSelectedProductIdx = Number(skuCard.dataset.heroSku) || 0;
    spotlightMode = "product";
    document.querySelectorAll("[data-hero-sku]").forEach((el) =>
      el.classList.toggle("is-selected", el === skuCard));
    renderSpotlightCard();
  }
});

document.addEventListener("click", (event) => {
  const openSku = event.target.closest("[data-open-sku]");
  if (openSku && lastQuarterlyData) {
    activeSku = openSku.dataset.openSku;
    syncUrlParam({ sku: activeSku });
    renderQuarterly(lastQuarterlyData);
    $("productDetailView")?.scrollIntoView({ behavior: "smooth", block: "nearest" });
    return;
  }
  if (event.target.closest("[data-close-sku]") && lastQuarterlyData) {
    activeSku = "";
    syncUrlParam({ sku: "" });
    renderQuarterly(lastQuarterlyData);
    return;
  }
  const spotTab = event.target.closest("[data-spotlight-tab]");
  if (spotTab) {
    spotlightMode = spotTab.dataset.spotlightTab;
    renderSpotlightCard();
    return;
  }
  const retailerBtn = event.target.closest("[data-retailer]");
  if (retailerBtn && lastQuarterlyData) {
    selectedRetailer = retailerBtn.dataset.retailer;
    state.productsLimit = 24;
    renderQuarterly(lastQuarterlyData);
    return;
  }
  const typeBtn = event.target.closest("#trendTypeTabs button[data-signal-type]");
  if (typeBtn) {
    state.signalType = typeBtn.dataset.signalType;
    state.trendsLimit = 24;
    syncUrlParam({ signal_type: state.signalType === "all" ? "" : state.signalType });
    refreshViews(false).catch(showLoadError);
    return;
  }
  if (event.target.closest("#trendsMoreBtn") && lastTrendsList) {
    state.trendsLimit += 24;
    renderTrends(lastTrendsList);
    return;
  }
  if (event.target.closest("#productsMoreBtn") && lastQuarterlyData) {
    state.productsLimit += 24;
    renderQuarterly(lastQuarterlyData);
    return;
  }
  const favoriteProd = event.target.closest("[data-favorite-product]");
  if (favoriteProd) {
    const prod = productItems.get(favoriteProd.dataset.favoriteProduct);
    if (!prod) return;
    if (savedState.favorites.some((item) => item.id === prod.id)) {
      savedState.favorites = savedState.favorites.filter((item) => item.id !== prod.id);
    } else {
      rememberTrend(prod, "favorites");
    }
    const saved = savedState.favorites.some((item) => item.id === prod.id);
    persistSaved();
    favoriteProd.setAttribute("aria-pressed", String(saved));
    favoriteProd.textContent = saved ? T("trends.saved", "Saved") : T("trends.save", "Save");
    renderSavedItems();
    return;
  }
  const favorite = event.target.closest("[data-favorite-trend]");
  if (favorite) {
    const trend = evidenceItems.get(favorite.dataset.favoriteTrend);
    if (!trend) return;
    if (savedState.favorites.some((item) => item.id === trend.id)) {
      savedState.favorites = savedState.favorites.filter((item) => item.id !== trend.id);
    } else {
      rememberTrend(trend, "favorites");
    }
    const saved = savedState.favorites.some((item) => item.id === trend.id);
    persistSaved();
    favorite.setAttribute("aria-pressed", String(saved));
    favorite.textContent = saved ? T("trends.saved", "Saved") : T("trends.save", "Save");
    renderSavedItems();
  }
  const historyLink = event.target.closest("[data-history-trend]");
  if (historyLink) {
    const trend = evidenceItems.get(historyLink.dataset.historyTrend);
    if (trend) rememberTrend(trend);
  }
  const tab = event.target.closest("[data-saved-tab]");
  if (tab) {
    document.querySelectorAll("[data-saved-tab]").forEach((item) =>
      item.setAttribute("aria-selected", String(item === tab)));
    renderSavedItems(tab.dataset.savedTab);
  }
});

$("savedToggle").addEventListener("click", () => {
  renderSavedItems();
  $("savedDialog").showModal();
});
persistSaved();

$("monthSelect")?.addEventListener("change", (e) => {
  state.month = e.target.value;
  state.trendsLimit = 24;
  syncUrlParam({ month: state.month });
  delete digestCache[state.month];
  refreshViews(false).catch(showLoadError);
});
$("qSelect")?.addEventListener("change", (e) => {
  activeSku = "";
  state.productsLimit = 24;
  syncUrlParam({ quarter: e.target.value, sku: "" });
  loadQuarterly(e.target.value).catch(showLoadError);
});
let searchTimer;
$("searchInput")?.addEventListener("input", (e) => {
  clearTimeout(searchTimer);
  const query = e.target.value.trim();
  $("searchValidation").textContent = query.length > 120 ? "Search is limited to 120 characters." : "";
  if (query.length > 120) return;
  searchTimer = setTimeout(() => {
    state.q = query;
    state.trendsLimit = 24;
    syncUrlParam({ q: query });
    refreshViews(false).catch(showLoadError);
  }, 350);
});
let manualRefreshRequested = false;
function renderRefreshStatus(refresh) {
  if (!refresh || refresh.state === "idle") return;
  const panel = $("refreshStatus");
  const showCompletedStats = ["complete", "partial"].includes(refresh.state) && manualRefreshRequested && refresh.stats;
  panel.hidden = (refresh.state === "complete" && !showCompletedStats) || refresh.state === "idle";
  $("btnRefresh").classList.toggle("busy", refresh.state === "running");
  $("retryRefresh").hidden = !["failed", "partial"].includes(refresh.state);
  const errors = $("refreshErrors");
  errors.replaceChildren();
  for (const item of refresh.errors || []) {
    const li = document.createElement("li");
    li.textContent = T("refresh.source_fail", "{source} did not respond successfully.", { source: item });
    errors.append(li);
  }
  if (refresh.error) {
    const li = document.createElement("li");
    li.textContent = refresh.error;
    errors.append(li);
  }
  if (refresh.state === "running") {
    const pct = Math.round((refresh.completed || 0) / Math.max(refresh.total || 1, 1) * 100);
    $("refreshMessage").textContent = refresh.phase === "saving"
      ? T("refresh.saving", "Saving and preparing the refreshed signals…")
      : refresh.phase === "collecting"
        ? T("refresh.loading", "Loading sources · {completed} / {total}", { completed: refresh.completed || 0, total: refresh.total || 0 })
        : T("refresh.starting", "Starting refresh…");
    $("refreshProgress").value = pct;
    $("refreshPercent").textContent = `${pct}%`;
  } else {
    $("refreshProgress").value = ["complete", "partial"].includes(refresh.state) ? 100 : 0;
    $("refreshPercent").textContent = "";
    const st = refresh.stats;
    if (st && st.categories) {
      const catStats = st.categories[state.category] || {};
      $("refreshMessage").textContent = T(
        "refresh.stats_done",
        "Run #{run} stats updated · {quarter} +{added} signals / +{prod_added} SKUs · {cat}: {cat_trends} trends + {cat_prods} retail SKUs ({total} total)",
        {
          run: refresh.run_id || st.run_id || 1,
          quarter: st.active_quarter || "Current",
          added: st.trends_added ?? 0,
          prod_added: st.products_added ?? 0,
          cat: wsCatLabel(),
          cat_trends: catStats.trends_total ?? 0,
          cat_prods: catStats.products_quarter ?? 0,
          total: st.total_trends ?? 0,
        },
      );
    } else {
      $("refreshMessage").textContent = refresh.state === "partial"
        ? T("refresh.partial", "Refresh finished with source errors.")
        : refresh.state === "failed"
          ? T("refresh.failed", "Refresh failed.")
          : T("refresh.complete", "Refresh complete.");
    }
  }
}

let refreshPoll = null;
let refreshRequestPending = false;
let retryAction = startRefresh;
async function startRefresh() {
  if (refreshRequestPending || refreshPoll) return;
  manualRefreshRequested = true;
  retryAction = startRefresh;
  $("retryRefresh").textContent = T("refresh.retry", "Retry refresh");
  refreshRequestPending = true;
  const btn = $("btnRefresh");
  btn.classList.add("busy");
  $("refreshStatus").hidden = false;
  $("refreshMessage").textContent = T("refresh.starting", "Starting refresh…");
  $("retryRefresh").hidden = true;
  try {
    const response = await fetch("/api/refresh", { method: "POST" });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok && response.status !== 409) throw new Error(payload.error || "Could not start refresh.");
    if (refreshPoll) clearInterval(refreshPoll);
    const poll = async () => {
      try {
        const response = await fetch("/api/refresh/status");
        if (!response.ok) throw new Error("Could not read refresh status.");
        const status = await response.json();
        renderRefreshStatus(status);
        if (["complete", "partial", "failed"].includes(status.state)) {
          clearInterval(refreshPoll);
          refreshPoll = null;
          btn.classList.remove("busy");
          if (status.state !== "failed") {
            for (const month of Object.keys(digestCache)) delete digestCache[month];
            await loadPage();
          }
        }
      } catch (error) {
        if (refreshPoll) clearInterval(refreshPoll);
        refreshPoll = null;
        renderRefreshStatus({ state: "failed", error: error.message });
        btn.classList.remove("busy");
      }
    };
    await poll();
    if (btn.classList.contains("busy") && !refreshPoll) refreshPoll = setInterval(poll, 1800);
  } catch (error) {
    renderRefreshStatus({ state: "failed", error: error.message });
    btn.classList.remove("busy");
  } finally {
    refreshRequestPending = false;
  }
}

$("btnRefresh").addEventListener("click", startRefresh);

function showLoadError(error) {
  retryAction = async () => {
    try {
      await loadPage();
      $("refreshStatus").hidden = true;
    } catch (loadError) {
      showLoadError(loadError);
    }
  };
  renderRefreshStatus({ state: "failed", error: error.message || "Could not load dashboard data." });
  $("retryRefresh").textContent = "Retry loading data";
}

$("retryRefresh").addEventListener("click", () => retryAction());

$("heroSearchForm")?.addEventListener("submit", (e) => {
  e.preventDefault();
  const q = ($("heroSearchInput")?.value || "").trim();
  const target = new URL(`/research/products`, window.location.origin);
  target.searchParams.set("category", state.category);
  if (q) target.searchParams.set("q", q);
  window.location.href = target.toString();
});

$("heroSearchTrendsBtn")?.addEventListener("click", () => {
  const q = ($("heroSearchInput")?.value || "").trim();
  const target = new URL(`/research/trends`, window.location.origin);
  target.searchParams.set("category", state.category);
  if (q) target.searchParams.set("q", q);
  window.location.href = target.toString();
});

$("productSearchInput")?.addEventListener("input", () => {
  state.q = ($("productSearchInput")?.value || "").trim();
  state.productsLimit = 24;
  if (lastQuarterlyData) renderQuarterly(lastQuarterlyData);
});

(async function init() {
  if ($("searchInput") && state.q) {
    $("searchInput").value = state.q;
  }
  if ($("productSearchInput") && state.q) {
    $("productSearchInput").value = state.q;
  }
  if ($("regionTabs") && state.region && state.region !== "ALL") {
    document.querySelectorAll("#regionTabs button").forEach((b) =>
      b.classList.toggle("active", b.dataset.region === state.region));
  }
  window.AuraI18n?.onChange(() => {
    loadStatus().catch(() => {});
    if ($("qSelect") && lastQuarterlyData) renderQuarterly(lastQuarterlyData);
    else if ($("heroSpotlight")) renderSpotlightCard();
    else if ($("trendGrid")) refreshViews(false).catch(() => {});
  });
  try {
    await loadPage();
  } catch (error) {
    showLoadError(error);
  }
  setInterval(() => loadStatus().catch(() => {}), 60000);
})();
