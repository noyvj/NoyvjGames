// Desktop only: shape the loop on the ring. A grip on each node drags (or takes arrow keys) to plan extra units, the
// flow lines redraw as you go, and nothing is spent until you press Buy.
(function () {
  "use strict";
  const bus = window.LoopBus;
  if (!bus || !bus.pc) return;
  const ring = window.LoopRing;
  const el = bus.el;
  const MEASURES = ring.MEASURES;
  const plan = { repair: 0, reuse: 0, recycle: 0 };
  let state = null;
  let stamp = "";
  let bar = null;
  const grips = {};

  const planned = () => MEASURES.some((m) => plan[m] > 0);

  function clear() { MEASURES.forEach((m) => { plan[m] = 0; }); }

  // The most of one measure the funds still cover beside the rest of the plan.
  function most(m) {
    const others = MEASURES.reduce((sum, k) => (k === m ? sum : sum + plan[k] * state.measures[k].cost), 0);
    if (!state.measures[m].allowed || state.decided) return 0;
    return Math.max(0, Math.floor((state.funds - others) / state.measures[m].cost));
  }

  function set(m, value) {
    if (!state) return;
    plan[m] = Math.max(0, Math.min(most(m), value));
    draw();
  }

  function draw() {
    if (!state) return;
    const preview = planned() ? bus.read("preview_split", JSON.stringify(plan)) : null;
    ring.update(state, preview);
    MEASURES.forEach((m) => {
      grips[m].setAttribute("aria-valuenow", plan[m]);
      grips[m].setAttribute("aria-valuemax", most(m));
      grips[m].setAttribute("aria-valuetext", "plan " + plan[m] + " more");
      grips[m].textContent = plan[m] ? "+" + plan[m] : "⇕";
      bar.querySelector('[data-count="' + m + '"]').textContent = "+" + plan[m];
      bar.querySelector('[data-step="' + m + '-less"]').disabled = plan[m] <= 0;
      bar.querySelector('[data-step="' + m + '-more"]').disabled = plan[m] >= most(m);
    });
    const pct = (v) => Math.round(v * 100) + "%";
    bar.querySelector(".loop-plan-summary").textContent = preview
      ? "Plan costs " + Math.round(preview.cost) + ". Circular " + pct(preview.before.fraction) + " → " +
        pct(preview.fraction) + ", new material " + ring.fmt(preview.before.extraction) + " → " +
        ring.fmt(preview.extraction) + " units. Nothing is bought yet."
      : "Drag a ⇕ grip up (or use the buttons) to plan more. Nothing is bought until you press Buy.";
    bar.querySelector(".loop-plan-buy").disabled = !planned();
    bar.querySelector(".loop-plan-buy").textContent = preview ? "Buy this split (" + Math.round(preview.cost) + ")" : "Buy this split";
    bar.querySelector(".loop-plan-clear").disabled = !planned();
  }

  function grip(m) {
    const node = el("button", {
      type: "button", class: "loop-grip loop-grip--" + m, role: "slider", "aria-valuemin": 0, "data-grip": m,
      title: "Drag up or down to plan more " + m + "; arrow keys work too",
      "aria-label": "Planned " + m + " units",
    });
    let drag = null;
    node.addEventListener("pointerdown", (e) => {
      if (e.button !== 0) return;
      drag = { y: e.clientY, from: plan[m], id: e.pointerId };
      try { node.setPointerCapture(e.pointerId); } catch (err) { /* a synthetic event has no pointer */ }
      e.preventDefault();
    });
    node.addEventListener("pointermove", (e) => {
      if (drag && e.pointerId === drag.id) set(m, drag.from + Math.round((drag.y - e.clientY) / 14));
    });
    ["pointerup", "pointercancel"].forEach((type) => node.addEventListener(type, () => { drag = null; }));
    node.addEventListener("keydown", (e) => {
      const step = { ArrowUp: 1, ArrowRight: 1, ArrowDown: -1, ArrowLeft: -1, PageUp: 5, PageDown: -5, Home: -1000, End: 1000 }[e.key];
      if (!step) return;
      e.preventDefault();
      e.stopPropagation();
      set(m, plan[m] + step);
    });
    return node;
  }

  // --- saved splits (Shift+1, 2, 3): a browser preference, never in a save ----------------------------------------
  const STORE = "loop-splits";
  const SLOTS = ["1", "2", "3"];
  let favourites = bus.load(STORE, {}) || {};
  let saved = null;

  const text = (split) => Object.entries(split || {}).map(([kind, n]) => n + " " + ((state && state.labels[kind]) || kind)).join(", ");

  // What "Save" stores: the plan on the ring, else what this cycle has bought, else the last cycle's purchases.
  function current() {
    const pick = (from) => Object.fromEntries(Object.entries(from || {}).filter(([, n]) => n > 0));
    for (const source of [pick(plan), pick(state && state.buys_now), pick(state && state.last_split)]) {
      if (Object.keys(source).length) return source;
    }
    return null;
  }

  function save(slot) {
    const split = current();
    if (!split) return say("Nothing to save yet: plan or buy something first.");
    favourites[slot] = split;
    bus.store(STORE, favourites);
    drawSaved();
    say("Split " + slot + " saved: " + text(split) + ".");
  }

  function apply(slot) {
    const split = favourites[slot];
    if (!split) return say("Split " + slot + " is empty. Plan something and press Save " + slot + ".");
    const result = bus.call("apply_split", JSON.stringify(split));
    if (result === "bought") say("Split " + slot + " applied: " + text(split) + " (as far as funds allow).");
    else if (result === "nothing") say("Split " + slot + " can't buy anything right now.");
  }

  function say(message) { if (saved) saved.querySelector(".loop-saved-note").textContent = message; }

  function drawSaved() {
    SLOTS.forEach((slot) => {
      const split = favourites[slot];
      saved.querySelector('[data-split="' + slot + '"]').textContent = split ? text(split) : "empty";
      saved.querySelector('[data-apply="' + slot + '"]').disabled = !split;
    });
  }

  function buildSaved() {
    saved = el("details", { id: "loop-saved-splits", class: "loop-saved" },
      el("summary", { text: "Saved splits (Shift+1, 2, 3)" }),
      ...SLOTS.map((slot) => el("div", { class: "loop-saved-row" },
        el("b", { text: slot }),
        el("span", { "data-split": slot }),
        el("button", { type: "button", class: "secondary", text: "Save", "aria-label": "Save split " + slot, onclick: () => save(slot) }),
        el("button", { type: "button", class: "secondary", "data-apply": slot, text: "Apply", "aria-label": "Apply split " + slot, onclick: () => apply(slot) }))),
      el("p", { class: "loop-saved-note", role: "status" }));
    bar.after(saved);
    drawSaved();
  }

  document.addEventListener("keydown", (e) => {
    const found = /^(?:Digit|Numpad)([123])$/.exec(e.code || "");
    if (!found || !e.shiftKey || e.ctrlKey || e.metaKey || e.altKey || e.repeat || bus.typing(e) || bus.blocked()) return;
    if (document.querySelector("#pc-backdrop:not([hidden])") || !saved) return;
    e.preventDefault();
    e.stopPropagation(); // the plain 1, 2, 3 keys stay quiet for this press
    saved.open = true;
    apply(found[1]);
  }, true);

  // --- mouse players: middle-click a node buys one, Shift-click buys ten (Enter and Shift+Enter from the keyboard) ----
  function buy(m, count) {
    bus.call("apply_split", JSON.stringify({ [m]: count }));
  }

  function wireNode(m) {
    const node = ring.node(m);
    node.title = "Middle-click: buy 1. Shift-click: buy 10. Enter and Shift+Enter do the same. Hold Alt (or press V) for a preview.";
    node.addEventListener("mousedown", (e) => { if (e.button === 1 || e.shiftKey) e.preventDefault(); });
    node.addEventListener("auxclick", (e) => { if (e.button === 1) { e.preventDefault(); buy(m, 1); } });
    node.addEventListener("click", (e) => { if (e.shiftKey) { e.preventDefault(); buy(m, 10); } });
    node.addEventListener("keydown", (e) => {
      if (e.key !== "Enter" && e.key !== " ") return;
      e.preventDefault(); // Space on a node must not also advance the cycle
      e.stopPropagation();
      if (!e.repeat) buy(m, e.shiftKey ? 10 : 1);
    });
  }

  // --- hold Alt over a node (or press V on it): a ghost of one more unit, nothing is bought --------------------------
  let over = null; // the node under the pointer or holding focus
  let ghost = null; // the measure whose ghost is showing
  let card = null;

  function showGhost(m) {
    if (!state || !card) return;
    const preview = bus.read("preview_split", JSON.stringify({ [m]: 1 }));
    const measure = state.measures[m];
    const pct = (v) => Math.round(v * 100) + "%";
    card.textContent = preview.bought[m]
      ? "One more " + measure.label + " (" + measure.cost + "): circular " + pct(preview.before.fraction) + " → " + pct(preview.fraction) +
        ", new material " + ring.fmt(preview.before.extraction) + " → " + ring.fmt(preview.extraction) + ", material bill " +
        Math.round(preview.before.bill) + " → " + Math.round(preview.bill) + ", funds " + Math.round(preview.before.funds) + " → " +
        Math.round(preview.funds) + ". Not bought."
      : "One more " + measure.label + " costs " + measure.cost + ", which you can't buy right now.";
    card.hidden = false;
    ghost = m;
    ring.update(state, preview);
    ring.element().classList.add("loop-ring--ghost");
  }

  function hideGhost() {
    if (!ghost) return;
    ghost = null;
    card.hidden = true;
    ring.element().classList.remove("loop-ring--ghost");
    draw();
  }

  function wireGhost(m) {
    const node = ring.node(m);
    const enter = (e) => { over = m; if (e.altKey) showGhost(m); };
    const leave = () => { if (over === m) over = null; if (ghost === m) hideGhost(); };
    node.addEventListener("pointerenter", enter);
    node.addEventListener("pointermove", (e) => { if (e.altKey && ghost !== m) enter(e); });
    node.addEventListener("pointerleave", leave);
    node.addEventListener("focus", () => { over = m; });
    node.addEventListener("blur", leave);
    node.addEventListener("keydown", (e) => {
      if (e.key.toLowerCase() !== "v" || e.ctrlKey || e.metaKey) return;
      e.preventDefault();
      if (ghost === m) hideGhost(); else showGhost(m);
    });
  }

  document.addEventListener("keydown", (e) => { if (e.key === "Alt" && over && !bus.blocked()) { e.preventDefault(); showGhost(over); } });
  document.addEventListener("keyup", (e) => { if (e.key === "Alt" && ghost) { e.preventDefault(); hideGhost(); } });
  window.addEventListener("blur", hideGhost);

  function build() {
    if (bar) return true;
    const host = ring.build();
    if (!host) return false;
    MEASURES.forEach((m) => { grips[m] = grip(m); host.append(grips[m]); wireNode(m); wireGhost(m); });
    const rows = MEASURES.map((m) => el("span", { class: "loop-plan-row" },
      el("span", { text: m.charAt(0).toUpperCase() + m.slice(1) }),
      el("button", { type: "button", class: "secondary", "data-step": m + "-less", "aria-label": "Plan one less " + m, text: "−", onclick: () => set(m, plan[m] - 1) }),
      el("span", { "data-count": m, text: "+0" }),
      el("button", { type: "button", class: "secondary", "data-step": m + "-more", "aria-label": "Plan one more " + m, text: "+", onclick: () => set(m, plan[m] + 1) })));
    bar = el("div", { id: "loop-plan-bar", class: "loop-plan-bar", role: "group", "aria-label": "Planned split" },
      el("div", { class: "loop-plan-rows" }, ...rows),
      el("p", { class: "loop-plan-summary", role: "status" }),
      el("div", { class: "loop-plan-actions" },
        el("button", { type: "button", class: "primary loop-plan-buy", id: "loop-plan-buy", onclick: () => bus.call("apply_split", JSON.stringify(plan)) }),
        el("button", { type: "button", class: "secondary loop-plan-clear", text: "Clear plan", onclick: () => { clear(); draw(); } })));
    card = el("p", { class: "loop-ghost-card", role: "status" });
    card.hidden = true;
    host.after(card, bar);
    buildSaved();
    return true;
  }

  bus.onRender(() => {
    hideGhost();
    state = bus.read("ring_state");
    if (!state || !build()) return;
    const now = state.cycle + ":" + JSON.stringify(state.buys_now);
    if (now !== stamp) { stamp = now; clear(); } // something was bought or a cycle ran: the old plan is spent
    MEASURES.forEach((m) => { if (plan[m] > most(m)) plan[m] = most(m); });
    draw();
    drawSaved();
  });

  window.LoopPlan = { plan, get: () => Object.assign({}, plan), clear: () => { clear(); draw(); }, state: () => state };
})();
