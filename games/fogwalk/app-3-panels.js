/* Fogwalk, part 3: difficulty, stats, the valley list, the Landmark Book, the Great Map, goals, achievements, About, What's New and the tutorial
   steps. Glue only. */
(function () {
  "use strict";

  var A = window.FogwalkApp;
  var $ = A.$, el = A.el, setText = A.setText, changed = A.changed, button = A.button;

  function renderLevels() {
    var box = $("level-buttons");
    if (changed(box, "levels")) {
      A.view.levels.forEach(function (l) {
        var btn = button("level", l.word, "fogwalk-level-" + l.id);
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
    setText($("stat-entries"), s.entries + "/" + s.entries_total);
    setText($("stat-valleys"), s.valleys + "/" + s.valleys_total);
    setText($("stat-marks"), s.marks + "/" + s.marks_total);
    setText($("stat-walks"), s.walks);
    setText($("walk-next-button"), "Take Night walk " + s.next_walk);
    $("walk-next-button").setAttribute("data-valley", "n-" + s.next_walk);
  }

  function renderBoard() {
    var board = $("board");
    if (!changed(board, A.view.board.map(function (r) { return r.status + r.current; }).join("|"))) return;
    var list = el("ul", "valley-list");
    A.view.board.forEach(function (r) {
      var li = el("li");
      var btn = button("valley-pick" + (r.done ? " done" : "") + (r.current ? " current" : ""), undefined, "fogwalk-valley-" + r.id);
      btn.setAttribute("data-valley", r.id);
      btn.appendChild(el("span", "pick-name", r.title + (r.done ? " ✓" : "")));
      btn.appendChild(el("span", "pick-status", (r.current ? "You are here. " : "") + r.status + " · " + r.size));
      btn.appendChild(el("span", "pick-blurb", r.blurb));
      li.appendChild(btn);
      list.appendChild(li);
    });
    board.appendChild(list);
  }

  function renderCatalogue() {
    var s = A.view.stats;
    setText($("catalogue-summary"), s.entries + " of " + s.entries_total + " landmarks in the book.");
    var box = $("catalogue-list");
    if (!changed(box, "c" + A.view.catalogue.map(function (z) { return z.rows.map(function (r) { return r.seen ? 1 : 0; }).join(""); }).join())) return;
    A.view.catalogue.forEach(function (zone) {
      box.appendChild(el("h3", null, zone.valley + " · " + zone.have + "/" + zone.total));
      var list = el("ul", "card-grid");
      zone.rows.forEach(function (row) {
        var li = el("li", "card" + (row.seen ? " seen" : ""));
        li.setAttribute("data-entry", row.id);
        li.appendChild(A.art("div", "entry-art", row.art));
        li.appendChild(el("p", "entry-name", row.name));
        li.appendChild(el("p", "note", row.glyph + " " + row.rule));
        if (row.note) li.appendChild(el("p", "entry-note", row.note));
        list.appendChild(li);
      });
      box.appendChild(list);
    });
  }

  function renderMap() {
    var box = $("great-map");
    if (!changed(box, "m" + A.view.great_map.map(function (m) { return m.percent; }).join() + A.view.stats.entries)) return;
    A.view.great_map.forEach(function (m) {
      var li = el("li", "map-card");
      var btn = button("map-pick", undefined, "fogwalk-map-" + m.id);
      btn.setAttribute("data-valley", m.id);
      btn.appendChild(A.art("span", "map-art", m.svg));
      btn.appendChild(el("span", "pick-name", m.title));
      btn.appendChild(el("span", "pick-status", m.percent + "% charted"));
      li.appendChild(btn);
      box.appendChild(li);
    });
  }

  function renderGoals() {
    var list = $("goals-list");
    if (!changed(list, "g" + A.view.goals.map(function (g) { return g.id + g.have; }).join(","))) return;
    if (!A.view.goals.length) { list.appendChild(el("li", null, "Every goal is done. The book is full and the map is clear.")); return; }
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
      renderChangelog(list.slice().sort(function (a, b) { return a.date === b.date ? 0 : (a.date < b.date ? 1 : -1); }));
    }).catch(function () { renderChangelog([]); });
  };

  var TUTORIAL_STEPS = [
    { title: "A night walk", text: "Old valleys lie under fog. Carry lanterns out from the gate, chart the ground and catalogue what you find. Skip any time and reopen this from the Tutorial button." },
    { selector: "#table-panel", title: "The valley", text: "Choose a valley, then tap open ground beside the light to set a lantern. With none spare, the oldest comes to you. Tap a lantern to pick it up." },
    { selector: "#level-panel", title: "How much help", text: "Easy shows glimmers in the fog. Normal says which way each landmark lies. Hard tells nothing until you light it." },
    { selector: "#board-panel", title: "Twelve valleys", text: "All are open. Night walks below go on for ever." },
    { selector: "#catalogue-toggle-button", title: "Landmark Book", text: "48 landmarks to collect. Each has a rule that says how to light it." },
    { selector: "#map-toggle-button", title: "Great Map", text: "Everything you have charted, valley by valley." },
    { selector: "#goals", title: "Your goals", text: "The next three achievements stay in view. Do them in any order." },
    { selector: "#settings-toggle-button", title: "Effects and sound", text: "Every effect has its own switch. Sound is off until you turn it on." },
    { title: "You are ready", text: "Nothing is timed, nothing hunts you and you can never be stuck. Your walk is saved as you go." }
  ];
  A.TUTORIAL_STEPS = TUTORIAL_STEPS;
  A.initTutorial = function () {
    var steps = window.FOGWALK_PC_TUTORIAL_STEPS || TUTORIAL_STEPS;
    if (window.GameTutorial) window.GameTutorial.init(steps, { gameId: "fogwalk" });
  };

  function pickValley(e) {
    var btn = e.target.closest("[data-valley]");
    if (btn) A.startValley(btn.getAttribute("data-valley"));
  }

  A.wirePanels = function () {
    ["catalogue", "map", "achievements", "changelog", "info-page"].forEach(function (name) {
      A.wirePanelToggle(name + "-toggle-button", name + "-panel");
    });
    $("level-buttons").addEventListener("click", function (e) {
      var btn = e.target.closest("[data-level]");
      if (!btn) return;
      A.lsSet(A.LEVEL_KEY, btn.getAttribute("data-level"));
      A.send({ action: "difficulty", level: btn.getAttribute("data-level") });
    });
    $("board").addEventListener("click", pickValley);
    $("great-map").addEventListener("click", pickValley);
    $("walk-next-button").addEventListener("click", function () { A.startWalk($("walk-next-button").getAttribute("data-valley")); });
    $("walk-form").addEventListener("submit", function (e) {
      e.preventDefault();
      var code = parseInt($("walk-input").value, 10);
      if (code >= 1 && code <= 999999) A.startWalk("n-" + code);
      else A.showToast("Type a walk number from 1 to 999999.");
    });
  };
  A.renderers.push(renderLevels, renderStats, renderBoard, renderCatalogue, renderMap, renderGoals, renderAchievements, renderInfo);
})();
