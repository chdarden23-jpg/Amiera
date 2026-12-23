(() => {
  "use strict";
  const root = document.documentElement;
  const opener = document.querySelector("#dc-change");
  const dialog = document.querySelector("#dc-colors");
  const status = document.querySelector("#dc-color-status");
  const options = Array.from(dialog.querySelectorAll(".dc-option"));
  const meta = document.querySelector('meta[name="theme-color"]');
  const imgCache = new Map();
  let persisted = root.dataset.dcAppearance;
  let target = persisted;
  let saved = Promise.resolve();
  let request = 0;
  function prime(theme) {
    if (!imgCache.has(theme)) {
      const images = [theme + "-controls.png", "approved-" + theme + "-gold.jpg"].map(filename => {
        const img = new Image();
        img.src = "/static/checkin-themes/" + filename;
        return img.decode();
      });
      imgCache.set(theme, Promise.all(images).catch(error => { imgCache.delete(theme); throw error; }));
    }
    return imgCache.get(theme);
  }
  function activate(theme) {
    root.dataset.dcAppearance = theme;
    // Owner artwork pages inherit the selected application theme for browser
    // chrome. Keep the saved appearance and every native control unchanged.
    if (meta && !root.hasAttribute("data-owner-viewport")) meta.content = theme === "sapphire" ? "#01143f" : "#49002b";
    for (const button of options) button.setAttribute("aria-pressed",String(button.dataset.color === theme));
  }
  activate(persisted);
  const other = persisted === "rose" ? "sapphire" : "rose";
  const preload = () => { void prime(other).catch(() => {}); };
  if (document.readyState === "complete") preload();
  else window.addEventListener("load",preload,{once:true});
  opener.addEventListener("click",() => { status.textContent = ""; dialog.showModal(); });
  dialog.addEventListener("click",event => { if (event.target === dialog) dialog.close(); });
  dialog.addEventListener("close",() => opener.focus({preventScroll:true}));
  options.forEach(button => button.addEventListener("click",async () => {
    const theme = button.dataset.color;
    if (!["rose","sapphire"].includes(theme)) return;
    const order = ++request;
    target = theme;
    try { await prime(theme); }
    catch { if (order === request) status.textContent = "Couldn’t load that appearance. Please try again."; return; }
    if (order !== request) return;
    activate(theme);
    status.textContent = "";
    saved = saved.catch(() => {}).then(async () => {
      if (theme === persisted) return;
      const response = await fetch("/api/private-dashboard/check-in-appearance", {
        method:"PUT",credentials:"same-origin",headers:{"Content-Type":"application/json"},body:JSON.stringify({theme}),
      });
      if (!response.ok || (await response.json()).theme !== theme) throw Error("Could not save the appearance");
      persisted = theme;
    });
    try {
      await saved;
      if (order === request && target === persisted && dialog.open) dialog.close();
    } catch {
      if (order === request) {
        activate(persisted);
        status.textContent = "Couldn’t save your appearance. Please try again.";
      }
    }
  }));
})();
