"use strict";
(() => {
  const root = document.querySelector(".org-master");
  if (!root) return;
  const $ = id => document.getElementById(id);
  const tabs = [...root.querySelectorAll('[role="tab"]')];
  const keys = new Set(["overview", "tools", "licensing"]);
  const details = $("orgMasterDetails");
  const input = $("licenseCount");
  const next = $("orgMasterContinue");
  const seats = $("masterCalcSeats");
  const formula = $("masterCalcFormula");
  const total = $("annualTotal");
  function openFromUrl() {
    const hash = location.hash.slice(1);
    const value = hash === "employee-tools" ? "tools" : hash;
    const tab = $("tab-" + (keys.has(value) ? value : "overview"));
    tab.click();
  }
  function setView() {
    const active = tabs.find(tab => tab.getAttribute("aria-selected") === "true");
    if (!active) return;
    const id = active.dataset.view;
    root.dataset.orgView = id;
    const hash = "#" + (id === "tools" ? "employee-tools" : id);
    if ((keys.has(location.hash.slice(1)) || location.hash === "#employee-tools" || !location.hash) && location.hash !== hash) {
      history.replaceState(history.state, "", location.pathname + location.search + hash);
    }
  }
  new MutationObserver(setView).observe(root.querySelector('[role="tablist"]'), {subtree:true, attributes:true, attributeFilter:["aria-selected"]});
  addEventListener("hashchange", openFromUrl);
  next.addEventListener("click", () => {
    if (!input.reportValidity()) return;
    details.hidden = false;
    next.setAttribute("aria-expanded", "true");
    $("organizationName").focus();
  });
  function reflectEstimate() {
    formula.hidden = !input.value || !input.validity.valid || total.textContent === "—";
    seats.textContent = input.value;
    total.classList.toggle("long-total", total.textContent.length > 10);
  }
  input.addEventListener("input", reflectEstimate);
  new MutationObserver(reflectEstimate).observe(total, {subtree:true, childList:true, characterData:true});
  reflectEstimate();
  openFromUrl();
  setView();
})();
