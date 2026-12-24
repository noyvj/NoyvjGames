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

  function build() {
    if (bar) return true;
    const host = ring.build();
    if (!host) return false;
    MEASURES.forEach((m) => { grips[m] = grip(m); host.append(grips[m]); });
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
    host.after(bar);
    return true;
  }

  bus.onRender(() => {
    state = bus.read("ring_state");
    if (!state || !build()) return;
    const now = state.cycle + ":" + JSON.stringify(state.buys_now);
    if (now !== stamp) { stamp = now; clear(); } // something was bought or a cycle ran: the old plan is spent
    MEASURES.forEach((m) => { if (plan[m] > most(m)) plan[m] = most(m); });
    draw();
  });

  window.LoopPlan = { plan, get: () => Object.assign({}, plan), clear: () => { clear(); draw(); }, state: () => state };
})();
