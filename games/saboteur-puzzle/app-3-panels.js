/* Saboteur Puzzle, part 3: the stats, goals, lamps, hint ladder, Endless, crew files and the Pallas log. Glue only. */
(function () {
  "use strict";

  var A = window.SaboteurPuzzleApp;
  var $ = A.$, el = A.el, changed = A.changed, setText = A.setText;

  function renderStats() {
    var t = A.view.totals;
    setText($("stat-cleared"), t.cleared + "/" + t.total);
    setText($("stat-clean"), String(t.clean));
    setText($("stat-files"), t.files + "/" + t.files_total);
    setText($("stat-seeds"), String(t.seeds));
    setText($("percent-text"), t.percent + "% of the deck lit");
    $("percent-fill").style.width = t.percent + "%";
    var holder = $("lamp-holder");
    if (holder.dataset.sig !== A.view.lamps) { holder.dataset.sig = A.view.lamps; holder.innerHTML = A.view.lamps; }     // drawn by render.py
  }

  function renderGoals() {
    var list = $("goals-list");
    if (!changed(list, "g" + A.view.goals.map(function (g) { return g.id + g.have; }).join(","))) return;
    if (!A.view.goals.length) { list.appendChild(el("li", null, "Every goal is done. The Pallas is quiet.")); return; }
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
    var h = A.view.case.hint;
    var b = $("hint-button");
    setText(b, h.rung === 0 ? "Would you like a suggestion?" : h.rung === 1 ? "Another hint" : h.rung === 2 ? "Another hint: the answer" : "No more hints");
    b.setAttribute("aria-disabled", String(h.rung >= 3));
    $("hint-nudge").hidden = !h.nudge;
    setText($("hint-nudge"), h.nudge ? "Nudge: " + h.nudge : "");
    $("hint-hint").hidden = !h.hint;
    setText($("hint-hint"), h.hint ? "Conflict: " + h.hint : "");
    var answer = $("hint-answer");
    answer.hidden = !h.answer.length;
    if (changed(answer, h.answer.join())) h.answer.forEach(function (line) { answer.appendChild(el("li", null, line)); });
  }

  function renderFiles() {
    var t = A.view.totals;
    setText($("files-summary"), t.files + " of " + t.files_total + " files complete (" + t.beats + " of " + t.beats_total + " entries).");
    var holder = $("files-list");
    if (!changed(holder, A.view.crew_files.map(function (f) { return f.seen.length; }).join(""))) return;
    A.view.crew_files.forEach(function (f) {
      var li = el("li", "file" + (f.full ? " full" : ""));
      li.appendChild(el("p", "file-name", f.name + " · " + f.job + ", " + f.height + " cm" + (f.full ? " ✓ complete" : "")));
      f.lines.forEach(function (line) { li.appendChild(el("p", "note", line)); });
      if (f.seen.length) li.appendChild(el("p", "note", "Seen: " + f.seen.join(", ") + "."));
      if (f.missing.length) li.appendChild(el("p", "note", "Still to see: " + f.missing.join(", ") + "."));
      holder.appendChild(li);
    });
  }

  function renderLog() {
    var holder = $("log-entries");
    var t = A.view.totals;
    setText($("log-summary"), t.cleared + " of " + t.total + " cases logged.");
    setText($("log-toggle-button"), "Pallas Log (" + t.cleared + ")");
    if (!changed(holder, "l" + A.view.log.map(function (e) { return e.id + e.seal; }).join())) return;
    A.view.log.slice().reverse().forEach(function (entry) {
      var row = el("article", "log-entry");
      row.appendChild(el("p", "log-title", entry.title + " · " + entry.seal));
      row.appendChild(el("p", "log-note", entry.line));
      var open = A.button(null, "Open this case", { "data-open-case": entry.id });
      row.appendChild(open);
      holder.appendChild(row);
    });
    if (!A.view.log.length) holder.appendChild(el("p", "note", "Nothing yet. Close a case and its line lands here."));
  }

  A.wirePanels = function () {
    $("hint-button").addEventListener("click", function () {
      if ($("hint-button").getAttribute("aria-disabled") === "true") return;
      A.send({ action: "hint" });
    });
    $("practice-button").addEventListener("click", function () { A.send({ action: "practice" }); $("case-panel").focus(); });
    function openCode() {
      var result = A.send({ action: "code", code: $("code-input").value });
      if (result && result.ok) $("case-panel").focus();
      else if (result) A.showToast(result.message);
    }
    $("code-button").addEventListener("click", openCode);
    $("code-input").addEventListener("keydown", function (e) { if (e.key === "Enter") openCode(); });
    $("log-entries").addEventListener("click", function (event) {
      var t = event.target.closest("[data-open-case]");
      if (t) { A.send({ action: "case", id: t.getAttribute("data-open-case") }); $("case-panel").focus(); }
    });
  };
  A.renderers.push(renderStats, renderGoals, renderHints, renderFiles, renderLog);
})();
