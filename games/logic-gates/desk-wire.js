/* Logic Gates, Desktop page only (R4-LGPC-1): drag a wire from one pin to another, with a live preview line that snaps to the
   nearest pin of the other kind. Tap-then-tap and the lists in Parts do the same without dragging. Letting go away from a pin
   does nothing, so a drag never cuts a wire. The preview is its own overlay, because the engine replaces the board on every move. */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT !== "pc") return;
  var SNAP = 36, SVGNS = "http://www.w3.org/2000/svg";
  var drag = null, swallow = false, overlay = null, line = null, ring = null;

  function $(id) { return document.getElementById(id); }
  function page() { return window.LogicGatesPage; }
  function pins(kind) {
    return Array.prototype.filter.call($("board-holder").querySelectorAll("[data-pin]"), function (p) { return p.getAttribute("data-pin").indexOf(kind) === 0; });
  }
  function pin(name) { return pins(name.slice(0, 2)).filter(function (p) { return p.getAttribute("data-pin") === name; })[0] || null; }
  function middle(node) {
    var r = node.getBoundingClientRect();
    return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
  }
  function nearest(kind, x, y) {
    var best = null, dist = SNAP;
    pins(kind).forEach(function (p) {
      var m = middle(p), d = Math.hypot(x - m.x, y - m.y);
      if (d < dist) { dist = d; best = p; }
    });
    return best;
  }
  function show() {
    if (!overlay) {
      overlay = document.createElementNS(SVGNS, "svg");
      overlay.setAttribute("class", "lg-drag-overlay");
      overlay.setAttribute("aria-hidden", "true");
      line = document.createElementNS(SVGNS, "path");
      line.setAttribute("class", "lg-drag-line");
      ring = document.createElementNS(SVGNS, "circle");
      ring.setAttribute("class", "lg-drag-ring");
      ring.setAttribute("r", "13");
      overlay.append(line, ring);
      document.body.appendChild(overlay);
    }
    overlay.style.display = "";
  }
  function hide() { if (overlay) overlay.style.display = "none"; }

  function move(e) {
    if (!drag || e.pointerId !== drag.id) return;
    if (!drag.moved && Math.hypot(e.clientX - drag.x, e.clientY - drag.y) < 6) return;
    drag.moved = true;
    show();
    var from = pin(drag.pin);
    if (!from) return cancel();
    var a = middle(from), snap = nearest(drag.pin.charAt(0) === "s" ? "d:" : "s:", e.clientX, e.clientY);
    var b = snap ? middle(snap) : { x: e.clientX, y: e.clientY };
    var out = drag.pin.charAt(0) === "s" ? 1 : -1, bend = Math.max(30, Math.abs(b.x - a.x) / 2) * out;
    line.setAttribute("d", "M" + a.x + "," + a.y + " C" + (a.x + bend) + "," + a.y + " " + (b.x - bend) + "," + b.y + " " + b.x + "," + b.y);
    ring.style.display = snap ? "" : "none";
    if (snap) { ring.setAttribute("cx", b.x); ring.setAttribute("cy", b.y); }
    drag.to = snap ? snap.getAttribute("data-pin") : null;
  }
  function cancel() { drag = null; hide(); }
  function up(e) {
    if (!drag || e.pointerId !== drag.id) return;
    var from = drag.pin, to = drag.to, moved = drag.moved;
    cancel();
    if (!moved) return;                 // a plain click: the tap-to-wire path takes it
    swallow = true;
    if (!to) return;
    var v = page().view();
    if (v.armed || v.target) page().send({ action: "cancel" });
    var source = from.charAt(0) === "s" ? from : to, dest = from.charAt(0) === "s" ? to : from;
    var result = page().send({ action: "wire", dest: dest.slice(2), src: source.slice(2) });
    if (result && !result.note) page().announce("Wire connected.");
  }

  var holder = $("board-holder");
  holder.addEventListener("pointerdown", function (e) {
    swallow = false;
    if (e.button !== 0 || e.pointerType === "touch") return;
    var p = e.target.closest && e.target.closest("[data-pin]");
    if (!p) return;
    e.preventDefault();                 // no text selection while dragging
    drag = { id: e.pointerId, pin: p.getAttribute("data-pin"), x: e.clientX, y: e.clientY, moved: false, to: null };
  });
  window.addEventListener("pointermove", move);
  window.addEventListener("pointerup", up);
  window.addEventListener("pointercancel", cancel);
  window.addEventListener("blur", cancel);
  $("board-scroll").addEventListener("click", function (e) {
    if (!swallow) return;
    swallow = false;
    e.stopImmediatePropagation();
    e.preventDefault();
  }, true);
  window.LogicGatesKeys.add("drop-wire", "Stop dragging a wire", ["escape"], function () {
    if (!drag) return false;
    cancel();
  });
})();
