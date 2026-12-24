/* Tide, Desktop page only: the graphs window and pinned graphs, the then/now wipe, the season filmstrip, the planner
   dock and named plans, and the ledger column. Loaded with defer before the page finishes, so the windows it makes are
   wrapped by shared/pc-shell.js like the page's own panels (see pc-config.json). Uses coast-build.js. */
(function () {
  "use strict";
  const T = window.TideViews;
  const game = document.getElementById("game");
  if (!T || !T.isPc || !game || !T.map) return;
  const el = T.el;
  const button = T.button;
  const openers = T.map.tools;

  function windowPanel(id, className) {
    const panel = el("div", { id: id, class: "section " + (className || "") });
    panel.hidden = true;
    game.appendChild(panel);
    return panel;
  }
  function opener(text, id, panel, draw) {
    openers.appendChild(button(text, { id: id }, () => { panel.hidden = false; draw(); }));
  }

  // ---- R4-TIPC-2: sea level and acidity with a crosshair that names the season, the value and the choices ----------
  const graphs = windowPanel("tide-graphs-panel", "tide-graphs-panel");
  graphs.appendChild(el("p", { class: "comparison-message",
    text: "Hover a graph (or focus it and use the arrow keys) to read a season: the value, and what you chose then." }));
  const GRAPH_LIST = [["sea", "Sea level (dashed lines: where each row floods)"], ["acidity", "Ocean acidity"], ["fish", "Fishing yield"]];
  const graphBlocks = GRAPH_LIST.map((pair) => {
    const head = el("div", { class: "tide-graph-head" }, [el("p", { class: "meter-label", text: pair[1] })]);
    const box = el("div", { id: "tide-graph-" + pair[0], class: "mini-graph tide-graph" });
    graphs.appendChild(head);
    graphs.appendChild(box);
    return { kind: pair[0], label: pair[1], head: head, box: box };
  });
  function drawGraph(box, kind) {
    const svg = T.py("view_graph", kind) || "";
    if (svg) box.innerHTML = svg;
    else box.textContent = "Play two seasons and the line appears here.";
  }
  function drawGraphs() {
    if (!graphs.hidden && T.data) graphBlocks.forEach((g) => drawGraph(g.box, g.kind));
  }
  opener("📈 Graphs", "tide-open-graphs", graphs, drawGraphs);
  T.onRender(drawGraphs);
  T.pc = { windowPanel: windowPanel, opener: opener, graphBlocks: graphBlocks, drawGraph: drawGraph };
})();
