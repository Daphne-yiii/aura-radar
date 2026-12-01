"use strict";

const T = (key, fallback, params) => (window.AuraI18n ? window.AuraI18n.t(key, fallback, params) : (fallback || key));
const langMode = () => (window.AuraI18n ? window.AuraI18n.getLang() : "en");

const form = document.querySelector("#brand-form");
const profileStatus = document.querySelector("#profile-status");
const analysisStatus = document.querySelector("#analysis-status");
const availability = document.querySelector("#ai-availability");
const saveButton = document.querySelector("#save-profile");
const deepseekButton = document.querySelector("#generate-deepseek");
const openaiButton = document.querySelector("#generate-openai");
const previewButton = document.querySelector("#generate-preview");
const direction = document.querySelector("#lab-direction");
const resultBox = document.querySelector("#lab-result");

const PROVIDER_PRESETS = {
  deepseek: {
    official: { baseUrl: "https://api.deepseek.com/v1", model: "deepseek-chat", wireApi: "chat_completions" },
    siliconflow: { baseUrl: "https://api.siliconflow.cn/v1", model: "deepseek-ai/DeepSeek-V3", wireApi: "chat_completions" },
  },
  openai: {
    official: { baseUrl: "https://api.openai.com/v1", model: "gpt-4o", wireApi: "responses" },
    openrouter: { baseUrl: "https://openrouter.ai/api/v1", model: "openai/gpt-4o", wireApi: "chat_completions" },
  },
};

const providerInputs = {
  deepseek: {
    presetEl: document.querySelector("#preset-deepseek"),
    advEl: document.querySelector("#adv-deepseek"),
    summaryEl: document.querySelector("#summary-deepseek"),
    baseEl: document.querySelector("#base-deepseek"),
    keyEl: document.querySelector("#key-deepseek"),
    modelEl: document.querySelector("#model-deepseek"),
    wireEl: document.querySelector("#wire-deepseek"),
    badgeEl: document.querySelector("#status-deepseek"),
    presetStorage: "aura_lab_preset_deepseek",
    baseStorage: "aura_lab_base_deepseek",
    keyStorage: "aura_lab_key_deepseek",
    modelStorage: "aura_lab_model_deepseek",
    wireStorage: "aura_lab_wire_deepseek",
    defaultBase: "https://api.deepseek.com/v1",
  },
  openai: {
    presetEl: document.querySelector("#preset-openai"),
    advEl: document.querySelector("#adv-openai"),
    summaryEl: document.querySelector("#summary-openai"),
    baseEl: document.querySelector("#base-openai"),
    keyEl: document.querySelector("#key-openai"),
    modelEl: document.querySelector("#model-openai"),
    wireEl: document.querySelector("#wire-openai"),
    badgeEl: document.querySelector("#status-openai"),
    presetStorage: "aura_lab_preset_openai",
    baseStorage: "aura_lab_base_openai",
    keyStorage: "aura_lab_key_openai",
    modelStorage: "aura_lab_model_openai",
    wireStorage: "aura_lab_wire_openai",
    defaultBase: "https://api.openai.com/v1",
  },
};

const SAMPLE_BRIEFS = {
  barrier: {
    zh: {
      name: "CalmCell 舒颜",
      audience: "敏感泛红肌、医美后修护与精简护肤人群",
      brief: "主打神经酰胺 NP + 积雪草胜肽的温和修护精华，0酒精0香精，解决换季刺痛泛红与功效猛药不耐受痛点，质地清爽不闷痘。",
      category: "skincare",
      currency: "USD",
      price: 36,
      rating: 4.7,
    },
    en: {
      name: "CalmCell Lab",
      audience: "Sensitive-skin & barrier-recovery shoppers",
      brief: "Fragrance-free ceramide + centella peptide barrier serum engineered to calm redness and stinging without greasy residue or harsh actives.",
      category: "skincare",
      currency: "USD",
      price: 36,
      rating: 4.7,
    },
  },
  gourmand: {
    zh: {
      name: "Velvet Pistachio 丝绒开心果",
      audience: "Z 世代与年轻香氛叠涂玩家",
      brief: "低酒精配方发丝与身体两用美食调香氛喷雾，烤开心果、海盐香草与白麝香层次，解决大牌香水易撞香与普通香雾留香太短痛点。",
      category: "fragrance",
      currency: "USD",
      price: 42,
      rating: 4.8,
    },
    en: {
      name: "Velvet Pistachio",
      audience: "Gen Z fragrance-wardrobe & mist layerers",
      brief: "Alcohol-gentle hair & body gourmand mist with toasted pistachio, salted vanilla, and skin musk designed for 6+ hour wear without cloying sweetness.",
      category: "fragrance",
      currency: "USD",
      price: 42,
      rating: 4.8,
    },
  },
  men_spf: {
    zh: {
      name: "ZeroCast 净研男士",
      audience: "18–40 岁通勤男性与控油防晒入门群",
      brief: "二合一轻薄哑光防晒保湿乳 SPF50+，涂后 10 秒速干不泛白、不泛油光，适合剃须后与日常通勤极简两步护理。",
      category: "skincare",
      currency: "USD",
      price: 24,
      rating: 4.6,
    },
    en: {
      name: "ZeroCast Men",
      audience: "18–40 male commuters seeking fast oil-free routines",
      brief: "Weightless 2-in-1 matte UV moisturizer SPF50+ that dries invisible in 10 seconds with zero white cast or post-shave stickiness.",
      category: "skincare",
      currency: "USD",
      price: 24,
      rating: 4.6,
    },
  },
};

let saved = null;
let serverProviders = {
  deepseek: { configured: false, default_model: "deepseek-chat" },
  openai: { configured: false, default_model: "gpt-4.1-mini" },
};
let lastCompetitors = [];
let loading = true;
let saving = false;
let generating = false;
let dirty = false;

function setStatus(el, message, error = false) {
  el.textContent = message;
  el.dataset.error = String(error);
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

function readStored(key, fallback = "") {
  try {
    return localStorage.getItem(key) || fallback;
  } catch {
    return fallback;
  }
}

function writeStored(key, val) {
  try {
    if (val) localStorage.setItem(key, val);
    else localStorage.removeItem(key);
  } catch {
    // ignore storage errors
  }
}

function isProviderReady(pid) {
  const localKey = (providerInputs[pid]?.keyEl?.value || "").trim();
  const envReady = Boolean(serverProviders[pid]?.configured);
  return { ready: Boolean(localKey || envReady), local: Boolean(localKey), env: envReady };
}

function syncProviderBadges() {
  for (const pid of ["deepseek", "openai"]) {
    const ui = providerInputs[pid];
    const st = isProviderReady(pid);
    if (!ui.badgeEl) continue;
    ui.badgeEl.classList.toggle("is-ready", st.ready);
    if (st.local) {
      ui.badgeEl.textContent = T("lab.api_ready_local", "Local Key Ready");
    } else if (st.env) {
      ui.badgeEl.textContent = T("lab.api_ready_env", "Server Env Ready");
    } else {
      ui.badgeEl.textContent = T("lab.api_need_key", "Key needed");
    }
    if (ui.summaryEl) {
      const b = (ui.baseEl?.value || ui.defaultBase).trim();
      const m = (ui.modelEl?.value || "").trim();
      const w = ui.wireEl?.value === "responses" ? "Responses" : "Chat Completions";
      ui.summaryEl.textContent = `${b} · ${m} · ${w}`;
    }
  }
  const anyReady = isProviderReady("deepseek").ready || isProviderReady("openai").ready;
  availability.textContent = anyReady
    ? T("lab.ai_ready", "DeepSeek / OpenAI is ready, or run the smart local preview anytime.")
    : T("lab.ai_missing", "Enter a DeepSeek or OpenAI key above to enable LLM synthesis, or run the smart local preview.");
}

function updateControls() {
  const ready = Boolean(saved && !loading && !saving && !generating && !dirty);
  saveButton.disabled = loading || saving || generating;
  direction.disabled = generating;
  deepseekButton.disabled = !ready || !isProviderReady("deepseek").ready;
  openaiButton.disabled = !ready || !isProviderReady("openai").ready;
  previewButton.disabled = !ready;
  syncProviderBadges();
}

function plot(profile, competitors) {
  const region = document.querySelector("#lab-map");
  const caption = document.querySelector("#map-caption");
  region.replaceChildren();
  const peers = competitors || [];
  const activeCurrency = profile?.currency || form.elements.namedItem("currency")?.value || "USD";
  if (!profile && !peers.length) return;

  caption.textContent = profile
    ? T("lab.plot_caption", "Your target versus live & curated retail benchmarks in the same category (FX-converted when needed).")
    : T("lab.default_map_caption", "Live category retail distribution shown below (dashed lines = category avg); save your brief to plot your target ◆.");

  const own = profile ? { brand: profile.name, price: profile.price, rating: profile.rating } : null;
  const allPoints = own ? [...peers, own] : [...peers];
  const maxPrice = Math.max(20, Math.ceil(Math.max(...allPoints.map((p) => p.price)) / 5) * 5);
  const amount = new Intl.NumberFormat(undefined, { style: "currency", currency: activeCurrency });
  const frame = node("div", undefined, "lab-plot-frame");
  frame.setAttribute("aria-hidden", "true");
  const chart = node("div", undefined, "lab-chart");
  const graph = node("div", undefined, "lab-plot");
  const ratings = node("div", undefined, "lab-scale lab-scale-y");
  ratings.append(...[5, 4, 3, 2, 1].map((n) => node("span", String(n))));
  const prices = node("div", undefined, "lab-scale lab-scale-x");
  prices.append(...[0, .5, 1].map((n) => node("span", amount.format(n * maxPrice))));

  if (peers.length) {
    const avgPrice = peers.reduce((s, p) => s + p.price, 0) / peers.length;
    const avgRating = peers.reduce((s, p) => s + p.rating, 0) / peers.length;
    const avgX = node("span", undefined, "lab-avg-x");
    avgX.style.left = `${(avgPrice / maxPrice) * 100}%`;
    avgX.title = `Avg ${amount.format(avgPrice)}`;
    const avgY = node("span", undefined, "lab-avg-y");
    avgY.style.bottom = `${((avgRating - 1) / 4) * 100}%`;
    avgY.title = `Avg ${avgRating.toFixed(2)}/5`;
    graph.append(avgX, avgY);
  }

  for (const product of allPoints) {
    const dot = node("span", undefined, product === own ? "lab-dot lab-dot-own" : "lab-dot");
    dot.style.left = `${(product.price / maxPrice) * 100}%`;
    dot.style.bottom = `${((product.rating - 1) / 4) * 100}%`;
    dot.title = `${product.brand}${product.name ? " / " + product.name : ""} · ${amount.format(product.price)} · ${product.rating}/5`;
    graph.append(dot);
  }

  chart.append(ratings, graph, prices, node("span", T("lab.axis_price", "Price ({currency})", { currency: activeCurrency }), "lab-axis-x"));
  frame.append(node("span", T("lab.axis_rating", "Rating / 5"), "lab-axis-y"), chart);
  region.append(frame);

  if (own) {
    const legend = node("p", undefined, "lab-legend");
    legend.append(node("strong", `◆ ${profile.name}`), ` ${T("lab.target_label", "target")} · ${amount.format(profile.price)} · ${profile.rating}/5`);
    region.append(legend);
  }
  if (!peers.length) {
    region.append(node("p", T("lab.no_peers", "No products are available for this category and currency."), "lab-muted"));
    return;
  }
  const listNode = node("details", undefined, "lab-peers");
  const list = node("ul");
  list.append(...peers.map((p) => node("li", `${p.brand} / ${p.name} · ${amount.format(p.price)} · ${p.rating}/5 · ${p.quarter}`)));
  listNode.append(node("summary", T("lab.peers_summary", "● {n} retail product snapshots", { n: peers.length })), list);
  region.append(listNode);
}

function renderProfile(payload) {
  saved = payload.profile;
  if (payload.ai_providers) serverProviders = payload.ai_providers;
  lastCompetitors = payload.competitors || [];
  if (saved) {
    for (const [name, value] of Object.entries(saved)) {
      const field = form.elements.namedItem(name);
      if (field) field.value = value;
    }
  }
  plot(saved, lastCompetitors);
  updateControls();
}

function buildStrategyCard(title, items, fallbackText, extraClass = "") {
  const card = node("section", undefined, `lab-strat-card ${extraClass}`.trim());
  card.append(node("h4", title));
  if (items && items.length) {
    const ul = node("ul");
    for (const item of items) ul.append(node("li", item));
    card.append(ul);
  } else if (fallbackText) {
    card.append(node("p", fallbackText));
  }
  return card;
}

function renderResult(payload) {
  const result = payload.result;
  let engineLabel = T("lab.engine_rules", "Smart local preview");
  if (payload.engine === "deepseek") engineLabel = T("lab.engine_deepseek", "DeepSeek AI analysis");
  else if (payload.engine === "openai") engineLabel = T("lab.engine_openai", "OpenAI analysis");

  const head = node("div", undefined, "lab-result-head");
  const badges = node("div", undefined, "lab-result-badges");
  badges.append(
    node("span", engineLabel, "lab-pill is-primary"),
    node("span", payload.mode, "lab-pill"),
  );
  head.append(badges, node("h3", result.title));
  if (result.verdict) {
    head.append(node("p", result.verdict, "lab-result-verdict"));
  } else {
    head.append(node("p", result.opportunity, "lab-result-verdict"));
  }
  resultBox.append(head);

  const grid = node("div", undefined, "lab-strategy-grid");
  const oppList = result.opportunity_points?.length ? result.opportunity_points : [result.opportunity];
  const hookList = result.hook_points?.length ? result.hook_points : (result.hook ? [result.hook] : []);
  const riskList = result.risk_points?.length ? result.risk_points : (result.risk_watch ? [result.risk_watch] : []);
  const valList = result.validation_steps?.length ? result.validation_steps : [result.validation];

  grid.append(
    buildStrategyCard(T("lab.card_opp", "Positioning & Competitor Strike"), oppList, result.opportunity),
    buildStrategyCard(T("lab.card_hook", "Selling Hook, Formula & Copy"), hookList, result.hook, "is-accent"),
    buildStrategyCard(T("lab.card_risk", "Pitfalls & Bad-Review Traps"), riskList, result.risk_watch, "is-warn"),
    buildStrategyCard(T("lab.card_val", "7-Day Validation Checklist"), valList, result.validation),
  );
  resultBox.append(grid);

  if (result.limitation) {
    const limitNote = node("p", undefined, "lab-limit-note");
    limitNote.append(node("strong", T("lab.limitation", "Evidence limitation") + ": "), result.limitation);
    resultBox.append(limitNote);
  }

  if (!payload.evidence || payload.evidence.length === 0) return;
  resultBox.append(node("h4", T("lab.evidence_used", "Evidence used"), "lab-ev-heading"));
  const evGrid = node("div", undefined, "lab-evidence-grid");
  for (const item of payload.evidence) {
    const card = node("article", undefined, "lab-ev-card");
    const top = node("div", undefined, "lab-ev-top");
    top.append(node("span", item.kind, "lab-ev-kind"));
    if (item.url) {
      const link = node("a", `${item.label} ↗`);
      link.href = item.url;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      top.append(link);
    } else {
      top.append(node("strong", item.label));
    }
    card.append(top, node("p", item.summary));
    evGrid.append(card);
  }
  resultBox.append(evGrid);
}

function applyPreset(pid, presetName) {
  const ui = providerInputs[pid];
  const spec = PROVIDER_PRESETS[pid]?.[presetName];
  if (!ui || !spec) return;
  if (ui.baseEl) {
    ui.baseEl.value = spec.baseUrl;
    writeStored(ui.baseStorage, spec.baseUrl);
  }
  if (ui.modelEl) {
    ui.modelEl.value = spec.model;
    writeStored(ui.modelStorage, spec.model);
  }
  if (ui.wireEl) {
    ui.wireEl.value = spec.wireApi;
    writeStored(ui.wireStorage, spec.wireApi);
  }
  syncProviderBadges();
}

for (const pid of ["deepseek", "openai"]) {
  const ui = providerInputs[pid];
  if (ui.presetEl) {
    const savedPreset = readStored(ui.presetStorage, "official");
    if ([...ui.presetEl.options].some((o) => o.value === savedPreset)) {
      ui.presetEl.value = savedPreset;
    }
    ui.presetEl.addEventListener("change", () => {
      const val = ui.presetEl.value;
      writeStored(ui.presetStorage, val);
      if (val === "custom") {
        if (ui.advEl) ui.advEl.open = true;
      } else {
        applyPreset(pid, val);
        if (ui.advEl) ui.advEl.open = false;
      }
      updateControls();
    });
  }
  if (ui.baseEl) {
    ui.baseEl.value = readStored(ui.baseStorage, ui.defaultBase);
    ui.baseEl.addEventListener("input", () => {
      writeStored(ui.baseStorage, ui.baseEl.value.trim());
      if (ui.presetEl) {
        ui.presetEl.value = "custom";
        writeStored(ui.presetStorage, "custom");
      }
      syncProviderBadges();
    });
  }
  if (ui.keyEl) {
    ui.keyEl.value = readStored(ui.keyStorage, "");
    ui.keyEl.addEventListener("input", () => {
      const val = ui.keyEl.value.trim();
      writeStored(ui.keyStorage, val);
      if (pid === "openai" && val.startsWith("sk-or-v1-") && ui.presetEl && ui.presetEl.value === "official") {
        ui.presetEl.value = "openrouter";
        writeStored(ui.presetStorage, "openrouter");
        applyPreset("openai", "openrouter");
      }
      updateControls();
    });
  }
  if (ui.modelEl) {
    const savedModel = readStored(ui.modelStorage, "");
    if (savedModel) ui.modelEl.value = savedModel;
    ui.modelEl.addEventListener("input", () => {
      writeStored(ui.modelStorage, ui.modelEl.value.trim());
      syncProviderBadges();
    });
  }
  if (ui.wireEl) {
    const savedWire = readStored(ui.wireStorage, "");
    if (savedWire && [...ui.wireEl.options].some((o) => o.value === savedWire)) {
      ui.wireEl.value = savedWire;
    }
    ui.wireEl.addEventListener("change", () => {
      writeStored(ui.wireStorage, ui.wireEl.value);
      syncProviderBadges();
    });
  }
}

document.querySelectorAll("[data-reset-base]").forEach((btn) => {
  btn.addEventListener("click", () => {
    const ui = providerInputs[btn.dataset.resetBase];
    if (!ui?.baseEl) return;
    ui.baseEl.value = ui.defaultBase;
    writeStored(ui.baseStorage, ui.defaultBase);
  });
});

document.querySelectorAll("[data-toggle-key]").forEach((btn) => {
  btn.addEventListener("click", () => {
    const ui = providerInputs[btn.dataset.toggleKey];
    if (!ui?.keyEl) return;
    const isHidden = ui.keyEl.type === "password";
    ui.keyEl.type = isHidden ? "text" : "password";
    btn.textContent = isHidden ? T("lab.hide_key", "Hide") : T("lab.show_key", "Show");
  });
});

document.querySelectorAll("#lab-presets button[data-preset]").forEach((btn) => {
  btn.addEventListener("click", () => {
    const pack = SAMPLE_BRIEFS[btn.dataset.preset];
    if (!pack) return;
    const sample = pack[langMode() === "zh" ? "zh" : "en"];
    for (const [k, v] of Object.entries(sample)) {
      const el = form.elements.namedItem(k);
      if (el) el.value = v;
    }
    dirty = true;
    setStatus(profileStatus, T("lab.dirty", "Save your changes to use the updated profile."));
    setStatus(analysisStatus, "");
    resultBox.replaceChildren();
    updateControls();
  });
});

form.addEventListener("input", () => {
  dirty = true;
  setStatus(profileStatus, T("lab.dirty", "Save your changes to use the updated profile."));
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
  setStatus(profileStatus, T("lab.saving", "Saving…"));
  try {
    renderProfile(await api("profile", "PUT", data));
    dirty = false;
    setStatus(profileStatus, T("lab.saved_ok", "Brand profile saved."));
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

async function generate(preview, provider = "openai") {
  if (!saved || generating || dirty || saving) return;
  generating = true;
  updateControls();
  resultBox.replaceChildren();
  form.querySelectorAll("input, select, textarea").forEach((input) => { input.disabled = true; });
  setStatus(analysisStatus, preview ? T("lab.prep_preview", "Preparing preview…") : T("lab.prep_ai", "Generating analysis…"));
  try {
    const ui = providerInputs[provider];
    const body = {
      mode: direction.value,
      preview,
      provider,
      lang: langMode(),
    };
    if (!preview && ui) {
      const b = (ui.baseEl?.value || "").trim();
      const k = (ui.keyEl?.value || "").trim();
      const m = (ui.modelEl?.value || "").trim();
      const w = (ui.wireEl?.value || "").trim();
      if (b) body.base_url = b;
      if (k) body.api_key = k;
      if (m) body.model = m;
      if (w) body.wire_api = w;
    }
    renderResult(await api("generate", "POST", body));
    setStatus(analysisStatus, "");
  } catch (error) {
    setStatus(analysisStatus, error.message, true);
  } finally {
    generating = false;
    form.querySelectorAll("input, select, textarea").forEach((input) => { input.disabled = false; });
    updateControls();
  }
}

deepseekButton.addEventListener("click", () => generate(false, "deepseek"));
openaiButton.addEventListener("click", () => generate(false, "openai"));
previewButton.addEventListener("click", () => generate(true, "openai"));
direction.addEventListener("change", () => {
  resultBox.replaceChildren();
  setStatus(analysisStatus, "");
});

window.AuraI18n?.onChange(() => {
  plot(saved, lastCompetitors);
  updateControls();
});

updateControls();
const initialInputs = [...form.querySelectorAll("input, select, textarea")];
initialInputs.forEach((input) => { input.disabled = true; });
const initCat = form.elements.namedItem("category")?.value || "skincare";
const initCur = form.elements.namedItem("currency")?.value || "USD";
api(`profile?category=${encodeURIComponent(initCat)}&currency=${encodeURIComponent(initCur)}`)
  .then(renderProfile)
  .catch((error) => {
    availability.textContent = "AI configuration unavailable.";
    setStatus(profileStatus, error.message, true);
  })
  .finally(() => {
    loading = false;
    initialInputs.forEach((input) => { input.disabled = false; });
    updateControls();
  });
