// Phone layout only (not the Desktop page): the ring is where you work. Tap a node for a bottom sheet with one slider
// that splits your spending; nothing is bought until you press Buy.
(function () {
  "use strict";
  const bus = window.LoopBus;
  if (!bus || bus.pc) return;
  const ring = window.LoopRing;
  const el = bus.el;
  const query = window.matchMedia(bus.phoneQuery);
  const BUDGETS = [["All funds", 1], ["Half", 0.5], ["A quarter", 0.25]];
  let state = null;
  let view = null;
  let sheet = null;
  let open = null; // the measure whose sheet is up
  let part = 1;
  let share = 60;
  let split = {};
  const tools = { taps: {} };

  const phone = () => query.matches;

  // The chosen node gets `share` percent of the budget, the other two halve the rest.
  function planFor(measure) {
    const budget = state.funds * part;
    const out = {};
    ring.MEASURES.forEach((m) => {
      const slice = m === measure ? share / 100 : (100 - share) / 200;
      out[m] = state.measures[m].allowed ? Math.floor((budget * slice) / state.measures[m].cost) : 0;
    });
    return out;
  }

  function drawSheet() {
    if (!open || !state) return;
    split = planFor(open);
    const preview = bus.read("preview_split", JSON.stringify(split));
    ring.update(state, preview);
    const label = state.measures[open].label;
    sheet.querySelector("h2").textContent = label;
    sheet.querySelector(".loop-sheet-share").textContent = label + " " + share + "%, the other two " + (100 - share) + "%";
    sheet.querySelector(".loop-sheet-result").textContent = Object.keys(preview.bought).length
      ? ring.MEASURES.map((m) => (preview.bought[m] || 0) + " " + m).join(", ") + ". Costs " + Math.round(preview.cost) +
        ". Circular " + Math.round(preview.before.fraction * 100) + "% → " + Math.round(preview.fraction * 100) + "%."
      : "That buys nothing: try a bigger budget or a different share.";
    const buy = sheet.querySelector(".loop-sheet-buy");
    buy.disabled = !Object.keys(preview.bought).length || !!state.decided;
    buy.textContent = "Buy this split (" + Math.round(preview.cost) + ")";
    sheet.querySelectorAll("[data-budget]").forEach((b) => b.setAttribute("aria-pressed", String(Number(b.dataset.budget) === part)));
    const flows = bus.read("flows_text", open);
    const list = sheet.querySelector("ul");
    list.textContent = "";
    list.append(...flows.lines.map((line) => el("li", { text: line })));
  }

  function closeSheet(focusNode) {
    if (!open) return;
    const was = open;
    open = null;
    sheet.hidden = true;
    ring.update(state, null);
    if (focusNode) ring.node(was).focus();
  }

  function openSheet(measure) {
    if (!state || !phone()) return;
    if (!sheet) buildSheet();
    open = measure;
    sheet.hidden = false;
    drawSheet();
    sheet.querySelector("input").focus({ preventScroll: true });
  }

  function buildSheet() {
    const slider = el("input", {
      type: "range", min: "0", max: "100", step: "5", value: share, id: "loop-sheet-slider", "aria-label": "Share of spending for this node",
      oninput: (e) => { share = Number(e.target.value); drawSheet(); },
    });
    sheet = el("div", { id: "loop-sheet", class: "loop-sheet", role: "dialog", "aria-label": "Split your spending" },
      el("h2", null),
      el("label", { for: "loop-sheet-slider", class: "loop-sheet-share" }), slider,
      el("div", { class: "loop-sheet-budgets", role: "group", "aria-label": "Budget" },
        ...BUDGETS.map(([text, value]) => el("button", { type: "button", class: "secondary", "data-budget": value, text, onclick: () => { part = value; drawSheet(); } }))),
      el("p", { class: "loop-sheet-result", role: "status" }),
      el("div", { class: "loop-sheet-actions" },
        el("button", { type: "button", class: "primary loop-sheet-buy", onclick: () => { const chosen = JSON.stringify(split); closeSheet(false); bus.call("apply_split", chosen); } }),
        el("button", { type: "button", class: "secondary loop-sheet-close", text: "Close", onclick: () => closeSheet(true) })),
      el("details", null, el("summary", { text: "What flows here" }), el("ul", null)));
    sheet.hidden = true;
    document.body.append(sheet);
    sheet.addEventListener("keydown", (e) => {
      if (e.key === "Escape") { e.preventDefault(); closeSheet(true); }
      e.stopPropagation(); // Space and digits stay in the sheet
    });
  }

  function wireNode(measure) {
    const node = ring.node(measure);
    node.addEventListener("click", () => { if (!tools.taps.swallow) openSheet(measure); });
    node.addEventListener("keydown", (e) => {
      if (e.key !== "Enter" && e.key !== " ") return;
      if (!phone()) return;
      e.preventDefault();
      e.stopPropagation();
      openSheet(measure);
    });
  }

  function build() {
    if (view) return true;
    const host = ring.build();
    if (!host) return false;
    view = el("div", { id: "loop-ring-view", class: "loop-ring-view", "data-loop-gesture": "" });
    host.before(view);
    view.append(host);
    ring.MEASURES.forEach(wireNode);
    tools.view = view;
    tools.ready.forEach((fn) => fn(view));
    return true;
  }

  function update() {
    document.body.classList.toggle("loop-phone", phone());
    if (!phone()) { closeSheet(false); return; }
    state = bus.read("ring_state");
    if (!state || !build()) return;
    if (open) drawSheet(); else ring.update(state, null);
    tools.drawn.forEach((fn) => fn(state));
  }

  tools.ready = []; // run once, when the ring view exists
  tools.drawn = []; // run after every redraw on a phone
  tools.state = () => state;
  tools.phone = phone;
  tools.openSheet = openSheet;
  window.LoopPhone = tools;
  bus.onRender(update);
  if (query.addEventListener) query.addEventListener("change", update);
})();
