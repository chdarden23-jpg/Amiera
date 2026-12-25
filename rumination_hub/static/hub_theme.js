(function () {
const root = document.getElementById("rumination-hub");
const saved = localStorage.getItem("aneira_hub_theme");
if (saved) root.setAttribute("data-aneira-theme", saved);
document.querySelectorAll("#rumination-hub .theme-pill").forEach((btn) => {
btn.setAttribute("aria-pressed", String(btn.dataset.theme === root.getAttribute("data-aneira-theme")));
btn.addEventListener("click", () => {
const t = btn.dataset.theme;
root.setAttribute("data-aneira-theme", t);
localStorage.setItem("aneira_hub_theme", t);
document.querySelectorAll("#rumination-hub .theme-pill").forEach((b) =>
b.setAttribute("aria-pressed", String(b.dataset.theme === t))
);
});
});
})();
