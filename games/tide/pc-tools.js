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
    const head = el("div", { class: "tide-graph-head" }, [el("h3", { class: "tide-graph-title", text: pair[1] })]);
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
  // ---- R4-TIPC-5: Pin floats a graph as a small always-on-top window beside the scene ------------------------------
  const PIN_KEY = "tide-pins-v1";
  const floats = {}; // key -> { node, body, draw, watcher }
  let saved = { open: [], at: {} };
  try {
    const raw = JSON.parse(localStorage.getItem(PIN_KEY) || "null");
    if (raw && Array.isArray(raw.open) && raw.at && typeof raw.at === "object") saved = raw;
  } catch (e) { /* a convenience only */ }
  const savePins = () => { try { localStorage.setItem(PIN_KEY, JSON.stringify(saved)); } catch (e) { /* ignore */ } };
  const PINNABLE = {}; // key -> { title, draw(body), source }

  function moveTo(node, left, top) {
    node.style.left = Math.max(0, Math.min(left, window.innerWidth - node.offsetWidth)) + "px";
    node.style.top = Math.max(0, Math.min(top, window.innerHeight - 40)) + "px";
  }
  function unpin(key, refocus) {
    const f = floats[key];
    if (!f) return;
    if (f.watcher) f.watcher.disconnect();
    f.node.remove();
    delete floats[key];
    saved.open = saved.open.filter((k) => k !== key);
    savePins();
    const back = refocus && document.getElementById("tide-pin-" + key);
    if (back && back.offsetParent) back.focus();
  }
  function pin(key) {
    const spec = PINNABLE[key];
    if (!spec || floats[key]) return;
    const body = el("div", { class: "tide-float-body mini-graph tide-graph" });
    const bar = el("div", { class: "tide-float-bar", tabindex: "0", title: "Drag to move, or use the arrow keys" },
      [el("span", { text: "📌 " + spec.title })]);
    const close = button("✕", { class: "secondary tide-float-close", "aria-label": "Unpin " + spec.title }, () => unpin(key, true));
    bar.appendChild(close);
    const node = el("div", { id: "tide-float-" + key, class: "tide-float", role: "dialog", "aria-label": spec.title + " (pinned)" }, [bar, body]);
    document.body.appendChild(node);
    const f = { node: node, body: body, watcher: null };
    f.draw = () => spec.draw(body);
    floats[key] = f;
    const source = spec.source && document.querySelector(spec.source);
    if (source) {
      f.watcher = new MutationObserver(f.draw);
      f.watcher.observe(source, { childList: true, characterData: true, subtree: false });
    }
    const n = Object.keys(floats).length - 1;
    const at = saved.at[key] || { left: window.innerWidth - 640 - n * 24, top: 150 + n * 140 };
    moveTo(node, at.left, at.top);
    const keep = () => { saved.at[key] = { left: parseInt(node.style.left, 10), top: parseInt(node.style.top, 10) }; savePins(); };
    let drag = null;
    bar.addEventListener("pointerdown", (e) => {
      if (e.button !== 0 || e.target.closest("button")) return;
      const box = node.getBoundingClientRect();
      drag = { dx: e.clientX - box.left, dy: e.clientY - box.top };
      try { bar.setPointerCapture(e.pointerId); } catch (err) { /* synthetic pointer */ }
    });
    bar.addEventListener("pointermove", (e) => { if (drag) moveTo(node, e.clientX - drag.dx, e.clientY - drag.dy); });
    bar.addEventListener("pointerup", () => { if (drag) keep(); drag = null; });
    bar.addEventListener("pointercancel", () => { drag = null; });
    bar.addEventListener("keydown", (e) => {
      const step = { ArrowLeft: [-16, 0], ArrowRight: [16, 0], ArrowUp: [0, -16], ArrowDown: [0, 16] }[e.key];
      if (!step) return;
      e.preventDefault();
      moveTo(node, node.offsetLeft + step[0], node.offsetTop + step[1]);
      keep();
    });
    node.addEventListener("keydown", (e) => {
      if (e.key !== "Escape") return;
      // pc.js has already flagged this Escape so the game Menu stays shut; a graph clearing its crosshair goes first.
      if (e.target.closest("svg[data-crosshair]") && e.target.__crosshairIndex != null) return;
      unpin(key, true);
    });
    if (saved.open.indexOf(key) < 0) saved.open.push(key);
    savePins();
    f.draw();
  }
  function pinButton(key, title) {
    return button("📌 Pin", { id: "tide-pin-" + key, class: "secondary tide-pin", "aria-label": "Pin " + title + " beside the scene" },
      () => pin(key));
  }
  graphBlocks.forEach((g) => {
    PINNABLE[g.kind] = { title: g.label.split(" (")[0], draw: (body) => drawGraph(body, g.kind) };
    g.head.appendChild(pinButton(g.kind, PINNABLE[g.kind].title));
  });
  // The page's own graphs (Status and Then vs. now windows) pin too: the float mirrors them as they change.
  [["history", "acidity-fish-graph", "Acidity vs. fishing yield"], ["lag", "delayed-consequence-graph", "Delayed consequence"],
    ["since", "then-vs-now-graph", "Damage since the baseline"]].forEach((item) => {
    const source = document.getElementById(item[1]);
    if (!source) return;
    PINNABLE[item[0]] = { title: item[2], source: "#" + item[1], draw: (body) => {
      body.innerHTML = source.innerHTML;
      body.querySelectorAll(".graph-readout, .graph-crosshair").forEach((n) => n.remove());
      if (!body.querySelector("svg")) body.textContent = "Not enough seasons yet.";
    } };
    source.parentNode.insertBefore(pinButton(item[0], item[2]), source);
  });
  T.onRender(() => {
    saved.open.slice().forEach((key) => { if (!floats[key]) pin(key); });
    Object.keys(floats).forEach((key) => floats[key].draw());
  });

  T.pc = { windowPanel: windowPanel, opener: opener, graphBlocks: graphBlocks, drawGraph: drawGraph };
})();
