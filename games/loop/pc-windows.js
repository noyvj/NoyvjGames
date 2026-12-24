// Desktop only: the extra windows (the shell turns each into a window with a title bar, Esc and dragging) and the split
// view: the chain drawing on the left, materials per cycle on the right, a divider you drag or move with the arrows.
(function () {
  "use strict";
  const bus = window.LoopBus;
  const game = document.getElementById("game");
  if (!bus || !bus.pc || !game || !window.NOYVJ_PC_WINDOWS) return;
  const el = bus.el;

  // A hidden panel plus its opener, listed in the Menu's Game group; `opened` runs each time it is shown.
  function make(id, title, label, opened) {
    const panel = el("div", { id, class: "section" });
    panel.hidden = true;
    const button = el("button", {
      type: "button", id: id + "-button", class: "secondary", text: label,
      onclick: () => { panel.hidden = !panel.hidden; },
    });
    game.append(button, panel);
    window.NOYVJ_PC_WINDOWS.push({ panel: id, toggle: button.id, title });
    const group = ((window.NOYVJ_PC_TOOLBAR || {}).menu || []).find((g) => g.heading === "Game");
    if (group) group.ids.push(button.id);
    if (opened) new MutationObserver(() => { if (!panel.hidden) opened(); }).observe(panel, { attributes: true, attributeFilter: ["hidden"] });
    return panel;
  }

  window.LoopWindows = { make };

  // --- split view ---------------------------------------------------------------------------------------------------
  const KEY = "loop-split-at";
  const map = el("div", { class: "loop-split-map rich-map-panel", role: "group", "aria-label": "Chain diagram" });
  const table = el("div", { class: "loop-split-table" });
  const divider = el("div", {
    class: "loop-split-divider", role: "separator", tabindex: "0", "aria-orientation": "vertical",
    "aria-label": "Divider between diagram and table: drag it or use the arrow keys", "aria-valuemin": "25", "aria-valuemax": "75",
  });
  const frame = el("div", { class: "loop-split" }, map, divider, table);
  const panel = make("loop-split-panel", "Split view", "🪟 Split view", draw);
  panel.append(frame);

  function setAt(percent) {
    const at = Math.round(Math.max(25, Math.min(75, percent)));
    frame.style.gridTemplateColumns = at + "% 12px minmax(0, 1fr)";
    divider.setAttribute("aria-valuenow", at);
    bus.store(KEY, at);
  }

  function draw() {
    const data = bus.read("split_view_data");
    if (!data) return;
    map.innerHTML = data.svg; // built by Python from the chain's own numbers
    const n = (v) => (Math.abs(v - Math.round(v)) < 0.05 ? String(Math.round(v)) : v.toFixed(1));
    const cells = (row, first) => el("tr", null, el("th", { scope: "row", text: first }),
      ...["extraction", "repair", "reuse", "recycle", "trade"].map((k) => el("td", { text: n(row[k]) })));
    table.textContent = "";
    table.append(el("table", null,
      el("caption", { text: "Materials per cycle (units)" }),
      el("thead", null, el("tr", null, ...["Cycle", "New", "Repair", "Reuse", "Recycle", "Trade"].map((t) => el("th", { scope: "col", text: t })))),
      el("tbody", null, ...data.rows.map((row) => cells(row, String(row.cycle))), cells(data.now, data.now.cycle + " (now)"))));
    table.scrollTop = table.scrollHeight;
  }

  let dragging = false;
  divider.addEventListener("pointerdown", (e) => {
    dragging = true;
    try { divider.setPointerCapture(e.pointerId); } catch (err) { /* a synthetic event has no pointer */ }
    e.preventDefault();
  });
  divider.addEventListener("pointermove", (e) => {
    if (!dragging) return;
    const box = frame.getBoundingClientRect();
    setAt((100 * (e.clientX - box.left)) / box.width);
  });
  ["pointerup", "pointercancel"].forEach((type) => divider.addEventListener(type, () => { dragging = false; }));
  divider.addEventListener("keydown", (e) => {
    const step = { ArrowLeft: -5, ArrowRight: 5, Home: -100, End: 100 }[e.key];
    if (!step) return;
    e.preventDefault();
    e.stopPropagation();
    setAt(Number(divider.getAttribute("aria-valuenow")) + step);
  });
  setAt(Number(bus.load(KEY, 58)) || 58);
  bus.onRender(() => { if (!panel.hidden) draw(); });
})();
