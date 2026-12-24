/* Overclock, part 8: the tall heat gauge (Desktop beside the ring, a phone at the screen edge). Solid cells are the heat now; the dashed ghost mark is the
   highest heat this turn would reach if you overclocked, and the cell above the line is meltdown. Glue only: every number is the engine's. */
(function () {
  "use strict";

  var A = window.OverclockApp;
  var $ = A.$, el = A.el, setText = A.setText;

  function render() {
    var box = $("heat-gauge");
    var v = A.view;
    var show = v.phase === "fight";
    box.hidden = !show;
    if (!show) return;
    var run = v.run;
    var max = run.heat_max, over = run.forecast.over, plain = run.forecast.plain;
    var ghost = over ? Math.min(max + 1, over.top) : null;
    var chosen = A.ui.overclock && over ? over : plain;
    var sig = run.heat + "|" + ghost + "|" + run.cool_limit + "|" + A.ui.overclock + "|" + chosen.top;
    A.rebuild($("gauge-cells"), sig, function () {
      var cells = $("gauge-cells");
      for (var k = max + 1; k >= 1; k--) {
        var cell = el("span", "gauge-cell");
        cell.setAttribute("data-heat", String(k));
        if (k === max + 1) cell.className += " melt";
        if (k <= run.heat) cell.className += " on";
        else if (A.ui.overclock && k <= chosen.top) cell.className += " coming";
        if (k === ghost) cell.className += " ghost";
        if (k === run.cool_limit) cell.className += " cool-line";
        if (k === max + 1) cell.textContent = "!";
        cells.appendChild(cell);
      }
    });
    setText($("gauge-now"), run.heat + "/" + max);
    var after = !over ? "No overclock" : over.melt ? "OC: meltdown" : "OC: " + over.top;
    setText($("gauge-after"), after);
    box.classList.toggle("danger", Boolean(over && over.melt));
    box.setAttribute("aria-label", "Heat " + run.heat + " of " + max + ". " + (!over ? "This module cannot overclock." :
      "If you overclock, heat reaches " + over.top + (over.melt ? " and the reactor melts down." : ".")));
  }

  A.renderers.push(render);
})();
