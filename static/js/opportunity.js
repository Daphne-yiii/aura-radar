"use strict";

const T = (key, fallback, params) => (window.AuraI18n ? window.AuraI18n.t(key, fallback, params) : (fallback || key));
const form = document.querySelector("#brand-form");
const profileStatus = document.querySelector("#profile-status");
const analysisStatus = document.querySelector("#analysis-status");
const availability = document.querySelector("#ai-availability");
const saveButton = document.querySelector("#save-profile");
const aiButton = document.querySelector("#generate-ai");
const previewButton = document.querySelector("#generate-preview");
const direction = document.querySelector("#lab-direction");
const resultBox = document.querySelector("#lab-result");
let saved = null;
let configured = false;
let loading = true;
let saving = false;
let generating = false;
let dirty = false;

function setStatus(node, message, error = false) {
  node.textContent = message;
  node.dataset.error = String(error);
}

async function api(path, method = "GET", data) {
  const response = await fetch("/api/opportunity/" + path, {
    method,
    headers: data ? { "Content-Type": "application/json" } : {},
    body: data ? JSON.stringify(data) : undefined,
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(payload.error || "Request failed. Please retry.");
    error.fields = payload.fields;
    throw error;
  }
  return payload;
}

function node(tag, text, className) {
  const result = document.createElement(tag);
  if (text !== undefined) result.textContent = text;
  if (className) result.className = className;
  return result;
}

function updateControls() {
  const ready = saved && !loading && !saving && !generating && !dirty;
  saveButton.disabled = loading || saving || generating;
  direction.disabled = generating;
  aiButton.disabled = !ready || !configured;
  previewButton.disabled = !ready;
}

function plot(profile, competitors) {
  const region = document.querySelector("#lab-map");
  const caption = document.querySelector("#map-caption");
  region.replaceChildren();
  if (!profile) return;
  caption.textContent = "Your target versus curated retail observations in the same category and currency.";
  const own = { brand: profile.name, price: profile.price, rating: profile.rating };
  const maxPrice = Math.ceil(Math.max(own.price, ...competitors.map((p) => p.price)) / 5) * 5;
  const amount = new Intl.NumberFormat(undefined, { style: "currency", currency: profile.currency });
  const frame = node("div", undefined, "lab-plot-frame");
  frame.setAttribute("aria-hidden", "true");
  const chart = node("div", undefined, "lab-chart");
  const graph = node("div", undefined, "lab-plot");
  const ratings = node("div", undefined, "lab-scale lab-scale-y");
  ratings.append(...[5, 4, 3, 2, 1].map((n) => node("span", String(n))));
  const prices = node("div", undefined, "lab-scale lab-scale-x");
  prices.append(...[0, .5, 1].map((n) => node("span", amount.format(n * maxPrice))));
  for (const product of [...competitors, own]) {
    const dot = node("span", undefined, product === own ? "lab-dot lab-dot-own" : "lab-dot");
    dot.style.left = `${product.price / maxPrice * 100}%`;
    dot.style.bottom = `${(product.rating - 1) / 4 * 100}%`;
    dot.title = `${product.brand}${product.name ? " / " + product.name : ""} · ${amount.format(product.price)} · ${product.rating}/5`;
    graph.append(dot);
  }
  chart.append(ratings, graph, prices, node("span", `Price (${profile.currency})`, "lab-axis-x"));
  frame.append(node("span", "Rating / 5", "lab-axis-y"), chart);
  const legend = node("p", undefined, "lab-legend");
  legend.append(node("strong", `◆ ${profile.name}`), ` target · ${amount.format(profile.price)} · ${profile.rating}/5`);
  region.append(frame, legend);
  if (!competitors.length) {
    region.append(node("p", "No products are available for this category and currency.", "lab-muted"));
    return;
  }
  const peers = node("details", undefined, "lab-peers");
  const list = node("ul");
  list.append(...competitors.map((p) => node("li", `${p.brand} / ${p.name} · ${amount.format(p.price)} · ${p.rating}/5 · ${p.quarter}`)));
  peers.append(node("summary", `● ${competitors.length} retail product snapshots`), list);
  region.append(peers);
}

function renderProfile(payload) {
  saved = payload.profile;
  configured = payload.ai_configured;
  if (saved) {
    for (const [name, value] of Object.entries(saved)) form.elements.namedItem(name).value = value;
  }
  availability.textContent = configured
    ? T("lab.ai_ready", "Generating with AI sends your saved brief and selected market evidence to OpenAI.")
    : T("lab.ai_missing", "AI requires OPENAI_API_KEY and AURA_OPENAI_MODEL on the server. The rules-based preview is available.");
  plot(saved, payload.competitors);
}

function renderResult(payload) {
  const result = payload.result;
  resultBox.append(node("p", `${payload.mode} · ${payload.engine === "ai" ? "AI analysis" : "Rules-based preview"}`, "lab-muted lab-small"),
    node("h3", result.title), node("p", result.opportunity));
  for (const [label, text] of [
    [T("lab.validation", "Validation experiment"), result.validation],
    [T("lab.limitation", "Evidence limitation"), result.limitation],
  ]) {
    const line = node("p");
    line.append(node("strong", label), " — ", text);
    resultBox.append(line);
  }
  if (payload.evidence.length === 0) return;
  const list = node("ul");
  for (const item of payload.evidence) {
    const line = node("li", `${item.kind} · `);
    if (item.url) {
      const link = node("a", item.label);
      link.href = item.url;
      line.append(link);
    } else {
      line.append(item.label);
    }
    line.append(node("p", item.summary, "lab-muted lab-small"));
    list.append(line);
  }
  resultBox.append(node("h3", T("lab.evidence_used", "Evidence used")), list);
}

form.addEventListener("input", () => {
  dirty = true;
  setStatus(profileStatus, "Save your changes to use the updated profile.");
  setStatus(analysisStatus, "");
  resultBox.replaceChildren();
  updateControls();
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (loading || saving || generating) return;
  const fields = new FormData(form);
  const data = Object.fromEntries(fields);
  data.price = Number(data.price);
  data.rating = Number(data.rating);
  const inputs = [...form.querySelectorAll("input, select, textarea")];
  inputs.forEach((input) => {
    input.disabled = true;
    input.removeAttribute("aria-invalid");
  });
  saving = true;
  updateControls();
  setStatus(profileStatus, "Saving…");
  try {
    renderProfile(await api("profile", "PUT", data));
    dirty = false;
    setStatus(profileStatus, "Brand profile saved.");
  } catch (error) {
    const errors = Object.entries(error.fields || {});
    for (const [name] of errors) form.elements.namedItem(name).setAttribute("aria-invalid", "true");
    setStatus(profileStatus, errors.length ? errors.map(([name, message]) => `${name}: ${message}`).join(" ") : error.message, true);
  } finally {
    saving = false;
    inputs.forEach((input) => { input.disabled = false; });
    updateControls();
  }
});

async function generate(preview) {
  if (!saved || generating || dirty || saving) return;
  generating = true;
  updateControls();
  resultBox.replaceChildren();
  form.querySelectorAll("input, select, textarea").forEach((input) => { input.disabled = true; });
  setStatus(analysisStatus, preview ? "Preparing preview…" : "Generating analysis…");
  try {
    renderResult(await api("generate", "POST", { mode: direction.value, preview }));
    setStatus(analysisStatus, "");
  } catch (error) {
    setStatus(analysisStatus, error.message, true);
  } finally {
    generating = false;
    form.querySelectorAll("input, select, textarea").forEach((input) => { input.disabled = false; });
    updateControls();
  }
}

aiButton.addEventListener("click", () => generate(false));
previewButton.addEventListener("click", () => generate(true));
direction.addEventListener("change", () => {
  resultBox.replaceChildren();
  setStatus(analysisStatus, "");
});
updateControls();
const initialInputs = [...form.querySelectorAll("input, select, textarea")];
initialInputs.forEach((input) => { input.disabled = true; });
api("profile").then(renderProfile).catch((error) => {
  availability.textContent = "AI configuration unavailable.";
  setStatus(profileStatus, error.message, true);
}).finally(() => {
  loading = false;
  initialInputs.forEach((input) => { input.disabled = false; });
  updateControls();
});
