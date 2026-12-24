/* Last Line, part 6: the standard kit pieces of the page: About, achievements, What's New and the tutorial. Glue only. */
(function () {
  "use strict";

  var A = window.LastLineApp;
  var $ = A.$, el = A.el, setText = A.setText;
  A.knownEarned = null;          // achievement ids earned in the last view (null until the first view, so loading never toasts)

  function renderAchievements() {
    if (A.replay) return;                      // a toast now would give the wave's result away; the end of the replay renders again
    var v = A.view;
    var list = $("achievements-list");
    var earnedNow = [];
    var sig = v.achievements.map(function (a) { return a.id + a.have; }).join(",");
    if (list.dataset.sig !== sig) {
      list.dataset.sig = sig;
      list.textContent = "";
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
    setText($("changelog-toggle-button"), "What's New (" + entries.length + ")");
  }
  A.loadChangelog = function () {
    return fetch("changelog.json", { cache: "no-cache" }).then(function (r) { return r.text(); }).then(function (text) {
      window.CHANGELOG_JSON = text;
      renderChangelog(JSON.parse(text).changelog);
    }).catch(function () { renderChangelog([]); });
  };

  function fillList(list, lines) {
    list.textContent = "";
    lines.forEach(function (t) { list.appendChild(el("li", null, t)); });
  }

  function renderInfo() {
    var info = A.view.info;
    if ($("info-page-sources").dataset.built === "1") return;
    $("info-page-sources").dataset.built = "1";
    setText($("info-page-framing"), info.framing);
    setText($("how-heading"), info.how_heading);
    setText($("pledge-heading"), info.pledge_heading);
    fillList($("how-list"), info.how);
    fillList($("pledge-list"), info.pledge);
    info.inspiration.forEach(function (item) {
      var li = el("li", "info-page-source");
      li.appendChild(el("strong", null, item.title));
      li.appendChild(el("p", "info-page-framing", item.note));
      $("info-page-sources").appendChild(li);
    });
  }

  var TUTORIAL_STEPS = [
    { title: "Welcome to the garden", text: "Your tower stands in the middle of a hedge maze. Enemies walk in from the gates, and you stop them with towers. Nothing is timed. Skip any time; the Tutorial button brings this back." },
    { selector: "#board", title: "The garden", text: "The castle mark is your tower. Numbered arrows are gates. Leafy squares are hedge, pale ones are paths, and lettered stones are plinths, the only places you can build. Towers never block the way." },
    { selector: "#marker-key", title: "The hedge is alive: read the forecast", text: "Before each wave the board marks what will change. A dashed square with a solid middle is budding: hedge grows there when you send. A crossed hedge square is withering: it dies back. So the way in changes." },
    { selector: "#forecast-text", title: "The way they will walk", text: "The dots on the board show the path enemies will take after the change, and this line says what is coming. Plan your towers against the dots, not against the board as it is now." },
    { selector: "#pad-panel", title: "Plinths", text: "Choose a plinth here or on the board. The number is how much of the coming way a bow there can reach. Build with 1, 2 or 3: bows for single targets, slings for crowds, lanterns to slow." },
    { selector: "#stats", title: "Gold and lives", text: "Defeating enemies and getting through waves earn gold. Each enemy that reaches your tower costs lives. A tower bought this turn sells back in full." },
    { selector: "#send-dock", title: "Send the wave", text: "When ready, send it. The result is decided at once and replayed: change the speed, pause or skip. Then the hedge has moved and a new forecast appears." },
    { title: "Campaign and endless", text: "The Campaign button holds twelve gardens with three stars each. Endless runs go as long as you can, and the garden code lets you replay or share one. You are ready." }
  ];
  A.TUTORIAL_STEPS = TUTORIAL_STEPS;
  A.initTutorial = function () {
    // On a phone the plinth list lives in the bottom sheet, so the step about plinths points there.
    if (A.isPhone()) TUTORIAL_STEPS.forEach(function (s) { if (s.selector === "#pad-panel") s.selector = "#pad-sheet"; });
    if (window.GameTutorial) window.GameTutorial.init(TUTORIAL_STEPS, { gameId: "last-line" });
  };

  // ---- difficulty (shared/difficulty.js): the page remembers the choice, the engine applies it ----
  var DIFF_GAME = "last-line";
  var DIFF_TEXT = {
    easy: "Half as many lives again, so more can slip past before the line falls or a star is lost.",
    normal: "The game as designed.",
    hard: "A quarter fewer lives, so the second star leaves less room."
  };
  var DIFF_NOTE = "A run that has not started changes at once; otherwise it applies from the next run or garden. Gold, enemies and the hedge never change, " +
    "so every garden can be held with three stars on every level.";
  A.sendDifficulty = function () {
    if (!window.NoyvjDifficulty || !A.engine || !A.view) return;
    var level = window.NoyvjDifficulty.get(DIFF_GAME);
    if (level !== A.view.difficulty || (A.view.run.wave === 1 && !A.view.run.built && level !== A.view.run.difficulty)) {
      A.send({ action: "difficulty", level: level });
    }
  };

  A.wireKit = function () {
    ["achievements", "changelog", "info-page"].forEach(function (name) { A.wirePanelToggle(name + "-toggle-button", name + "-panel"); });
    if (window.NoyvjDifficulty) {
      window.NoyvjDifficulty.mount("#difficulty-slot", { game: DIFF_GAME, collapsible: true, descriptions: DIFF_TEXT, note: DIFF_NOTE });
      window.NoyvjDifficulty.onChange(function (d) { if (d.game === DIFF_GAME) A.sendDifficulty(); });
    }
  };
  A.renderers.push(renderInfo, renderAchievements);
})();
