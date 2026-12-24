/* Logic Gates on a phone (R4-LGMO-10): Move chips. Tap a chip, then tap its new spot; a list and four arrows do the same
   without tapping the board. The engine draws the wires to wherever a chip is (action "place"). Positions are a per-device
   drawing choice: they are never part of a save. */
(function () {
  "use strict";
  var POS_KEY = "logic-gates:chip-pos", SNAP_KEY = "logic-gates:snap";
  var GRID = 20, NUDGE = 4;
  var moving = false, picked = null, sent = false;

  function $(id) { return document.getElementById(id); }
  function lsGet(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function lsSet(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* convenience only */ } }
  function page() { return window.LogicGatesPage; }
  function view() { return page() ? page().view() : null; }
  function phone() {
    if (window.NOYVJ_LAYOUT === "pc") return false;
    try { return window.innerWidth <= 600 || window.matchMedia("(pointer: coarse)").matches; } catch (e) { return window.innerWidth <= 600; }
  }
  function snapOn() { return lsGet(SNAP_KEY) !== "0"; }
  function layout() {
    try {
      var data = JSON.parse(lsGet(POS_KEY) || "{}");
      return data && typeof data === "object" ? data : {};
    } catch (e) { return {}; }
  }
  function store(data) {
    lsSet(POS_KEY, JSON.stringify(data));
    page().send({ action: "place", layout: data });
  }

  function box(id) {                       // the chip's place on the drawing, read from the drawing itself
    var rect = document.querySelector("#lg-board [data-chip='" + id + "'] rect");
    if (!rect) return null;
    return { x: +rect.getAttribute("x"), y: +rect.getAttribute("y"), w: +rect.getAttribute("width"), h: +rect.getAttribute("height") };
  }
  function put(id, x, y) {
    var v = view(), data = layout(), lid = v.level.id;
    var step = snapOn() ? GRID : 1;
    data[lid] = data[lid] || {};
    data[lid][id] = [Math.max(0, Math.min(4000, Math.round(x / step) * step)), Math.max(0, Math.min(4000, Math.round(y / step) * step))];
    store(data);
    page().announce("Chip " + id + " moved.");
  }
  function nudge(dx, dy) {
    var b = picked !== null && box(picked);
    if (!b) return;
    var step = snapOn() ? GRID : NUDGE;
    put(picked, b.x + dx * step, b.y + dy * step);
  }

  // ---- the panel -------------------------------------------------------------------------------------
  function paint() {
    var v = view();
    if (!v) return;
    var chips = v.board.chips, ids = chips.map(function (c) { return c.id; });
    if (ids.indexOf(picked) === -1) picked = ids.length ? ids[0] : null;
    var list = $("lg-move-chip");
    list.textContent = "";
    chips.forEach(function (c) {
      var o = document.createElement("option");
      o.value = String(c.id);
      o.textContent = "#" + c.id + " " + c.label;
      o.selected = c.id === picked;
      list.appendChild(o);
    });
    if (!chips.length) list.appendChild(document.createElement("option")).textContent = "No chips on the board";
    var g = moving && picked !== null && document.querySelector("#lg-board [data-chip='" + picked + "']");
    Array.prototype.forEach.call(document.querySelectorAll("#lg-board .lg-picked-chip"), function (n) { n.classList.remove("lg-picked-chip"); });
    if (g) g.classList.add("lg-picked-chip");
    $("lg-snap-toggle").setAttribute("aria-pressed", String(snapOn()));
  }
  function setMoving(on) {
    moving = on && phone();
    $("lg-move-panel").hidden = !moving;
    $("lg-move-btn").setAttribute("aria-pressed", String(moving));
    paint();
  }

  // In move mode a tap on the board moves chips instead of wiring them; switches still flip.
  function onBoardTap(e) {
    if (!moving || e.target.closest("[data-flip]")) return;
    var svg = $("lg-board");
    if (!svg) return;
    e.stopPropagation();
    var chip = e.target.closest("[data-chip]");
    if (chip) { picked = +chip.getAttribute("data-chip"); paint(); return; }
    var b = picked !== null && box(picked);
    if (!b) return;
    var r = svg.getBoundingClientRect(), view_ = svg.viewBox.baseVal;
    put(picked, (e.clientX - r.left) * view_.width / r.width - b.w / 2, (e.clientY - r.top) * view_.height / r.height - b.h / 2);
  }

  function onView(e) {
    var d = e.detail;
    if (!sent) {                        // hand the stored layout to the engine once, when it has drawn the first board
      sent = true;
      var data = layout();
      if (phone() && Object.keys(data).length) { page().send({ action: "place", layout: data }); return; }
    }
    // a chip that was just added (or an answer put on the board) starts in its automatic spot, not where an old one sat
    var all = layout(), lid = d.view.level.id, spots = all[lid], act = d.request.action;
    if (spots && (act === "add" || act === "answer")) {
      var ids = d.view.board.chips.map(function (c) { return String(c.id); });
      var stale = act === "answer" ? Object.keys(spots) : [ids[ids.length - 1]].filter(function (id) { return spots[id]; });
      if (stale.length) {
        stale.forEach(function (id) { delete spots[id]; });
        store(all);
        return;
      }
    }
    paint();
  }

  function init() {
    $("lg-move-btn").addEventListener("click", function () { setMoving(!moving); });
    $("lg-move-chip").addEventListener("change", function () { picked = +this.value; paint(); });
    $("lg-move-left").addEventListener("click", function () { nudge(-1, 0); });
    $("lg-move-right").addEventListener("click", function () { nudge(1, 0); });
    $("lg-move-up").addEventListener("click", function () { nudge(0, -1); });
    $("lg-move-down").addEventListener("click", function () { nudge(0, 1); });
    $("lg-snap-toggle").addEventListener("click", function () { lsSet(SNAP_KEY, snapOn() ? "0" : "1"); paint(); });
    $("lg-move-reset").addEventListener("click", function () {
      var data = layout();
      delete data[view().level.id];
      store(data);
      page().announce("Chips put back.");
    });
    $("board-scroll").addEventListener("click", onBoardTap, true);
    document.addEventListener("keydown", function (e) {
      var keys = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };
      if (!moving || !keys[e.key] || e.altKey || e.ctrlKey || e.metaKey || (e.target && /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName))) return;
      e.preventDefault();
      nudge(keys[e.key][0], keys[e.key][1]);
    });
    document.addEventListener("lg:view", onView);
    window.addEventListener("resize", function () { if (moving && !phone()) setMoving(false); });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
