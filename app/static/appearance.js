"use strict";

(() => {
  const key = "stat117.appearance";
  const themes = new Set(["default", "plant", "cozy", "light", "dark", "blue", "lavender", "amber"]);
  let theme = "default";
  try {
    const saved = localStorage.getItem(key);
    if (themes.has(saved)) theme = saved;
  } catch {
    // The default is available when storage is blocked.
  }
  document.documentElement.dataset.theme = theme;
  document.addEventListener("DOMContentLoaded", () => {
    const picker = document.querySelector("[data-appearance]");
    if (!picker) return;
    picker.value = theme;
    picker.addEventListener("change", () => {
      if (!themes.has(picker.value)) return;
      document.documentElement.dataset.theme = picker.value;
      try {
        localStorage.setItem(key, picker.value);
      } catch {
        // A choice still works for this page.
      }
    });
    window.addEventListener("pageshow", (event) => {
      if (!event.persisted) return;
      try {
        const saved = localStorage.getItem(key);
        const current = themes.has(saved) ? saved : "default";
        picker.value = current;
        document.documentElement.dataset.theme = current;
      } catch {}
    });
  });
})();
