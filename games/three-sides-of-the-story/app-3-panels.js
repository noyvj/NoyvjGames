/* Three Sides of the Story, part 3: the stats, the three goals, the hint ladder, Compare, the Notebook and the Fact cards. Glue only. */
(function () {
  "use strict";

  var A = window.ThreeSidesApp;
  var $ = A.$, el = A.el, button = A.button, changed = A.changed, setText = A.setText;

  function renderStats() {
    var t = A.view.totals;
    setText($("stat-scenes"), t.scenes + "/" + t.scenes_total);
    setText($("stat-endings"), t.endings + "/" + t.endings_total);
    setText($("stat-compared"), t.compared + "/" + t.compared_total);
    setText($("stat-notes"), t.notes + "/" + t.notes_total);
  }

  function renderGoals() {
    var list = $("goals-list");
    if (!changed(list, "g" + A.view.goals.map(function (g) { return g.id + g.have; }).join(","))) return;
    if (!A.view.goals.length) { list.appendChild(el("li", null, "Every goal is done.")); return; }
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

  function renderHints() {
    var h = A.view.hint;
    var btn = $("hint-button");
    btn.hidden = h.rung >= 3;
    setText(btn, h.rung === 0 ? "Would you like a suggestion?" : (h.rung === 1 ? "Another hint: which day" : "Show the answer"));
    ["nudge", "hint", "answer"].forEach(function (name) {
      var node = $("hint-" + name);
      node.hidden = !h[name];
      setText(node, h[name] ? name.charAt(0).toUpperCase() + name.slice(1) + ": " + h[name] : "");
    });
    $("take-button").hidden = !h.can_take;
  }

  function renderCompare() {
    var rows = A.view.compare, t = A.view.totals;
    setText($("compare-summary"), t.compared + " of " + t.compared_total + " moments compared, " + t.versions + " of " + t.versions_total + " versions seen.");
    var ready = rows.filter(function (r) { return r.can && !r.compared; }).length;
    setText($("compare-toggle-button"), "Compare" + (ready ? " (" + ready + " new)" : ""));
    var list = $("compare-list");
    var sig = rows.map(function (r) { return r.sides.map(function (s) { return +s.seen + s.news; }).join("") + +r.compared; }).join();
    if (!changed(list, sig)) return;
    rows.forEach(function (r) {
      var box = el("article", "moment" + (r.compared ? " done" : ""));
      box.setAttribute("data-moment", r.event);
      box.appendChild(el("h3", null, "Day " + r.day + ": " + r.name + (r.compared ? " ✓" : "")));
      var grid = el("div", "sides");
      r.sides.forEach(function (s) {
        var side = el("div", "side" + (s.seen ? "" : " unseen"));
        side.appendChild(el("p", "side-name", s.name));
        if (!s.seen) side.appendChild(el("p", "note", "Not yet seen from this side."));
        else {
          side.appendChild(el("p", "note", s.news));
          side.appendChild(el("p", null, s.told[0] + ": " + s.told[1]));
        }
        grid.appendChild(side);
      });
      box.appendChild(grid);
      if (r.can && !r.compared) box.appendChild(button("Mark these " + r.seen + " sides as compared", null, { compare: r.event }));
      list.appendChild(box);
    });
  }

  function renderNotebook() {
    var t = A.view.totals;
    setText($("notebook-summary"), t.notes + " of " + t.notes_total + " entries filled.");
    setText($("notebook-toggle-button"), "Notebook (" + t.notes + "/" + t.notes_total + ")");
    var holder = $("notebook-groups");
    var sig = "n" + A.view.notebook.map(function (g) { return g.entries.map(function (e) { return +e.met; }).join(""); }).join();
    if (!changed(holder, sig)) return;
    A.view.notebook.forEach(function (group) {
      holder.appendChild(el("h3", null, group.group));
      var ul = el("ul", "note-list");
      group.entries.forEach(function (e) {
        var li = el("li", e.met ? "met" : "");
        li.setAttribute("data-note", e.id);
        li.appendChild(el("strong", null, e.name));
        if (e.text) li.appendChild(el("p", "note", e.text));
        ul.appendChild(li);
      });
      holder.appendChild(ul);
    });
  }

  function renderCards() {
    var cards = A.view.cards;
    setText($("cards-summary"), cards.read + " read, " + cards.list.length + " met, " + cards.total + " in all.");
    setText($("cards-toggle-button"), "Fact cards (" + cards.read + "/" + cards.total + ")");
    var list = $("cards-list");
    var sig = "c" + cards.list.map(function (c) { return c.id + +c.read; }).join();
    if (!changed(list, sig)) return;
    if (!cards.list.length) list.appendChild(el("p", "note", "No cards met yet. Answer a scene or two."));
    cards.list.forEach(function (c) {
      var box = el("article", "fact" + (c.read ? " read" : ""));
      box.setAttribute("data-fact", c.id);
      box.appendChild(el("p", "fact-topic", c.topic));
      if (!c.read) {
        box.appendChild(button("Read this card", null, { card: c.id }));
      } else {
        box.appendChild(el("p", null, c.text));
        var src = el("p", "note");
        src.appendChild(document.createTextNode("Where this comes from: "));
        var a = el("a", null, c.source.title + ", " + c.source.publisher);
        a.href = c.source.url; a.target = "_blank"; a.rel = "noopener noreferrer";
        src.appendChild(a);
        src.appendChild(document.createTextNode(". Read on " + c.source.date_read + "."));
        box.appendChild(src);
        var ul = el("ul", "voices");
        c.voices.forEach(function (voice) { ul.appendChild(el("li", null, voice[0] + ": “" + voice[1] + "”")); });
        box.appendChild(ul);
      }
      list.appendChild(box);
    });
  }

  A.wirePanels = function () {
    $("hint-button").addEventListener("click", function () {
      if ($("hint-button").hidden) return;
      A.send({ action: "hint" });
      if ($("hint-button").hidden && document.activeElement === document.body) $("hint-box").focus();
    });
    $("take-button").addEventListener("click", function () { A.send({ action: "take" }); A.toThread(); });
    ["compare", "notebook", "cards"].forEach(function (name) { A.wirePanelToggle(name + "-toggle-button", name + "-panel"); });
    $("compare-list").addEventListener("click", function (e) {
      var b = e.target.closest("[data-compare]");
      if (b) A.send({ action: "compare", event: b.getAttribute("data-compare") });
    });
    $("cards-list").addEventListener("click", function (e) {
      var b = e.target.closest("[data-card]");
      if (b) A.send({ action: "card", id: b.getAttribute("data-card") });
    });
  };
  A.renderers.push(renderStats, renderGoals, renderHints, renderCompare, renderNotebook, renderCards);
})();
