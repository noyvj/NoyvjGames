// Phone layout only: the half-asleep mode. One big button buys your last split again and runs the cycle, and it says
// beforehand exactly what it will buy. Turned on by its own button; Wake up (or Esc) leaves it.
(function () {
  "use strict";
  const bus = window.LoopBus;
  const tools = window.LoopPhone;
  if (!bus || !tools) return;
  const el = bus.el;
  const NAMES = { repair: "Repair", reuse: "Reuse", recycle: "Recycle", trade: "Trade Link", regional: "Regional Trade", overseas: "Overseas Trade" };
  let opener = null;
  let screen = null;

  const big = el("p", { class: "loop-sleep-percent" });
  const line = el("p", { class: "loop-sleep-line" });
  const said = el("p", { class: "loop-sleep-said", role: "status" });
  const go = el("button", { type: "button", class: "primary loop-sleep-go", onclick: press });
  const wake = el("button", { type: "button", class: "secondary loop-sleep-wake", text: "Wake up", onclick: () => show(false) });

  function press() {
    go.disabled = true;
    bus.call("repeat_and_advance");
    setTimeout(() => draw(tools.state()), 700); // a moment before it can be pressed again
  }

  function plan(state) {
    if (state.decided) return "This level is finished";
    if (Object.values(state.buys_now).some((n) => n > 0)) return "Run the cycle (you have already bought in it)";
    const items = Object.entries(state.last_split).map(([kind, n]) => NAMES[kind] + " ×" + n);
    return items.length ? "Buy " + items.join(", ") + " again, then run the cycle" : "Run the cycle (nothing to repeat yet)";
  }

  function draw(state) {
    if (!screen || screen.hidden || !state) return;
    big.textContent = Math.floor(state.fraction * 100 + 1e-6) + "% circular";
    line.textContent = "Cycle " + state.cycle + " · Funds " + Math.round(state.funds);
    go.textContent = plan(state);
    go.disabled = !!state.decided;
    const last = document.getElementById("cycle-live-summary");
    said.textContent = last ? last.textContent : "";
  }

  function show(on) {
    if (!screen) {
      screen = el("div", { id: "loop-sleep", class: "loop-sleep", role: "dialog", "aria-label": "Half-asleep mode" }, big, line, go, said, wake);
      screen.addEventListener("keydown", (e) => {
        if (e.key === "Escape") { e.preventDefault(); show(false); }
        e.stopPropagation();
      });
      screen.hidden = true;
      document.body.append(screen);
    }
    screen.hidden = !on;
    document.getElementById("game").inert = on;
    if (on) { draw(tools.state()); go.focus({ preventScroll: true }); } else if (opener) opener.focus({ preventScroll: true });
  }

  tools.ready.push((view) => {
    opener = el("button", { type: "button", id: "loop-sleep-button", class: "secondary", text: "😴 Half-asleep mode", onclick: () => show(true) });
    view.append(opener);
  });
  tools.drawn.push(draw);
  window.matchMedia(bus.phoneQuery).addEventListener("change", (e) => { if (!e.matches && screen) show(false); });
})();
