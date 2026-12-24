/* Circuit Playground, part 3: the stats strip, the warnings and the readings list. Glue only. */
(function () {
  "use strict";

  var A = window.CircuitApp;
  var $ = A.$, el = A.el, setText = A.setText;

  function renderStats() {
    var t = A.view.totals;
    setText($("stat-met"), t.met + "/" + t.of_parts);
    setText($("stat-built"), String(t.built));
  }

  function renderWarnings() {
    var list = $("warnings-list");
    var sig = A.view.warnings.join("|") + A.view.no_ground;
    if (list.dataset.sig === sig) return;
    list.dataset.sig = sig;
    list.textContent = "";
    A.view.warnings.forEach(function (w) { list.appendChild(el("li", "warning", "! " + w)); });
    if (A.view.no_ground) list.appendChild(el("li", "note", "No Ground part yet: volts are measured from the battery's minus end."));
  }

  function renderReadings() {
    var list = $("readings-list");
    list.textContent = "";
    A.view.cards.forEach(function (c) {
      var text = c.label + ": " + (c.kind === "ground" ? "0 V." : c.word + ", " + c.volts + " across, " + c.amps + ", " + c.power + ".");
      list.appendChild(el("li", null, text));
    });
    if (!A.view.cards.length) list.appendChild(el("li", null, "The board is empty."));
  }

  A.renderers.push(renderStats, renderWarnings, renderReadings);
})();
