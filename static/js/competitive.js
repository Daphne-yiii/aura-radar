"use strict";

const T = (key, fallback, params) => (window.AuraI18n ? window.AuraI18n.t(key, fallback, params) : (fallback || key));
const catName = (c) => (window.AuraI18n ? window.AuraI18n.cat(c, categories[c] || c) : (categories[c] || c));
const axisNames = {
  price: "Price",
  rating: "Customer rating",
  reviews: "Review volume",
  index: "Sales index",
  momentum: "Momentum",
};
const axisLabel = (metric) => T(`comp.metric_${metric}`, axisNames[metric] || metric);
const map = document.querySelector("#market-map");
const list = document.querySelector("#competitor-list");
const detail = document.querySelector("#product-detail");
const detailEmpty = document.querySelector("#detail-empty");
const status = document.querySelector("#map-status");
const xSelect = document.querySelector("#axis-x");
const ySelect = document.querySelector("#axis-y");
const categorySelect = document.querySelector("#category-filter");
const currencySelect = document.querySelector("#currency-filter");
let products = [];
let categories = {};
let categoryGroups = {};
let fxRate = 7.2;
let selectedIds = new Set();
let activeProductId = null;

const SAVED_STORAGE_KEY = "aura_radar_saved_v1";

function skuSlug(p) {
  return `${p.brand || ""}-${p.name || ""}`.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
}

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

function readSavedState() {
  try {
    const raw = JSON.parse(localStorage.getItem(SAVED_STORAGE_KEY) || "{}");
    return {
      favorites: Array.isArray(raw.favorites) ? raw.favorites : [],
      history: Array.isArray(raw.history) ? raw.history : [],
    };
  } catch {
    return { favorites: [], history: [] };
  }
}

function toggleFavoriteProduct(product) {
  const prodId = `prod-${product.quarter || ""}-${product.brand}-${product.name}`.toLowerCase().replace(/[^a-z0-9]+/g, "-");
  const st = readSavedState();
  const exists = st.favorites.some((item) => item.id === prodId);
  if (exists) {
    st.favorites = st.favorites.filter((item) => item.id !== prodId);
  } else {
    st.favorites.unshift({
      id: prodId,
      title: `${product.brand} — ${product.name}`,
      source: `${product.market || product.category} · ${displayPriceLabel(product)} · ${product.rating}★`,
      published: product.quarter || "",
      url: `/research/products?category=${encodeURIComponent(categorySelect.value !== "ALL" ? categorySelect.value : product.category)}&sku=${encodeURIComponent(skuSlug(product))}`,
    });
  }
  try {
    localStorage.setItem(SAVED_STORAGE_KEY, JSON.stringify(st));
  } catch {
    // ignore
  }
  return !exists;
}

function isProductSaved(product) {
  const prodId = `prod-${product.quarter || ""}-${product.brand}-${product.name}`.toLowerCase().replace(/[^a-z0-9]+/g, "-");
  return readSavedState().favorites.some((item) => item.id === prodId);
}

function textNode(tag, text, className) {
  const element = document.createElement(tag);
  element.textContent = text ?? "";
  if (className) element.className = className;
  return element;
}

function productImgUrl(img) {
  if (!img) return "";
  if (img.startsWith("http://") || img.startsWith("https://")) return "/api/img?url=" + encodeURIComponent(img);
  return "/static/img/" + encodeURIComponent(img);
}

function currencyFormatter(currency) {
  return new Intl.NumberFormat(undefined, {
    style: "currency",
    currency,
    maximumFractionDigits: 2,
  });
}

function convertedPrice(product, targetCurrency = currencySelect.value) {
  const raw = Number(product.price) || 0;
  const src = product.currency || "USD";
  if (src === targetCurrency) return raw;
  if (src === "USD" && targetCurrency === "CNY") return Math.round(raw * fxRate * 100) / 100;
  if (src === "CNY" && targetCurrency === "USD") return Math.round((raw / fxRate) * 100) / 100;
  return raw;
}

function displayPriceLabel(product, targetCurrency = currencySelect.value) {
  const val = convertedPrice(product, targetCurrency);
  const formatted = currencyFormatter(targetCurrency).format(val);
  if ((product.currency || "USD") !== targetCurrency) {
    return `${formatted} (${T("comp.orig_price", "orig. {orig}", { orig: product.price_label })})`;
  }
  return formatted;
}

function metricValue(product, metric) {
  if (metric === "price") return convertedPrice(product, currencySelect.value);
  return Number(product[metric]) || 0;
}

function formatMetric(value, metric, currency = currencySelect.value) {
  if (metric === "price") return currencyFormatter(currency).format(value);
  if (metric === "rating") return value.toFixed(1) + " / 5";
  if (metric === "reviews") return new Intl.NumberFormat(undefined, { notation: "compact" }).format(value);
  if (metric === "momentum") return value.toFixed(1);
  return value.toFixed(0) + " pts";
}

function matchesCategory(product) {
  return categorySelect.value === "ALL" || categoryGroups[categorySelect.value]?.includes(product.category);
}

function filteredProducts() {
  const query = document.querySelector("#competitor-search").value.trim();
  return products.filter((product) => {
    const categoryMatches = matchesCategory(product);
    const hay = `${product.brand || ""} ${product.name || ""} ${(product.highlights || []).join(" ")}`;
    const textMatches = fuzzyMatch(hay, query);
    return categoryMatches && textMatches;
  });
}

function mapProducts() {
  return products.filter((product) =>
    selectedIds.has(product.id) &&
    matchesCategory(product)
  );
}

function rangeFor(items, metric) {
  const values = items.map((product) => metricValue(product, metric));
  let min = Math.min(...values);
  let max = Math.max(...values);
  if (!Number.isFinite(min) || !Number.isFinite(max)) return [0, 1];
  if (min === max) {
    const pad = Math.max(Math.abs(min) * 0.1, 1);
    min -= pad;
    max += pad;
  }
  return [min, max];
}

function setDetail(product) {
  if (!product) return;
  activeProductId = product.id;
  detail.replaceChildren();
  detail.hidden = false;
  detailEmpty.hidden = true;

  const wrapper = textNode("div", undefined, "product-detail-grid");
  const image = document.createElement("img");
  image.className = "product-detail-image";
  image.src = productImgUrl(product.image);
  image.alt = product.brand + " " + product.name;
  image.addEventListener("error", () => { image.hidden = true; }, { once: true });

  const body = textNode("div", undefined, "product-detail-main");
  body.append(
    textNode("p", product.brand, "product-detail-brand"),
    textNode("h2", product.name),
  );
  const facts = textNode("div", undefined, "product-facts");
  const marketLabel = window.AuraI18n ? window.AuraI18n.region(product.market, product.market) : product.market;
  [
    catName(product.category) + " · " + marketLabel,
    displayPriceLabel(product, currencySelect.value) + " · " + product.rating.toFixed(1) + " / 5",
    T("comp.fact_reviews", "{n} reviews", { n: new Intl.NumberFormat().format(product.reviews) }),
    T("comp.fact_index_mom", "Sales index {index} · momentum {momentum}", { index: product.index, momentum: product.momentum }),
    T("comp.fact_snapshot", "Snapshot {quarter}", { quarter: product.quarter }),
  ].forEach((fact) => facts.append(textNode("span", fact)));
  body.append(facts);
  if (product.highlights?.length) {
    body.append(textNode("p", T("comp.signals", "Product signals: ") + product.highlights.join(" · ")));
  }
  if (product.review) {
    const quote = textNode("p", "“" + product.review + "”");
    quote.append(textNode("span", " — " + (product.review_source || "Retail review"), "competitive-muted"));
    body.append(quote);
  }
  if (product.image_source) body.append(textNode("p", T("retail.packshot", "Image source: ") + product.image_source, "competitive-muted"));
  if (product.intel) {
    const isZh = (window.AuraI18n?.getLang() === "zh");
    const intel = product.intel;
    const intelBox = textNode("div", undefined, "sku-intel-panel");
    const head = textNode("div", undefined, "sku-intel-head");
    head.append(
      textNode("span", T("detail.intel_heading", "Matched Pain Points & Target Audience"), "detail-subhead"),
      textNode("span", isZh ? intel.price_tier_zh : intel.price_tier_en, "sku-tier-pill"),
    );
    intelBox.append(head);
    const grid = textNode("div", undefined, "sku-intel-grid");
    const painCol = textNode("div", undefined, "sku-intel-card");
    painCol.append(textNode("em", T("detail.solved_pains", "Solved Pain Points")));
    const painUl = document.createElement("ul");
    for (const mp of intel.matched_pains || []) {
      const li = document.createElement("li");
      li.append(textNode("strong", isZh ? mp.label_zh : mp.label_en), textNode("small", isZh ? mp.reason_zh : mp.reason_en));
      painUl.append(li);
    }
    painCol.append(painUl);

    const persCol = textNode("div", undefined, "sku-intel-card");
    persCol.append(textNode("em", T("detail.target_personas", "Target Buyer Cohorts")));
    const persUl = document.createElement("ul");
    for (const tp of intel.target_personas || []) {
      const li = document.createElement("li");
      li.append(
        textNode("strong", `${isZh ? tp.label_zh : tp.label_en} (${tp.fit}/5)`),
        textNode("small", isZh ? tp.focus_zh : tp.focus_en),
      );
      persUl.append(li);
    }
    persCol.append(persUl);
    grid.append(painCol, persCol);
    intelBox.append(grid);
    intelBox.append(textNode("p", `${T("detail.positioning_gap", "Positioning Angle")}: ${isZh ? intel.gap_zh : intel.gap_en}`, "sku-gap-note"));
    body.append(intelBox);
  }
  const retailers = textNode("div", undefined, "product-retailers");
  const saveBtn = textNode("button", isProductSaved(product) ? T("trends.saved", "Saved") : T("retail.save_product", "Save Product"), "favorite-toggle");
  saveBtn.type = "button";
  saveBtn.setAttribute("aria-pressed", String(isProductSaved(product)));
  saveBtn.addEventListener("click", () => {
    const nowSaved = toggleFavoriteProduct(product);
    saveBtn.setAttribute("aria-pressed", String(nowSaved));
    saveBtn.textContent = nowSaved ? T("trends.saved", "Saved") : T("retail.save_product", "Save Product");
  });
  retailers.append(saveBtn);
  for (const retailer of product.retailer_links || []) {
    const link = textNode("a", T("comp.search_retailer", "Search {label} ↗", { label: retailer.label }));
    link.href = retailer.url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    retailers.append(link);
  }
  if (retailers.childElementCount) body.append(retailers);
  wrapper.append(image, body);
  detail.append(wrapper);
  map.querySelectorAll(".competitive-bubble").forEach((bubble) => {
    bubble.classList.toggle("is-active", bubble.dataset.productId === product.id);
  });
  detail.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function renderMap() {
  const items = mapProducts();
  const xMetric = xSelect.value;
  const yMetric = ySelect.value;
  document.querySelector("#axis-x-label").textContent = axisLabel(xMetric);
  document.querySelector("#axis-y-label").textContent = axisLabel(yMetric);
  let summary = T("comp.plotted", "0 plotted · {currency}", { n: 0, currency: currencySelect.value });
  if (items.length) {
    const hasConverted = items.some((p) => (p.currency || "USD") !== currencySelect.value);
    const fxTag = hasConverted ? " · " + T("comp.fx_note", "1 USD = {rate} CNY", { rate: fxRate }) : "";
    summary = T("comp.plotted", "{n} plotted · {currency}", { n: items.length, currency: currencySelect.value }) +
      fxTag +
      " · " + axisLabel(xMetric) + " " +
      formatMetric(Math.min(...items.map((product) => metricValue(product, xMetric))), xMetric) + "–" +
      formatMetric(Math.max(...items.map((product) => metricValue(product, xMetric))), xMetric) +
      " · " + axisLabel(yMetric) + " " +
      formatMetric(Math.min(...items.map((product) => metricValue(product, yMetric))), yMetric) + "–" +
      formatMetric(Math.max(...items.map((product) => metricValue(product, yMetric))), yMetric);
  }
  document.querySelector("#map-summary").textContent = summary;
  map.replaceChildren();

  if (!items.length) {
    status.textContent = T("comp.empty_plot", "No selected products match these filters. Choose competitors from the list.");
    activeProductId = null;
    detail.hidden = true;
    detailEmpty.hidden = false;
    return;
  }
  status.textContent = "";
  const [xMin, xMax] = rangeFor(items, xMetric);
  const [yMin, yMax] = rangeFor(items, yMetric);
  const [sizeMin, sizeMax] = rangeFor(items, "index");

  const xTicks = document.querySelector("#axis-x-ticks");
  const yTicks = document.querySelector("#axis-y-ticks");
  if (xTicks) {
    xTicks.innerHTML = "";
    [xMin, (xMin + xMax) / 2, xMax].forEach((val) => {
      xTicks.append(textNode("span", formatMetric(val, xMetric)));
    });
  }
  if (yTicks) {
    yTicks.innerHTML = "";
    [yMax, (yMin + yMax) / 2, yMin].forEach((val) => {
      yTicks.append(textNode("span", formatMetric(val, yMetric)));
    });
  }

  const sweetZone = document.createElement("div");
  sweetZone.className = "competitive-sweet-zone";
  sweetZone.setAttribute("aria-hidden", "true");
  map.append(sweetZone);

  const tooltip = document.createElement("div");
  tooltip.className = "competitive-tooltip";
  tooltip.hidden = true;
  map.append(tooltip);

  const showTooltip = (product, bubble) => {
    tooltip.replaceChildren(
      textNode("strong", product.brand + " · " + product.name),
      textNode("span",
        formatMetric(metricValue(product, xMetric), xMetric) + " · " +
        formatMetric(metricValue(product, yMetric), yMetric) + " · " + T("comp.index_short", "Index") + " " + product.index)
    );
    const leftPct = parseFloat(bubble.style.left) || 50;
    const bottomPct = parseFloat(bubble.style.bottom) || 50;
    tooltip.style.left = bubble.style.left;
    tooltip.style.bottom = bubble.style.bottom;
    const tx = leftPct < 20 ? "-10%" : leftPct > 80 ? "-90%" : "-50%";
    const ty = bottomPct > 70 ? "calc(100% + 14px)" : "calc(-100% - 22px)";
    tooltip.style.transform = `translate(${tx}, ${ty})`;
    tooltip.hidden = false;
  };
  const hideTooltip = () => { tooltip.hidden = true; };

  for (const product of items) {
    const bubble = document.createElement("button");
    bubble.type = "button";
    bubble.className = "competitive-bubble";
    bubble.dataset.productId = product.id;
    bubble.style.left = (8 + (metricValue(product, xMetric) - xMin) / (xMax - xMin) * 84) + "%";
    bubble.style.bottom = (8 + (metricValue(product, yMetric) - yMin) / (yMax - yMin) * 84) + "%";
    const size = 20 + (metricValue(product, "index") - sizeMin) / (sizeMax - sizeMin) * 24;
    bubble.style.setProperty("--bubble-size", size + "px");
    const mono = (product.brand || "").replace(/[^A-Za-z0-9]/g, "").slice(0, 2).toUpperCase();
    if (size >= 24 && mono) bubble.textContent = mono;
    bubble.setAttribute("aria-label",
      product.brand + ", " + product.name + "; " + axisNames[xMetric] + " " +
      formatMetric(metricValue(product, xMetric), xMetric) + "; " + axisNames[yMetric] + " " +
      formatMetric(metricValue(product, yMetric), yMetric) + ". Open product details.");
    bubble.classList.toggle("is-active", product.id === activeProductId);
    bubble.addEventListener("mouseenter", () => showTooltip(product, bubble));
    bubble.addEventListener("focus", () => showTooltip(product, bubble));
    bubble.addEventListener("mouseleave", hideTooltip);
    bubble.addEventListener("blur", hideTooltip);
    bubble.addEventListener("click", () => setDetail(product));
    map.append(bubble);
  }
  if (activeProductId && !items.some((product) => product.id === activeProductId)) {
    activeProductId = null;
    detail.hidden = true;
    detailEmpty.hidden = false;
  }
}

function renderCompetitorList() {
  const visible = filteredProducts();
  list.replaceChildren();
  for (const product of visible) {
    const label = textNode("label", undefined, "competitor-option");
    const checkbox = document.createElement("input");
    checkbox.type = "checkbox";
    checkbox.checked = selectedIds.has(product.id);
    checkbox.value = product.id;
    checkbox.setAttribute("aria-label", "Plot " + product.brand + " " + product.name);
    checkbox.addEventListener("change", () => {
      if (checkbox.checked) selectedIds.add(product.id);
      else selectedIds.delete(product.id);
      renderMap();
      updateSelectionCount();
    });
    const thumb = document.createElement("img");
    thumb.className = "competitor-thumb";
    thumb.src = productImgUrl(product.image);
    thumb.alt = "";
    thumb.loading = "lazy";
    thumb.addEventListener("error", () => { thumb.hidden = true; }, { once: true });

    const description = textNode("span", undefined, "competitor-meta");
    description.append(textNode("strong", product.brand + " · " + product.name));
    description.append(textNode("small",
      catName(product.category) + " · " + displayPriceLabel(product, currencySelect.value) + " · ★" + product.rating.toFixed(1) + " · " + product.quarter));
    label.append(checkbox, thumb, description);
    list.append(label);
  }
  if (!visible.length) list.append(textNode("p", T("comp.no_match", "No products match this search and filter."), "competitive-muted"));
  updateSelectionCount();
}

function updateSelectionCount() {
  const visible = filteredProducts();
  const count = visible.filter((product) => selectedIds.has(product.id)).length;
  document.querySelector("#selected-count").textContent =
    T("comp.selected_count", "{count} of {total} visible selected", { count, total: visible.length });
}

function keepAxesDistinct(changed, previous) {
  if (xSelect.value !== ySelect.value) return;
  const other = changed === xSelect ? ySelect : xSelect;
  other.value = previous;
  if (other.value === changed.value) {
    other.value = [...other.options].find((option) => option.value !== changed.value)?.value || "";
  }
}

async function init() {
  try {
    const response = await fetch("/api/competitive/products");
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || "Could not load competitor snapshots.");
    products = payload.products || [];
    categories = payload.categories || {};
    categoryGroups = payload.groups || {};
    if (payload.fx_rates?.USD_to_CNY) fxRate = Number(payload.fx_rates.USD_to_CNY) || 7.2;
    const sp = new URLSearchParams(window.location.search);
    const urlQ = (sp.get("q") || "").trim();
    const urlSku = (sp.get("sku") || "").trim();
    const searchEl = document.querySelector("#competitor-search");
    if (urlQ && searchEl) searchEl.value = urlQ;
    seedSelection();
    let targetProd = null;
    if (urlSku) {
      targetProd = products.find((p) => skuSlug(p) === urlSku) || null;
      if (targetProd) selectedIds.add(targetProd.id);
    }
    document.querySelector("#market-updated").textContent =
      T("comp.snapshots", "{n} latest product snapshots", { n: products.length }) +
      (payload.updated_at ? " · " + new Date(payload.updated_at).toLocaleDateString() : "");
    renderCompetitorList();
    renderMap();
    if (targetProd) setDetail(targetProd);
    window.AuraI18n?.onChange(() => {
      document.querySelector("#market-updated").textContent =
        T("comp.snapshots", "{n} latest product snapshots", { n: products.length }) +
        (payload.updated_at ? " · " + new Date(payload.updated_at).toLocaleDateString() : "");
      renderCompetitorList();
      renderMap();
      if (activeProductId) {
        const cur = products.find((p) => p.id === activeProductId);
        if (cur) setDetail(cur);
      }
    });
  } catch (error) {
    status.textContent = error.message || "Could not load competitor snapshots.";
    document.querySelector("#market-updated").textContent = "Market snapshots unavailable";
  }
}

function syncPresetButtons() {
  const curX = xSelect.value;
  const curY = ySelect.value;
  document.querySelectorAll("[data-map-preset]").forEach((btn) => {
    const p = btn.dataset.mapPreset;
    const match =
      (p === "value" && curX === "price" && curY === "rating") ||
      (p === "growth" && curX === "reviews" && curY === "momentum") ||
      (p === "leaders" && curX === "index" && curY === "rating");
    btn.classList.toggle("is-active", match);
    btn.setAttribute("aria-pressed", String(match));
  });
}

document.querySelectorAll("[data-map-preset]").forEach((btn) => {
  btn.addEventListener("click", () => {
    const p = btn.dataset.mapPreset;
    if (p === "value") { xSelect.value = "price"; ySelect.value = "rating"; }
    else if (p === "growth") { xSelect.value = "reviews"; ySelect.value = "momentum"; }
    else if (p === "leaders") { xSelect.value = "index"; ySelect.value = "rating"; }
    syncPresetButtons();
    renderMap();
  });
});

for (const select of [xSelect, ySelect]) {
  select.addEventListener("change", () => {
    const previous = select === xSelect ? ySelect.value : xSelect.value;
    keepAxesDistinct(select, previous);
    syncPresetButtons();
    renderMap();
  });
}
syncPresetButtons();
function seedSelection() {
  filteredProducts().slice(0, 12).forEach((product) => selectedIds.add(product.id));
}

categorySelect.addEventListener("change", () => {
  const category = categorySelect.value;
  const home = document.querySelector("#competitive-home");
  const url = new URL(home.href);
  if (category === "ALL") url.searchParams.delete("category");
  else url.searchParams.set("category", category);
  home.href = url.href;
  if (!mapProducts().length) seedSelection();
  renderCompetitorList();
  renderMap();
});
currencySelect.addEventListener("change", () => {
  renderCompetitorList();
  renderMap();
  if (activeProductId) {
    const cur = products.find((p) => p.id === activeProductId);
    if (cur) setDetail(cur);
  }
});
document.querySelector("#competitor-search").addEventListener("input", renderCompetitorList);
document.querySelector("#select-visible").addEventListener("click", () => {
  filteredProducts().forEach((product) => selectedIds.add(product.id));
  renderCompetitorList();
  renderMap();
});
document.querySelector("#clear-visible").addEventListener("click", () => {
  filteredProducts().forEach((product) => selectedIds.delete(product.id));
  renderCompetitorList();
  renderMap();
});

init();
