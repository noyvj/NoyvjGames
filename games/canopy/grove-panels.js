/* R4-PC-18: grove panels. Draw a tree line from the bottom-left corner to the gate so that every clue is kept.
   Click the points one by one, or focus the stone and use the arrow keys; Backspace takes a step back. */
(function () {
  "use strict";
  const grove = window.CanopyGrove;
  if (!grove) return;
  const SIZE = 60;

  function step(point) { grove.call("panel_step", point); grove.refresh(); }

  grove.register({
    id: "panels", order: 40, icon: "\uD83E\uDEA8", title: "Grove panels",
    render(body) {
      const el = grove.el;
      const state = grove.json("panel_json");
      const w = state.width, h = state.height, row = w + 1;
      const xy = (p) => [30 + (p % row) * SIZE, 30 + Math.floor(p / row) * SIZE];
      body.append(el("p", { text: "Plant a tree line from the leaf (bottom left) to the gate (top right). Pass every seed. A number says how many sides of its square the line uses. The line must keep light and dark stones in separate patches." }));
      body.append(el("div", { class: "grove-row" }, ...Array.from({ length: state.count }, (_, n) => grove.button(String(n + 1),
        () => { grove.call("panel_open", n); grove.refresh(); }, { id: "panel-pick-" + n, "aria-pressed": String(n === state.index), "aria-label": "Panel " + (n + 1) }))));
      const svg = el("svg", { viewBox: "0 0 " + (w * SIZE + 60) + " " + (h * SIZE + 60), width: w * SIZE + 60, id: "panel-stone", class: "panel-stone",
        tabindex: "0", role: "application", "aria-label": "Panel " + (state.index + 1) + ", " + w + " by " + h + " squares. Line of " + (state.path.length - 1) + " steps. Arrow keys draw, Backspace takes back." });
      svg.append(el("rect", { x: 0, y: 0, width: w * SIZE + 60, height: h * SIZE + 60, rx: 12, class: "panel-bg" }));
      for (let x = 0; x <= w; x += 1) svg.append(el("line", { x1: 30 + x * SIZE, y1: 30, x2: 30 + x * SIZE, y2: 30 + h * SIZE, class: "panel-grid" }));
      for (let y = 0; y <= h; y += 1) svg.append(el("line", { x1: 30, y1: 30 + y * SIZE, x2: 30 + w * SIZE, y2: 30 + y * SIZE, class: "panel-grid" }));
      Object.entries(state.counts).forEach(([cell, n]) => {
        const c = Number(cell);
        svg.append(el("text", { x: 60 + (c % w) * SIZE, y: 68 + Math.floor(c / w) * SIZE, class: "panel-number", text: String(n) }));
      });
      Object.entries(state.stones).forEach(([cell, colour]) => {
        const c = Number(cell);
        const cx = 60 + (c % w) * SIZE, cy = 60 + Math.floor(c / w) * SIZE;
        svg.append(colour === "l" ? el("circle", { cx, cy, r: 13, class: "panel-light" }) : el("rect", { x: cx - 12, y: cy - 12, width: 24, height: 24, class: "panel-dark" }));
      });
      svg.append(el("polyline", { points: state.path.map((p) => xy(p).join(",")).join(" "), class: "panel-line" }));
      state.dots.forEach((p) => svg.append(el("circle", { cx: xy(p)[0], cy: xy(p)[1], r: 7, class: "panel-seed" })));
      svg.append(el("text", { x: xy(state.start)[0], y: xy(state.start)[1] + 7, class: "panel-mark", text: "\uD83C\uDF43" }));
      svg.append(el("text", { x: xy(state.end)[0], y: xy(state.end)[1] + 7, class: "panel-mark", text: "\u26E9" }));
      for (let p = 0; p < row * (h + 1); p += 1) {
        const hit = el("circle", { cx: xy(p)[0], cy: xy(p)[1], r: 24, class: "panel-hit", "data-point": p });
        hit.addEventListener("click", () => step(p));
        svg.append(hit);
      }
      svg.addEventListener("keydown", (event) => {
        const dir = { ArrowUp: "up", ArrowDown: "down", ArrowLeft: "left", ArrowRight: "right" }[event.key];
        if (dir) grove.call("panel_move", dir);
        else if (event.key === "Backspace" && state.path.length > 1) grove.call("panel_step", state.path[state.path.length - 2]);
        else return;
        event.preventDefault();
        event.stopPropagation();
        grove.refresh();
      });
      body.append(svg);
      body.append(el("div", { class: "grove-row" },
        grove.button("Step back", () => step(state.path[state.path.length - 2]), { id: "panel-back", disabled: state.path.length < 2 }),
        grove.button("Start again", () => { grove.call("panel_restart"); grove.refresh(); }, { id: "panel-restart" })));
      const solvedNow = state.path[state.path.length - 1] === state.end && !state.faults.length;
      body.append(el("p", { role: "status", text: solvedNow ? "Solved. The panel gives up a " + state.gift + " for the cabin." : state.faults.join(" ") }));
      body.append(el("p", { class: "grove-count", text: "Panels solved: " + state.solved_total + " of " + state.count + (state.solved ? " \u00b7 this one is solved (" + state.gift + ")" : "") }));
    },
  });
})();
