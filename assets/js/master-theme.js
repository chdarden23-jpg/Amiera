/* ANEIRA shared-template color preference only.
   Existing Grief and other standalone preferences remain untouched. */
(() => {
  "use strict";
  const root = document.documentElement;
  if (!root.hasAttribute("data-aneira-luxury")) return;

  const MASTER_KEY = "aneira_master_theme";
  const LEGACY_KEY = "aneira_hub_theme";
  const DEFAULT_THEME = "royal-onyx";
  const themes = Object.freeze({
    "royal-onyx": "Royal Onyx",
    "royal-amethyst": "Royal Amethyst",
    "botanical-reserve": "Botanical Reserve",
    "imperial-emerald": "Imperial Emerald",
    "royal-jade": "Royal Jade",
    "sanctuary-sage": "Sanctuary Sage",
    "malachite": "Malachite",
    "hot-baby-pink": "Hot Baby Pink"
  });
  const legacyThemes = Object.freeze({
    charcoal: "royal-onyx",
    amethyst: "royal-amethyst",
    botanical: "botanical-reserve",
    burgundy: "royal-onyx"
  });
  const valid = value => typeof value === "string" && Object.prototype.hasOwnProperty.call(themes, value);

  function readPreference() {
    try {
      const saved = localStorage.getItem(MASTER_KEY);
      if (valid(saved)) return { theme: saved, saved: true, source: "master" };
      const legacy = localStorage.getItem(LEGACY_KEY);
      if (legacy && Object.prototype.hasOwnProperty.call(legacyThemes, legacy)) {
        return { theme: legacyThemes[legacy], saved: false, source: "legacy" };
      }
    } catch (error) {
      return { theme: DEFAULT_THEME, saved: false, source: "unavailable" };
    }
    return { theme: DEFAULT_THEME, saved: false, source: "default" };
  }

  let active = readPreference();
  function syncBrowserColor() {
    const meta = document.querySelector('meta[name="theme-color"]');
    if (!meta) return;
    const tint = getComputedStyle(root).getPropertyValue("--theme-quilt-tint").trim();
    if (/^#[0-9a-f]{6}$/i.test(tint)) meta.setAttribute("content", tint);
  }
  function syncPicker() {
    const picker = document.getElementById("master-theme-picker");
    if (!picker) return;
    picker.querySelectorAll('input[name="aneira-master-theme"]').forEach(input => {
      input.checked = input.value === active.theme;
    });
    const status = document.getElementById("master-theme-status");
    if (!status) return;
    const name = themes[active.theme];
    if (active.saved) status.textContent = name + " is saved on this browser.";
    else if (active.source === "unavailable") status.textContent = name + " is active. This browser could not save your preference.";
    else if (active.source === "legacy") status.textContent = name + " is active using your existing preference. Selecting a theme saves it for the master template.";
    else status.textContent = name + " is active.";
  }
  function apply(preference) {
    active = valid(preference.theme) ? preference : { theme: DEFAULT_THEME, saved: false, source: "default" };
    root.dataset.aneiraCustomerTheme = active.theme;
    if (document.readyState !== "loading") {
      syncBrowserColor();
      syncPicker();
    }
  }

  // Runs in the head before the shared theme sheet paints.
  apply(active);
  function initialize() {
    syncBrowserColor();
    syncPicker();
    const picker = document.getElementById("master-theme-picker");
    if (!picker) return; // No switchers outside My Account.
    picker.addEventListener("change", event => {
      const input = event.target;
      if (!(input instanceof HTMLInputElement) || input.name !== "aneira-master-theme" || !input.checked || !valid(input.value)) return;
      try {
        localStorage.setItem(MASTER_KEY, input.value);
        apply({ theme: input.value, saved: true, source: "master" });
      } catch (error) {
        apply({ theme: input.value, saved: false, source: "unavailable" });
      }
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", initialize, { once: true });
  else initialize();

  // Retain the master selection across same-origin pages, tabs and bfcache
  // restores without touching the legacy key or making a backend claim.
  window.addEventListener("storage", event => {
    if (event.key === MASTER_KEY || event.key === LEGACY_KEY || event.key === null) apply(readPreference());
  });
  window.addEventListener("pageshow", event => {
    if (event.persisted) apply(readPreference());
  });
})();
