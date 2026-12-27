/* Sonar Archive, part 3: difficulty, stats, the chart drawer, the Field Catalogue, goals, achievements, About, What's New and the tutorial steps.
   Glue only. */
(function () {
  "use strict";

  var A = window.SonarArchiveApp;
  var $ = A.$, el = A.el, setText = A.setText, changed = A.changed, button = A.button;

  function renderLevels() {
    var box = $("level-buttons");
    if (changed(box, "levels")) {
      A.view.levels.forEach(function (l) {
        var btn = button("level", l.word, "sonar-archive-level-" + l.id);
        btn.setAttribute("data-level", l.id);
        box.appendChild(btn);
      });
    }
    A.view.levels.forEach(function (l) {
      box.querySelector('[data-level="' + l.id + '"]').setAttribute("aria-pressed", String(l.current));
      if (l.current) setText($("level-note"), l.note);
    });
  }

  function renderStats() {
    var s = A.view.stats;
    setText($("stat-charts"), s.filed + "/" + s.charts);
    setText($("stat-entries"), s.entries + "/" + s.entries_total);
    setText($("stat-stars"), (s.silent + s.unaided) + "/" + (2 * s.charts));
    setText($("stat-drift"), s.drift);
    setText($("drift-next-button"), "Open Drift chart " + s.next_drift);
    $("drift-next-button").setAttribute("data-chart", "drift-" + s.next_drift);
  }

  function renderBoard() {
    var board = $("board");
    var sig = A.view.board.map(function (z) { return z.charts.map(function (c) { return c.status + c.current; }).join(); }).join("|");
    if (!changed(board, sig)) return;
    A.view.board.forEach(function (zone) {
      board.appendChild(el("h3", "zone-title", zone.title + " · " + zone.done + "/" + zone.total));
      board.appendChild(el("p", "note", zone.blurb));
      var list = el("ul", "chart-list");
      zone.charts.forEach(function (c) {
        var li = el("li");
        var btn = button("chart-pick" + (c.filed ? " filed" : "") + (c.current ? " current" : ""), undefined, "sonar-archive-chart-" + c.id);
        btn.setAttribute("data-chart", c.id);
        btn.appendChild(el("span", "pick-name", c.title));
        btn.appendChild(el("span", "pick-status", (c.current ? "On the table. " : "") + c.status + " · " + c.size));
        li.appendChild(btn);
        list.appendChild(li);
      });
      board.appendChild(list);
    });
  }

  function renderCatalogue() {
    var s = A.view.stats;
    setText($("catalogue-summary"), s.entries + " of " + s.entries_total + " entries filed: " + s.creatures + " of 24 creatures, " + s.wrecks + " of 12 wrecks.");
    var box = $("catalogue-list");
    if (!changed(box, "c" + A.view.catalogue.map(function (z) { return z.rows.map(function (r) { return r.seen ? 1 : 0; }).join(""); }).join())) return;
    A.view.catalogue.forEach(function (zone) {
      box.appendChild(el("h3", null, zone.zone + " · " + zone.have + "/" + zone.total));
      var list = el("ul", "card-grid catalogue-grid");
      zone.rows.forEach(function (row) {
        var li = el("li", "catalogue-card " + row.kind + (row.seen ? " seen" : ""));
        li.setAttribute("data-entry", row.id);
        li.appendChild(A.art("div", "entry-art", row.art));
        li.appendChild(el("p", "entry-name", row.name));
        li.appendChild(el("p", "note", row.seen ? row.kind + " · " + row.size + " squares" : row.size + " squares"));
        if (row.note) li.appendChild(el("p", "entry-note", row.note));
        if (row.log) li.appendChild(el("p", "wreck-log", row.log));
        list.appendChild(li);
      });
      box.appendChild(list);
    });
  }

  function renderGoals() {
    var list = $("goals-list");
    if (!changed(list, "g" + A.view.goals.map(function (g) { return g.id + g.have; }).join(","))) return;
    if (!A.view.goals.length) { list.appendChild(el("li", null, "Every goal is done. The archive is full and the water is quiet.")); return; }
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

  function renderAchievements() {
    var v = A.view;
    var list = $("achievements-list");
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
    var earnedNow = v.achievements.filter(function (a) { return a.earned; }).map(function (a) { return a.id; });
    setText($("achievements-count"), v.achievements_summary.text);
    setText($("achievements-toggle-button"), "Achievements (" + earnedNow.length + "/" + v.achievements.length + ")");
    if (A.knownEarned !== null) {
      v.achievements.forEach(function (a) { if (a.earned && A.knownEarned.indexOf(a.id) === -1) A.unlocked.push(a.label); });
    }
    A.knownEarned = earnedNow;
  }

  function fillList(list, lines) {
    list.textContent = "";
    lines.forEach(function (t) { list.appendChild(el("li", null, t)); });
  }
  function renderInfo() {
    var info = A.view.info;
    if (!info || $("how-list").children.length) return;
    setText($("info-page-framing"), info.framing);
    setText($("how-heading"), info.how_heading);
    setText($("pledge-heading"), info.pledge_heading);
    fillList($("how-list"), info.how);
    fillList($("pledge-list"), info.pledge);
  }

  // ---- what's new: the page sets window.CHANGELOG_JSON (the raw text of changelog.json) for shared/whats-new-banner.js ----
  function renderChangelog(entries) {
    var holder = $("changelog-entries");
    holder.textContent = "";
    entries.forEach(function (entry) {
      var row = el("article", "changelog-entry");
      row.appendChild(el("div", "changelog-date", entry.date));
      row.appendChild(el("p", "changelog-text", entry.entry));
      holder.appendChild(row);
    });
    $("changelog-toggle-button").textContent = "What's New (" + entries.length + ")";
  }
  A.loadChangelog = function () {
    return fetch("changelog.json").then(function (r) { return r.text(); }).then(function (text) {
      window.CHANGELOG_JSON = text;
      var data = JSON.parse(text);
      var list = Array.isArray(data) ? data : (data && data.changelog) || [];
      renderChangelog(list.slice().sort(function (a, b) { return a.date === b.date ? 0 : (a.date < b.date ? 1 : -1); }));   // same day: file order, newest first
    }).catch(function () { renderChangelog([]); });
  };

  var TUTORIAL_STEPS = [
    { title: "A quiet survey", text: "Something is down there: creatures and old wrecks. Find where each lies and it goes into the Field Catalogue. Skip any time and reopen this from the Tutorial button." },
    { selector: "#table-panel", title: "The chart", text: "Tap a marked instrument to hear it. A sounder says how many steps away the nearest contact is. Then mark squares Contact or Water." },
    { selector: "#level-panel", title: "How much help", text: "Easy hatches water your sounders rule out and counts places left. Hard gives numbers only. Stars are the same at every level." },
    { selector: "#board-panel", title: "Chart drawer", text: "Every chart is open. Drift charts below go on for ever." },
    { selector: "#catalogue-toggle-button", title: "Field Catalogue", text: "36 entries to collect. Unfiled ones show only their outline." },
    { selector: "#goals", title: "Your goals", text: "The next three achievements stay in view. Do them in any order." },
    { selector: "#settings-toggle-button", title: "Effects and sound", text: "Every effect has its own switch. Sound is off until you turn it on." },
    { title: "You are ready", text: "Nothing is timed, nothing attacks and nothing can be lost. Your game is saved as you go." }
  ];
  A.TUTORIAL_STEPS = TUTORIAL_STEPS;
  A.initTutorial = function () {
    var steps = window.SONAR_ARCHIVE_PC_TUTORIAL_STEPS || TUTORIAL_STEPS;
    if (window.GameTutorial) window.GameTutorial.init(steps, { gameId: "sonar-archive" });
  };

  A.wirePanels = function () {
    ["catalogue", "achievements", "changelog", "info-page"].forEach(function (name) {
      A.wirePanelToggle(name + "-toggle-button", name + "-panel");
    });
    $("level-buttons").addEventListener("click", function (e) {
      var btn = e.target.closest("[data-level]");
      if (!btn) return;
      A.lsSet(A.LEVEL_KEY, btn.getAttribute("data-level"));
      A.send({ action: "difficulty", level: btn.getAttribute("data-level") });
    });
    $("board").addEventListener("click", function (e) {
      var btn = e.target.closest("[data-chart]");
      if (btn) A.startChart(btn.getAttribute("data-chart"));
    });
    $("drift-next-button").addEventListener("click", function () { A.startChart($("drift-next-button").getAttribute("data-chart")); });
    $("drift-form").addEventListener("submit", function (e) {
      e.preventDefault();
      var code = parseInt($("drift-input").value, 10);
      if (code >= 1 && code <= 999999) A.startChart("drift-" + code);
      else A.showToast("Type a chart number from 1 to 999999.");
    });
  };
  A.renderers.push(renderLevels, renderStats, renderBoard, renderCatalogue, renderGoals, renderAchievements, renderInfo);
})();
