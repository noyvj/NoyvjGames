/* Memory Archivist, part 4: the standard kit pieces of the page: the About panel, What's New, achievements, the difficulty choice, the sound control and the
   tutorial steps. Glue only. */
(function () {
  "use strict";

  var A = window.MemoryArchivistApp;
  var $ = A.$, el = A.el, setText = A.setText;
  var GAME = "memory-archivist";

  function fillList(list, lines) {
    list.textContent = "";
    lines.forEach(function (t) { list.appendChild(el("li", null, t)); });
  }

  function renderInfo() {
    var info = A.view.info, body = $("info-page-sources");
    if (!info || body.dataset.built === "1") return;
    body.dataset.built = "1";
    setText($("info-page-framing"), info.framing);
    setText($("how-heading"), info.how_heading);
    setText($("facts-heading"), info.facts_heading);
    setText($("pledge-heading"), info.pledge_heading);
    fillList($("how-list"), info.how);
    fillList($("pledge-list"), info.pledge);
    info.facts.forEach(function (fact) {
      var li = el("li", "info-page-source");
      li.appendChild(el("strong", null, fact.heading));
      li.appendChild(el("p", "info-page-framing", fact.fact));
      li.appendChild(el("p", "info-page-tie-in", fact.tie_in));
      var src = el("p", "info-page-source-note");
      var a = el("a", null, fact.source.title);
      a.href = fact.source.url; a.target = "_blank"; a.rel = "noopener noreferrer";
      src.appendChild(a);
      src.appendChild(document.createTextNode(", " + fact.source.publisher + ". Read on " + fact.source.date_read + "."));
      li.appendChild(src);
      body.appendChild(li);
    });
  }

  function renderAchievements() {
    var v = A.view;
    var list = $("achievements-list");
    var earnedNow = [];
    if (A.changed(list, v.achievements.map(function (a) { return a.id + a.have; }).join(","))) {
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
      var fresh = v.achievements.filter(function (a) { return a.earned && A.knownEarned.indexOf(a.id) === -1; });
      if (fresh.length) {
        var text = "Achievement unlocked: " + fresh.map(function (a) { return a.label; }).join(", ") + ".";
        A.showToast(text);
        A.announce(text);
      }
    }
    A.knownEarned = earnedNow;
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
      renderChangelog(list.slice().sort(function (a, b) { return a.date < b.date ? 1 : -1; }));
    }).catch(function () { renderChangelog([]); });
  };

  // ---- difficulty (shared/difficulty.js): the page keeps the choice, the engine applies it and never saves it ----
  var DIFF_TEXT = {
    easy: "The Notes pane flags any two scraps the wrong way round, anywhere on the strip, and you can clean every scrap at once. Check gives a number.",
    normal: "The Notes pane flags neighbouring scraps that clash. Check gives the number in place.",
    hard: "Nothing is flagged. Check gives the number in place. The rules are the same."
  };
  A.sendDifficulty = function () {
    return A.send({ action: window.NoyvjDifficulty ? "difficulty" : "open", level: window.NoyvjDifficulty ? window.NoyvjDifficulty.get(GAME) : undefined });
  };

  var TUTORIAL_STEPS = [
    { title: "Tern Station", text: "HALCY, the caretaker AI, is in pieces. Each memory is cut into scraps: put them back in the order they happened. Nothing is timed and nothing is lost. Skip any time and reopen this from the Tutorial button." },
    { selector: "#tray", title: "Loose scraps", text: "Each has a line and a few chips: a time of day, something that changes, or a line it follows. Press Add to strip, drag it, or use the number keys." },
    { selector: "#strip", title: "The strip", text: "First at the top. Move a scrap with its arrows, or pick it up and press another slot. A full, correct strip plays the memory." },
    { selector: "#tracks-list", title: "Notes", text: "What changes in this memory, and in which direction. Clashing neighbours are pointed out here." },
    { selector: "#check-button", title: "Check", text: "It says how many scraps are in the right place, never which ones." },
    { selector: "#hint-button", title: "Suggestions are free", text: "A nudge, then the next slot, then the whole order. Only when you press." },
    { selector: "#archive-toggle-button", title: "The Archive", text: "Every memory you restore is kept in a drawer, with a timeline of the whole station. Three goals stay in view." },
    { title: "You are ready", text: "Put your first scrap on the strip. It saves as you go." }
  ];
  A.TUTORIAL_STEPS = TUTORIAL_STEPS;
  A.initTutorial = function () {
    if (window.GameTutorial) window.GameTutorial.init(window.memoryArchivistTutorialSteps ? window.memoryArchivistTutorialSteps(TUTORIAL_STEPS) : TUTORIAL_STEPS, { gameId: GAME });
  };
  A.wireKit = function () {
    ["achievements", "changelog", "info-page"].forEach(function (name) { A.wirePanelToggle(name + "-toggle-button", name + "-panel"); });
    if (window.NoyvjSfx) $("sfx-slot").appendChild(window.NoyvjSfx.control());
    if (window.NoyvjDifficulty) {
      window.NoyvjDifficulty.mount("#difficulty-slot", { game: GAME, collapsible: true, descriptions: DIFF_TEXT,
        note: "Normal is the game as designed, and every achievement can be earned on any level. Easy and Hard only change the help you get, and you can switch at any time." });
      window.NoyvjDifficulty.onChange(function (d) { if (d.game === GAME) A.sendDifficulty(); });
    }
  };
  A.renderers.push(renderInfo, renderAchievements);
})();
