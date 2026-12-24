/* Query the Archive, part 3: the Archive index, the Clause Drawer, the stats, the three goals, the hint ladder and the achievements. Glue only. */
(function () {
  "use strict";

  var A = window.QueryArchiveApp;
  var $ = A.$, el = A.el, changed = A.changed, setText = A.setText;

  function renderIndex() {
    var holder = $("index-tables");
    if (!changed(holder, "index")) return;
    A.view.index.forEach(function (t) {
      var box = el("details", "index-table");
      box.appendChild(el("summary", null, t.name + " (" + t.rows + " rows): " + t.line));
      var list = el("dl");
      t.columns.forEach(function (c) {
        list.appendChild(el("dt", null, c.name));
        list.appendChild(el("dd", null, (c.kind === "text" ? "words" : "number") + ": " + c.means));
      });
      box.appendChild(list);
      holder.appendChild(box);
    });
  }

  function renderDrawer() {
    var holder = $("drawer-list");
    var t = A.view.totals;
    setText($("drawer-summary"), t.clauses + " of " + t.clauses_total + " words collected.");
    setText($("drawer-toggle-button"), "Clause Drawer (" + t.clauses + "/" + t.clauses_total + ")");
    if (!changed(holder, A.view.drawer.map(function (c) { return c.known ? "1" : "0"; }).join(""))) return;
    A.view.drawer.forEach(function (card) {
      var li = el("li", "card" + (card.known ? " filled" : ""));
      li.appendChild(el("p", "card-name", (card.known ? "✓ " : "") + card.name));
      li.appendChild(el("p", "note", card.line));
      li.appendChild(el("p", "note card-state", card.known ? "In your drawer." : "Not used yet."));
      holder.appendChild(li);
    });
  }

  function renderStats() {
    var t = A.view.totals;
    A.bumpStat("stat-filed", t.filed + "/" + t.total);
    A.bumpStat("stat-clauses", t.clauses + "/" + t.clauses_total);
    A.bumpStat("stat-searches", t.searches);
    A.bumpStat("stat-tables", t.tables + "/" + t.tables_total);
  }

  function renderGoals() {
    var list = $("goals-list");
    if (!changed(list, "g" + A.view.goals.map(function (g) { return g.id + g.have; }).join(","))) return;
    if (!A.view.goals.length) { list.appendChild(el("li", null, "Every goal is done. The stacks are yours.")); return; }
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
    $("hint-box").hidden = !h.shown;
    var btn = $("hint-button");
    btn.hidden = !h.can_ask;
    setText(btn, h.rung === 0 ? "Would you like a suggestion?" : (h.rung === 1 ? "Another hint" : "Another hint: the answer"));
    [["hint-nudge", "Nudge: ", h.nudge], ["hint-hint", "Hint: ", h.hint], ["hint-answer", "Answer: ", h.answer]].forEach(function (row) {
      $(row[0]).hidden = !row[2];
      setText($(row[0]), row[2] ? row[1] + row[2] : "");
    });
    $("use-button").hidden = !h.can_use;
  }

  function renderAchievements() {
    var v = A.view;
    var list = $("achievements-list");
    var earnedNow = [];
    if (changed(list, v.achievements.map(function (a) { return a.id + a.have; }).join(","))) {
      v.achievements.forEach(function (a) {
        var li = el("li", a.earned ? "earned" : "");
        li.setAttribute("data-achievement-id", a.id);
        li.appendChild(el("span", "tick", a.earned ? "Earned" : a.have + "/" + a.need));
        var name = el("strong", null, " " + a.label + " ");
        name.setAttribute("data-achievement-label", "");
        li.appendChild(name);
        li.appendChild(el("span", null, a.description));
        list.appendChild(li);
      });
    }
    v.achievements.forEach(function (a) { if (a.earned) earnedNow.push(a.id); });
    setText($("achievements-count"), v.achievements_summary.text);
    setText($("achievements-toggle-button"), "Achievements (" + earnedNow.length + "/" + v.achievements.length + ")");
    if (A.knownEarned !== null) {
      earnedNow.filter(function (id) { return A.knownEarned.indexOf(id) === -1; }).forEach(function (id) {
        var a = v.achievements.filter(function (x) { return x.id === id; })[0];
        A.showToast("Achievement unlocked: " + a.label + ".");
        A.announce("Achievement unlocked: " + a.label + ".");
      });
    }
    A.knownEarned = earnedNow;
  }

  A.wirePanels = function () {
    $("hint-button").addEventListener("click", function () {
      var btn = $("hint-button");
      A.send({ action: "hint" });
      if (btn.hidden && document.activeElement === document.body) $("hint-box").focus();
    });
    $("use-button").addEventListener("click", function () { A.send({ action: "use" }); $("editor").focus(); });
    ["index", "drawer", "achievements"].forEach(function (name) { A.wirePanelToggle(name + "-toggle-button", name + "-panel"); });
  };
  A.renderers.push(renderIndex, renderDrawer, renderStats, renderGoals, renderHints, renderAchievements);
})();
