/* Water Works, part 3: the voices, the stats, the three goals, the suggestion ladder, the Valley Atlas and the Voices Book. Glue only. */
(function () {
  "use strict";

  var A = window.WaterWorksApp;
  var $ = A.$, el = A.el, changed = A.changed, setText = A.setText;
  var openRules = {};

  function renderStats() {
    var t = A.view.totals;
    setText($("stat-settled"), t.settled + "/" + t.total);
    setText($("stat-common"), String(t.common));
    setText($("stat-fair"), String(t.fair));
    setText($("stat-met"), t.met + "/" + t.total);
    setText($("tally-line"), "Purchases and share changes so far: " + t.tally + ".");
  }

  function renderGoals() {
    var list = $("goals-list");
    if (!changed(list, "g" + A.view.goals.map(function (g) { return g.id + g.have; }).join(","))) return;
    if (!A.view.goals.length) { list.appendChild(el("li", null, "Every goal is done. Every valley has been heard.")); return; }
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

  function renderVoices() {
    var list = $("voices-list");
    var v = A.view.valley;
    var sig = v.id + v.year + v.voices.map(function (x) { return x.level + x.years.map(function (y) { return y.level + y.reason; }).join(); }).join("|");
    var focused = document.activeElement && document.activeElement.getAttribute && document.activeElement.getAttribute("data-rule");
    if (!changed(list, sig)) return;
    v.voices.forEach(function (voice) {
      var li = el("li", "voice l" + voice.level);
      li.setAttribute("data-voice", voice.id);
      var head = el("p", "voice-head");
      head.appendChild(el("strong", null, voice.name));
      head.appendChild(el("span", "verdict", voice.mark + " " + voice.word));
      li.appendChild(head);
      voice.years.forEach(function (year) {
        var p = el("p", "voice-year l" + year.level + (year.shown ? " shown" : ""));
        p.appendChild(el("span", "year-name", year.name + " " + year.mark + " " + year.word + ": "));
        p.appendChild(document.createTextNode(year.reason));
        li.appendChild(p);
      });
      var rule = el("details", "rule");
      rule.open = Boolean(openRules[voice.id]);
      var summary = el("summary", null, "Their rule");
      summary.setAttribute("data-rule", voice.id);
      rule.appendChild(summary);
      rule.appendChild(el("p", "note", voice.rule));
      rule.addEventListener("toggle", function () { openRules[voice.id] = rule.open; });
      li.appendChild(rule);
      list.appendChild(li);
    });
    if (focused && list.querySelector('[data-rule="' + focused + '"]')) list.querySelector('[data-rule="' + focused + '"]').focus({ preventScroll: true });
  }

  function renderHints() {
    var h = A.view.hint;
    var btn = $("hint-button");
    btn.hidden = h.rung >= h.limit;
    setText(btn, h.rung === 0 ? "Would you like a suggestion?" : (h.rung === 1 ? "A hint: one change" : "Show a whole answer"));
    $("hint-nudge").hidden = !h.nudge;
    setText($("hint-nudge"), h.nudge ? "Nudge: " + h.nudge : "");
    $("hint-hint").hidden = !h.hint;
    setText($("hint-hint"), h.hint ? "Hint: " + h.hint : "");
    $("hint-answer").hidden = !h.answer.length;
    setText($("hint-reaches"), h.reaches);
    var steps = $("hint-steps");
    if (changed(steps, "s" + h.answer.join("|"))) h.answer.forEach(function (s) { steps.appendChild(el("li", null, s)); });
    $("use-button").hidden = !h.answer.length;
    $("again-button").hidden = h.rung === 0;
  }

  function renderAtlas() {
    var t = A.view.totals;
    setText($("atlas-summary"), t.settled + " of " + t.total + " settled · " + t.common + " Common ground · " + t.fair + " Fair share");
    setText($("atlas-toggle-button"), "Valley Atlas (" + t.settled + ")");
    var holder = $("atlas-holder");
    if (holder.dataset.sig !== A.view.atlas) { holder.dataset.sig = A.view.atlas; holder.innerHTML = A.view.atlas; }     // drawn by render.py
    var list = $("atlas-list");
    var sig = A.view.chapters.map(function (c) { return c.open + c.valleys.map(function (v) { return v.stamp; }).join(""); }).join("|");
    if (!changed(list, "a" + sig)) return;
    A.view.chapters.forEach(function (chapter) {
      list.appendChild(el("h3", null, chapter.name + " (" + chapter.done + "/" + chapter.total + ")"));
      if (!chapter.open) list.appendChild(el("p", "note", chapter.lock));
      var grid = el("div", "atlas-grid");
      chapter.valleys.forEach(function (valley) {
        var b = A.button("", "atlas-tile s" + valley.stamp);
        b.setAttribute("data-open-valley", valley.id);
        b.disabled = !chapter.open;
        b.appendChild(el("span", "tile-name", valley.name));
        b.appendChild(el("span", "tile-stamp", chapter.open ? valley.stamp_name : "Locked"));
        grid.appendChild(b);
      });
      list.appendChild(grid);
    });
  }

  function renderBook() {
    var holder = $("book-entries");
    var t = A.view.totals;
    setText($("book-summary"), t.met + " of " + t.total + " people met.");
    setText($("book-toggle-button"), "Voices Book (" + t.met + ")");
    if (!changed(holder, "b" + A.view.book.map(function (e) { return e.met ? e.got : "-"; }).join("|"))) return;
    A.view.book.forEach(function (entry) {
      var row = el("article", "book-entry" + (entry.met ? " met" : ""));
      if (entry.met) {
        row.appendChild(el("p", "book-name", entry.name + " · " + entry.voice));
        row.appendChild(el("p", "note", entry.valley + ". " + entry.name.split(" ")[0] + " " + entry.does + "."));
        row.appendChild(el("p", "book-wanted", entry.wanted + " " + entry.got));
      } else {
        row.appendChild(el("p", "note", entry.valley + ": not met yet."));
      }
      holder.appendChild(row);
    });
  }

  A.wirePanels = function () {
    $("hint-button").addEventListener("click", function () {
      A.send({ action: "hint" });
      if ($("hint-button").hidden && document.activeElement === document.body) $("hint-box").focus();
    });
    $("use-button").addEventListener("click", function () { A.sendStamped({ action: "use" }); });
    $("again-button").addEventListener("click", function () { A.send({ action: "again" }); $("hint-button").focus(); });
    A.wirePanelToggle("atlas-toggle-button", "atlas-panel");
    A.wirePanelToggle("book-toggle-button", "book-panel");
    $("atlas-list").addEventListener("click", function (e) {
      var b = e.target.closest("[data-open-valley]");
      if (!b) return;
      A.send({ action: "valley", id: b.getAttribute("data-open-valley") });
      A.toTable();
    });
  };

  // ---- difficulty (shared/difficulty.js keeps the choice; the engine is told and only changes how the suggestions open) ----
  var DIFF_TEXT = {
    easy: "A suggestion opens with the nudge and one change at once.",
    normal: "The game as designed: nudge, one change, then a whole answer.",
    hard: "Suggestions stop at the one change; there is no answer step."
  };
  A.sendDifficulty = function () {
    if (!window.NoyvjDifficulty) return A.send({ action: "open" });
    return A.send({ action: "difficulty", level: window.NoyvjDifficulty.get(A.DIFF_GAME) });
  };
  A.wireDifficulty = function () {
    if (!window.NoyvjDifficulty) return;
    window.NoyvjDifficulty.mount("#difficulty-slot", { game: A.DIFF_GAME, collapsible: true, descriptions: DIFF_TEXT });
    window.NoyvjDifficulty.onChange(function (d) { if (d.game === A.DIFF_GAME) A.sendDifficulty(); });
  };

  A.renderers.push(renderStats, renderGoals, renderVoices, renderHints, renderAtlas, renderBook);
})();
