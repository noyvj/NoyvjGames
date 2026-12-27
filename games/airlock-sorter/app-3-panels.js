/* Airlock Sorter, part 3: speed buttons, stats, the shift board, the Patch Wall, goals, achievements, About, What's New and the tutorial steps.
   Glue only. */
(function () {
  "use strict";

  var A = window.AirlockSorterApp;
  var $ = A.$, el = A.el, setText = A.setText, changed = A.changed;

  function renderSpeeds() {
    var box = $("speed-buttons");
    if (changed(box, "speeds")) {
      A.view.speeds.forEach(function (s) {
        var btn = el("button", "speed", s.word);
        btn.type = "button";
        btn.setAttribute("data-speed", s.id);
        btn.setAttribute("data-testid", "airlock-sorter-speed-" + s.id);
        box.appendChild(btn);
      });
    }
    A.view.speeds.forEach(function (s) {
      box.querySelector('[data-speed="' + s.id + '"]').setAttribute("aria-pressed", String(s.current));
      if (s.current) setText($("speed-note"), s.note);
    });
  }

  function renderStats() {
    var s = A.view.stats;
    setText($("stat-sorted"), s.sorted);
    setText($("stat-practice"), s.practice);
    setText($("stat-patches"), s.patches + "/" + s.patches_total);
    setText($("stat-streak"), s.best_streak);
  }

  function renderBoard() {
    var board = $("board");
    var sig = A.view.board.map(function (w) { return w.shifts.map(function (s) { return s.status + s.current; }).join(); }).join("|");
    if (!changed(board, sig)) return;
    A.view.board.forEach(function (watch) {
      board.appendChild(el("h3", "watch-title", watch.title + " · " + watch.done + "/" + watch.total));
      board.appendChild(el("p", "note", watch.blurb));
      var list = el("ul", "shift-list");
      watch.shifts.forEach(function (s) {
        var li = el("li");
        var btn = el("button", "shift" + (s.earned ? " earned" : "") + (s.current ? " current" : ""));
        btn.type = "button";
        btn.setAttribute("data-shift", s.id);
        btn.setAttribute("data-testid", "airlock-sorter-shift-" + s.id);
        var art = el("span", "shift-art");
        art.innerHTML = s.art;   // engine-built SVG
        btn.appendChild(art);
        var words = el("span", "shift-words");
        words.appendChild(el("span", "shift-name", s.number + ". " + s.title));
        words.appendChild(el("span", "shift-status", (s.current ? "On the belt now. " : "") + s.status + " · " + s.lines + " lines"));
        btn.appendChild(words);
        li.appendChild(btn);
        list.appendChild(li);
      });
      board.appendChild(list);
    });
  }

  function renderPatches() {
    var list = $("patches-list");
    setText($("patches-summary"), A.view.stats.patches + " of " + A.view.stats.patches_total + " mission patches sewn on.");
    var all = [].concat.apply([], A.view.board.map(function (w) { return w.shifts; }));
    if (!changed(list, all.map(function (s) { return s.status; }).join("|"))) return;
    all.forEach(function (s) {
      var li = el("li", "patch-card" + (s.earned ? " earned" : ""));
      li.setAttribute("data-patch", s.id);
      var art = el("div", "patch-big");
      art.innerHTML = s.art;   // engine-built SVG
      li.appendChild(art);
      li.appendChild(el("p", "patch-name", s.title));
      li.appendChild(el("p", "note", s.status));
      list.appendChild(li);
    });
  }

  function renderGoals() {
    var list = $("goals-list");
    if (!changed(list, "g" + A.view.goals.map(function (g) { return g.id + g.have; }).join(","))) return;
    if (!A.view.goals.length) { list.appendChild(el("li", null, "Every goal is done. The sleeve is full.")); return; }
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
    { title: "The cargo airlock", text: "Parcels arrive one at a time. A short card says where each one goes. Skip any time and reopen this from the Tutorial button." },
    { selector: "#speed-panel", title: "The clock is your choice", text: "Practice has no clock. Slower, Normal and Faster give each parcel a few seconds. Change it whenever you like." },
    { selector: "#dock-panel", title: "Card, parcel, door", text: "Read the card from the top; the first line that fits wins. Then press Stores, Lab or Airlock, or use the arrow keys." },
    { selector: "#dock-panel", title: "A miss is fine", text: "It goes to the catch net, you are told the line that applied, and the shift waits for you. Nothing is lost." },
    { selector: "#board-panel", title: "Shift board", text: "All twelve shifts are open. Finishing one sews on its patch. No misses adds a star rim." },
    { selector: "#goals", title: "Your goals", text: "The next three achievements stay in view. Do them in any order." },
    { selector: "#settings-toggle-button", title: "Effects and sound", text: "Every effect has its own switch. Sound is off until you turn it on." },
    { title: "You are ready", text: "Try your first shift in Practice if you like. Your game is saved as you go." }
  ];
  A.TUTORIAL_STEPS = TUTORIAL_STEPS;
  A.initTutorial = function () {
    var steps = window.AIRLOCK_SORTER_PC_TUTORIAL_STEPS || TUTORIAL_STEPS;
    if (window.GameTutorial) window.GameTutorial.init(steps, { gameId: "airlock-sorter" });
  };

  A.wirePanels = function () {
    ["patches", "achievements", "changelog", "info-page"].forEach(function (name) { A.wirePanelToggle(name + "-toggle-button", name + "-panel"); });
    $("speed-buttons").addEventListener("click", function (e) {
      var btn = e.target.closest("[data-speed]");
      if (!btn) return;
      A.lsSet(A.SPEED_KEY, btn.getAttribute("data-speed"));
      A.send({ action: "speed", level: btn.getAttribute("data-speed") });
    });
    $("board").addEventListener("click", function (e) {
      var btn = e.target.closest("[data-shift]");
      if (btn) A.startShift(btn.getAttribute("data-shift"));
    });
  };
  A.renderers.push(renderSpeeds, renderStats, renderBoard, renderPatches, renderGoals, renderAchievements, renderInfo);
})();
