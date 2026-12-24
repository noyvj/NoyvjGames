/* Last Line, Desktop: a whole build phase from the keyboard. 1 to 9 pick a tower, Q and E step through the plinths, Enter builds the picked
   tower. Picking with the mouse works the same way. Esc puts the tower down again. */
(function () {
  "use strict";

  var A = window.LastLineApp;
  if (!A.isPc) return;
  var $ = A.$, el = A.el;
  A.armed = null;

  A.arm = function (kind) {
    if (A.armed === kind) return;
    A.armed = kind;
    A.render();
    var item = kind && A.view.shop.filter(function (s) { return s.id === kind; })[0];
    A.announce(item ? item.name + " picked. Enter or a click on an empty plinth builds it; Esc puts it down." : "No tower picked.");
  };

  A.buildArmed = function (cell) {
    var pad = A.padAt(cell);
    if (!A.armed || !pad || pad.tower || A.replay) return false;
    A.selected = cell;
    A.send({ action: "build", pad: cell, kind: A.armed });
    return true;
  };

  function cycle(step) {
    var pads = A.view.pads;
    var at = pads.map(function (p) { return p.cell; }).indexOf(A.selected);
    var next = at < 0 ? (step > 0 ? 0 : pads.length - 1) : (at + step + pads.length) % pads.length;
    A.select(pads[next].cell);
    var node = $("board").querySelector('[data-cell="' + pads[next].cell + '"]');
    if (node) node.focus({ preventScroll: true });
  }

  document.addEventListener("keydown", function (e) {
    if (e.defaultPrevented || A.keysBusy(e) || A.replay) return;
    var k = e.key.toLowerCase();
    if (/^[1-9]$/.test(k) && !e.shiftKey) {
      var item = A.view.shop[Number(k) - 1];
      if (item) A.arm(item.id);
    } else if (k === "q" || k === "e") {
      cycle(k === "q" ? -1 : 1);
    } else if (k === "enter") {
      var t = e.target.closest ? e.target.closest("button, a, summary") : null;
      if (t && !t.hasAttribute("data-cell")) return;                  // some other button: its own Enter
      var cell = t ? Number(t.getAttribute("data-cell")) : A.selected;
      if (!A.buildArmed(cell)) return;
    } else {
      return;
    }
    e.preventDefault();
  });
  window.addEventListener("keydown", function (e) {
    if (e.key !== "Escape" || !A.armed || A.keysBusy(e)) return;
    e.preventDefault();
    e.stopPropagation();
    A.arm(null);
  }, true);

  // ---- the ghost: the picked tower and its reach on the plinth under the mouse; a click places it, a right click puts it down ----
  var under = null;
  function ghost() {
    var g = A.marks("ghost");
    var pad = under === null ? null : A.padAt(under);
    $("board-view").classList.toggle("placing", Boolean(A.armed) && !A.replay);
    if (!A.armed || !pad || pad.tower || A.replay || A.view.run.over) return;
    var item = A.view.shop.filter(function (s) { return s.id === A.armed; })[0];
    var short = item.cost > A.view.run.gold;
    A.drawRing(g, pad, pad.reach[A.armed]);
    A.svg(g, "circle", { cx: pad.x + 0.5, cy: pad.y + 0.5, r: 0.75, class: "ghost-body" + (short ? " short" : "") });
    A.svg(g, "text", { x: pad.x + 0.5, y: pad.y + 0.9, class: "ghost-letter", "text-anchor": "middle" }, short ? "×" : item.letter);
  }
  $("board").addEventListener("mouseover", function (e) {
    var b = e.target.closest("button[data-cell]");
    under = b ? Number(b.getAttribute("data-cell")) : null;
    ghost();
  });
  $("board").addEventListener("mouseleave", function () { under = null; ghost(); });
  $("board-view").addEventListener("click", function (e) {
    var b = e.target.closest("button[data-cell]");
    if (!b || !A.armed || e.shiftKey || e.defaultPrevented) return;      // prevented: the end of a drag
    var pad = A.padAt(Number(b.getAttribute("data-cell")));
    if (!pad || pad.tower) return;                                   // a built plinth: select it as usual
    e.stopPropagation();
    A.buildArmed(pad.cell);
  }, true);
  $("board-view").addEventListener("contextmenu", function (e) {
    if (!A.armed) return;                                            // nothing in hand: the plinth menu opens instead
    e.preventDefault();
    e.stopPropagation();
    A.arm(null);
  }, true);

  A.renderers.push(ghost);
  A.renderers.push(function () {
    var holder = $("tower-palette");
    holder.textContent = "";
    $("keys-note").textContent = "Keys: 1 2 3 pick a tower, Q and E step through plinths, Enter builds, U upgrades, X sells, N sends. " +
      "Right click or Esc puts a picked tower down.";
    A.view.shop.forEach(function (s, n) {
      var b = A.button("palette-btn", "", function () { A.arm(A.armed === s.id ? null : s.id); });
      b.appendChild(el("kbd", null, String(n + 1)));
      b.appendChild(document.createTextNode(" " + s.name + " (" + s.cost + ")"));
      b.setAttribute("aria-pressed", String(A.armed === s.id));
      b.setAttribute("data-testid", "last-line-pick-" + s.id);
      holder.appendChild(b);
    });
  });
})();
