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

  T.phone = { read: read, write: write, scene: scene, say: say, get armed() { return armed; },
    get chosen() { return chosen; }, set chosen(col) { chosen = col; syncLift(); } };
})();
