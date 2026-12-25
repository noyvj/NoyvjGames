/* Chronicle, extra part 23: the progress figures around the puzzles: the one "things I understand" total, and the
 * small helper that opens the extra panels. Browser glue only. */
(function () {
  "use strict";

  var A = window.ChronicleApp;
  var $ = A.$, el = A.el, clear = A.clear, send = A.send, startEngine = A.startEngine;

  // a toolbar button that shows one panel; draw() runs when it opens and after every redraw while it is open
  function panel(buttonId, panelId, draw) {
    function paint() { if (A.engineReady && A.view && !A.view.empty && !$(panelId).hidden) draw(); }
    $(buttonId).addEventListener("click", function () {
      var box = $(panelId);
      box.hidden = !box.hidden;
      $(buttonId).setAttribute("aria-expanded", String(!box.hidden));
      if (!box.hidden && !A.engineReady) startEngine();
      paint();
    });
    A.hooks.push(paint);
    return paint;
  }

  function button(label, fk, onClick, cls) {
    var b = el("button", cls || "small-btn", label);
    b.type = "button";
    b.setAttribute("data-fk", fk);
    b.addEventListener("click", onClick);
    return b;
  }

  A.hooks.push(function () {
    var u = A.view && A.view.understood, line = $("understood-line");
    line.hidden = !u;
    if (u) line.textContent = "Things I understand: " + u.total + (u.words ? " (includes " + u.words + ")" : "");
  });

  // what the other parts use (see the File map in CLAUDE.md)
  A.panel = panel; A.button = button;
})();
