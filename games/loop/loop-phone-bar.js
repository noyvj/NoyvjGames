// Phone layout only: Advance Cycle as a wide bar at the bottom with a thin ring round it that fills with the circular
// share of this cycle (the number is written on it too).
(function () {
  "use strict";
  const bus = window.LoopBus;
  const tools = window.LoopPhone;
  if (!bus || !tools) return;
  const NS = "http://www.w3.org/2000/svg";
  let fill = null;
  let label = null;

  function ringSvg() {
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("class", "loop-bar-ring");
    svg.setAttribute("aria-hidden", "true");
    ["loop-bar-track", "loop-bar-fill"].forEach((name) => {
      const rect = document.createElementNS(NS, "rect");
      rect.setAttribute("class", name);
      rect.setAttribute("x", "2");
      rect.setAttribute("y", "2");
      rect.setAttribute("rx", "12");
      rect.setAttribute("pathLength", "100");
      svg.append(rect);
      fill = rect;
    });
    return svg;
  }

  // The dock is built by loop-dock.js once the game has booted; dress its Advance button then.
  function dress() {
    const button = document.getElementById("loop-dock-advance");
    if (!button) return false;
    if (label) return true;
    label = bus.el("span", { class: "loop-bar-label", text: "Advance Cycle" });
    button.textContent = "";
    button.append(ringSvg(), label);
    button.removeAttribute("aria-label");
    return true;
  }

  function draw(state) {
    if (!dress()) { setTimeout(() => draw(tools.state()), 400); return; }
    if (!state) return;
    const percent = Math.floor(state.fraction * 100 + 1e-6);
    // A dash pattern would show a dot at 0%, so nothing is drawn there.
    fill.style.strokeDasharray = percent + " " + (100 - percent + 0.01);
    fill.style.display = percent > 0 ? "" : "none";
    label.textContent = "Advance Cycle · " + percent + "% circular";
    if (tools.barText) label.textContent = tools.barText(state, percent);
  }

  tools.drawn.push(draw);
  tools.redrawBar = () => draw(tools.state());
})();
