/* Overclock, part 11: the Desktop parts catalogue window: every module with filters and a detail card. The facts are the engine's (look.py). Glue only. */
(function () {
  "use strict";

  var A = window.OverclockApp;
  var $ = A.$, el = A.el, setText = A.setText;
  if (window.NOYVJ_LAYOUT !== "pc") return;
  var picked = null;

  function matches(m, kind, show) {
    if (kind && m.kind !== kind) return false;
    if (show === "found") return m.found;
    if (show === "missing") return !m.found;
    if (show === "fired") return m.fired;
    if (show === "unfired") return m.found && !m.fired;
    return true;
  }

  function renderDetail(m) {
    var box = $("catalogue-detail");
    box.hidden = !m;
    A.rebuild(box, m ? JSON.stringify(m) : "", function () {
      if (!m) return;
      box.appendChild(A.glyph(m.id));
      box.appendChild(el("h3", null, m.name + " (" + m.kind + ")"));
      box.appendChild(el("p", null, m.text));
      box.appendChild(el("p", "note", m.figures.join(" · ")));
      box.appendChild(el("p", "note", (m.found ? "Found. " : "Not found yet. ") + m.how));
      box.appendChild(el("p", "note", (m.fired ? "You have fired it." : "Not fired yet.") + " " + m.on_ring + " on your ring now (two at most)."));
    });
  }

  function render() {
    if ($("catalogue-panel").hidden) return;
    var data = A.peek({ about: "catalogue" });
    if (!data) return;
    var kind = $("catalogue-kind").value, show = $("catalogue-show").value;
    var rows = data.modules.filter(function (m) { return matches(m, kind, show); });
    setText($("catalogue-summary"), data.found + " of " + data.total + " modules found. Showing " + rows.length + ".");
    var shown = rows.filter(function (m) { return m.id === picked; })[0] || rows[0] || null;
    var list = $("catalogue-list");
    A.rebuild(list, JSON.stringify(rows) + (shown && shown.id), function () {
      rows.forEach(function (m) {
        var li = el("li");
        var b = A.button("card part kind-" + m.kind + (m.found ? " got" : ""), undefined, function () { picked = m.id; render(); });
        b.setAttribute("data-key", "part-" + m.id);
        b.setAttribute("data-part", m.id);
        b.setAttribute("aria-pressed", String(shown && m.id === shown.id));
        b.appendChild(A.glyph(m.id));
        b.appendChild(el("strong", null, m.name));
        b.appendChild(el("span", "note", m.found ? (m.fired ? "★ Found, fired" : "★ Found") : "☆ Locked"));
        li.appendChild(b);
        list.appendChild(li);
      });
    });
    renderDetail(shown);
  }

  $("catalogue-toggle-button").addEventListener("click", function () {
    $("catalogue-panel").hidden = !$("catalogue-panel").hidden;
    $("catalogue-toggle-button").setAttribute("aria-expanded", String(!$("catalogue-panel").hidden));
    render();
  });
  $("catalogue-kind").addEventListener("change", render);
  $("catalogue-show").addEventListener("change", render);
  A.renderers.push(render);
})();
