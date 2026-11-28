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

const state = { month: "ALL", region: "ALL", category: document.body.dataset.workspaceCategory, q: "" };
const workspaceLabel = document.body.dataset.workspaceLabel;
let CATEGORIES = {};
let digestCache = {};
let evidenceLastUpdated = null;
const evidenceItems = new Map();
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
function fmtDate(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  return isNaN(d) ? "" : d.toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
}
function catLabel(c) { return CATEGORIES[c] || c; }

/* ------------------------------------------------ data loading ---------- */
async function loadStatus() {
  const response = await fetch("/api/status");
  if (!response.ok) throw new Error("Could not load source status.");
  const st = await response.json();
  evidenceLastUpdated = st.last_refresh;
  CATEGORIES = st.categories || {};
  const sel = $("monthSelect");
  if (sel) {
    const cur = sel.value;
    sel.innerHTML = '<option value="ALL">All months</option>' +
      (st.months || []).map((m) => `<option value="${m}">${m}</option>`).join("");
    if ((st.months || []).includes(cur) || cur === "ALL") sel.value = cur;
    else if (st.months?.length) { sel.value = st.months[0]; state.month = st.months[0]; }
  }

  $("refreshMeta").innerHTML = st.last_refresh
    ? `${st.total_trends} signals · updated ${new Date(st.last_refresh).toLocaleString()}`
    : "first harvest running…";
  renderRefreshStatus(st.refresh);

  const legend = Object.entries(st.tier_colors || {})
    .map(([t, c]) => `<span><i style="background:${c}"></i>${t} source</span>`).join("");
  if ($("tierLegend")) {
    $("tierLegend").innerHTML = legend +
      `<span><i style="background:#000"></i>heat = source weight + recency + keyword density</span>`;
    $("sourcesNote").textContent =
      `Live sources: ${Object.keys(st.sources || {}).join(" · ")} + curated research intelligence.`;
  }
  return st;
}

async function loadTrends() {
  const p = new URLSearchParams({ region: state.region, category: state.category, q: state.q });
  if (state.month !== "ALL") p.set("month", state.month);
  const response = await fetch(`/api/trends?${p}`);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Could not load trends.");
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
    $("briefTitle").textContent = workspaceLabel + " Trends";
    $("briefStats").replaceChildren();
    $("headlineList").replaceChildren();
    $("briefEmpty").hidden = false;
    return;
  }
  $("briefEmpty").hidden = true;
  $("briefEyebrow").textContent = `Monthly Brief · ${digest.month}`;
  $("briefTitle").textContent = workspaceLabel + " Trends";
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
    evidenceItems.set(String(t.id), t);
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
        <div class="t-title"><a data-history-trend="${esc(t.id)}" href="${esc(t.url)}" target="_blank" rel="noopener noreferrer">${esc(t.title)}</a></div>
        <div class="t-summary">${esc(t.summary)}</div>
        ${evidence}
        <div class="t-tags">${cats}${regs}</div>
        <div class="t-evidence-actions">
          <a class="t-link" href="${esc(t.url)}" target="_blank" rel="noopener noreferrer">View source ↗</a>
          <button class="evidence-button" type="button" data-evidence-trend="${esc(t.id)}">View Evidence</button>
          <button class="favorite-toggle" type="button" data-favorite-trend="${esc(t.id)}"
            aria-pressed="${savedState.favorites.some((item) => item.id === t.id)}">
            ${savedState.favorites.some((item) => item.id === t.id) ? "Saved" : "Save"}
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

function renderQuarterly(data) {
  const q = data.quarter;
  $("qSub").textContent = `${data.period} · ${data.products.length} products from the quarterly retail snapshot`;
  $("qEmpty").hidden = data.products.length > 0;
  $("qRetailers").innerHTML = data.all_retailers.map((r) =>
    `<span class="rl ${r.region === "CN" ? "cn" : ""}" title="${esc(r.region)}">${esc(r.label)}</span>`).join("");

  $("qMeta").innerHTML =
    `Avg rating <strong>${data.avg_rating ?? "—"}</strong><br>` +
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
  const params = new URLSearchParams({ category: state.category });
  if (quarter) params.set("quarter", quarter);
  const response = await fetch(`/api/products/top?${params}`);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Could not load retail products.");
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
    container.textContent = view === "favorites" ? "No favorites saved in this browser." : "No viewed trends in this browser.";
    return;
  }
  for (const item of items) {
    const row = document.createElement("div");
    row.className = "saved-entry";
    const details = document.createElement("div");
    const link = document.createElement("a");
    link.href = item.url || "#";
    link.target = "_blank";
    link.rel = "noopener noreferrer";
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
      remove.textContent = "Remove";
      remove.addEventListener("click", () => {
        savedState.favorites = savedState.favorites.filter((entry) => entry.id !== item.id);
        persistSaved();
        const cardButton = [...document.querySelectorAll("[data-favorite-trend]")].find((el) => el.dataset.favoriteTrend === item.id);
        if (cardButton) {
          cardButton.setAttribute("aria-pressed", "false");
          cardButton.textContent = "Save";
        }
        renderSavedItems(view);
      });
      row.append(remove);
    }
    container.append(row);
  }
}

document.addEventListener("click", (event) => {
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
    favorite.textContent = saved ? "Saved" : "Save";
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
  delete digestCache[state.month];
  refreshViews(false).catch(showLoadError);
});
$("qSelect")?.addEventListener("change", (e) => loadQuarterly(e.target.value).catch(showLoadError));
let searchTimer;
$("searchInput")?.addEventListener("input", (e) => {
  clearTimeout(searchTimer);
  const query = e.target.value.trim();
  $("searchValidation").textContent = query.length > 120 ? "Search is limited to 120 characters." : "";
  if (query.length > 120) return;
  searchTimer = setTimeout(() => {
    state.q = query;
    refreshViews(false).catch(showLoadError);
  }, 350);
});
function renderRefreshStatus(refresh) {
  if (!refresh || refresh.state === "idle") return;
  const panel = $("refreshStatus");
  panel.hidden = ["complete", "idle"].includes(refresh.state);
  $("btnRefresh").classList.toggle("busy", refresh.state === "running");
  $("retryRefresh").hidden = !["failed", "partial"].includes(refresh.state);
  const errors = $("refreshErrors");
  errors.replaceChildren();
  for (const item of refresh.errors || []) {
    const li = document.createElement("li");
    li.textContent = `${item} did not respond successfully.`;
    errors.append(li);
  }
  if (refresh.error) {
    const li = document.createElement("li");
    li.textContent = refresh.error;
    errors.append(li);
  }
  if (refresh.state === "running") {
    const pct = Math.round((refresh.completed || 0) / Math.max(refresh.total || 1, 1) * 100);
    $("refreshMessage").textContent = refresh.phase === "saving" ? "Saving and preparing the refreshed signals…" :
      refresh.phase === "collecting" ? `Loading sources · ${refresh.completed || 0} / ${refresh.total || 0}` : "Starting refresh…";
    $("refreshProgress").value = pct;
    $("refreshPercent").textContent = `${pct}%`;
  } else {
    $("refreshProgress").value = refresh.state === "complete" ? 100 : 0;
    $("refreshPercent").textContent = "";
    $("refreshMessage").textContent = refresh.state === "partial" ? "Refresh finished with source errors." :
      refresh.state === "failed" ? "Refresh failed." : "Refresh complete.";
  }
}

let refreshPoll = null;
let refreshRequestPending = false;
let retryAction = startRefresh;
async function startRefresh() {
  if (refreshRequestPending || refreshPoll) return;
  retryAction = startRefresh;
  $("retryRefresh").textContent = "Retry refresh";
  refreshRequestPending = true;
  const btn = $("btnRefresh");
  btn.classList.add("busy");
  $("refreshStatus").hidden = false;
  $("refreshMessage").textContent = "Starting refresh…";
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

(async function init() {
  try {
    await loadPage();
  } catch (error) {
    showLoadError(error);
  }
  setInterval(() => loadStatus().catch(() => {}), 60000);
})();
