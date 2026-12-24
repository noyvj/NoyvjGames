// R4-HEPC, Desktop only: the farm itself as the place to act (HEPC-1). Every purchase presses the game's own button,
// so bulk mode, the big-purchase setting and every rule stay the game's own.
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT !== "pc") return;

  function el(tag, attrs, ...children) {
    const node = document.createElement(tag);
    Object.entries(attrs || {}).forEach(([key, value]) => {
      if (value === null || value === undefined) return;
      if (key === "text") node.textContent = value;
      else if (key === "class") node.className = value;
      else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
      else node.setAttribute(key, value);
    });
    children.forEach((child) => { if (child !== null && child !== undefined) node.append(child); });
    return node;
  }
  const load = (key, fallback) => {
    try { const v = JSON.parse(localStorage.getItem(key)); return v === null ? fallback : v; } catch (e) { return fallback; }
  };
  const store = (key, value) => { try { localStorage.setItem(key, JSON.stringify(value)); } catch (e) { /* this visit only */ } };

  // Calls a snapshot function of herd_desk.py and parses its JSON (null until the engine is ready).
  function py(name, ...args) {
    const fn = window.pyodide && window.pyodide.globals.get(name);
    if (!fn) return null;
    const out = fn(...args);
    return typeof out === "string" ? JSON.parse(out) : null;
  }

  const renderers = [];
  let queued = false, watching = false;
  function refresh() {
    if (queued) return;
    queued = true;
    setTimeout(() => { queued = false; renderers.forEach((fn) => fn()); }, 30);
  }
  function watch() {
    const ids = ["round-display", "funds-display", "herd-display", "methane-display", "grow-herd-button", "feed-invest-button",
      "caps-invest-button", "capture-invest-button", "plant-pivot-invest-button"];
    const observer = new MutationObserver(refresh);
    ids.forEach((id) => {
      const node = document.getElementById(id);
      if (node) observer.observe(node, { childList: true, characterData: true, subtree: true, attributes: true, attributeFilter: ["disabled"] });
    });
  }
  function onRender(fn) {
    renderers.push(fn);
    if (watching) return;
    watching = true;
    // The shell has built the page by "load"; the Python engine may take longer.
    window.addEventListener("load", () => {
      watch();
      const wait = () => {
        if (window.pyodide && window.pyodide.globals.get("desk_paddocks")) refresh();
        else setTimeout(wait, 300);
      };
      wait();
    });
  }

  // One floating card, shared by every hover (or focus) target.
  let card = null, owner = null;
  function hideCard() {
    if (card) card.hidden = true;
    if (owner) owner.removeAttribute("aria-describedby");
    owner = null;
  }
  function showCard(target, lines) {
    if (!card) {
      card = el("div", { id: "desk-card", class: "desk-card", role: "tooltip" });
      document.body.append(card);
    }
    if (owner && owner !== target) owner.removeAttribute("aria-describedby");
    owner = target;
    card.textContent = "";
    lines.forEach((line, i) => card.append(el(i ? "p" : "strong", { text: line })));
    card.hidden = false;
    target.setAttribute("aria-describedby", "desk-card");
    const box = target.getBoundingClientRect();
    const below = box.bottom + 6 + card.offsetHeight <= window.innerHeight;
    card.style.left = Math.max(4, Math.min(box.left + box.width / 2 - card.offsetWidth / 2, window.innerWidth - card.offsetWidth - 4)) + "px";
    card.style.top = Math.max(4, below ? box.bottom + 6 : box.top - card.offsetHeight - 6) + "px";
  }
  // Shows the card on hover and keyboard focus; `lines` is asked for each time.
  function hoverCard(target, lines) {
    const show = () => { const text = lines(); if (text) showCard(target, text); };
    target.addEventListener("pointerenter", show);
    target.addEventListener("focus", show);
    target.addEventListener("pointerleave", hideCard);
    target.addEventListener("blur", hideCard);
  }
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && card && !card.hidden) { e.__pcMenuOpened = true; hideCard(); }
  }, true);

  // A Desktop window with its Menu button, made before the shell starts so it gets a frame like the others.
  function windowPanel(id, title, label, group, onShow) {
    const panel = el("div", { id, class: "section desk-panel" });
    panel.hidden = true;
    const button = el("button", {
      type: "button", id: id + "-button", class: "secondary", text: label,
      onclick: () => { panel.hidden = !panel.hidden; },
    });
    document.getElementById("game").append(button, panel);
    (window.NOYVJ_PC_WINDOWS = window.NOYVJ_PC_WINDOWS || []).push({ panel: id, toggle: button.id, title });
    const menu = ((window.NOYVJ_PC_TOOLBAR || {}).menu || []).find((g) => g.heading === group);
    if (menu) menu.ids.push(button.id);
    if (onShow) new MutationObserver(() => { if (!panel.hidden) onShow(); }).observe(panel, { attributes: true, attributeFilter: ["hidden"] });
    return panel;
  }

  const fixed = (v) => (Math.round(v * 10) / 10).toLocaleString("en-US");
  window.HerdDesk = { el, load, store, py, onRender, refresh, hoverCard, hideCard, windowPanel, fixed };

  // --- HEPC-1: paddocks on the farm ---------------------------------------------------------------------------------
  const FARM_KEY = "herd-desk-farm-levers";
  let data = null;
  const tiles = {};

  function cardLines(key) {
    const lever = data && data.levers.find((l) => l.key === key);
    if (!lever) return null;
    const afford = !document.getElementById(lever.button).disabled;
    const count = lever.units > 1 ? ` x${lever.units}` : "";
    return [
      `${lever.place}: ${lever.label}`,
      `Herd ${data.herd}, ${fixed(data.methane)} methane and ${fixed(data.income)} income per round now.`,
      `Buy${count} for ${fixed(lever.cost)} funds: ${fixed(lever.methane)} methane and ${fixed(lever.income)} income per round.`,
      afford ? "Click to buy it (you are asked first)." : "Not enough funds (or the cap is reached) right now.",
    ];
  }

  function buy(key) {
    const lever = data && data.levers.find((l) => l.key === key);
    if (!lever) return;
    const real = document.getElementById(lever.button);
    if (real.disabled) { if (tiles[key]) showCard(tiles[key], cardLines(key)); return; }
    hideCard();
    if (lever.asks || !window.ConfirmDialog) { real.click(); return; }
    const count = lever.units > 1 ? ` x${lever.units}` : "";
    window.ConfirmDialog.ask({
      id: "herd-desk-paddock", confirmLabel: "Buy", onConfirm: () => real.click(),
      message: `Buy ${lever.label}${count} for ${fixed(lever.cost)} funds?`,
    });
  }

  function build() {
    const pasture = document.getElementById("pasture-visual");
    if (!pasture) return;
    // The art stays hidden from screen readers; the paddocks on top of it do not.
    [...pasture.children].forEach((child) => child.setAttribute("aria-hidden", "true"));
    pasture.removeAttribute("aria-hidden");
    const row = el("div", { id: "desk-paddocks", class: "desk-paddocks", role: "group", "aria-label": "Levers on the farm" });
    ["herd", "feed", "caps", "capture", "pivot"].forEach((key) => {
      const tile = el("button", { type: "button", class: "desk-paddock", "data-paddock": key, onclick: () => buy(key) },
        el("span", { class: "desk-paddock-name" }), el("span", { class: "desk-paddock-count" }));
      hoverCard(tile, () => cardLines(key));
      tiles[key] = tile;
      row.append(tile);
    });
    pasture.append(row);

    const settings = document.getElementById("settings-panel");
    const box = el("input", { type: "checkbox", id: "desk-farm-levers-checkbox" });
    box.checked = load(FARM_KEY, false) === true;
    const apply = () => document.documentElement.classList.toggle("desk-farm-levers", box.checked);
    box.addEventListener("change", () => { store(FARM_KEY, box.checked); apply(); });
    apply();
    if (settings) settings.append(el("div", { class: "settings-row" }, el("label", { class: "settings-checkbox-label", for: box.id },
      box, " Levers on the farm only (take the buy buttons out of the side column)")));
  }

  window.addEventListener("load", build);
  onRender(() => {
    data = py("desk_paddocks");
    if (!data) return;
    data.levers.forEach((lever) => {
      const tile = tiles[lever.key];
      if (!tile) return;
      const off = document.getElementById(lever.button).disabled;
      tile.querySelector(".desk-paddock-name").textContent = lever.place;
      tile.querySelector(".desk-paddock-count").textContent = lever.key === "herd" ? `${lever.count} head` : `x${lever.count}`;
      tile.setAttribute("aria-disabled", off ? "true" : "false");
      tile.setAttribute("aria-label", `${lever.place}: ${lever.label}, ${lever.count} now, ${fixed(lever.cost)} funds${off ? ", not affordable" : ""}`);
    });
    if (owner && owner.dataset.paddock && !card.hidden) showCard(owner, cardLines(owner.dataset.paddock));
  });

  // --- HEPC-2: a card on each gauge with its last five rounds -------------------------------------------------------
  const gaugeLines = (key) => () => {
    const d = py("desk_gauge", key);
    return d ? [d.title, ...d.lines, d.why] : null;
  };
  function gaugeTarget(node, key, name) {
    if (!node) return;
    node.classList.add("desk-gauge");
    node.setAttribute("tabindex", "0");
    node.setAttribute("aria-label", name + ": show the last five rounds");
    hoverCard(node, gaugeLines(key));
    // The shell's own tooltip would sit on top of the card.
    node.addEventListener("pointerenter", () => node.removeAttribute("title"));
  }
  window.addEventListener("load", () => {
    document.querySelectorAll("#pc-readouts .pc-readout").forEach((chip) => {
      const name = chip.querySelector(".pc-readout-label").textContent;
      const key = name.toLowerCase();
      if (["funds", "herd", "methane", "coupling", "pressure", "score"].includes(key)) {
        gaugeTarget(chip, key, name);
        chip.removeAttribute("aria-label"); // the chip's own text is its name; the card describes it
      }
    });
    gaugeTarget(document.querySelector("#gauge-section .gauge-dial-frame"), "coupling", "Coupling gauge");
  });

  // --- HEPC-10: interface size and high-contrast outlines, both in Settings -----------------------------------------
  const SCALE_KEY = "herd-desk-scale", OUTLINE_KEY = "herd-desk-outlines";
  function setScale(percent) {
    const value = Math.max(80, Math.min(130, Math.round(Number(percent) / 5) * 5 || 100));
    document.documentElement.style.setProperty("--desk-scale", String(value / 100));
    document.documentElement.classList.toggle("desk-scaled", value !== 100);
    return value;
  }
  const setOutlines = (on) => document.documentElement.classList.toggle("desk-outlines", on);
  let scale = setScale(load(SCALE_KEY, 100));
  setOutlines(load(OUTLINE_KEY, false) === true);

  window.addEventListener("load", () => {
    const settings = document.getElementById("settings-panel");
    if (!settings) return;
    const out = el("output", { for: "desk-scale-slider", text: scale + "%" });
    const slider = el("input", { type: "range", id: "desk-scale-slider", min: "80", max: "130", step: "5", value: String(scale) });
    slider.addEventListener("input", () => { out.textContent = slider.value + "%"; });
    // Applied when the handle is let go (or per arrow press), so the slider does not move under the pointer.
    slider.addEventListener("change", () => { scale = setScale(slider.value); store(SCALE_KEY, scale); out.textContent = scale + "%"; refresh(); });
    const box = el("input", { type: "checkbox", id: "desk-outlines-checkbox" });
    box.checked = load(OUTLINE_KEY, false) === true;
    box.addEventListener("change", () => { setOutlines(box.checked); store(OUTLINE_KEY, box.checked); });
    settings.append(
      el("div", { class: "settings-row desk-scale-row" }, el("label", { class: "settings-label", for: slider.id, text: "Interface size" }), slider, out),
      el("div", { class: "settings-row" }, el("label", { class: "settings-checkbox-label", for: box.id }, box, " High-contrast outlines around buttons, panels and gauges")));
  });
})();
