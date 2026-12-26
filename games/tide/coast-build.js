/* Tide: shared helpers for the Desktop and phone views, and the harbour map (structures on the coastline and, on the
   Desktop page, click-to-place). Nothing here keeps game state: it reads view_data() from tide_views.py after each
   redraw (watched through the coastline grid, which every render() rebuilds) and calls back into Python to act.
   Loaded with defer, so the page's elements exist when it runs. */
(function () {
  "use strict";
  const isPc = window.NOYVJ_LAYOUT === "pc";
  const phoneQuery = window.matchMedia ? window.matchMedia("(max-width: 640px)") : null;
  const isPhone = () => !isPc && Boolean(phoneQuery && phoneQuery.matches);
  const NAMES = "ABCDEFGH";
  const ICON = { wall: "🧱", wetland: "🌾" };
  const WORD = { wall: "seawall", wetland: "wetland" };
  const listeners = [];
  let data = null;

  function py(name) {
    const fn = window.pyodide && window.pyodide.globals.get(name);
    if (!fn) return undefined;
    try { return fn.apply(null, Array.prototype.slice.call(arguments, 1)); } finally { fn.destroy(); }
  }
  function json() {
    const text = py.apply(null, arguments);
    return typeof text === "string" ? JSON.parse(text) : null;
  }
  function el(tag, attrs, children) {
    const node = document.createElement(tag);
    Object.keys(attrs || {}).forEach((key) => {
      if (key === "text") node.textContent = attrs[key];
      else node.setAttribute(key, attrs[key]);
    });
    (children || []).forEach((child) => node.appendChild(child));
    return node;
  }
  function button(text, attrs, onClick) {
    const node = el("button", Object.assign({ type: "button", class: "secondary", text: text }, attrs || {}));
    if (onClick) node.addEventListener("click", onClick);
    return node;
  }

  const grid = document.getElementById("coastline-grid");
  const tilePos = (node) => {
    const tile = node && node.closest ? node.closest(".coastline-tile") : null;
    const match = tile && /^coastline-tile-(\d+)-(\d+)$/.exec(tile.id);
    return match ? { tile: tile, row: Number(match[1]), col: Number(match[2]) } : null;
  };
  const columnTiles = (col) => Array.from(grid.querySelectorAll('[id$="-' + col + '"].coastline-tile'));
  const counts = (col) => {
    const out = { wall: 0, wetland: 0 };
    (data ? data.units : []).forEach((u) => { if (u[0] === col) out[u[1]] += 1; });
    return out;
  };

  // The structures of a stretch are drawn on its shore: the lowest row still dry (the bottom row once all are under).
  function decorate() {
    grid.querySelectorAll(".tide-unit").forEach((node) => node.remove());
    if (!data || data.scrubbed || !(isPc || isPhone())) return;
    for (let col = 0; col < NAMES.length; col += 1) {
      const have = counts(col);
      if (!have.wall && !have.wetland) continue;
      const tiles = columnTiles(col);
      const dry = tiles.filter((t) => t.classList.contains("coastline-land"));
      const tile = dry[dry.length - 1] || tiles[tiles.length - 1];
      if (!tile) continue;
      const badge = el("span", { class: "tide-unit", "aria-hidden": "true" });
      ["wall", "wetland"].forEach((kind) => {
        if (have[kind]) badge.appendChild(el("b", { text: ICON[kind] + (have[kind] > 1 ? have[kind] : "") }));
      });
      tile.appendChild(badge);
    }
  }

  // The chosen stretch, outlined, with the rows the defence line would cover after one more unit there.
  function highlight(col, withRange) {
    grid.querySelectorAll(".tide-stretch-on, .tide-range").forEach((t) => t.classList.remove("tide-stretch-on", "tide-range"));
    if (col == null || !data) return;
    columnTiles(col).forEach((tile) => {
      tile.classList.add("tide-stretch-on");
      if (withRange && tilePos(tile).row >= data.thresholds.length - data.tier_after) tile.classList.add("tide-range");
    });
  }

  function rangeText(col) {
    if (!data) return "";
    const have = counts(col);
    const rows = data.thresholds.length;
    let text = "Stretch " + NAMES[col] + ": " + have.wall + " seawall, " + have.wetland + " wetland. ";
    text += data.unplaced
      ? "A unit you already bought is waiting, so placing is free. "
      : "Placing here buys 1 Adaptation unit for " + data.cost + " funds. ";
    text += data.tier_after
      ? "Protection range: " + (data.tier_after === 1 ? "row " + rows + " carries"
        : "rows " + (rows - data.tier_after + 1) + " to " + rows + " carry") + " the line and "
        + data.soak_after + "% of sea damage is held back (now " + data.soak + "%). "
      : "No tier yet, so no sea damage is held back (first tier at 3 units). ";
    text += data.next_flood == null ? "Every row is already under."
      : "It never stops the water: the next dry row floods at sea level " + Math.round(data.next_flood)
        + " (now " + Math.round(data.sea_level) + ").";
    return text;
  }

  // Why a placement cannot happen right now, or "".
  function blocked() {
    if (!data) return "The game is still loading.";
    if (data.watch) return "Stop watch mode to build.";
    if (data.scrubbed) return "You are looking back at Season " + data.scrubbed + ". Go back to live to build.";
    if (!data.unplaced && !data.allowed) return "This trial's investments for the season are used up.";
    if (!data.unplaced && !data.affordable) return "Not enough funds: this unit costs " + data.cost + ".";
    return "";
  }
  function place(col, kind) {
    const why = blocked();
    if (why) return why;
    return py("view_place", col, kind) ? "Built a " + WORD[kind] + " on stretch " + NAMES[col] + "." : "That could not be built.";
  }

  function refresh() {
    if (!(window.pyodide && window.pyodide.globals.get("view_data"))) return;
    data = json("view_data");
    decorate();
    listeners.forEach((fn) => fn(data));
  }
  if (grid && window.MutationObserver) new MutationObserver(refresh).observe(grid, { childList: true });
  if (phoneQuery && phoneQuery.addEventListener) phoneQuery.addEventListener("change", refresh);

  window.TideViews = {
    isPc: isPc, isPhone: isPhone, phoneQuery: phoneQuery, NAMES: NAMES, ICON: ICON, WORD: WORD,
    py: py, json: json, el: el, button: button, grid: grid, tilePos: tilePos, columnTiles: columnTiles,
    counts: counts, highlight: highlight, rangeText: rangeText, blocked: blocked, place: place,
    get data() { return data; },
    onRender: function (fn) { listeners.push(fn); if (data) fn(data); },
    refresh: refresh,
  };

  // LZ-4: the phone layout (phone.js, a pack in modules.json) is only fetched on a phone-sized screen.
  if (!isPc && phoneQuery && window.NoyvjPacks) {
    const wantPhone = () => {
      if (!phoneQuery.matches) return;
      window.NoyvjPacks.load("phone-layout", { ui: false }).catch(() => window.NoyvjPacks.load("phone-layout")).catch(() => {});
    };
    wantPhone();
    if (phoneQuery.addEventListener) phoneQuery.addEventListener("change", wantPhone);
  }

  if (!isPc || !grid) return;

  // ---- Desktop: the map you edit (R4-TIPC-1) ------------------------------------------------------------------
  const scene = grid.parentNode;
  let tool = "look";
  let chosen = null; // the stretch last clicked or focused
  let note = "";

  const tools = el("div", { class: "tide-map-tools", role: "group", "aria-label": "Map tool" });
  const toolButtons = {};
  [["look", "🔍 Look"], ["wall", "🧱 Seawall"], ["wetland", "🌾 Wetland"]].forEach((pair) => {
    toolButtons[pair[0]] = button(pair[1], { id: "tide-tool-" + pair[0], "aria-pressed": "false" }, () => setTool(pair[0]));
    tools.appendChild(toolButtons[pair[0]]);
  });
  const lift = button("↩ Lift one", { id: "tide-lift", title: "Take a unit off the chosen stretch to place it elsewhere" }, () => {
    if (chosen != null && py("view_lift", chosen)) show(chosen, "Lifted one unit. It can be placed again for free.");
  });
  tools.appendChild(lift);
  const info = el("p", { id: "tide-map-info", class: "tide-map-info", role: "status" });
  const row = el("div", { class: "tide-stretches", role: "group", "aria-label": "Coast stretches A to H" });
  const stretchButtons = [];
  for (let col = 0; col < NAMES.length; col += 1) {
    const b = button(NAMES[col], { id: "tide-stretch-" + col, "aria-pressed": "false" }, () => act(col, tool));
    b.addEventListener("mouseenter", () => show(col));
    b.addEventListener("focus", () => show(col));
    stretchButtons.push(b);
    row.appendChild(b);
  }
  scene.insertBefore(tools, grid);
  scene.insertBefore(row, grid.nextSibling);
  scene.insertBefore(info, row.nextSibling);

  const HELP = "Pick 🧱 or 🌾, then click a stretch of coast. Hover a stretch to see its protection range. "
    + "Seawall and wetland count the same; the choice is how your coast looks.";

  function show(col, message) {
    highlight(col, col != null && tool !== "look");
    info.textContent = message || (col == null ? note || HELP : rangeText(col));
  }
  function setTool(next) {
    tool = next;
    Object.keys(toolButtons).forEach((key) => toolButtons[key].setAttribute("aria-pressed", key === tool ? "true" : "false"));
    grid.setAttribute("data-tide-tool", tool);
    show(chosen);
  }
  function act(col, kind) {
    chosen = col;
    window.TideViews.clearPreview();
    if (kind === "look") { show(col); render(); return; }
    const result = place(col, kind);
    render();
    show(col, result + " " + rangeText(col));
  }
  function render() {
    if (!data) return;
    stretchButtons.forEach((b, col) => {
      const have = counts(col);
      b.textContent = NAMES[col] + (have.wall ? " 🧱" + have.wall : "") + (have.wetland ? " 🌾" + have.wetland : "");
      b.setAttribute("aria-label", "Stretch " + NAMES[col] + ": " + have.wall + " seawall, " + have.wetland + " wetland");
      b.setAttribute("aria-pressed", chosen === col ? "true" : "false");
    });
    lift.disabled = chosen == null || !(counts(chosen).wall + counts(chosen).wetland);
  }

  grid.addEventListener("mouseover", (e) => { const at = tilePos(e.target); if (at) show(at.col); });
  grid.addEventListener("mouseleave", () => show(chosen));
  grid.addEventListener("focusin", (e) => { const at = tilePos(e.target); if (at) show(at.col); });
  grid.addEventListener("click", (e) => { const at = tilePos(e.target); if (at) act(at.col, tool); });
  grid.addEventListener("keydown", (e) => {
    const at = tilePos(e.target);
    if (!at || (e.key !== "Enter" && e.key !== " ")) return;
    e.preventDefault();
    act(at.col, tool);
  });

  // ---- R4-TIPC-3: the right-click menu (also the Menu key, Shift+F10 or the "Actions" button) ----------------------
  const menu = el("div", { id: "tide-map-menu", class: "tide-menu", role: "menu", "aria-label": "Stretch actions" });
  menu.hidden = true;
  let menuCol = 0;
  let menuBack = null;
  [["wall", "🧱 Build seawall"], ["wetland", "🌾 Restore wetland"], ["look", "🔍 Inspect"], ["plan", "🧭 Add to the planner"]]
    .forEach((pair) => {
      menu.appendChild(button(pair[1], { id: "tide-menu-" + pair[0], role: "menuitem", tabindex: "-1" }, () => {
        closeMenu(pair[0] !== "plan");
        chosen = menuCol;
        if (pair[0] === "plan") {
          if (py("view_plan_add")) show(menuCol, "One Adaptation unit added to the planner's next season. Nothing is spent yet.");
          render();
        } else if (pair[0] === "look") {
          const tiles = columnTiles(menuCol);
          show(menuCol, rangeText(menuCol) + " Rows: " + tiles.map((t, i) => (i + 1) + " "
            + (t.classList.contains("coastline-flooded") ? "flooded" : "floods at " + Math.round(data.thresholds[i]))).join(", ") + ".");
          render();
        } else act(menuCol, pair[0]);
      }));
    });
  document.body.appendChild(menu);
  function openMenu(col, x, y) {
    menuCol = col;
    menuBack = document.activeElement;
    menu.setAttribute("aria-label", "Actions for stretch " + NAMES[col]);
    menu.hidden = false;
    menu.style.left = Math.max(4, Math.min(x, window.innerWidth - menu.offsetWidth - 4)) + "px";
    menu.style.top = Math.max(4, Math.min(y, window.innerHeight - menu.offsetHeight - 4)) + "px";
    menu.firstChild.focus();
  }
  function closeMenu(refocus) {
    if (menu.hidden) return;
    menu.hidden = true;
    if (refocus && menuBack && document.contains(menuBack)) menuBack.focus({ preventScroll: true });
  }
  function onContext(e) {
    const at = tilePos(e.target);
    const stretch = e.target.closest ? e.target.closest("[id^='tide-stretch-']") : null;
    const col = at ? at.col : stretch ? Number(stretch.id.slice("tide-stretch-".length)) : null;
    if (col == null) return;
    e.preventDefault();
    const box = e.target.getBoundingClientRect();
    openMenu(col, e.clientX || box.left, e.clientY || box.bottom);
  }
  grid.addEventListener("contextmenu", onContext);
  row.addEventListener("contextmenu", onContext);
  const actions = button("⋯ Actions", { id: "tide-actions", "aria-haspopup": "menu", title: "Actions for the chosen stretch (or right-click the coast)" }, () => {
    const box = actions.getBoundingClientRect();
    openMenu(chosen == null ? 0 : chosen, box.left, box.bottom);
  });
  tools.appendChild(actions);
  menu.addEventListener("keydown", (e) => {
    const items = Array.from(menu.children);
    const at = items.indexOf(document.activeElement);
    const step = e.key === "ArrowDown" ? 1 : e.key === "ArrowUp" ? -1 : 0;
    if (step) items[(at + step + items.length) % items.length].focus();
    else if (e.key === "Home") items[0].focus();
    else if (e.key === "End") items[items.length - 1].focus();
    else if (e.key === "Escape" || e.key === "Tab") closeMenu(true);
    else return;
    e.preventDefault();
    e.stopPropagation();
  });
  document.addEventListener("pointerdown", (e) => { if (!menu.contains(e.target)) closeMenu(false); });

  // ---- R4-TIPC-7: middle-click (or P, or the Preview button) flips a stretch between seawall and wetland previews --
  let preview = null; // { col, kind }
  function drawPreview() {
    grid.querySelectorAll(".tide-ghost-unit").forEach((t) => { t.classList.remove("tide-ghost-unit"); t.removeAttribute("data-ghost"); });
    if (!preview || !data || data.scrubbed) return;
    const tiles = columnTiles(preview.col);
    const dry = tiles.filter((t) => t.classList.contains("coastline-land"));
    const tile = dry[dry.length - 1] || tiles[tiles.length - 1];
    if (!tile) return;
    tile.classList.add("tide-ghost-unit");
    tile.setAttribute("data-ghost", ICON[preview.kind]);
  }
  function flipPreview(col) {
    preview = { col: col, kind: preview && preview.col === col && preview.kind === "wall" ? "wetland" : "wall" };
    chosen = col;
    highlight(col, true);
    drawPreview();
    render();
    info.textContent = "Preview only, nothing built: a " + WORD[preview.kind] + " on stretch " + NAMES[col] + ". "
      + (preview.kind === "wall" ? "A hard wall that holds the line. " : "Marsh that soaks up waves and shelters wildlife. ")
      + "In this game both do the same: " + rangeText(col);
  }
  function clearPreview() { preview = null; drawPreview(); }
  grid.addEventListener("mousedown", (e) => { if (e.button === 1 && tilePos(e.target)) e.preventDefault(); });
  grid.addEventListener("auxclick", (e) => {
    const at = tilePos(e.target);
    if (!at || e.button !== 1) return;
    e.preventDefault();
    flipPreview(at.col);
  });
  const previewButton = button("👁 Preview", { id: "tide-preview", title: "Flip the chosen stretch between seawall and wetland previews (middle-click, or P)" },
    () => flipPreview(chosen == null ? 0 : chosen));
  tools.appendChild(previewButton);
  [grid, row].forEach((node) => node.addEventListener("keydown", (e) => {
    if (e.key.toLowerCase() !== "p" || e.ctrlKey || e.metaKey || e.altKey) return;
    const at = tilePos(e.target);
    const stretch = e.target.closest("[id^='tide-stretch-']");
    const col = at ? at.col : stretch ? Number(stretch.id.slice("tide-stretch-".length)) : null;
    if (col == null) return;
    e.preventDefault();
    flipPreview(col);
  }));
  Object.assign(window.TideViews, { clearPreview: clearPreview, redrawPreview: drawPreview });

  Object.assign(window.TideViews, { map: { act: act, show: show, setTool: setTool, tools: tools, info: info,
    get tool() { return tool; }, get chosen() { return chosen; }, set chosen(col) { chosen = col; render(); } } });
  window.TideViews.onRender(() => { render(); show(chosen); window.TideViews.redrawPreview(); });
  setTool("look");
})();
