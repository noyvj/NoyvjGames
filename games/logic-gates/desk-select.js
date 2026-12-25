/* Logic Gates, Desktop page only (R4-LGPC-5): pick several chips, move them together, copy and paste them.
   Click a chip to pick it (Shift or Ctrl click adds or removes one), Shift+drag over empty space draws a box, Ctrl+A picks all.
   Drag a picked chip, or use the arrow keys, to move them. Ctrl+C copies, Ctrl+V pastes, Delete removes; Undo takes any of it
   back. Where a chip sits is a drawing choice kept on this device, never part of a save (same store as the phone's Move chips). */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT !== "pc") return;
  var POS_KEY = "logic-gates:chip-pos", CLIP_KEY = "logic-gates:clip", GRID = 20;
  var picked = [], level = null, loaded = false;
  var box = null, boxNode = null, moving = null, swallow = false;

  function $(id) { return document.getElementById(id); }
  function page() { return window.LogicGatesPage; }
  function view() { return page() ? page().view() : null; }
  function announce(text) { if (page()) page().announce(text); }
  function read(key, fallback) {
    try {
      var data = JSON.parse(localStorage.getItem(key));
      return data && typeof data === "object" ? data : fallback;
    } catch (e) { return fallback; }
  }
  function write(key, data) { try { localStorage.setItem(key, JSON.stringify(data)); } catch (e) { /* convenience only */ } }
  function chipNode(id) { return document.querySelector("#lg-board [data-chip='" + id + "']"); }
  function spot(id) {
    var rect = document.querySelector("#lg-board [data-chip='" + id + "'] rect");
    return rect ? { x: +rect.getAttribute("x"), y: +rect.getAttribute("y"), w: +rect.getAttribute("width"), h: +rect.getAttribute("height") } : null;
  }
  function clamp(v) { return Math.max(0, Math.min(4000, Math.round(v))); }

  // spots = {chip id: [x, y]} for this level; the engine draws the wires to wherever the chips are
  function place(spots) {
    var data = read(POS_KEY, {}), lid = view().level.id;
    data[lid] = data[lid] || {};
    Object.keys(spots).forEach(function (id) { data[lid][id] = [clamp(spots[id][0]), clamp(spots[id][1])]; });
    write(POS_KEY, data);
    page().send({ action: "place", layout: data });
  }

  function paint() {
    Array.prototype.forEach.call(document.querySelectorAll("#lg-board .lg-picked-chip"), function (n) { n.classList.remove("lg-picked-chip"); });
    picked.forEach(function (id) { var g = chipNode(id); if (g) g.classList.add("lg-picked-chip"); });
  }
  function select(ids, quiet) {
    picked = ids;
    paint();
    if (!quiet) announce(ids.length ? ids.length + (ids.length === 1 ? " chip picked." : " chips picked.") : "Nothing picked.");
  }
  function toggle(id) { select(picked.indexOf(id) === -1 ? picked.concat([id]) : picked.filter(function (x) { return x !== id; })); }

  function moveBy(dx, dy) {
    var spots = {};
    picked.forEach(function (id) { var b = spot(id); if (b) spots[id] = [b.x + dx, b.y + dy]; });
    if (Object.keys(spots).length) place(spots);
  }

  // ---- copy, paste, delete ---------------------------------------------------------------------------
  function clipOf(ids) {
    var clip = { chips: [], wires: {}, spots: {} };
    view().board.chips.forEach(function (c) {
      if (ids.indexOf(c.id) === -1) return;
      clip.chips.push({ id: c.id, type: c.type });
      c.ins.forEach(function (p) { if (p.src) clip.wires[p.dest] = p.src; });
      var b = spot(c.id);
      if (b) clip.spots[c.id] = [b.x, b.y];
    });
    return clip;
  }
  // Paste a clip; `at` puts its top-left corner there, otherwise it lands a step down and right of the originals.
  function paste(clip, at) {
    var before = view().board.chips.map(function (c) { return c.id; });
    var result = page().send({ action: "paste", clip: { chips: clip.chips, wires: clip.wires } });
    if (!result || result.note && !/solved|Par|truth table/i.test(result.note)) return null;
    var fresh = view().board.chips.map(function (c) { return c.id; }).filter(function (id) { return before.indexOf(id) === -1; });
    var xs = clip.chips.map(function (c) { return clip.spots[c.id] ? clip.spots[c.id][0] : 0; });
    var ys = clip.chips.map(function (c) { return clip.spots[c.id] ? clip.spots[c.id][1] : 0; });
    var dx = at ? at.x - Math.min.apply(null, xs) : 2 * GRID, dy = at ? at.y - Math.min.apply(null, ys) : 2 * GRID;
    var spots = {};
    clip.chips.forEach(function (c, i) { if (fresh[i] !== undefined && clip.spots[c.id]) spots[fresh[i]] = [xs[i] + dx, ys[i] + dy]; });
    if (Object.keys(spots).length) place(spots);
    select(fresh, true);
    announce("Pasted " + fresh.length + (fresh.length === 1 ? " chip." : " chips."));
    return fresh;
  }
  function copy() {
    if (!picked.length || String(window.getSelection && window.getSelection())) return false;
    write(CLIP_KEY, clipOf(picked));
    announce("Copied " + picked.length + (picked.length === 1 ? " chip." : " chips."));
  }
  function pasteKept() {
    var clip = read(CLIP_KEY, null);
    if (!clip || !clip.chips || window.LogicGatesKeys.dialogOpen()) return false;
    var mouse = window.LogicGatesBoard.pointer();
    paste(clip, mouse ? window.LogicGatesBoard.toBoard(mouse.x, mouse.y) : null);
  }
  function remove() {
    if (!picked.length || window.LogicGatesKeys.dialogOpen()) return false;
    var ids = picked;
    picked = [];
    page().send({ action: "remove_many", ids: ids });
    announce("Removed. Undo brings them back.");
  }

  // ---- mouse -----------------------------------------------------------------------------------------
  function drawBox() {
    if (!boxNode) {
      boxNode = document.createElement("div");
      boxNode.className = "lg-select-box";
      boxNode.setAttribute("aria-hidden", "true");
      document.body.appendChild(boxNode);
    }
    boxNode.hidden = false;
    boxNode.style.left = Math.min(box.x, box.x2) + "px";
    boxNode.style.top = Math.min(box.y, box.y2) + "px";
    boxNode.style.width = Math.abs(box.x2 - box.x) + "px";
    boxNode.style.height = Math.abs(box.y2 - box.y) + "px";
  }
  function inBox() {
    var left = Math.min(box.x, box.x2), right = Math.max(box.x, box.x2), top = Math.min(box.y, box.y2), bottom = Math.max(box.y, box.y2);
    return view().board.chips.filter(function (c) {
      var g = chipNode(c.id);
      if (!g) return false;
      var r = g.querySelector("rect").getBoundingClientRect();
      return r.left < right && r.right > left && r.top < bottom && r.bottom > top;
    }).map(function (c) { return c.id; });
  }
  function down(e) {
    swallow = false;
    if (e.button !== 0 || e.pointerType === "touch" || !view()) return;
    if (e.target.closest("[data-pin],[data-flip],#lg-zoom-bar")) return;
    var chip = e.target.closest("[data-chip]");
    if (chip) {
      e.preventDefault();
      var id = +chip.getAttribute("data-chip");
      if (e.shiftKey || e.ctrlKey || e.metaKey) { toggle(id); return; }
      if (picked.indexOf(id) === -1) select([id]);
      moving = { x: e.clientX, y: e.clientY, at: window.LogicGatesBoard.toBoard(e.clientX, e.clientY), moved: false, from: {} };
      picked.forEach(function (p) { var b = spot(p); if (b) moving.from[p] = [b.x, b.y]; });
    } else if (e.shiftKey) {
      e.preventDefault();
      box = { x: e.clientX, y: e.clientY, x2: e.clientX, y2: e.clientY };
    } else moving = { x: e.clientX, y: e.clientY, empty: true, moved: false };
  }
  function move(e) {
    if (box) { box.x2 = e.clientX; box.y2 = e.clientY; drawBox(); return; }
    if (!moving) return;
    if (!moving.moved && Math.hypot(e.clientX - moving.x, e.clientY - moving.y) < 6) return;
    moving.moved = true;
    if (moving.empty) return;          // the board file pans
    var now = window.LogicGatesBoard.toBoard(e.clientX, e.clientY), spots = {};
    Object.keys(moving.from).forEach(function (id) {
      spots[id] = [Math.round((moving.from[id][0] + now.x - moving.at.x) / GRID) * GRID, Math.round((moving.from[id][1] + now.y - moving.at.y) / GRID) * GRID];
    });
    var key = JSON.stringify(spots);
    if (key !== moving.last) { moving.last = key; place(spots); }
  }
  function up() {
    if (box) {
      var wide = Math.abs(box.x2 - box.x) + Math.abs(box.y2 - box.y) > 6;
      if (wide) { select(inBox()); swallow = true; }
      box = null;
      if (boxNode) boxNode.hidden = true;
    } else if (moving) {
      if (moving.moved) swallow = true;
      else if (moving.empty && picked.length) select([]);
      moving = null;
    }
  }

  function onView(e) {
    var v = e.detail.view;
    if (v.level.id !== level) { level = v.level.id; picked = []; }
    var ids = v.board.chips.map(function (c) { return c.id; });
    picked = picked.filter(function (id) { return ids.indexOf(id) !== -1; });
    if (!loaded) {                     // hand the stored drawing to the engine once
      loaded = true;
      var data = read(POS_KEY, {});
      if (Object.keys(data).length) { page().send({ action: "place", layout: data }); return; }
    }
    paint();
  }

  $("board-scroll").addEventListener("pointerdown", down);
  window.addEventListener("pointermove", move);
  window.addEventListener("pointerup", up);
  window.addEventListener("pointercancel", up);
  $("board-scroll").addEventListener("click", function (e) {
    if (!swallow) return;
    swallow = false;
    e.stopImmediatePropagation();
    e.preventDefault();
  }, true);
  document.addEventListener("lg:view", onView);

  var keys = window.LogicGatesKeys;
  keys.add("copy", "Copy the picked chips", ["ctrl+c"], copy);
  keys.add("paste", "Paste chips", ["ctrl+v"], pasteKept);
  keys.add("select-all", "Pick every chip", ["ctrl+a"], function () {
    if (window.LogicGatesKeys.dialogOpen() || !view().board.chips.length) return false;
    select(view().board.chips.map(function (c) { return c.id; }));
  });
  keys.add("delete", "Remove the picked chips", ["delete", "backspace"], remove);
  [["left", "Move picked chips left", -1, 0], ["right", "Move picked chips right", 1, 0], ["up", "Move picked chips up", 0, -1], ["down", "Move picked chips down", 0, 1]].forEach(function (d) {
    keys.add("move-" + d[0], d[1], ["arrow" + d[0]], function () {
      if (!picked.length || window.LogicGatesKeys.dialogOpen()) return false;
      moveBy(d[2] * GRID, d[3] * GRID);
    });
  });
  keys.add("unpick", "Pick nothing", ["escape"], function () {
    if (!picked.length) return false;
    select([]);
  });

  window.LogicGatesSelect = {
    picked: function () { return picked.slice(); },
    select: select,
    clipOf: clipOf,
    paste: paste,
    placeAt: function (id, x, y) { var s = {}; s[id] = [x, y]; place(s); },
  };
})();
