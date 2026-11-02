/* Aura Radar — dashboard logic */
"use strict";

const CAT_COLORS = {
  skincare: "#000000", lips: "#1a1a1a", eyes: "#2a2a2a", face: "#3a3a3a",
  hair: "#4a4a4a", fragrance: "#5a5a5a", body: "#6a6a6a", nails: "#7a7a7a",
  "beauty-tech": "#8a8a8a",
};
const CAT_EMOJI = {
  skincare: "🧴", lips: "💄", eyes: "👁", face: "🌺", hair: "💇",
  fragrance: "🌸", body: "🛁", nails: "💅", "beauty-tech": "⚡",
};
const REGION_LABELS = { USA: "United States", EU: "Europe", APAC: "Asia-Pacific", GLOBAL: "Global" };

const state = { month: "ALL", region: "ALL", category: "ALL", q: "" };
let CATEGORIES = {};
let digestCache = {};

const $ = (id) => document.getElementById(id);

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
function proxyImg(url) {
  return url ? `/api/img?url=${encodeURIComponent(url)}` : "";
}
function fmtDate(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  return isNaN(d) ? "" : d.toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
}
function catLabel(c) { return CATEGORIES[c] || c; }

/* ------------------------------------------------ data loading ---------- */
async function loadStatus() {
  const st = await (await fetch("/api/status")).json();
  CATEGORIES = st.categories || {};
  const sel = $("monthSelect");
  const cur = sel.value;
  sel.innerHTML = '<option value="ALL">All months</option>' +
    (st.months || []).map((m) => `<option value="${m}">${m}</option>`).join("");
  if ((st.months || []).includes(cur) || cur === "ALL") sel.value = cur;
  else if (st.months?.length) { sel.value = st.months[0]; state.month = st.months[0]; }

  $("refreshMeta").innerHTML = st.last_refresh
    ? `${st.total_trends} signals · updated ${new Date(st.last_refresh).toLocaleString()}`
    : "first harvest running…";

  const legend = Object.entries(st.tier_colors || {})
    .map(([t, c]) => `<span><i style="background:${c}"></i>${t} source</span>`).join("");
  $("tierLegend").innerHTML = legend +
    `<span><i style="background:#000"></i>heat = source weight + recency + keyword density</span>`;
  $("sourcesNote").textContent =
    `Live sources: ${Object.keys(st.sources || {}).join(" · ")} + curated research intelligence.`;
  return st;
}

async function loadTrends() {
  const p = new URLSearchParams({ region: state.region, category: state.category, q: state.q });
  if (state.month !== "ALL") p.set("month", state.month);
  const r = await (await fetch(`/api/trends?${p}`)).json();
  return r.trends || [];
}

async function loadDigest() {
  if (state.month === "ALL") {
    const st = await (await fetch("/api/status")).json();
    const m = (st.months || [])[0];
    if (!m) return null;
    state.month = m;
    $("monthSelect").value = m;
  }
  if (digestCache[state.month]) return digestCache[state.month];
  const r = await fetch(`/api/digest/${state.month}`);
  if (!r.ok) return null;
  const d = await r.json();
  digestCache[state.month] = d;
  return d;
}

/* ------------------------------------------------ rendering ------------- */
function renderBrief(digest) {
  const sec = $("briefSection");
  if (!digest) {
    sec.style.display = "none";
    return;
  }
  sec.style.display = "";
  $("briefEyebrow").textContent = `Monthly Brief · ${digest.month}`;
  $("briefTitle").textContent = "This Month in Beauty";
  $("briefStats").innerHTML = `
    <div class="stat"><div class="n">${digest.total_signals}</div><div class="l">Trend signals</div></div>
    <div class="stat"><div class="n">${digest.total_sources.length}</div><div class="l">Sources</div></div>
    <div class="stat"><div class="n">${Object.keys(digest.categories).length}</div><div class="l">Categories</div></div>
    <div class="stat"><div class="n">${digest.top_category ? catLabel(digest.top_category) : "—"}</div><div class="l">Hottest category</div></div>`;

  $("headlineList").innerHTML = digest.headline_trends.filter((t) => t.product_image).map((t, i) => `
    <a class="headline-item" href="${esc(t.url)}" target="_blank" rel="noopener">
      <div class="h-rank">${String(i + 1).padStart(2, "0")}</div>
      <img class="h-thumb" src="${proxyImg(t.product_image)}" alt="" onerror="this.replaceWith(Object.assign(document.createElement('div'),{className:'h-thumb ph ph-broken',textContent:'img unavailable'}))">
      <div class="h-body">
        <div class="h-title">${esc(t.title)}</div>
        <div class="h-sub">${esc(t.source)} · ${esc(catLabel(t.categories[0]))} · ${esc((t.regions || []).map(r => REGION_LABELS[r] || r).join(" / "))}</div>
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
         <a href="${esc(t.url)}" target="_blank" rel="noopener">${esc(t.title)}</a>
         <span class="src">${esc(t.source)} · heat ${t.heat}</span>
       </div>`).join("");
    const kws = (b.keywords || []).slice(0, 4).map((k) => `<span class="kw">${esc(k)}</span>`).join("");
    return `<div class="region-card" data-region="${r}" style="cursor:pointer">
      <h3>${REGION_LABELS[r] || r}</h3>
      <div class="r-count">${b.count} trend signals · ${b.sources.length} sources</div>
      ${tops}<div class="kw-row">${kws}</div>
    </div>`;
  }).join("");
  grid.querySelectorAll(".region-card").forEach((el) =>
    el.addEventListener("click", () => setRegion(el.dataset.region)));
}

function renderCatStrip(trends, digest) {
  const counts = {};
  trends.forEach((t) => t.categories.forEach((c) => counts[c] = (counts[c] || 0) + 1));
  const cats = Object.keys(CATEGORIES);
  $("catStrip").innerHTML = cats.map((c) => `
    <div class="cat-cell ${state.category === c ? "active" : ""}" data-cat="${c}"
         style="--cat-color:${CAT_COLORS[c] || "#d95d6e"}">
      <div class="n">${counts[c] || 0}</div>
      <div class="l"><span class="dot"></span>${esc(catLabel(c))}</div>
    </div>`).join("");
  $("catChips").innerHTML =
    `<button data-cat="ALL" class="${state.category === "ALL" ? "active" : ""}">All</button>` +
    cats.map((c) => `<button data-cat="${c}" class="${state.category === c ? "active" : ""}"
      style="${state.category === c ? `--cat-color:${CAT_COLORS[c]}` : ""}">${esc(catLabel(c))}</button>`).join("");
  document.querySelectorAll("[data-cat]").forEach((el) =>
    el.addEventListener("click", () => setCategory(el.dataset.cat)));
}

function renderTrends(trends) {
  const grid = $("trendGrid");
  const empty = $("emptyState");
  if (!trends.length) { grid.innerHTML = ""; empty.hidden = false; return; }
  empty.hidden = true;
  // Catalog quality gate: every card must show a real product photo.
  // Items without `evidence.product_image` are dropped client-side as a
  // defence in depth (server already filters them too).
  const visible = trends.filter((t) => (t.evidence || {}).product_image);
  if (!visible.length) { grid.innerHTML = ""; empty.hidden = false; return; }
  empty.hidden = !visible.length || !!trends.length && !visible.length;
  grid.innerHTML = visible.map((t) => {
    const ev = t.evidence || {};
    const cats = t.categories.map((c) =>
      `<span class="tag cat" style="background:${(CAT_COLORS[c] || "#3D7BD6")}22;color:${CAT_COLORS[c] || "#3D7BD6"}">${esc(catLabel(c))}</span>`).join("");
    const regs = t.regions.map((r) =>
      `<span class="tag reg">${esc(REGION_LABELS[r] || r)}</span>`).join("");
    const photo = `<img src="${proxyImg(ev.product_image)}" alt="${esc(ev.product || "")}"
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
      <div class="t-photo">${photo}<span class="t-heat">🔥 ${t.heat}</span></div>
      <div class="t-body">
        <div class="t-meta">
          <span class="badge ${esc(t.tier)}">${esc(t.tier)}</span>
          <span class="src">${esc(t.source)}</span>
          <span class="date">${fmtDate(t.published)}</span>
        </div>
        <div class="t-title"><a href="${esc(t.url)}" target="_blank" rel="noopener">${esc(t.title)}</a></div>
        <div class="t-summary">${esc(t.summary)}</div>
        ${evidence}
        <div class="t-tags">${cats}${regs}</div>
        <a class="t-link" href="${esc(t.url)}" target="_blank" rel="noopener">View source ↗</a>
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

function renderQuarterly(data) {
  const q = data.quarter;
  $("qSub").textContent =
    `Ranked from sales, review volume and sell-through across ${data.retailer_count} retail platforms — ` +
    `${data.period}. Product imagery is the real manufacturer packshot; rebuilt automatically each ` +
    `quarter with live momentum applied inside the quarter.`;
  $("qRetailers").innerHTML = data.all_retailers.map((r) =>
    `<span class="rl ${r.region === "CN" ? "cn" : ""}" title="${esc(r.region)}">${esc(r.label)}</span>`).join("");

  $("qMeta").innerHTML =
    `Avg rating <strong>${data.avg_rating}</strong><br>` +
    `${compactNum(data.total_reviews)} reviews analysed<br>` +
    `Updated ${data.updated_at ? new Date(data.updated_at).toLocaleString() : "—"}`;

  $("qGrid").innerHTML = data.products.map((p) => {
    const rets = p.retailer_links.map((r) =>
      `<a class="q-ret" href="${esc(r.url)}" target="_blank" rel="noopener">${esc(r.label)} ↗</a>`).join("");
    const hl = (p.highlights || []).map((h) => `<span>${esc(h)}</span>`).join("");
    const mom = p.momentum >= 0 ? `▲ ${p.momentum}%` : `▼ ${Math.abs(p.momentum)}%`;
    const ratingPct = Math.round((p.rating / 5) * 100);
    const idxPct = Math.min(p.index, 100);
    return `
    <article class="q-card">
      <div class="q-photo">
        <img src="${esc(data.image_base + p.image)}?v=8" alt="${esc(p.brand + " " + p.name)}"
             loading="lazy">
        <div class="q-rank">${p.rank}</div>
        <div class="q-mom">${mom} QoQ</div>
        <div class="q-market">${esc(p.market)}</div>
      </div>
      <div class="q-body">
        <div class="q-brand">${esc(p.brand)}</div>
        <div class="q-name">${esc(p.name)}</div>
        <div class="q-credit">Packshot: ${esc(p.image_source || "official brand site")}</div>
        <div class="q-stats">
          <span class="q-stars">${stars(p.rating)} ${p.rating}</span>
          <span class="q-reviews">${compactNum(p.reviews)} reviews</span>
          <span class="q-price">${esc(p.price)}</span>
        </div>
        <div class="q-bars">
          <div class="q-bar-row"><span class="bl">Sales index</span>
            <span class="bt"><i style="width:${idxPct}%"></i></span>${p.index}</div>
          <div class="q-bar-row"><span class="bl">Rating</span>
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
}

async function loadQuarterly(quarter) {
  const url = "/api/products/top" + (quarter ? `?quarter=${encodeURIComponent(quarter)}` : "");
  const data = await (await fetch(url)).json();
  const sel = $("qSelect");
  if (!sel.dataset.filled) {
    sel.innerHTML = (data.quarters || []).map((q) =>
      `<option value="${q}"${q === data.quarter ? " selected" : ""}>${q}</option>`).join("");
    sel.dataset.filled = "1";
  }
  sel.value = data.quarter;
  renderQuarterly(data);
}

/* ------------------------------------------------ filters --------------- */
function setRegion(r) {
  state.region = r;
  document.querySelectorAll("#regionTabs button").forEach((b) =>
    b.classList.toggle("active", b.dataset.region === r));
  refreshViews(false);
}
function setCategory(c) {
  state.category = c;
  refreshViews(false);
}
async function refreshViews(reloadStatus = true) {
  if (reloadStatus) await loadStatus();
  const [digest, trends] = await Promise.all([loadDigest(), loadTrends()]);
  renderBrief(digest);
  renderRegions(digest);
  renderCatStrip(trends, digest);
  renderTrends(trends);
}

/* ------------------------------------------------ wiring ---------------- */
$("regionTabs").addEventListener("click", (e) => {
  const b = e.target.closest("button[data-region]");
  if (b) setRegion(b.dataset.region);
});
$("monthSelect").addEventListener("change", async (e) => {
  state.month = e.target.value;
  delete digestCache[state.month];
  await refreshViews(false);
});
$("qSelect").addEventListener("change", (e) => loadQuarterly(e.target.value));
let searchTimer;
$("searchInput").addEventListener("input", (e) => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => { state.q = e.target.value.trim(); refreshViews(false); }, 350);
});
$("btnRefresh").addEventListener("click", async () => {
  const btn = $("btnRefresh");
  btn.classList.add("busy");
  await fetch("/api/refresh", { method: "POST" });
  let tries = 0;
  const poll = setInterval(async () => {
    tries++;
    const st = await (await fetch("/api/status")).json();
    if (new Date(st.last_refresh || 0) > new Date(window.__lastLoad || 0) || tries > 30) {
      clearInterval(poll);
      btn.classList.remove("busy");
      window.__lastLoad = new Date(st.last_refresh || Date.now()).toISOString();
      await refreshViews(true);
    }
  }, 4000);
  const st = await (await fetch("/api/status")).json();
  window.__lastLoad = st.last_refresh || new Date().toISOString();
});

(async function init() {
  window.__lastLoad = (await (await fetch("/api/status")).json()).last_refresh;
  await refreshViews(true);
  loadQuarterly().catch(() => {});
  setInterval(() => loadStatus().then((st) => {
    $("refreshMeta").innerHTML =
      `${st.total_trends} signals · updated ${st.last_refresh ? new Date(st.last_refresh).toLocaleString() : "…"}`;
  }), 60000);
})();
