/* Night Cameras, part 4: stats, goals, suggestions, the case picker, the Night Book and the annex map. Glue only. */
(function () {
  "use strict";

  var A = window.NightCamerasApp;
  var $ = A.$, el = A.el, button = A.button, changed = A.changed, setText = A.setText, send = A.send;
  var shownChapter = null, lastCase = null;

  function renderStats() {
    var t = A.view.totals;
    setText($("stat-closed"), t.closed + "/" + t.total);
    setText($("stat-clean"), String(t.clean));
    setText($("stat-looks"), String(t.looks));
    setText($("stat-notes"), t.notes + "/" + t.notes_total);
  }

  function renderGoals() {
    var list = $("goals-list");
    if (!changed(list, "g" + A.view.goals.map(function (g) { return g.id + g.have; }).join(","))) return;
    if (!A.view.goals.length) { list.appendChild(el("li", null, "Every goal is done. The whole annex is lit.")); return; }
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
    var h = A.view.hint, btn = $("hint-button");
    btn.hidden = h.rung >= 3;
    setText(btn, h.rung === 0 ? "Would you like a suggestion?" : (h.rung === 1 ? "Another suggestion: which camera" : "Show the answer"));
    $("hint-nudge").hidden = !h.nudge;
    setText($("hint-nudge"), h.nudge ? "Nudge: " + h.nudge : "");
    $("hint-hint").hidden = !h.hint;
    setText($("hint-hint"), h.hint ? "Hint: " + h.hint : "");
    $("hint-answer").hidden = !h.answer;
    setText($("hint-answer"), h.answer ? "Answer: " + h.answer + " Their walk is marked in your notes with ▸." : "");
    $("fill-button").hidden = !h.answer || Boolean(A.view.result);
  }

  function renderCases() {
    var v = A.view;
    if (lastCase !== v.case.id) { lastCase = v.case.id; shownChapter = v.case.chapter - 1; }
    var tabs = $("chapter-tabs");
    if (changed(tabs, JSON.stringify([shownChapter, v.chapters.map(function (c) { return c.closed; })]))) {
      v.chapters.forEach(function (c, i) {
        var b = button("chapter-tab" + (i === shownChapter ? " on" : ""), (i + 1) + ". " + c.name + " " + c.closed + "/" + c.cases.length, function () {
          shownChapter = i;
          renderCases();
        });
        b.setAttribute("aria-pressed", String(i === shownChapter));
        b.setAttribute("data-focus", "chapter-" + i);
        tabs.appendChild(b);
      });
    }
    var chapter = v.chapters[shownChapter];
    setText($("chapter-blurb"), chapter.blurb);
    var row = $("case-row");
    if (changed(row, JSON.stringify([shownChapter, chapter.cases, v.case.id]))) {
      chapter.cases.forEach(function (c, i) {
        var on = c.id === v.case.id;
        var b = button("case-button" + (c.seal ? " closed" : "") + (on ? " on" : ""), "", function () {
          send({ action: "case", id: c.id });
          $("case-panel").scrollIntoView({ block: "start" });
        });
        b.setAttribute("data-testid", "night-cameras-case-" + c.id);
        b.setAttribute("data-focus", "case-" + c.id);
        b.setAttribute("aria-pressed", String(on));
        b.appendChild(el("span", "case-name", (shownChapter + 1) + "." + (i + 1) + " " + c.name));
        b.appendChild(el("span", "case-seal", c.seal ? "✓ " + c.seal : "Open"));
        row.appendChild(b);
      });
    }
    setText($("tally"), v.totals.closed + " of " + v.totals.total + " cases closed (" + v.totals.percent + "%).");
  }

  function renderBook() {
    var v = A.view;
    setText($("book-summary"), v.totals.notes + " of " + v.totals.notes_total + " notes.");
    setText($("book-toggle-button"), "Night Book (" + v.totals.notes + ")");
    var holder = $("book-entries");
    if (!changed(holder, "n" + v.nightbook.map(function (n) { return n.title; }).join("|"))) return;
    if (!v.nightbook.length) holder.appendChild(el("p", "note", "Empty so far. Each closed case adds a note."));
    v.nightbook.forEach(function (n) {
      var box = el("article", "book-entry");
      box.appendChild(el("h3", null, n.title));
      box.appendChild(el("p", "note", n.area));
      box.appendChild(el("p", null, n.why));
      box.appendChild(el("p", "remark", n.remark));
      holder.appendChild(box);
    });
  }

  function renderMap() {
    var m = A.view.map;
    var holder = $("map-holder");
    if (changed(holder, m.plaques.map(function (p) { return p.lit ? 1 : 0; }).join(""))) {
      holder.innerHTML = m.svg;
      var list = $("map-plaques");
      list.textContent = "";
      m.plaques.forEach(function (p) {
        list.appendChild(el("li", p.lit ? "lit" : "", p.name + ": " + (p.lit ? p.plaque : "dark until a case here is closed.")));
      });
    }
  }

  A.wirePanels = function () {
    ["book", "map"].forEach(function (name) { A.wirePanelToggle(name + "-toggle-button", name + "-panel"); });
    $("hint-button").addEventListener("click", function () { send({ action: "hint" }); });
    $("prev-button").addEventListener("click", function () { send({ action: "step", by: -1 }); });
    $("forward-button").addEventListener("click", function () { send({ action: "step", by: 1 }); });
    $("next-button").addEventListener("click", function () { send({ action: "next" }); });
  };
  A.forgetCase = function () { lastCase = null; };
  A.renderers.push(renderStats, renderGoals, renderHints, renderCases, renderBook, renderMap);
})();
