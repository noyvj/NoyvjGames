/* Tide, phone layout only (640 px wide and under, Classic page): the drag-to-build harbour and the other R4-TIMO views.
   Loaded with defer; uses coast-build.js. Every gesture has a tap and a keyboard way, and a drag never spends without
   being confirmed unless the player turns "Place without asking" on. */
(function () {
  "use strict";
  const T = window.TideViews;
  if (!T || T.isPc || !T.grid) return;
  const el = T.el;
  const button = T.button;
  const root = document.documentElement;
  const grid = T.grid;
  const scene = grid.parentNode;

  function read(key, fallback) {
    try { const v = localStorage.getItem(key); return v == null ? fallback : v; } catch (e) { return fallback; }
  }
  function write(key, value) { try { localStorage.setItem(key, value); } catch (e) { /* a convenience only */ } }
  // Phone-only rules hang off this, so a widened window goes straight back to the ordinary page.
  function syncPhone() { root.classList.toggle("tide-phone", T.isPhone()); }
  syncPhone();
  if (T.phoneQuery && T.phoneQuery.addEventListener) T.phoneQuery.addEventListener("change", syncPhone);

  // The bottom dock would cover the coast on a phone, so there it keeps only the Advance row: the investment rows and
  // the season notes sit in the page instead. A wider window puts them back.
  const dock = document.getElementById("actions-dock");
  if (dock) {
    const holder = el("div", { id: "tide-phone-invest" });
    dock.parentNode.insertBefore(holder, dock);
    const moved = ["investments", "balance-display", "domino-display", "speedrun-display", "net-funds-chip"]
      .map((id) => document.getElementById(id)).filter(Boolean);
    const advanceRow = dock.querySelector(".advance-row");
    const arrange = () => moved.forEach((node) => {
      if (T.isPhone()) holder.appendChild(node);
      else dock.insertBefore(node, advanceRow);
    });
    arrange();
    if (T.phoneQuery && T.phoneQuery.addEventListener) T.phoneQuery.addEventListener("change", arrange);
  }

  // ---- R4-TIMO-1: drag a seawall or wetland onto the coast ----------------------------------------------------------
  let armed = null; // "wall" or "wetland" after a tap on a chip
  let chosen = null; // the stretch last dropped on or tapped
  let pending = null; // { col, kind } waiting for a yes
  let autoPlace = read("tide-place-without-asking", "off") === "on";

  const palette = el("div", { id: "tide-palette", class: "tide-palette tide-phone-only", role: "group", "aria-label": "Build on the coast" });
  const chips = {};
  ["wall", "wetland"].forEach((kind) => {
    chips[kind] = button(T.ICON[kind] + " " + (kind === "wall" ? "Seawall" : "Wetland"),
      { id: "tide-chip-" + kind, class: "secondary tide-chip", "aria-pressed": "false" });
    palette.appendChild(chips[kind]);
  });
  const liftButton = button("↩ Lift one", { id: "tide-phone-lift" }, () => {
    if (chosen != null && T.py("view_lift", chosen)) say("Lifted one unit from stretch " + T.NAMES[chosen] + ". It can be placed again for free.");
  });
  palette.appendChild(liftButton);
  const note = el("p", { id: "tide-build-note", class: "tide-map-info tide-phone-only", role: "status" });
  const confirmText = el("span", { id: "tide-drop-text" });
  const yes = button("Build", { id: "tide-drop-yes" });
  const no = button("Cancel", { id: "tide-drop-no" });
  const confirmBox = el("div", { id: "tide-drop-confirm", class: "tide-drop-confirm tide-phone-only", role: "group", "aria-labelledby": "tide-drop-text" },
    [confirmText, yes, no]);
  confirmBox.hidden = true;
  const auto = el("input", { type: "checkbox", id: "tide-auto-place" });
  auto.checked = autoPlace;
  const autoLabel = el("label", { class: "tide-auto-place tide-phone-only", for: "tide-auto-place" }, [auto]);
  autoLabel.appendChild(document.createTextNode(" Place without asking (a drop or tap spends at once)"));
  auto.addEventListener("change", () => { autoPlace = auto.checked; write("tide-place-without-asking", autoPlace ? "on" : "off"); });
  const HINT = "Drag 🧱 or 🌾 onto the coast, or tap one and then tap a stretch. Both count the same.";
  [palette, confirmBox, note, autoLabel].reduce((after, node) => {
    scene.insertBefore(node, after.nextSibling);
    return node;
  }, grid);
  note.textContent = HINT;

  function say(text) { note.textContent = text; }
  function arm(kind) {
    armed = kind;
    Object.keys(chips).forEach((k) => chips[k].setAttribute("aria-pressed", k === armed ? "true" : "false"));
    if (armed) say("Now tap the stretch of coast for the " + T.WORD[armed] + ".");
  }
  function closeConfirm(refocus) {
    confirmBox.hidden = true;
    if (refocus && pending) chips[pending.kind].focus({ preventScroll: true });
    pending = null;
    T.highlight(null);
  }
  function build(col, kind) {
    const result = T.place(col, kind);
    say(result + " " + T.rangeText(col));
  }
  // A drop or a tap asks first, unless "Place without asking" is on.
  function attempt(col, kind) {
    chosen = col;
    arm(null);
    syncLift();
    const why = T.blocked();
    if (why) { say(why); return; }
    if (autoPlace) { closeConfirm(false); build(col, kind); return; }
    pending = { col: col, kind: kind };
    const free = T.data.unplaced > 0;
    confirmText.textContent = "Build a " + T.WORD[kind] + " on stretch " + T.NAMES[col]
      + (free ? " (already bought, free)?" : " for " + T.data.cost + " funds?");
    confirmBox.hidden = false;
    T.highlight(col, true);
    say(T.rangeText(col));
    yes.focus({ preventScroll: true });
  }
  yes.addEventListener("click", () => {
    const what = pending;
    if (!what) return;
    closeConfirm(false);
    build(what.col, what.kind);
  });
  no.addEventListener("click", () => { closeConfirm(true); say("Nothing built."); });
  confirmBox.addEventListener("keydown", (e) => { if (e.key === "Escape") { e.stopPropagation(); closeConfirm(true); say("Nothing built."); } });

  Object.keys(chips).forEach((kind) => {
    const chip = chips[kind];
    let drag = null;
    let dragged = false;
    chip.addEventListener("pointerdown", (e) => {
      if (e.button !== 0) return;
      drag = { x: e.clientX, y: e.clientY, ghost: null, col: null };
      dragged = false;
      try { chip.setPointerCapture(e.pointerId); } catch (err) { /* synthetic pointer */ }
    });
    chip.addEventListener("pointermove", (e) => {
      if (!drag) return;
      if (!drag.ghost) {
        if (Math.hypot(e.clientX - drag.x, e.clientY - drag.y) < 10) return;
        dragged = true;
        closeConfirm(false);
        drag.ghost = el("div", { class: "tide-drag-ghost", "aria-hidden": "true", text: T.ICON[kind] });
        document.body.appendChild(drag.ghost);
      }
      drag.ghost.style.left = e.clientX + "px";
      drag.ghost.style.top = e.clientY + "px";
      const at = T.tilePos(document.elementFromPoint(e.clientX, e.clientY));
      drag.col = at && grid.contains(at.tile) ? at.col : null;
      T.highlight(drag.col, true);
    });
    const drop = (e, cancelled) => {
      if (!drag) return;
      const done = drag;
      drag = null;
      if (!done.ghost) return;
      done.ghost.remove();
      T.highlight(null);
      if (cancelled || done.col == null) say("Nothing built: let go over the coast to place it.");
      else attempt(done.col, kind);
    };
    chip.addEventListener("pointerup", (e) => drop(e, false));
    chip.addEventListener("pointercancel", (e) => drop(e, true));
    chip.addEventListener("click", () => {
      if (dragged) { dragged = false; return; } // the click that ends a drag
      closeConfirm(false);
      if (armed === kind) { arm(null); say(HINT); } else arm(kind);
    });
  });

  function syncLift() {
    const have = chosen == null ? null : T.counts(chosen);
    liftButton.disabled = !have || !(have.wall + have.wetland);
  }
  grid.addEventListener("click", (e) => {
    const at = T.tilePos(e.target);
    if (!at || !T.isPhone()) return;
    chosen = at.col;
    if (armed) attempt(at.col, armed);
    syncLift();
  });
  grid.addEventListener("keydown", (e) => {
    const at = T.tilePos(e.target);
    if (!at || !T.isPhone() || (e.key !== "Enter" && e.key !== " ")) return;
    e.preventDefault();
    chosen = at.col;
    if (armed) attempt(at.col, armed); else say(T.rangeText(at.col));
    syncLift();
  });
  T.onRender(syncLift);

  // ---- R4-TIMO-2: a big Advance button at the bottom centre, ringed with the seasons left in the year -----------------
  const advance = document.getElementById("advance-season-button");
  const row = advance && advance.parentNode;
  if (row) {
    const ring = el("span", { class: "tide-ring", "aria-hidden": "true" });
    const left = el("span", { class: "tide-ring-count", "aria-hidden": "true" });
    const words = el("span", { id: "tide-year-left", class: "sr-only" });
    const wrap = el("span", { class: "tide-ring-wrap" }, [ring, left, words]);
    row.insertBefore(wrap, advance);
    wrap.appendChild(advance);
    advance.setAttribute("aria-describedby", "tide-year-left");
    T.onRender(() => {
      // Season 1 is spring, so a year is four seasons from there; the current one still counts as left.
      const seasons = 4 - ((T.data.season - 1) % 4);
      ring.style.setProperty("--tide-left", seasons / 4);
      left.textContent = String(seasons);
      words.textContent = seasons + (seasons === 1 ? " season left" : " seasons left") + " in this year.";
    });
  }

  // ---- R4-TIMO-3: a slim sea-level gauge on the screen edge, with the next flood line marked --------------------------
  const gaugeFill = el("span", { class: "tide-gauge-fill", "aria-hidden": "true" });
  const gaugeLine = el("span", { class: "tide-gauge-line", "aria-hidden": "true" });
  const gauge = button("", { id: "tide-gauge", class: "tide-gauge tide-phone-only", "aria-expanded": "false" }, () => {
    const open = bubble.hidden;
    bubble.hidden = !open;
    gauge.setAttribute("aria-expanded", open ? "true" : "false");
  });
  gauge.append(gaugeFill, gaugeLine);
  const bubble = el("p", { id: "tide-gauge-text", class: "tide-gauge-text tide-phone-only", role: "status" });
  bubble.hidden = true;
  document.body.append(gauge, bubble);
  gauge.addEventListener("keydown", (e) => {
    if (e.key === "Escape") { bubble.hidden = true; gauge.setAttribute("aria-expanded", "false"); }
  });
  T.onRender(() => {
    const data = T.data;
    // The top of the gauge is the sea level that floods the last row.
    const top = Math.max.apply(null, data.thresholds);
    const part = (level) => Math.max(0, Math.min(100, (level / top) * 100)) + "%";
    gaugeFill.style.height = part(data.sea_level);
    const next = data.next_flood;
    gaugeLine.hidden = next == null;
    if (next != null) gaugeLine.style.bottom = part(next);
    const words = "Sea level " + Math.round(data.sea_level)
      + (next == null ? ". Every row is under water." : ". The next row floods at " + Math.round(next) + ".");
    gauge.setAttribute("aria-label", "Sea-level gauge. " + words);
    bubble.textContent = words;
  });

  // ---- R4-TIMO-4: double-tap a stretch to zoom the harbour into it (and its two neighbours) ---------------------------
  let zoom = null; // the first of the three stretches shown, or null for the whole coast
  let lastTap = { col: null, at: 0 };
  const zoomButton = button("🔍 Zoom", { id: "tide-zoom", "aria-pressed": "false", title: "Shortcut: Z, or double-tap the coast" }, () => {
    setZoom(zoom == null ? (chosen == null ? 0 : chosen) : null);
  });
  palette.appendChild(zoomButton);
  function applyZoom() {
    const on = zoom != null && T.isPhone();
    grid.classList.toggle("tide-zoomed", on);
    grid.querySelectorAll(".coastline-tile").forEach((tile) => {
      const at = T.tilePos(tile);
      tile.classList.toggle("tide-zoom-out", on && Boolean(at) && (at.col < zoom || at.col > zoom + 2));
    });
    zoomButton.setAttribute("aria-pressed", on ? "true" : "false");
    zoomButton.textContent = on ? "🔍 Whole coast" : "🔍 Zoom";
  }
  // col null shows the whole coast; a stretch is centred in a window of three.
  function setZoom(col) {
    zoom = col == null ? null : Math.max(0, Math.min(T.NAMES.length - 3, col - 1));
    applyZoom();
    say(zoom == null ? "Showing the whole coast."
      : "Zoomed on stretches " + T.NAMES[zoom] + " to " + T.NAMES[zoom + 2] + ". " + T.rangeText(col));
  }
  grid.addEventListener("pointerup", (e) => {
    const at = T.tilePos(e.target);
    if (!at || !T.isPhone() || armed || !confirmBox.hidden) { lastTap = { col: null, at: 0 }; return; }
    const now = Date.now();
    if (lastTap.col === at.col && now - lastTap.at < 350) {
      lastTap = { col: null, at: 0 };
      chosen = at.col;
      syncLift();
      setZoom(zoom == null ? at.col : null);
    } else lastTap = { col: at.col, at: now };
  });
  document.addEventListener("keydown", (e) => {
    if ((e.key !== "z" && e.key !== "Z") || e.ctrlKey || e.metaKey || e.altKey || !T.isPhone()) return;
    if (e.target && e.target.closest && e.target.closest("input, textarea, select")) return;
    const at = T.tilePos(e.target);
    setZoom(zoom == null ? (at ? at.col : chosen == null ? 0 : chosen) : null);
  });
  T.onRender(applyZoom);

  // ---- A bottom sheet, shared by the season strip (R4-TIMO-5) and the graph press (R4-TIMO-8) ---------------------------
  const sheetTitle = el("h2", { id: "tide-sheet-title", tabindex: "-1" });
  const sheetBody = el("div", { class: "tide-sheet-body" });
  const sheetClose = button("✕ Close", { id: "tide-sheet-close" }, () => closeSheet());
  const sheet = el("div", { id: "tide-sheet", class: "tide-sheet tide-phone-only", role: "dialog", "aria-labelledby": "tide-sheet-title" },
    [sheetTitle, sheetBody, sheetClose]);
  sheet.hidden = true;
  document.body.appendChild(sheet);
  let sheetFrom = null;
  function openSheet(title, nodes, from) {
    sheetTitle.textContent = title;
    sheetBody.textContent = "";
    nodes.forEach((node) => sheetBody.appendChild(node));
    sheetFrom = from || null;
    sheet.hidden = false;
    sheetTitle.focus({ preventScroll: true });
  }
  function closeSheet() {
    if (sheet.hidden) return;
    sheet.hidden = true;
    if (sheetFrom && document.contains(sheetFrom)) sheetFrom.focus({ preventScroll: true });
  }
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !sheet.hidden) { e.preventDefault(); closeSheet(); } });

  // What happened in one resolved season, as sheet paragraphs.
  function seasonFacts(row) {
    const names = ["Output", "Acidity Reduction", "Adaptation"];
    const bought = row.bought && names.map((name, i) => (row.bought[i] ? row.bought[i] + " " + name : "")).filter(Boolean);
    const lines = [
      "You bought: " + (bought ? bought.join(", ") || "nothing" : "not recorded") + ".",
      "Income: " + (row.income == null ? "not recorded" : Math.round(row.income)) + ". Funds at the end: " + Math.round(row.funds) + ".",
      "Sea level " + (row.sea == null ? "not recorded" : Math.round(row.sea)) + ", acidity " + row.acidity.toFixed(1)
        + ", fishing yield " + Math.round(row.fish_yield * 100) + "%, rows dry " + row.rows_dry + ".",
    ];
    return lines.map((text) => el("p", { text: text }));
  }
  // The coast after season N is the coast at the start of N + 1; the newest one is simply the live game.
  function viewThen(season) {
    return button("🌊 See the harbour after this season", { class: "secondary tide-sheet-view" }, () => {
      T.py("scrub_to", season + 1);
      closeSheet();
      grid.scrollIntoView({ block: "center" });
      say(season + 1 >= T.data.season ? "This is the harbour now."
        : "Looking back: the harbour after season " + season + ". Use Back to live to return.");
    });
  }

  // ---- R4-TIMO-5: a swipeable season strip at the top, tiny bars for income and sea level ------------------------------
  const strip = el("div", { id: "tide-strip", class: "tide-strip tide-phone-only", role: "group",
    "aria-label": "Season history: the left bar is income, the right bar is sea level. Arrow keys move between seasons." });
  const game = document.getElementById("game");
  const heading = game && game.querySelector("h1");
  if (heading) heading.parentNode.insertBefore(strip, heading.nextSibling);
  let stripStamp = "";
  let stripRows = [];
  function drawStrip() {
    stripRows = T.json("view_history") || [];
    const stamp = stripRows.length + ":" + (stripRows.length ? JSON.stringify(stripRows[stripRows.length - 1]) : "");
    if (stamp === stripStamp) return;
    stripStamp = stamp;
    strip.textContent = "";
    if (!stripRows.length) { strip.appendChild(el("p", { class: "tide-strip-empty", text: "Each season you finish appears here." })); return; }
    const most = (key) => Math.max.apply(null, stripRows.map((r) => r[key] || 0).concat([1]));
    const topIncome = most("income");
    const topSea = most("sea");
    stripRows.forEach((row, index) => {
      const bar = (name, value, top) => el("span", { class: "tide-bar tide-bar--" + name,
        style: "height:" + (value == null ? 0 : Math.max(2, Math.round((value / top) * 26))) + "px" });
      const chip = button("", { class: "secondary tide-season", "data-season": String(row.season),
        tabindex: index === stripRows.length - 1 ? "0" : "-1",
        "aria-label": "Season " + row.season + ": income " + (row.income == null ? "not recorded" : Math.round(row.income))
          + ", sea level " + (row.sea == null ? "not recorded" : Math.round(row.sea)) + ". Open." },
        () => openSheet("Season " + row.season, seasonFacts(row).concat([viewThen(row.season)]), chip));
      chip.appendChild(el("span", { class: "tide-bars", "aria-hidden": "true" },
        [bar("income", row.income, topIncome), bar("sea", row.sea, topSea)]));
      chip.appendChild(el("span", { class: "tide-season-name", text: "S" + row.season }));
      strip.appendChild(chip);
    });
    strip.scrollLeft = strip.scrollWidth;
  }
  strip.addEventListener("keydown", (e) => {
    const chips = Array.from(strip.querySelectorAll(".tide-season"));
    const at = chips.indexOf(document.activeElement);
    const to = { ArrowLeft: at - 1, ArrowRight: at + 1, Home: 0, End: chips.length - 1 }[e.key];
    if (at < 0 || to === undefined || !chips[to]) return;
    e.preventDefault();
    chips[at].tabIndex = -1;
    chips[to].tabIndex = 0;
    chips[to].focus();
  });
  T.onRender(drawStrip);
  // A strip built while hidden (a wide window) has nowhere to scroll: go to the newest season on turning phone.
  if (T.phoneQuery && T.phoneQuery.addEventListener) T.phoneQuery.addEventListener("change", () => { strip.scrollLeft = strip.scrollWidth; });

  // A row of phone views under the season strip, and the full-screen overlays they open.
  const quick = el("div", { id: "tide-quick", class: "tide-quick tide-phone-only", role: "group", "aria-label": "Phone views" });
  if (heading) heading.parentNode.insertBefore(quick, strip.nextSibling);
  function overlay(id, className, label) {
    const node = el("div", { id: id, class: "tide-overlay tide-phone-only " + className, role: "dialog", "aria-modal": "true",
      "aria-label": label });
    node.hidden = true;
    document.body.appendChild(node);
    let from = null;
    // Everything behind goes inert, so Tab and a screen reader stay inside the overlay.
    const behind = () => ["game", "actions-dock", "tide-gauge", "tide-rail"].map((n) => document.getElementById(n)).filter(Boolean);
    node.open = (opener) => {
      from = opener || null;
      node.hidden = false;
      behind().forEach((n) => { n.inert = true; });
      root.classList.add("tide-overlay-open");
    };
    node.close = () => {
      if (node.hidden) return;
      node.hidden = true;
      behind().forEach((n) => { n.inert = false; });
      root.classList.remove("tide-overlay-open");
      if (from && document.contains(from)) from.focus({ preventScroll: true });
    };
    document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !node.hidden) { e.preventDefault(); node.close(); } });
    if (T.phoneQuery && T.phoneQuery.addEventListener) T.phoneQuery.addEventListener("change", () => { if (!T.isPhone()) node.close(); });
    return node;
  }

  // ---- R4-TIMO-6: the three meters as swipeable cards, one to a screen, the graph on the back ---------------------------
  const cards = overlay("tide-cards", "tide-cards", "Meter cards");
  const track = el("div", { class: "tide-card-track" });
  const counter = el("span", { class: "tide-card-counter", role: "status" });
  let cardAt = 0;
  const METERS = [
    ["acidity", "Ocean acidity", "Acidity bites the fishing a few seasons after you raise it."],
    ["fish", "Fishing yield", "This answers to the acidity of three seasons ago."],
    ["sea", "Sea level", "The sea rises whatever you do; adaptation only softens the damage."],
  ];
  const meterCards = METERS.map((meter) => {
    const value = el("p", { class: "tide-card-value" });
    const fill = el("span", { class: "tide-card-fill" });
    const front = el("div", { class: "tide-card-face" }, [value, el("div", { class: "tide-card-meter", "aria-hidden": "true" }, [fill]),
      el("p", { text: meter[2] })]);
    const graph = el("div", { class: "mini-graph tide-card-graph" });
    const back = el("div", { class: "tide-card-face" }, [graph]);
    back.hidden = true;
    const flip = button("📈 Flip to the graph", { class: "secondary tide-card-flip", "aria-pressed": "false" }, () => {
      const toBack = back.hidden;
      back.hidden = !toBack;
      front.hidden = toBack;
      flip.textContent = toBack ? "↩ Flip to the meter" : "📈 Flip to the graph";
      flip.setAttribute("aria-pressed", toBack ? "true" : "false");
      if (toBack) drawCardGraph(meter[0], graph);
    });
    const card = el("section", { class: "tide-card", "data-meter": meter[0], "aria-label": meter[1] },
      [el("h2", { text: meter[1] }), front, back, flip]);
    track.appendChild(card);
    return { kind: meter[0], card: card, value: value, fill: fill, back: back, graph: graph };
  });
  function drawCardGraph(kind, node) {
    node.innerHTML = T.py("view_graph", kind) || "<p>The graph appears after two seasons.</p>";
  }
  function fillCards() {
    if (cards.hidden) return;
    const data = T.data;
    const top = Math.max.apply(null, data.thresholds);
    const shown = {
      acidity: [data.acidity.toFixed(1), Math.min(1, data.acidity / 100)],
      fish: [Math.round(data.fish_yield * 100) + "%", Math.min(1, data.fish_yield)],
      sea: [String(Math.round(data.sea_level)), Math.min(1, data.sea_level / top)],
    };
    meterCards.forEach((c) => {
      c.value.textContent = shown[c.kind][0];
      c.fill.style.width = Math.round(shown[c.kind][1] * 100) + "%";
      if (!c.back.hidden) drawCardGraph(c.kind, c.graph);
    });
  }
  // Only the card on screen can be reached by Tab or a screen reader.
  function showCard(index, scroll) {
    cardAt = Math.max(0, Math.min(meterCards.length - 1, index));
    meterCards.forEach((c, i) => { c.card.inert = i !== cardAt; });
    counter.textContent = METERS[cardAt][1] + ", card " + (cardAt + 1) + " of " + meterCards.length;
    prev.disabled = cardAt === 0;
    next.disabled = cardAt === meterCards.length - 1;
    if (scroll) track.scrollLeft = cardAt * track.clientWidth;
  }
  const prev = button("◀", { class: "secondary", "aria-label": "Previous card" }, () => showCard(cardAt - 1, true));
  const next = button("▶", { class: "secondary", "aria-label": "Next card" }, () => showCard(cardAt + 1, true));
  const cardsClose = button("✕ Close", { id: "tide-cards-close" }, () => cards.close());
  cards.append(track, el("div", { class: "tide-card-nav" }, [prev, counter, next, cardsClose]));
  track.addEventListener("scroll", () => {
    const at = Math.round(track.scrollLeft / Math.max(1, track.clientWidth));
    if (at !== cardAt) showCard(at, false);
  });
  document.addEventListener("keydown", (e) => {
    if (cards.hidden) return;
    if (e.key === "ArrowRight") showCard(cardAt + 1, true);
    else if (e.key === "ArrowLeft") showCard(cardAt - 1, true);
  });
  quick.appendChild(button("📊 Meter cards", { id: "tide-open-cards", class: "secondary" }, (e) => {
    cards.open(e.currentTarget);
    showCard(cardAt, true);
    fillCards();
    cardsClose.focus({ preventScroll: true });
  }));
  T.onRender(fillCards);

  // ---- R4-TIMO-7: calm harbour: a dim slow scene, one health word, no numbers ---------------------------------------------
  const calm = overlay("tide-calm", "tide-calm", "Calm harbour");
  const word = el("p", { class: "tide-calm-word", role: "status" });
  const shore = el("div", { class: "tide-calm-shore", "aria-hidden": "true" });
  const waves = el("div", { class: "tide-calm-waves", "aria-hidden": "true" }, [el("span"), el("span"), el("span")]);
  const waiting = el("p", { class: "tide-calm-waiting" });
  const calmAdvance = button("Advance Season", { id: "tide-calm-advance", class: "secondary" }, () => document.getElementById("advance-season-button").click());
  // The same three investments by name only: each presses the ordinary button, price and rules unchanged.
  const calmInvest = [["output", "Build output"], ["reduction", "Cut acidity"], ["adaptation", "Strengthen the coast"]].map((pair) => {
    const real = document.getElementById(pair[0] + "-invest-button");
    const node = button(pair[1], { class: "secondary", "data-invest": pair[0] }, () => real.click());
    return { real: real, node: node };
  });
  const calmClose = button("Leave calm mode", { id: "tide-calm-close", class: "secondary" }, () => calm.close());
  calm.append(word, shore, waves, waiting, el("div", { class: "tide-calm-actions" },
    calmInvest.map((i) => i.node).concat([calmAdvance, calmClose])));
  function fillCalm() {
    if (calm.hidden) return;
    const health = T.py("view_health");
    if (word.textContent !== health) word.textContent = health;
    shore.textContent = "";
    T.data.thresholds.forEach((threshold, r) => {
      const wet = T.data.retreat_rows.indexOf(r) >= 0 || T.data.sea_level >= threshold;
      shore.appendChild(el("span", { class: wet ? "tide-calm-row tide-calm-row--wet" : "tide-calm-row" }));
    });
    calmInvest.forEach((i) => { i.node.disabled = i.real.disabled; });
    const market = document.getElementById("market-panel");
    waiting.textContent = market && !market.hidden ? "A trader is waiting. Leave calm mode to answer." : "";
  }
  quick.appendChild(button("🌙 Calm harbour", { id: "tide-open-calm", class: "secondary" }, (e) => {
    calm.open(e.currentTarget);
    fillCalm();
    calmClose.focus({ preventScroll: true });
  }));
  T.onRender(fillCalm);

  // ---- R4-TIMO-8: press and hold a season on a graph to see what you decided then -----------------------------------------
  // ui.js already tracks which point is under the finger (svg.__crosshairIndex, one line of text per point).
  function seasonAt(svg) {
    const lines = svg.__crosshairLines;
    const at = svg.__crosshairIndex;
    const match = lines && at != null && /Season (\d+)/.exec(lines[at] || "");
    return match ? Number(match[1]) : null;
  }
  function openDecisions(svg) {
    const season = seasonAt(svg);
    if (season == null) return;
    const row = (T.json("view_history") || []).find((h) => h.season === season);
    if (!row) { openSheet("Season " + season, [el("p", { text: "This season is not finished yet, so there is nothing to look back on." })], svg); return; }
    openSheet("Season " + season + ": what you decided", seasonFacts(row).concat([viewThen(season)]), svg);
  }
  let hold = null;
  const cancelHold = () => { if (hold) { window.clearTimeout(hold.timer); hold = null; } };
  const graphOf = (node) => (node && node.closest ? node.closest("svg[data-crosshair]") : null);
  document.addEventListener("pointerdown", (e) => {
    cancelHold();
    const svg = graphOf(e.target);
    if (!svg || !T.isPhone() || e.button !== 0) return;
    hold = { x: e.clientX, y: e.clientY, timer: window.setTimeout(() => { hold = null; openDecisions(svg); }, 500) };
  });
  document.addEventListener("pointermove", (e) => { if (hold && Math.hypot(e.clientX - hold.x, e.clientY - hold.y) > 10) cancelHold(); });
  ["pointerup", "pointercancel", "scroll"].forEach((name) => document.addEventListener(name, cancelHold, true));
  // A long press on a phone also asks for the context menu; the sheet is the answer here.
  document.addEventListener("contextmenu", (e) => { if (T.isPhone() && graphOf(e.target)) e.preventDefault(); });
  document.addEventListener("keydown", (e) => {
    const svg = graphOf(e.target);
    if (e.key !== "Enter" || !svg || !T.isPhone()) return;
    e.preventDefault();
    openDecisions(svg);
  });

  // ---- R4-TIMO-9: battery saver: the water and sky hold still, and the screen only changes when you act ----------------------
  // Every redraw in Tide already follows an action, so stopping the CSS animation is all it takes.
  let saver = read("tide-battery-saver", "off") === "on";
  const saverButton = button("🔋 Battery saver", { id: "tide-battery", class: "secondary" }, () => {
    saver = !saver;
    write("tide-battery-saver", saver ? "on" : "off");
    applySaver();
    say(saver ? "Battery saver on: waves and clouds hold still." : "Battery saver off.");
  });
  function applySaver() {
    root.toggleAttribute("data-tide-battery", saver && T.isPhone());
    saverButton.setAttribute("aria-pressed", saver ? "true" : "false");
    saverButton.textContent = saver ? "🔋 Battery saver: on" : "🔋 Battery saver: off";
  }
  quick.appendChild(saverButton);
  applySaver();
  if (T.phoneQuery && T.phoneQuery.addEventListener) T.phoneQuery.addEventListener("change", applySaver);

  // ---- R4-TIMO-10: the three investments as a thumb rail on one edge, with a flip for left-handers ----------------------
  const rail = el("div", { id: "tide-rail", class: "tide-rail tide-phone-only", role: "group", "aria-label": "Invest" });
  const railButtons = [["output", "🎣", "Output"], ["reduction", "🌿", "Acidity"], ["adaptation", "🧱", "Coast"]].map((spec) => {
    const real = document.getElementById(spec[0] + "-invest-button");
    const cost = el("span", { class: "tide-rail-cost" });
    const node = button("", { class: "secondary tide-rail-button", "data-rail": spec[0] }, () => real.click());
    node.append(el("span", { class: "tide-rail-icon", "aria-hidden": "true", text: spec[1] }),
      el("span", { class: "tide-rail-word", text: spec[2] }), cost);
    rail.appendChild(node);
    return { real: real, node: node, cost: cost, word: spec[2] };
  });
  let railSide = read("tide-rail-side", "right") === "left" ? "left" : "right";
  const flipSide = button("⇆", { id: "tide-rail-flip", class: "secondary tide-rail-flip" }, () => {
    railSide = railSide === "right" ? "left" : "right";
    write("tide-rail-side", railSide);
    applySide();
  });
  function applySide() {
    root.classList.toggle("tide-rail-left", railSide === "left");
    const other = railSide === "right" ? "left" : "right";
    flipSide.setAttribute("aria-label", "Move these buttons to the " + other + " edge");
    flipSide.title = "Move to the " + other + " edge";
  }
  rail.appendChild(flipSide);
  document.body.appendChild(rail);
  applySide();
  T.onRender(() => {
    railButtons.forEach((entry) => {
      const price = /\d+/.exec(entry.real.textContent || "");
      const words = price ? price[0] : "";
      entry.node.disabled = entry.real.disabled;
      entry.cost.textContent = words;
      entry.node.setAttribute("aria-label", "Invest in " + entry.word + (words ? ", " + words + " funds" : ""));
    });
  });

  T.phone = { overlay: overlay, quick: quick, openSheet: openSheet, closeSheet: closeSheet, seasonFacts: seasonFacts, viewThen: viewThen,
    sheet: sheet, read: read, write: write, scene: scene, say: say, get armed() { return armed; },
    get chosen() { return chosen; }, set chosen(col) { chosen = col; syncLift(); } };
})();
