/* Chronicle, extra part 17: sorting statements on a phone, one at a time on a sheet: swipe right for documented, up for
 * disputed, left for doubtful, or tap the same three buttons. A swipe only fills a bin: it can be changed, and nothing
 * is graded until Check. */
(function () {
  "use strict";

  var A = window.ChronicleApp;
  var $ = A.$, el = A.el, kit = A.kit, openSheet = A.openSheet, sortClaim = A.sortClaim, announce = A.announce,
      currentMode = A.currentMode;
  var DIRECTIONS = { "documented": "right", "disputed": "up", "traditional-but-doubtful": "left" };
  var ARROWS = { right: "\u2192", up: "\u2191", left: "\u2190" };
  var at = 0;

  function board() { return A.view && A.view.myth && !A.view.myth.locked && A.view.myth.status === "playing" ? A.view.myth : null; }
  function binLabel(m, id) { return m.bins.filter(function (b) { return b.id === id; })[0].label; }

  // the statements still open to change, unsorted ones first
  function queue(m) {
    var open = m.claims.filter(function (c) { return !c.locked; });
    var fresh = open.filter(function (c) { return !c.bin; });
    return fresh.length ? fresh : open;
  }

  function show(note) {
    var m = board();
    if (!m) return;
    var list = queue(m);
    if (!list.length) return;
    var c = list[at % list.length];
    var left = m.claims.filter(function (x) { return !x.locked && !x.bin; }).length;
    openSheet("Sort the statements", function (body) {
      body.appendChild(el("p", "note", (note ? note + " " : "") + (left ? left + " still to sort." : "Every statement has a bin. Close this and press Check.")));
      var card = el("div", "swipe-card");
      card.setAttribute("data-claim", c.id);
      card.appendChild(el("span", "myth-about", "About: " + c.subject_title));
      card.appendChild(el("p", "myth-text", c.text));
      if (c.bin) card.appendChild(el("span", "slot-state", "Now in: " + binLabel(m, c.bin)));
      body.appendChild(card);
      drag(card, c);
      var row = el("div", "swipe-bins");
      m.bins.forEach(function (b) {
        var btn = el("button", "bin-btn " + b.id, ARROWS[DIRECTIONS[b.id]] + " " + b.label);
        btn.type = "button";
        btn.setAttribute("data-swipe-bin", b.id);
        btn.setAttribute("aria-pressed", String(c.bin === b.id));
        btn.addEventListener("click", function () { put(c, b.id); });
        row.appendChild(btn);
      });
      body.appendChild(row);
      if (list.length > 1) {
        var skip = el("button", "small-btn", "Next statement");
        skip.type = "button";
        skip.addEventListener("click", function () { at = (at + 1) % list.length; show(); });
        body.appendChild(skip);
      }
      return row.firstChild;
    });
  }

  function put(claim, bin) {
    var m = board();
    if (!m) return;
    var label = binLabel(m, bin);
    sortClaim(claim.id, bin);
    // a statement that had a bin already leaves the queue position as it is
    if (claim.bin) at += 1;
    announce("Sorted as " + label + ".");
    show("Sorted as " + label + ".");
  }

  function drag(card, claim) {
    var start = null;
    card.addEventListener("pointerdown", function (ev) {
      start = [ev.clientX, ev.clientY];
      try { card.setPointerCapture(ev.pointerId); } catch (e) { /* ok */ }
    });
    card.addEventListener("pointermove", function (ev) {
      if (start) card.style.transform = "translate(" + (ev.clientX - start[0]) + "px," + Math.min(0, ev.clientY - start[1]) + "px)";
    });
    card.addEventListener("pointercancel", function () { start = null; card.style.transform = ""; });
    card.addEventListener("pointerup", function (ev) {
      if (!start) return;
      var dx = ev.clientX - start[0], dy = ev.clientY - start[1];
      start = null;
      card.style.transform = "";
      if (Math.abs(dx) > 70 && Math.abs(dx) > Math.abs(dy)) put(claim, dx > 0 ? "documented" : "traditional-but-doubtful");
      else if (dy < -70 && Math.abs(dy) > Math.abs(dx)) put(claim, "disputed");
    });
  }

  $("swipe-sort-button").addEventListener("click", function () { at = 0; show(); });
  A.hooks.push(function () { $("swipe-sort-button").hidden = !(kit.isPhone() && currentMode() === "myth" && board()); });
})();
