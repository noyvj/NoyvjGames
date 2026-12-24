/* Circuit Playground, part 3: the stats strip, the warnings, the readings list and the three goals. Glue only. */
(function () {
  "use strict";

  var A = window.CircuitApp;
  var $ = A.$, el = A.el, setText = A.setText;

  function renderStats() {
    var t = A.view.totals;
    setText($("stat-met"), t.met + "/" + t.of_parts);
    setText($("stat-built"), String(t.built));
    setText($("stat-jobs"), t.jobs + "/" + t.of_jobs);
    setText($("stat-found"), t.found + "/" + t.of_found);
  }

  function renderGoals() {
    var list = $("goals-list");
    var sig = A.view.goals.map(function (g) { return g.id + g.have; }).join(",");
    if (list.dataset.sig === sig) return;
    list.dataset.sig = sig;
    list.textContent = "";
    if (!A.view.goals.length) { list.appendChild(el("li", null, "Every goal is done. The wall is full.")); return; }
    A.view.goals.forEach(function (g) {
      var li = el("li");
      li.appendChild(el("strong", null, g.label + ": "));
      li.appendChild(document.createTextNode(g.description + " "));
      var bar = el("span", "bar");
      bar.setAttribute("aria-hidden", "true");
      var fill = el("span", "bar-fill");
      fill.style.width = Math.round(100 * g.have / g.need) + "%";
      bar.appendChild(fill);
      li.appendChild(bar);
      li.appendChild(el("span", "goal-count", " " + g.have + "/" + g.need));
      list.appendChild(li);
    });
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

  A.renderers.push(renderStats, renderWarnings, renderReadings, renderGoals);
})();
