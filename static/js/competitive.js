"use strict";

const axisNames = {
  price: "Price",
  rating: "Customer rating",
  reviews: "Review volume",
  index: "Sales index",
  momentum: "Momentum",
};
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
let selectedIds = new Set();
let activeProductId = null;

function textNode(tag, text, className) {
  const element = document.createElement(tag);
  element.textContent = text ?? "";
  if (className) element.className = className;
  return element;
}

function currencyFormatter(currency) {
  return new Intl.NumberFormat(undefined, {
    style: "currency",
    currency,
    maximumFractionDigits: 2,
  });
}

function metricValue(product, metric) {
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
  const query = document.querySelector("#competitor-search").value.trim().toLocaleLowerCase();
  return products.filter((product) => {
    const categoryMatches = matchesCategory(product);
    const currencyMatches = product.currency === currencySelect.value;
    const textMatches = !query || (product.brand + " " + product.name).toLocaleLowerCase().includes(query);
    return categoryMatches && currencyMatches && textMatches;
  });
}

function mapProducts() {
  return products.filter((product) =>
    selectedIds.has(product.id) &&
    product.currency === currencySelect.value &&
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
  image.src = "/static/img/" + encodeURIComponent(product.image);
  image.alt = product.brand + " " + product.name;
  image.addEventListener("error", () => { image.hidden = true; }, { once: true });

  const body = textNode("div", undefined, "product-detail-main");
  body.append(
    textNode("p", product.brand, "product-detail-brand"),
    textNode("h2", product.name),
  );
  const facts = textNode("div", undefined, "product-facts");
  [
    (categories[product.category] || product.category) + " · " + product.market,
    product.price_label + " · " + product.rating.toFixed(1) + " / 5",
    new Intl.NumberFormat().format(product.reviews) + " reviews",
    "Sales index " + product.index + " · momentum " + product.momentum,
    "Snapshot " + product.quarter,
  ].forEach((fact) => facts.append(textNode("span", fact)));
  body.append(facts);
  if (product.highlights?.length) {
    body.append(textNode("p", "Product signals: " + product.highlights.join(" · ")));
  }
  if (product.review) {
    const quote = textNode("p", "“" + product.review + "”");
    quote.append(textNode("span", " — " + (product.review_source || "Retail review"), "competitive-muted"));
    body.append(quote);
  }
  if (product.image_source) body.append(textNode("p", "Image source: " + product.image_source, "competitive-muted"));
  const retailers = textNode("div", undefined, "product-retailers");
  for (const retailer of product.retailer_links || []) {
    const link = textNode("a", "Search " + retailer.label + " ↗");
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
  document.querySelector("#axis-x-label").textContent = axisNames[xMetric];
  document.querySelector("#axis-y-label").textContent = axisNames[yMetric];
  let summary = "0 plotted · " + currencySelect.value;
  if (items.length) {
    summary = items.length + " plotted · " + axisNames[xMetric] + " " +
      formatMetric(Math.min(...items.map((product) => metricValue(product, xMetric))), xMetric) + "–" +
      formatMetric(Math.max(...items.map((product) => metricValue(product, xMetric))), xMetric) +
      " · " + axisNames[yMetric] + " " +
      formatMetric(Math.min(...items.map((product) => metricValue(product, yMetric))), yMetric) + "–" +
      formatMetric(Math.max(...items.map((product) => metricValue(product, yMetric))), yMetric) +
      " · " + currencySelect.value;
  }
  document.querySelector("#map-summary").textContent = summary;
  map.replaceChildren();

  if (!items.length) {
    status.textContent = "No selected products match these filters. Choose competitors from the list.";
    activeProductId = null;
    detail.hidden = true;
    detailEmpty.hidden = false;
    return;
  }
  status.textContent = "";
  const [xMin, xMax] = rangeFor(items, xMetric);
  const [yMin, yMax] = rangeFor(items, yMetric);
  const [sizeMin, sizeMax] = rangeFor(items, "index");
  for (const product of items) {
    const bubble = document.createElement("button");
    bubble.type = "button";
    bubble.className = "competitive-bubble";
    bubble.dataset.productId = product.id;
    bubble.style.left = (8 + (metricValue(product, xMetric) - xMin) / (xMax - xMin) * 84) + "%";
    bubble.style.bottom = (8 + (metricValue(product, yMetric) - yMin) / (yMax - yMin) * 84) + "%";
    const size = 14 + (metricValue(product, "index") - sizeMin) / (sizeMax - sizeMin) * 22;
    bubble.style.setProperty("--bubble-size", size + "px");
    bubble.setAttribute("aria-label",
      product.brand + ", " + product.name + "; " + axisNames[xMetric] + " " +
      formatMetric(metricValue(product, xMetric), xMetric) + "; " + axisNames[yMetric] + " " +
      formatMetric(metricValue(product, yMetric), yMetric) + ". Open product details.");
    bubble.classList.toggle("is-active", product.id === activeProductId);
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
    const description = textNode("span");
    description.append(textNode("strong", product.brand + " · " + product.name));
    description.append(textNode("small",
      (categories[product.category] || product.category) + " · " + product.price_label + " · " + product.quarter));
    label.append(checkbox, description);
    list.append(label);
  }
  if (!visible.length) list.append(textNode("p", "No products match this search and filter.", "competitive-muted"));
  updateSelectionCount();
}

function updateSelectionCount() {
  const visible = filteredProducts();
  const count = visible.filter((product) => selectedIds.has(product.id)).length;
  document.querySelector("#selected-count").textContent = count + " of " + visible.length + " visible selected";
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
    seedSelection();
    document.querySelector("#market-updated").textContent =
      products.length + " latest product snapshots" +
      (payload.updated_at ? " · data updated " + new Date(payload.updated_at).toLocaleDateString() : "");
    renderCompetitorList();
    renderMap();
  } catch (error) {
    status.textContent = error.message || "Could not load competitor snapshots.";
    document.querySelector("#market-updated").textContent = "Market snapshots unavailable";
  }
}

for (const select of [xSelect, ySelect]) {
  select.addEventListener("change", () => {
    const previous = select === xSelect ? ySelect.value : xSelect.value;
    keepAxesDistinct(select, previous);
    renderMap();
  });
}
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
currencySelect.addEventListener("change", () => { renderCompetitorList(); renderMap(); });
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
