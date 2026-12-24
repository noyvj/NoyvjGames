/* Continuum, Desktop page only -- R4-COPC-6: Ctrl+K (Command+K on a Mac) opens a command palette that jumps to a
 * research node, building, citizen, heritage site or era by name. Type, Up/Down, Enter; Escape closes.
 */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT !== "pc" || !window.ContinuumUI) return;
  const UI = window.ContinuumUI;
  let win = null, input = null, list = null, items = [], shown = [], active = 0;

  function build() {
    if (win) return;
    win = UI.dialog({ id: "cx-palette", title: "Search", className: "cx-overlay--top" });
    input = document.createElement("input");
    input.type = "text";
    input.className = "cx-search";
    input.autocomplete = "off";
    input.setAttribute("role", "combobox");
    input.setAttribute("aria-label", "Search buildings, research, citizens, heritage sites and eras");
    input.setAttribute("aria-controls", "cx-palette-list");
    input.setAttribute("aria-expanded", "true");
    input.placeholder = "Building, research, person, era\u2026";
    list = UI.el("ul", "cx-options");
    list.id = "cx-palette-list";
    list.setAttribute("role", "listbox");
    win.body.append(input, list);
    input.addEventListener("input", () => { active = 0; draw(); });
    input.addEventListener("keydown", (e) => {
      if (e.key === "ArrowDown" || e.key === "ArrowUp") {
        e.preventDefault();
        if (shown.length) active = (active + (e.key === "ArrowDown" ? 1 : -1) + shown.length) % shown.length;
        mark();
      } else if (e.key === "Enter") {
        e.preventDefault();
        if (shown[active]) pick(shown[active]);
      }
    });
  }

  function draw() {
    const words = input.value.toLowerCase().split(/\s+/).filter(Boolean);
    shown = items.filter((i) => {
      const hay = (i.name + " " + i.kind + " " + i.detail).toLowerCase();
      return words.every((w) => hay.includes(w));
    }).slice(0, 40);
    list.textContent = "";
    shown.forEach((item, index) => {
      const li = UI.el("li", "cx-option");
      li.id = "cx-option-" + index;
      li.setAttribute("role", "option");
      li.append(UI.el("span", null, item.name), UI.el("span", "cx-dim", item.kind + " \u00b7 " + item.detail));
      li.addEventListener("click", () => pick(item));
      list.appendChild(li);
    });
    if (!shown.length) list.appendChild(UI.el("li", "cx-dim", "Nothing by that name."));
    mark();
  }

  function mark() {
    [...list.querySelectorAll("[role=option]")].forEach((li, i) => li.setAttribute("aria-selected", i === active ? "true" : "false"));
    const now = list.querySelector("#cx-option-" + active);
    if (now) { input.setAttribute("aria-activedescendant", now.id); now.scrollIntoView({ block: "nearest" }); }
    else input.removeAttribute("aria-activedescendant");
  }

  function openPanel(panelId, toggleId, text) {
    const panel = document.getElementById(panelId);
    const toggle = document.getElementById(toggleId);
    if (panel && panel.hidden && toggle) toggle.click();
    setTimeout(() => {
      const found = panel && [...panel.querySelectorAll("h3, li, strong, p, span")].find((n) => n.textContent.includes(text));
      if (found) found.scrollIntoView({ block: "center" });
    }, 200);
  }

  function pick(item) {
    win.close();
    if (item.kind === "Building") {
      const spot = (UI.json("inspect_station_list") || []).find((s) => s.id === item.id);
      if (spot && window.ContinuumCamera && window.ContinuumCamera.lookAt) window.ContinuumCamera.lookAt(spot.x, spot.z);
      const main = document.getElementById("hamlet-" + item.id + "-main");
      if (main) main.focus({ preventScroll: true }); // focus shows its card
    } else if (item.kind === "Research") {
      window.ContinuumMenu.study(item.id, item.name);
    } else if (item.kind === "Citizen") {
      openPanel("citizens-panel", "citizens-toggle-button", item.name);
    } else if (item.kind === "Heritage") {
      openPanel("heritage-panel", "heritage-toggle-button", item.name);
    } else {
      window.ContinuumMenu.openRevisit(item.id, item.name.replace(/ era$/, ""));
    }
  }

  function open() {
    build();
    items = UI.json("palette_index") || [];
    input.value = "";
    active = 0;
    draw();
    win.open();
    input.focus();
  }

  document.addEventListener("keydown", (e) => {
    if (!(e.ctrlKey || e.metaKey) || e.altKey || e.shiftKey || String(e.key).toLowerCase() !== "k") return;
    e.preventDefault();
    e.stopImmediatePropagation();
    if (win && win.isOpen()) win.close(); else if (!UI.anyDialogOpen() && window.pyodide) open();
  }, true);

  UI.ready(() => {
    UI.hint("Ctrl+K", "Search");
    const bar = document.querySelector(".game-toolbar");
    if (!bar) return;
    const button = UI.button("\ud83d\udd0e", open, "secondary cx-search-button");
    button.id = "pc-search-button";
    button.title = "Search (Ctrl+K)";
    button.setAttribute("aria-label", "Search buildings, research, citizens, heritage sites and eras (Ctrl+K)");
    bar.appendChild(button);
  });
})();
