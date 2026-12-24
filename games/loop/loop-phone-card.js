// Phone layout only: press and hold a ring node for a plain-words card of what flows into it and out of it. From a
// keyboard: the I key or the menu key (Shift+F10) on a node; the node's tap sheet has the same words folded away.
(function () {
  "use strict";
  const bus = window.LoopBus;
  const tools = window.LoopPhone;
  if (!bus || !tools) return;
  const el = bus.el;
  const HOLD_MS = 500;
  let card = null;
  let from = null;
  let held = false;

  function close() {
    if (!card || card.hidden) return;
    card.hidden = true;
    if (from) from.focus({ preventScroll: true });
  }

  function open(measure) {
    const flows = bus.read("flows_text", measure);
    if (!flows) return;
    if (!card) {
      card = el("div", { id: "loop-flows-card", class: "loop-sheet", role: "dialog", "aria-label": "What flows here" },
        el("h2", null), el("ul", null), el("button", { type: "button", class: "secondary", text: "Close", onclick: close }));
      card.addEventListener("keydown", (e) => { if (e.key !== "Escape") e.stopPropagation(); }); // Space stays here
      // Listened for on the document: after a long press the focus may not have moved into the card.
      document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !card.hidden) { e.preventDefault(); close(); } });
      document.body.append(card);
    }
    from = window.LoopRing.node(measure);
    card.querySelector("h2").textContent = flows.title;
    const list = card.querySelector("ul");
    list.textContent = "";
    list.append(...flows.lines.map((line) => el("li", { text: line })));
    card.hidden = false;
    card.querySelector("button").focus({ preventScroll: true });
  }

  function wire(measure) {
    const node = window.LoopRing.node(measure);
    let timer = 0;
    let start = null;
    const stop = () => { clearTimeout(timer); timer = 0; };
    // The tap that ends a long press must not also open the slider sheet.
    const release = () => {
      stop();
      if (held) setTimeout(() => { held = false; tools.taps.swallow = false; }, 80);
    };
    const hold = () => {
      stop();
      held = true;
      tools.taps.swallow = true;
      open(measure);
    };
    node.addEventListener("pointerdown", (e) => {
      if (!tools.phone() || !e.isPrimary || e.button > 0) { stop(); return; }
      start = [e.clientX, e.clientY];
      held = false;
      timer = setTimeout(hold, HOLD_MS);
    });
    node.addEventListener("pointermove", (e) => { if (timer && Math.hypot(e.clientX - start[0], e.clientY - start[1]) > 10) stop(); });
    node.addEventListener("pointerup", release);
    node.addEventListener("pointercancel", release);
    node.addEventListener("contextmenu", (e) => {
      if (!tools.phone()) return;
      e.preventDefault();
      if (!held) { stop(); open(measure); }
    });
    node.addEventListener("keydown", (e) => {
      if (tools.phone() && e.key.toLowerCase() === "i" && !e.ctrlKey && !e.metaKey && !e.altKey) { e.preventDefault(); open(measure); }
    });
  }

  tools.ready.push(() => window.LoopRing.MEASURES.forEach(wire));
  tools.drawn.push(() => { if (!tools.phone()) close(); });
})();
