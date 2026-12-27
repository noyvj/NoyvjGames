/* Salvage Yard, part 3: difficulty, stats, the job board, the Shelf, Logbook and Parts Catalogue, goals, achievements, About, What's New and the
   tutorial steps. Glue only. */
(function () {
  "use strict";

  var A = window.SalvageYardApp;
  var $ = A.$, el = A.el, setText = A.setText, changed = A.changed, button = A.button;

  function renderLevels() {
    var box = $("level-buttons");
    if (changed(box, "levels")) {
      A.view.levels.forEach(function (l) {
        var btn = button("level", l.word, "salvage-yard-level-" + l.id);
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
    setText($("stat-shelf"), s.shelf + "/" + s.shelf_total);
    setText($("stat-logs"), s.logs + "/" + s.logs_total);
    setText($("stat-parts"), s.parts + "/" + s.parts_total);
    setText($("stat-odd"), s.odd);
    setText($("odd-next-button"), "Open Odd Lot " + s.next_odd);
    $("odd-next-button").setAttribute("data-job", "odd-" + s.next_odd);
  }

  function renderBoard() {
    var board = $("board");
    var sig = A.view.board.map(function (c) { return c.jobs.map(function (j) { return j.status + j.current; }).join(); }).join("|");
    if (!changed(board, sig)) return;
    A.view.board.forEach(function (crate) {
      board.appendChild(el("h3", "crate-title", crate.title + " · " + crate.done + "/" + crate.total));
      board.appendChild(el("p", "note", crate.blurb));
      var list = el("ul", "job-list");
      crate.jobs.forEach(function (j) {
        var li = el("li");
        var btn = button("job" + (j.restored ? " restored" : "") + (j.current ? " current" : ""), undefined, "salvage-yard-job-" + j.id);
        btn.setAttribute("data-job", j.id);
        btn.appendChild(el("span", "job-name", j.title));
        btn.appendChild(el("span", "job-status", (j.current ? "On the bench. " : "") + j.status + " · " + j.kind + ", " + j.parts + " parts"));
        li.appendChild(btn);
        list.appendChild(li);
      });
      board.appendChild(list);
    });
  }

  function stars(row) {
    return "Restored" + (row.tidy ? " · ★ Tidy" : "") + (row.unaided ? " · ★ Unaided" : "");
  }

  function renderShelf() {
    var rows = A.view.shelf, s = A.view.stats;
    setText($("shelf-summary"), rows.length ? rows.length + " of " + s.shelf_total + " machines on the shelf." : "The shelf is bare. Restore a machine to set it here.");
    var list = $("shelf-list");
    if (changed(list, "s" + rows.map(function (r) { return r.id + r.tidy + r.unaided; }).join(","))) {
      rows.forEach(function (r) {
        var li = el("li", "shelf-card");
        li.setAttribute("data-shelf", r.id);
        li.appendChild(A.art("div", "shelf-art", r.art));
        li.appendChild(el("p", "shelf-name", r.title));
        li.appendChild(el("p", "note", r.owner));
        li.appendChild(el("p", "note", stars(r)));
        var again = button("again", "Mend again", "salvage-yard-again-" + r.id);
        again.setAttribute("data-job", r.id);
        again.setAttribute("aria-label", "Mend " + r.title + " again");
        li.appendChild(again);
        list.appendChild(li);
      });
    }
    var logs = rows.filter(function (r) { return r.log; });
    setText($("logbook-summary"), logs.length + " of " + s.logs_total + " owner logs collected.");
    var book = $("logbook-list");
    if (changed(book, "l" + logs.map(function (r) { return r.id; }).join(","))) {
      logs.forEach(function (r) {
        var li = el("li", "owner-log");
        li.appendChild(el("h3", null, r.title));
        li.appendChild(el("p", null, r.log));
        li.appendChild(el("p", "note", "From " + r.owner));
        book.appendChild(li);
      });
    }
  }

  function renderCatalogue() {
    var s = A.view.stats;
    setText($("catalogue-summary"), s.parts + " of " + s.parts_total + " parts recorded. A part is recorded when you restore a machine that uses it.");
    var box = $("catalogue-list");
    if (!changed(box, "c" + A.view.catalogue.map(function (k) { return k.have; }).join(","))) return;
    A.view.catalogue.forEach(function (kind) {
      box.appendChild(el("h3", null, kind.kind + " parts · " + kind.have + "/" + kind.total));
      var list = el("ul", "card-grid catalogue-grid");
      kind.rows.forEach(function (row) {
        var li = el("li", "catalogue-card" + (row.seen ? " seen" : ""));
        if (row.art) li.appendChild(A.art("span", "part-art", row.art));
        li.appendChild(el("p", "part-name", row.name));
        if (row.note) li.appendChild(el("p", "note", row.note));
        list.appendChild(li);
      });
      box.appendChild(list);
    });
  }

  function renderGoals() {
    var list = $("goals-list");
    if (!changed(list, "g" + A.view.goals.map(function (g) { return g.id + g.have; }).join(","))) return;
    if (!A.view.goals.length) { list.appendChild(el("li", null, "Every goal is done. The yard is quiet and bright.")); return; }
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
    { title: "Cinderby Yard", text: "Broken robots, radios, probes and lamps arrive in pieces. You put them back. Skip any time and reopen this from the Tutorial button." },
    { selector: "#bench-panel", title: "Sort, then fit", text: "First keep the parts that match a slot and scrap the strays. Then fit the tray parts in an order the repair sheet allows." },
    { selector: "#level-panel", title: "How much help", text: "Easy names the parts and marks what can go in. Hard works from words only. Stars are the same at every level." },
    { selector: "#board-panel", title: "Job board", text: "Every job is open. Odd Lots below it go on for ever." },
    { selector: "#shelf-toggle-button", title: "Shelf, Logbook, Catalogue", text: "Restored machines, their owners' notes and every part you have met are kept here." },
    { selector: "#goals", title: "Your goals", text: "The next three achievements stay in view. Do them in any order." },
    { selector: "#settings-toggle-button", title: "Effects and sound", text: "Every effect has its own switch. Sound is off until you turn it on." },
    { title: "You are ready", text: "Nothing is timed and nothing can be lost. Your game is saved as you go." }
  ];
  A.TUTORIAL_STEPS = TUTORIAL_STEPS;
  A.initTutorial = function () {
    var steps = window.SALVAGE_YARD_PC_TUTORIAL_STEPS || TUTORIAL_STEPS;
    if (window.GameTutorial) window.GameTutorial.init(steps, { gameId: "salvage-yard" });
  };

  A.wirePanels = function () {
    ["shelf", "logbook", "catalogue", "achievements", "changelog", "info-page"].forEach(function (name) {
      A.wirePanelToggle(name + "-toggle-button", name + "-panel");
    });
    $("level-buttons").addEventListener("click", function (e) {
      var btn = e.target.closest("[data-level]");
      if (!btn) return;
      A.lsSet(A.LEVEL_KEY, btn.getAttribute("data-level"));
      A.send({ action: "difficulty", level: btn.getAttribute("data-level") });
    });
    $("board").addEventListener("click", function (e) {
      var btn = e.target.closest("[data-job]");
      if (btn) A.startJob(btn.getAttribute("data-job"));
    });
    $("shelf-list").addEventListener("click", function (e) {
      var btn = e.target.closest("[data-job]");
      if (!btn) return;
      $("shelf-toggle-button").click();
      A.startJob(btn.getAttribute("data-job"));
    });
    $("odd-next-button").addEventListener("click", function () { A.startJob($("odd-next-button").getAttribute("data-job")); });
    $("odd-form").addEventListener("submit", function (e) {
      e.preventDefault();
      var code = parseInt($("odd-input").value, 10);
      if (code >= 1 && code <= 999999) A.startJob("odd-" + code);
      else A.showToast("Type a lot number from 1 to 999999.");
    });
  };
  A.renderers.push(renderLevels, renderStats, renderBoard, renderShelf, renderCatalogue, renderGoals, renderAchievements, renderInfo);
})();
