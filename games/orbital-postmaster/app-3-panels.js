/* Orbital Postmaster, part 3: difficulty, stats, the round drawer, the Postmark Album, the Station Register, goals, achievements, About, What's New and the tutorial steps.
   Glue only. */
(function () {
  "use strict";

  var A = window.OrbitalPostmasterApp;
  var $ = A.$, el = A.el, setText = A.setText, changed = A.changed, button = A.button;

  function renderLevels() {
    var box = $("level-buttons");
    if (changed(box, "levels")) {
      A.view.levels.forEach(function (l) {
        var btn = button("level", l.word, "orbital-postmaster-level-" + l.id);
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
    setText($("stat-delivered"), s.delivered + "/" + s.rounds);
    setText($("stat-met"), s.met + "/" + s.stations);
    setText($("stat-seals"), (s.thrifty + s.unaided) + "/" + (2 * s.rounds));
    setText($("stat-night"), s.night);
    setText($("night-next-button"), "Open Night Post " + s.next_night);
    $("night-next-button").setAttribute("data-round", "night-" + s.next_night);
  }

  function renderBoard() {
    var board = $("board");
    var sig = A.view.board.map(function (z) { return z.rounds.map(function (c) { return c.status + c.current; }).join(); }).join("|");
    if (!changed(board, sig)) return;
    A.view.board.forEach(function (sector) {
      board.appendChild(el("h3", "zone-title", sector.title + " · " + sector.done + "/" + sector.total));
      board.appendChild(el("p", "note", sector.blurb));
      var list = el("ul", "round-list");
      sector.rounds.forEach(function (r) {
        var li = el("li");
        var btn = button("round-pick" + (r.delivered ? " delivered" : "") + (r.current ? " current" : ""), undefined, "orbital-postmaster-round-" + r.id);
        btn.setAttribute("data-round", r.id);
        btn.appendChild(el("span", "pick-name", r.title));
        btn.appendChild(el("span", "pick-status", (r.current ? "On the desk. " : "") + r.status + " · " + r.size));
        li.appendChild(btn);
        list.appendChild(li);
      });
      board.appendChild(list);
    });
  }

  function renderAlbum() {
    var s = A.view.stats;
    setText($("album-summary"), s.delivered + " of " + s.rounds + " postmarks collected. " + s.thrifty + " Thrifty and " + s.unaided + " Unaided seals.");
    var box = $("album-list");
    var sig = "a" + A.view.album.map(function (z) { return z.cards.map(function (c) { return (c.got ? 1 : 0) + c.seals.join(""); }).join(""); }).join();
    if (!changed(box, sig)) return;
    A.view.album.forEach(function (sector) {
      box.appendChild(el("h3", null, sector.sector + " · " + sector.have + "/" + sector.total));
      var list = el("ul", "card-grid");
      sector.cards.forEach(function (card) {
        var li = el("li", "stamp-card" + (card.got ? " got" : ""));
        li.setAttribute("data-round-card", card.id);
        li.appendChild(A.art("div", "stamp-art", card.art));
        li.appendChild(el("p", "entry-name", card.title));
        li.appendChild(el("p", "note", card.got ? (card.seals.join(", ") || "No seal yet") : "Not delivered"));
        if (card.note) li.appendChild(el("p", "thanks", card.note));
        list.appendChild(li);
      });
      box.appendChild(list);
    });
  }

  function renderRegister() {
    var s = A.view.stats;
    setText($("register-summary"), "You know " + s.met + " of " + s.stations + " stations.");
    var list = $("register-list");
    if (!changed(list, "r" + A.view.register.map(function (r) { return r.met ? 1 : 0; }).join(""))) return;
    A.view.register.forEach(function (row) {
      var li = el("li", "station-card" + (row.met ? " seen" : ""));
      li.setAttribute("data-entry", row.id);
      li.appendChild(A.art("div", "station-art", row.mark));
      li.appendChild(el("p", "entry-name", row.name));
      li.appendChild(el("p", "note", row.kind_name));
      li.appendChild(el("p", "note", row.rule));
      li.appendChild(el("p", row.met ? "entry-note" : "note", row.met ? row.line : "Not met yet."));
      list.appendChild(li);
    });
  }

  function renderGoals() {
    var list = $("goals-list");
    if (!changed(list, "g" + A.view.goals.map(function (g) { return g.id + g.have; }).join(","))) return;
    if (!A.view.goals.length) { list.appendChild(el("li", null, "Every goal is done. The album is full and every lamp is lit.")); return; }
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
    { title: "The night sorting office", text: "Parcels wait at stations round the ring. Plan one tour for your tug, launch it and see what happens. Skip any time and reopen this from the Tutorial button." },
    { selector: "#desk-panel", title: "The desk", text: "Start a round. Tap a station next to your last stop to fly there, and tick what to load. The chute is last in, first out." },
    { selector: "#level-panel", title: "How much help", text: "Easy predicts the chute and each dock. Normal shows fuel and hop numbers. Hard shows lane costs only. Seals are the same at every level." },
    { selector: "#board-panel", title: "Round drawer", text: "Every round is open. Night Post below goes on for ever." },
    { selector: "#album-toggle-button", title: "Postmarks", text: "Each delivered round gives a postmark and a thank-you note. 36 to collect." },
    { selector: "#register-toggle-button", title: "Stations", text: "24 neighbours. You meet one by delivering a round that calls there." },
    { selector: "#settings-toggle-button", title: "Effects and sound", text: "Every effect has its own switch. Sound is off until you turn it on." },
    { title: "You are ready", text: "Nothing is timed and nothing is lost. If a run goes wrong, watch why and re-route from that stop." }
  ];
  A.TUTORIAL_STEPS = TUTORIAL_STEPS;
  A.initTutorial = function () {
    var steps = window.ORBITAL_POSTMASTER_PC_TUTORIAL_STEPS || TUTORIAL_STEPS;
    if (window.GameTutorial) window.GameTutorial.init(steps, { gameId: "orbital-postmaster" });
  };

  A.wirePanels = function () {
    ["album", "register", "achievements", "changelog", "info-page"].forEach(function (name) {
      A.wirePanelToggle(name + "-toggle-button", name + "-panel");
    });
    $("level-buttons").addEventListener("click", function (e) {
      var btn = e.target.closest("[data-level]");
      if (!btn) return;
      A.lsSet(A.LEVEL_KEY, btn.getAttribute("data-level"));
      A.send({ action: "difficulty", level: btn.getAttribute("data-level") });
    });
    $("board").addEventListener("click", function (e) {
      var btn = e.target.closest("[data-round]");
      if (btn) A.startRound(btn.getAttribute("data-round"));
    });
    $("night-next-button").addEventListener("click", function () { A.startRound($("night-next-button").getAttribute("data-round")); });
    $("night-form").addEventListener("submit", function (e) {
      e.preventDefault();
      var number = parseInt($("night-input").value, 10);
      if (number >= 1 && number <= 999999) A.startRound("night-" + number);
      else A.showToast("Type a round number from 1 to 999999.");
    });
  };
  A.renderers.push(renderLevels, renderStats, renderBoard, renderAlbum, renderRegister, renderGoals, renderAchievements, renderInfo);
})();
