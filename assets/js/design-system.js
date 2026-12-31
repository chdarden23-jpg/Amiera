(() => {
  "use strict";

  const componentNames = [
    "aneira-atmosphere",
    "aneira-header",
    "aneira-navigation",
    "aneira-chamber",
    "aneira-card",
    "aneira-button",
    "aneira-form",
    "aneira-field",
    "aneira-dropdown",
    "aneira-selection-controls",
    "aneira-interactive-control",
    "aneira-divider",
    "aneira-footer"
  ];

  for (const name of componentNames) {
    if (!customElements.get(name)) customElements.define(name, class extends HTMLElement {});
  }

  function wrap(element, componentName) {
    if (!element.parentNode || element.parentElement?.localName === componentName) return;
    const component = document.createElement(componentName);
    element.parentNode.insertBefore(component, element);
    component.append(element);
  }

  function ensurePrimaryLinks(nav) {
    const primaryLinks = [
      ["/", "Home"],
      ["/all-tools", "Tools"],
      ["/organizations", "Resources"],
      ["/my-account", "My Account"]
    ];
    const existing = new Set([...nav.querySelectorAll("a[href]")].map((link) =>
      new URL(link.href, window.location.href).pathname.replace(/\/+$/, "") || "/"
    ));

    for (const [href, label] of primaryLinks) {
      if (existing.has(href)) continue;
      const link = document.createElement("a");
      link.href = href;
      link.textContent = label;
      nav.append(link);
    }
  }

  const atmosphere = document.createElement("aneira-atmosphere");
  atmosphere.setAttribute("aria-hidden", "true");
  document.body.prepend(atmosphere);

  document.querySelectorAll(".site-header").forEach((header) => wrap(header, "aneira-header"));
  document.querySelectorAll(".primary-nav").forEach((nav) => {
    ensurePrimaryLinks(nav);
    wrap(nav, "aneira-navigation");
  });
  document.querySelectorAll(".dark-section").forEach((chamber) => wrap(chamber, "aneira-chamber"));
  document.querySelectorAll(".content-card").forEach((card) => wrap(card, "aneira-card"));
  document.querySelectorAll(".button, .lotus-button, button").forEach((button) => wrap(button, "aneira-button"));
  document.querySelectorAll("form").forEach((form) => wrap(form, "aneira-form"));
  document.querySelectorAll("input:not([type=button]):not([type=submit]):not([type=reset]), textarea").forEach((field) => wrap(field, "aneira-field"));
  document.querySelectorAll("select").forEach((select) => wrap(select, "aneira-dropdown"));
  document.querySelectorAll(".segmented-tabs").forEach((controls) => wrap(controls, "aneira-selection-controls"));
  document.querySelectorAll('input[type=checkbox], input[type=radio], input[type=range]').forEach((control) => wrap(control, "aneira-interactive-control"));
  document.querySelectorAll("hr").forEach((divider) => wrap(divider, "aneira-divider"));
  document.querySelectorAll(".site-footer").forEach((footer) => wrap(footer, "aneira-footer"));
})();
