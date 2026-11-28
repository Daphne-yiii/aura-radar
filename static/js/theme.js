/* Aura Radar — adaptive system light/dark + manual theme switcher */
(function () {
  "use strict";
  const STORAGE_KEY = "aura-radar-theme";
  const VALID = new Set(["auto", "light", "dark"]);
  const media = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;

  function readMode() {
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      return VALID.has(saved) ? saved : "auto";
    } catch {
      return "auto";
    }
  }

  function resolveTheme(mode) {
    if (mode === "dark" || mode === "light") return mode;
    return media && media.matches ? "dark" : "light";
  }

  function syncButtons(mode) {
    document.querySelectorAll("[data-theme-option]").forEach((btn) => {
      const active = btn.dataset.themeOption === mode;
      btn.setAttribute("aria-pressed", String(active));
      btn.classList.toggle("is-active", active);
    });
  }

  function applyTheme(mode, persist = false) {
    const safeMode = VALID.has(mode) ? mode : "auto";
    const resolved = resolveTheme(safeMode);
    const root = document.documentElement;
    root.dataset.themeMode = safeMode;
    root.dataset.theme = resolved;
    root.style.colorScheme = resolved;
    if (persist) {
      try {
        localStorage.setItem(STORAGE_KEY, safeMode);
      } catch {}
    }
    syncButtons(safeMode);
  }

  applyTheme(readMode(), false);

  if (media) {
    const onSystemChange = () => {
      if (readMode() === "auto") applyTheme("auto", false);
    };
    if (typeof media.addEventListener === "function") {
      media.addEventListener("change", onSystemChange);
    } else if (typeof media.addListener === "function") {
      media.addListener(onSystemChange);
    }
  }

  document.addEventListener("DOMContentLoaded", () => syncButtons(readMode()));
  document.addEventListener("click", (event) => {
    const btn = event.target.closest("[data-theme-option]");
    if (!btn) return;
    applyTheme(btn.dataset.themeOption, true);
  });
})();
