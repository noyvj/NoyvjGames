/* Continuum, Desktop page only -- R4-COPC-2: a hover card on every building with its output, workers and the next
 * upgrade. The buildings are the Hamlet chips (which hamlet.js also highlights when the 3D building is pointed at),
 * so one watcher covers mouse on the chip, mouse on the model and keyboard focus. Python (continuum_inspect.py)
 * supplies every number. Escape puts the card away.
 */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT !== "pc" || !window.ContinuumUI) return;
  const UI = window.ContinuumUI;
  let card = null;
  let shownFor = null;
  let timer = 0;
  let dismissed = null;

  function ensureCard() {
    if (card) return card;
    card = UI.el("div", "cx-card");
    card.id = "cx-building-card";
    card.setAttribute("role", "tooltip");
    card.hidden = true;
    document.body.appendChild(card);
    return card;
  }

  function list(lines) {
    const ul = UI.el("ul", "cx-lines");
    lines.forEach((line) => ul.appendChild(UI.el("li", null, line)));
    return ul;
  }

  // Also used by the menu and the palette, so the wording lives in one place.
  function fill(node, data) {
    node.textContent = "";
    node.appendChild(UI.el("strong", "cx-card-title", data.emoji + " " + data.name));
    node.appendChild(UI.el("p", "cx-card-facts", data.facts.join(" · ")));
    node.appendChild(UI.el("h3", null, "Output now"));
    node.appendChild(data.output.length ? list(data.output) : UI.el("p", "cx-dim", "Nothing yet: build it or staff it."));
    if (data.next_title) {
      node.appendChild(UI.el("h3", null, "Next upgrade"));
      node.appendChild(UI.el("p", null, data.next_title));
      if (data.next.length) node.appendChild(list(data.next));
    }
    if (data.research_hint) node.appendChild(UI.el("p", "cx-dim", data.research_hint));
  }

  function place(chip) {
    const box = chip.getBoundingClientRect();
    const width = card.offsetWidth, height = card.offsetHeight;
    let left = box.right + 8;
    if (left + width > window.innerWidth - 8) left = box.left - width - 8;
    let top = Math.min(box.top, window.innerHeight - height - 56);
    card.style.left = Math.max(8, left) + "px";
    card.style.top = Math.max(8, top) + "px";
  }

  function hide() {
    clearTimeout(timer);
    shownFor = null;
    if (card) card.hidden = true;
    document.querySelectorAll("#hamlet-chips .hamlet-main[aria-describedby='cx-building-card']")
      .forEach((b) => b.removeAttribute("aria-describedby"));
  }

  function show(chip) {
    if (document.querySelector("#cx-building-menu:not([hidden])") || UI.anyDialogOpen()) return;
    const id = chip.getAttribute("data-station");
    const data = UI.json("inspect_building", id);
    if (!data) return hide();
    ensureCard();
    fill(card, data);
    card.hidden = false;
    shownFor = id;
    const main = chip.querySelector(".hamlet-main");
    if (main) main.setAttribute("aria-describedby", card.id);
    place(chip);
  }

  function hovered() { return document.querySelector("#hamlet-chips .hamlet-chip--hover"); }

  function check() {
    const chip = hovered();
    const id = chip && chip.getAttribute("data-station");
    if (!chip) { dismissed = null; return hide(); }
    if (id === shownFor || id === dismissed) return;
    dismissed = null;
    hide();
    timer = setTimeout(() => { const again = hovered(); if (again) show(again); }, 120);
  }

  function refresh() {
    if (!shownFor) return;
    const chip = document.getElementById("hamlet-chip-" + shownFor);
    if (chip && chip.classList.contains("hamlet-chip--hover")) show(chip); else hide();
  }

  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape" || !card || card.hidden) return;
    dismissed = shownFor;
    hide();
    e.__pcMenuOpened = true; // Escape only closed the card; the shell's Menu stays shut
    e.stopImmediatePropagation();
  }, true);

  UI.ready(() => {
    const chips = document.getElementById("hamlet-chips");
    if (!chips) return;
    new MutationObserver(check).observe(chips, { subtree: true, attributes: true, attributeFilter: ["class"] });
    UI.onRender(refresh);
  });
  window.ContinuumCards = { fill, hide };
})();
