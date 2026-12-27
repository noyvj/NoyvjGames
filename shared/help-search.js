/*
 * R4-XG-16: search every help text in the current game. Pressing the help key (?) shows the keyboard list with a
 * search box on top (shared/keyboard-shortcuts.js); the same search is under the Tools button for touch screens and
 * for games without that list. It searches How to Play, the information and settings panels, any guide, and the word
 * list, and "Show" opens the panel at the line found. It reads the page only.
 */
(function () {
  "use strict";
  const extras = window.NoyvjExtras;
  if (!extras || window.NoyvjHelpSearch) return;

  // [panel selector, its toggle button id, name shown]. Any other element with a help-like id is found too.
  const PANELS = [
    ["#howto-panel", "howto-toggle-button", "How to Play"],
    ["#info-page-panel", "info-page-toggle-button", "About"],
    ["#settings-panel", "settings-toggle-button", "Settings"],
  ];
  const EXTRA = '[id$="-guide-panel"], [id$="-help-panel"], [id$="-legend-panel"], [id$="-guide"], #kb-shortcuts-panel ul';
  const BLOCKS = "p, li, h2, h3, h4, dt, dd, td, summary, label, .howto-step";
  const MAX_RESULTS = 25;
  let uid = 0;

  function panels() {
    const list = PANELS.map(([selector, toggle, name]) => ({ node: document.querySelector(selector), toggle, name }));
    document.querySelectorAll(EXTRA).forEach((node) => {
      if (list.some((p) => p.node === node)) return;
      const heading = node.querySelector("h2, h3");
      const toggle = node.id ? node.id.replace(/-panel$/, "-toggle-button") : "";
      list.push({ node, toggle, name: (heading && heading.textContent.trim()) || (node.id ? "Guide" : "Keyboard") });
    });
    return list.filter((p) => p.node);
  }

  // Panels a game only fills the first time they are opened are opened and closed again, so they can be searched.
  function fill() {
    PANELS.forEach(([selector, toggleId]) => {
      const node = document.querySelector(selector);
      const toggle = document.getElementById(toggleId);
      if (!node || !toggle || node.textContent.trim() || !node.hidden) return;
      toggle.click();
      if (!node.hidden) toggle.click();
    });
  }

  function lines() {
    const out = [];
    const seen = new Set();
    panels().forEach((panel) => {
      panel.node.querySelectorAll(BLOCKS).forEach((node) => {
        if (node.querySelector(BLOCKS) || node.closest(".noyvj-info-footer, .noyvj-help-search")) return;
        const text = node.textContent.replace(/\s+/g, " ").trim();
        if (text.length < 3 || seen.has(panel.name + text)) return;
        seen.add(panel.name + text);
        out.push({ panel, node, text });
      });
    });
    return out;
  }

  function search(query) {
    const words = String(query || "").toLowerCase().split(/\s+/).filter(Boolean);
    if (!words.length) return [];
    return lines().filter((line) => words.every((w) => line.text.toLowerCase().indexOf(w) >= 0));
  }

  function reveal(line) {
    const { panel, node } = line;
    const toggle = document.getElementById(panel.toggle);
    if (panel.node.hidden && toggle) toggle.click();
    // The game may have rebuilt the panel on opening: find the same words again.
    const fresh = node.isConnected ? node : lines().filter((l) => l.text === line.text).map((l) => l.node)[0];
    if (!fresh) return;
    for (let up = fresh.parentElement; up; up = up.parentElement) if (up.tagName === "DETAILS") up.open = true;
    fresh.setAttribute("tabindex", "-1");
    fresh.scrollIntoView({ block: "center" });
    fresh.focus({ preventScroll: true });
    fresh.classList.add("noyvj-found");
    setTimeout(() => fresh.classList.remove("noyvj-found"), 4000);
  }

  function snippet(text, query) {
    const first = String(query).toLowerCase().split(/\s+/).filter(Boolean)[0];
    const at = text.toLowerCase().indexOf(first);
    const from = Math.max(0, at - 50);
    const cut = text.slice(from, from + 130);
    return (from ? "\u2026" : "") + cut + (from + 130 < text.length ? "\u2026" : "");
  }

  function style() {
    if (document.getElementById("noyvj-help-style")) return;
    const node = extras.el("style", { id: "noyvj-help-style" });
    node.textContent = ".noyvj-help-search input { width: 100%; box-sizing: border-box; min-height: 44px; font: inherit; }\n" +
      ".noyvj-help-search ul { list-style: none; margin: 0.4rem 0 0.8rem; padding: 0; max-height: 45vh; overflow-y: auto; }\n" +
      ".noyvj-help-search li { display: flex; gap: 0.5rem; align-items: center; justify-content: space-between; margin: 0.35rem 0; }\n" +
      ".noyvj-help-search li button { flex: 0 0 auto; width: auto; min-height: 44px; margin: 0; }\n" +
      ".noyvj-found { outline: 3px solid #ff9f43; outline-offset: 3px; }";
    document.head.appendChild(node);
  }

  // Puts a search box at the top of `container`; `onShow` closes whatever holds it before a result is shown.
  function mount(container, onShow) {
    let box = container.querySelector(":scope > .noyvj-help-search");
    if (box) return box.querySelector("input");
    style();
    fill();
    const id = "noyvj-help-input-" + (++uid);
    box = extras.el("div", { class: "noyvj-help-search", role: "search" });
    const input = extras.el("input", { type: "search", id, "aria-label": "Search the help of this game", placeholder: "Search help\u2026", autocomplete: "off" });
    const status = extras.el("p", { role: "status" });
    const results = extras.el("ul");
    box.append(input, status, results);
    container.insertBefore(box, container.firstChild);
    input.addEventListener("input", () => {
      results.textContent = "";
      const found = search(input.value);
      status.textContent = !input.value.trim() ? "" : found.length ? `${found.length} line${found.length === 1 ? "" : "s"} found.` : "Nothing found.";
      found.slice(0, MAX_RESULTS).forEach((line) => {
        const item = extras.el("li");
        const text = extras.el("span");
        text.append(extras.el("strong", {}, line.panel.name + ": "), document.createTextNode(snippet(line.text, input.value)));
        const button = extras.el("button", { type: "button" }, "Show");
        button.addEventListener("click", () => { if (onShow) onShow(); reveal(line); });
        item.append(text, button);
        results.appendChild(item);
      });
    });
    return input;
  }

  function open() {
    const panel = extras.dialog("Search help");
    mount(panel.body, panel.close).focus();
  }

  window.NoyvjHelpSearch = { mount, open, search };
  extras.tool({ id: "help", label: "Search help", order: 10, run: open });
})();
