/* Repair the Ship's Code, part 2: the ship (36 systems, one button each), the progress bar, the stats strip and the three goals. Glue only. */
(function () {
  "use strict";

  var A = window.ShipCodeApp;
  var $ = A.$, el = A.el, setText = A.setText, changed = A.changed;
  var COLUMNS = 6;

  function renderShip() {
    var holder = $("ship-map");
    var sig = A.view.ship.map(function (c) { return c.modules.map(function (m) { return (m.fixed ? "1" : "0") + (m.current ? "c" : ""); }).join(""); }).join();
    var focusId = holder.contains(document.activeElement) ? document.activeElement.getAttribute("data-id") : null;
    if (changed(holder, sig)) {
      A.view.ship.forEach(function (chapter) {
        var row = el("div", "deck");
        row.appendChild(el("span", "deck-name", chapter.name + " " + chapter.fixed + "/6"));
        var cells = el("span", "deck-cells");
        chapter.modules.forEach(function (m) {
          var btn = A.button("module" + (m.fixed ? " fixed" : "") + (m.current ? " current" : ""), m.fixed ? "✓" : String(m.number));
          btn.setAttribute("data-id", m.id);
          btn.setAttribute("tabindex", m.current ? "0" : "-1");
          if (m.current) btn.setAttribute("aria-current", "true");
          btn.setAttribute("aria-label", chapter.name + " " + m.number + ", " + m.title + (m.fixed ? ", online" : ", broken"));
          btn.title = m.title;
          cells.appendChild(btn);
        });
        row.appendChild(cells);
        holder.appendChild(row);
      });
      if (focusId) {
        var again = holder.querySelector('[data-id="' + focusId + '"]');
        if (again) again.focus();
      }
    }
    var s = A.view.stats;
    $("ship-bar").setAttribute("aria-valuenow", String(s.percent));
    $("ship-bar-fill").style.width = s.percent + "%";
    setText($("ship-percent"), s.percent + "% online");
    $("ship-done").hidden = s.fixed < s.total;
  }

  function renderStats() {
    var s = A.view.stats;
    setText($("stat-fixed"), s.fixed + "/" + s.total);
    setText($("stat-green"), s.green + "/" + s.green_total);
    setText($("stat-kinds"), s.kinds + "/" + s.kinds_total);
    setText($("stat-runs"), String(s.runs));
  }

  function renderGoals() {
    var list = $("goals-list");
    if (!changed(list, "g" + A.view.goals.map(function (g) { return g.id + g.have; }).join(","))) return;
    if (!A.view.goals.length) { list.appendChild(el("li", null, "Every goal is done. The Wren is fully awake.")); return; }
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

  A.wireShip = function () {
    var holder = $("ship-map");
    holder.addEventListener("click", function (e) {
      var btn = e.target.closest("[data-id]");
      if (!btn) return;
      A.send({ action: "level", id: btn.getAttribute("data-id") });
      if (window.NOYVJ_LAYOUT !== "pc") $("work-panel").scrollIntoView({ block: "start" });
      $("work-panel").focus({ preventScroll: true });
    });
    holder.addEventListener("keydown", function (e) {
      var step = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -COLUMNS, ArrowDown: COLUMNS }[e.key];
      if (!step) return;
      var all = Array.prototype.slice.call(holder.querySelectorAll("[data-id]"));
      var at = all.indexOf(document.activeElement);
      var next = all[at + step];
      if (at < 0 || !next) return;
      e.preventDefault();
      all[at].setAttribute("tabindex", "-1");
      next.setAttribute("tabindex", "0");
      next.focus();
    });
  };
  A.renderers.push(renderShip, renderStats, renderGoals);
})();
