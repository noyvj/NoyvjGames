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

  // ---- R4-TIPC-6: then and now on one coast, with a divider that wipes between them --------------------------------
  const wipe = windowPanel("tide-wipe-panel", "tide-wipe-panel");
  const pick = el("select", { id: "tide-wipe-season" });
  wipe.appendChild(el("label", { class: "tide-wipe-pick", for: "tide-wipe-season", text: "Then: the start of " }, []));
  wipe.firstChild.appendChild(pick);
  const stage = el("div", { id: "tide-wipe-stage", class: "tide-wipe-stage" });
  const thenGrid = el("div", { class: "tide-wipe-grid", "aria-hidden": "true" });
  const nowGrid = el("div", { class: "tide-wipe-grid tide-wipe-grid--now", "aria-hidden": "true" });
  const line = el("div", { class: "tide-wipe-line", "aria-hidden": "true" }, [el("span", { text: "⇆" })]);
  stage.append(thenGrid, nowGrid, line);
  wipe.appendChild(stage);
  const slider = el("input", { id: "tide-wipe-slider", type: "range", min: "0", max: "100", value: "50",
    "aria-label": "Divider between then (left) and now (right)" });
  wipe.appendChild(slider);
  const wipeText = el("p", { id: "tide-wipe-text", class: "comparison-message", role: "status" });
  wipe.appendChild(wipeText);
  let history = [];
  let picked = null; // season whose start is "then"; null follows the baseline

  function setDivider(percent) {
    const p = Math.max(0, Math.min(100, Math.round(percent)));
    slider.value = String(p);
    stage.style.setProperty("--tide-wipe", p + "%");
  }
  slider.addEventListener("input", () => setDivider(Number(slider.value)));
  let wiping = false;
  const follow = (e) => {
    const box = stage.getBoundingClientRect();
    setDivider(((e.clientX - box.left) / Math.max(1, box.width)) * 100);
  };
  stage.addEventListener("pointerdown", (e) => {
    if (e.button !== 0) return;
    wiping = true;
    try { stage.setPointerCapture(e.pointerId); } catch (err) { /* synthetic pointer */ }
    follow(e);
    e.preventDefault();
  });
  stage.addEventListener("pointermove", (e) => { if (wiping) follow(e); });
  stage.addEventListener("pointerup", () => { wiping = false; });
  stage.addEventListener("pointercancel", () => { wiping = false; });

  // The coast at the start of a season: season 1 is the fixed start, later ones come from the season before.
  function coastAt(season) {
    if (season >= T.data.season) return { sea: T.data.sea_level, tier: T.data.tier, retreat: T.data.retreat_rows };
    if (season <= 1) return { sea: 0, tier: 0, retreat: [] };
    const row = history.find((h) => h.season === season - 1);
    return row && row.sea != null ? { sea: row.sea, tier: row.tier, retreat: row.retreat } : null;
  }
  function paint(node, coast) {
    node.textContent = "";
    let under = 0;
    T.data.thresholds.forEach((threshold, r) => {
      const wet = coast.retreat.indexOf(r) >= 0 || coast.sea >= threshold;
      if (wet) under += 1;
      for (let c = 0; c < T.NAMES.length; c += 1) {
        let name = "coastline-tile coastline-" + (wet ? "flooded" : "land");
        if (coast.tier && r >= T.data.thresholds.length - coast.tier) name += " coastline-seawall coastline-seawall--t" + coast.tier;
        node.appendChild(el("div", { class: name }));
      }
    });
    return under;
  }
  function drawWipe() {
    if (wipe.hidden || !T.data) return;
    history = T.json("view_history") || [];
    const seasons = [1].concat(history.filter((h) => h.sea != null).map((h) => h.season + 1));
    const baseline = seasons.indexOf(T.data.baseline_season) >= 0 ? T.data.baseline_season : 1;
    const then = picked != null && seasons.indexOf(picked) >= 0 ? picked : baseline;
    pick.textContent = "";
    seasons.forEach((s) => pick.appendChild(el("option", { value: String(s),
      text: "Season " + s + (s === T.data.baseline_season ? " (your baseline)" : "") })));
    pick.value = String(then);
    const before = paint(thenGrid, coastAt(then));
    const after = paint(nowGrid, coastAt(T.data.season));
    const taken = after - before;
    wipeText.textContent = "Left of the divider: Season " + then + ", " + (T.data.thresholds.length - before)
      + " rows dry. Right: now (Season " + T.data.season + "), " + (T.data.thresholds.length - after) + " rows dry. "
      + (taken > 0 ? "The sea has taken " + taken + (taken === 1 ? " row." : " rows.") : "The sea has taken no row since then.");
  }
  pick.addEventListener("change", () => { picked = Number(pick.value); drawWipe(); });
  setDivider(50);
  opener("⇆ Then / now", "tide-open-wipe", wipe, drawWipe);
  T.onRender(drawWipe);

  // ---- R4-TIPC-8: the season filmstrip under the scene; a frame shows the harbour as it was (read-only) ------------
  const film = el("div", { id: "tide-film", class: "tide-film", role: "group",
    "aria-label": "Season filmstrip. Each frame shows the harbour at the start of that season; arrow keys move between frames." });
  T.grid.parentNode.appendChild(film);
  let filmStamp = "";
  function drawFilm() {
    const data = T.data;
    if (!data) return;
    const rows = T.json("view_history") || [];
    const stamp = JSON.stringify([data.season, rows.map((h) => [h.season, h.sea]), data.thresholds, data.sea_level]);
    const shown = data.scrubbed == null ? data.season : data.scrubbed;
    if (stamp !== filmStamp) {
      filmStamp = stamp;
      const focusedSeason = film.contains(document.activeElement) ? document.activeElement.dataset.season : null;
      film.textContent = "";
      const frames = [{ season: 1, sea: 0, retreat: [] }].concat(rows.filter((h) => h.sea != null)
        .map((h) => ({ season: h.season + 1, sea: h.sea, retreat: h.retreat })));
      // A frame only for seasons the game can still show, plus the live one.
      frames.filter((f) => f.season < data.season).concat([{ season: data.season, sea: data.sea_level,
        retreat: data.retreat_rows, live: true }]).forEach((f) => {
        const picture = el("span", { class: "tide-frame-picture", "aria-hidden": "true" });
        let dry = 0;
        data.thresholds.forEach((threshold, r) => {
          const wet = f.retreat.indexOf(r) >= 0 || f.sea >= threshold;
          if (!wet) dry += 1;
          picture.appendChild(el("span", { class: wet ? "tide-frame-row tide-frame-row--wet" : "tide-frame-row" }));
        });
        const frame = button("", { class: "secondary tide-frame", "data-season": String(f.season), tabindex: "-1",
          "aria-label": (f.live ? "Now, Season " : "Season ") + f.season + ": " + dry + " rows dry" },
          () => { T.py("scrub_to", f.season); });
        frame.appendChild(picture);
        frame.appendChild(el("span", { class: "tide-frame-name", text: f.live ? "Now" : "S" + f.season }));
        film.appendChild(frame);
      });
      film.scrollLeft = film.scrollWidth;
      if (focusedSeason) { const again = film.querySelector('[data-season="' + focusedSeason + '"]'); if (again) again.focus(); }
    }
    film.querySelectorAll(".tide-frame").forEach((frame) => {
      const on = Number(frame.dataset.season) === shown;
      frame.setAttribute("aria-pressed", on ? "true" : "false");
      frame.tabIndex = on ? 0 : -1;
    });
  }
  film.addEventListener("keydown", (e) => {
    const frames = Array.from(film.children);
    const at = frames.indexOf(document.activeElement);
    const to = { ArrowLeft: at - 1, ArrowRight: at + 1, Home: 0, End: frames.length - 1 }[e.key];
    if (at < 0 || to === undefined || !frames[to]) return;
    e.preventDefault();
    frames[to].focus();
    T.py("scrub_to", Number(frames[to].dataset.season));
  });
  T.onRender(drawFilm);

  // ---- R4-TIPC-4: resize the Season Planner window, or pin it beside the harbour and keep playing ---------------------
  const DOCK_KEY = "tide-planner-dock";
  const root = document.documentElement;
  const planner = document.getElementById("planner-panel");
  let dock = { pinned: false, width: 360 };
  try {
    const raw = JSON.parse(localStorage.getItem(DOCK_KEY) || "null");
    if (raw && typeof raw.width === "number") dock = { pinned: raw.pinned === true, width: raw.width };
  } catch (e) { /* a convenience only */ }
  const saveDock = () => { try { localStorage.setItem(DOCK_KEY, JSON.stringify(dock)); } catch (e) { /* ignore */ } };
  const frameOf = () => (planner && planner.parentNode.classList.contains("pc-window-frame") ? planner.parentNode : null);
  const clampWidth = (w) => Math.round(Math.max(280, Math.min(w, Math.min(560, window.innerWidth * 0.45))));

  // The shell dims the page behind any open window. A pinned planner is part of the desk, so the dimming only stays
  // while some other window is open.
  function syncDock() {
    const frame = frameOf();
    if (!frame) return;
    const docked = dock.pinned && !planner.hidden;
    frame.classList.toggle("tide-pinned-frame", dock.pinned);
    root.classList.toggle("tide-planner-docked", docked);
    const others = Array.from(document.querySelectorAll(".pc-window-frame:not([hidden])")).some((f) => f !== frame || !dock.pinned);
    root.classList.toggle("tide-no-backdrop", docked && !others);
    if (dock.pinned) root.style.setProperty("--tide-dock-w", clampWidth(dock.width) + "px");
    if (pinToggle) {
      pinToggle.textContent = dock.pinned ? "📌 Unpin (float again)" : "📌 Pin beside the harbour";
      pinToggle.setAttribute("aria-pressed", dock.pinned ? "true" : "false");
    }
  }
  function setWidth(width) {
    const frame = frameOf();
    if (!frame) return;
    if (!dock.pinned) {
      frame.style.width = Math.round(Math.max(280, Math.min(width, window.innerWidth * 0.92))) + "px";
      return;
    }
    dock.width = clampWidth(width);
    saveDock();
    syncDock();
  }
  const widthNow = () => (dock.pinned ? clampWidth(dock.width) : (frameOf() ? frameOf().offsetWidth : dock.width));
  let pinToggle = null;
  if (planner) {
    pinToggle = button("", { id: "tide-planner-pin" }, () => {
      dock.pinned = !dock.pinned;
      saveDock();
      syncDock();
    });
    const narrower = button("◀ Narrower", { id: "tide-planner-narrower" }, () => setWidth(widthNow() - 40));
    const wider = button("Wider ▶", { id: "tide-planner-wider" }, () => setWidth(widthNow() + 40));
    const grip = el("div", { id: "tide-planner-grip", class: "tide-planner-grip", role: "separator", tabindex: "0",
      "aria-orientation": "vertical", "aria-label": "Planner width: drag, or use the left and right arrow keys" });
    const bar = el("div", { class: "tide-planner-bar" }, [pinToggle, narrower, wider, grip]);
    planner.insertBefore(bar, planner.firstChild.nextSibling);
    let sizing = false;
    grip.addEventListener("pointerdown", (e) => {
      sizing = true;
      try { grip.setPointerCapture(e.pointerId); } catch (err) { /* synthetic pointer */ }
      e.preventDefault();
    });
    grip.addEventListener("pointermove", (e) => {
      if (sizing) setWidth(frameOf().getBoundingClientRect().right - e.clientX);
    });
    grip.addEventListener("pointerup", () => { sizing = false; });
    grip.addEventListener("pointercancel", () => { sizing = false; });
    grip.addEventListener("keydown", (e) => {
      if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
      e.preventDefault();
      setWidth(widthNow() + (e.key === "ArrowLeft" ? 20 : -20));
    });
    syncDock();
    // The shell wraps windows once the page has loaded; watch every window's open state from then on.
    let watching = false;
    T.onRender(() => {
      if (!watching && frameOf()) {
        watching = true;
        const watcher = new MutationObserver(syncDock);
        document.querySelectorAll(".pc-window-frame").forEach((f) => watcher.observe(f, { attributes: true, attributeFilter: ["hidden"] }));
        syncDock();
      }
    });
  }

  // ---- R4-TIPC-9: named plans, kept in this browser; load one, or compare it side by side with the staged one ----
  if (planner) {
    const name = el("input", { id: "tide-plan-name", type: "text", maxlength: "24", placeholder: "Name this plan",
      "aria-label": "Plan name", autocomplete: "off" });
    const list = el("select", { id: "tide-plan-list", "aria-label": "Saved plans" });
    const status = el("p", { id: "tide-plan-status", class: "comparison-message", role: "status" });
    const split = el("div", { id: "tide-plan-split", class: "tide-plan-split" });
    split.hidden = true;
    let compared = "";
    function fill(selected) {
      const names = T.json("view_plan_names") || [];
      list.textContent = "";
      list.appendChild(el("option", { value: "", text: names.length ? "Choose a saved plan…" : "No saved plans yet" }));
      names.forEach((n) => list.appendChild(el("option", { value: n, text: n })));
      list.value = names.indexOf(selected) >= 0 ? selected : "";
    }
    function drawSplit() {
      const table = compared && !planner.hidden ? T.py("view_plan_compare", compared) : "";
      split.innerHTML = table || "";
      split.hidden = !table;
    }
    const chosen = () => { if (!list.value) status.textContent = "Choose a saved plan first."; return list.value; };
    const save = button("Save plan", { id: "tide-plan-save" }, () => {
      const used = T.py("view_plan_save", name.value);
      status.textContent = used ? "Saved as " + used + "." : "That is 12 plans already: delete one first.";
      if (used) { name.value = ""; fill(used); }
    });
    const load = button("Load", { id: "tide-plan-load" }, () => {
      if (chosen() && T.py("view_plan_load", list.value)) { status.textContent = "Loaded " + list.value + " onto the planner."; drawSplit(); }
    });
    const compare = button("Compare", { id: "tide-plan-compare" }, () => {
      compared = chosen();
      drawSplit();
      if (compared) status.textContent = "Comparing the planner with " + compared + ".";
    });
    const remove = button("Delete", { id: "tide-plan-delete" }, () => {
      const gone = chosen();
      if (!gone || !window.confirm("Delete the saved plan " + gone + "?")) return;
      T.py("view_plan_delete", gone);
      if (compared === gone) compared = "";
      status.textContent = "Deleted " + gone + ".";
      fill("");
      drawSplit();
    });
    const box = el("div", { class: "tide-plans", role: "group", "aria-label": "Saved plans" }, [name, save, list, load, compare, remove]);
    planner.append(box, status, split);
    // The split follows the planner: its own inputs redraw the table below them.
    const body = document.getElementById("planner-body");
    if (body) new MutationObserver(drawSplit).observe(body, { childList: true });
    let filled = false;
    T.onRender(() => { if (!filled) { filled = true; fill(""); } drawSplit(); });
  }

  // ---- R4-TIPC-10: on a wide screen the Harbor Ledger stays open beside the action, scrolled to the newest season ----
  const LEDGER_PREF = "tide-ledger-column";
  let ledgerOn = true;
  try { ledgerOn = localStorage.getItem(LEDGER_PREF) !== "off"; } catch (e) { /* stays on */ }
  const column = el("aside", { id: "tide-ledger-column", class: "tide-ledger-column", "aria-label": "Harbor Ledger, newest season last" });
  column.appendChild(el("h2", { text: "📒 Harbor Ledger" }));
  const scroller = el("div", { class: "tide-ledger-scroll", tabindex: "0", role: "region", "aria-label": "Ledger rows" });
  column.appendChild(scroller);
  const columnToggle = button("📒 Ledger column", { id: "tide-ledger-toggle" }, () => {
    ledgerOn = !ledgerOn;
    try { localStorage.setItem(LEDGER_PREF, ledgerOn ? "on" : "off"); } catch (e) { /* ignore */ }
    drawColumn();
  });
  openers.appendChild(columnToggle);
  let lastRow = "";
  function drawColumn() {
    root.classList.toggle("tide-ledger-on", ledgerOn);
    columnToggle.setAttribute("aria-pressed", ledgerOn ? "true" : "false");
    const host = document.getElementById("pc-body");
    if (!host || !T.data) return;
    if (column.parentNode !== host) host.appendChild(column);
    const rows = T.json("view_history") || [];
    const stamp = JSON.stringify(rows.length ? rows[rows.length - 1] : null) + rows.length;
    if (stamp === lastRow) return;
    lastRow = stamp;
    scroller.textContent = "";
    if (!rows.length) { scroller.appendChild(el("p", { class: "comparison-message", text: "Advance a season and its row appears here." })); return; }
    const table = el("table", { class: "ledger-table" });
    const head = el("tr");
    ["Season", "Funds", "Acidity", "Fish", "Damage", "Dry"].forEach((h) => head.appendChild(el("th", { scope: "col", text: h })));
    table.appendChild(el("thead", {}, [head]));
    const tbody = el("tbody");
    rows.forEach((r) => {
      const tr = el("tr");
      tr.appendChild(el("th", { scope: "row", text: String(r.season) }));
      [Math.round(r.funds), r.acidity.toFixed(1), Math.round(r.fish_yield * 100) + "%", r.damage.toFixed(1), r.rows_dry]
        .forEach((v) => tr.appendChild(el("td", { text: String(v) })));
      tbody.appendChild(tr);
    });
    table.appendChild(tbody);
    scroller.appendChild(table);
    scroller.scrollTop = scroller.scrollHeight;
  }
  T.onRender(drawColumn);
  // The column has no height while it is hidden, so scroll to the newest row again when the window widens.
  window.addEventListener("resize", () => { scroller.scrollTop = scroller.scrollHeight; });

  T.pc = { windowPanel: windowPanel, opener: opener, graphBlocks: graphBlocks, drawGraph: drawGraph };
})();
