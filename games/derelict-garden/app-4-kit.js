/* Derelict Garden, part 4: the standard kit pieces of the page: the About panel, What's New, achievements, the sound control and the tutorial steps.
   Glue only. */
(function () {
  "use strict";

  var A = window.DerelictGardenApp;
  var $ = A.$, el = A.el, setText = A.setText;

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
        if (a.quiet) li.setAttribute("data-achievement-hidden", "true");     // only keeps it out of shared/next-achievement-auto.js; the row shows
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

  var TUTORIAL_STEPS = [
    { title: "The ship Verdigris", text: "You are its new groundskeeper. The garden is asleep, and Moss, a small robot with a lamp, keeps you company. Nothing is timed and nothing can wither. Skip any time and reopen this from the Tutorial button." },
    { selector: "#board", title: "One deck at a time", text: "Planted beds want things. Every section is open from the start, in any order." },
    { selector: "#tray", title: "The tray", text: "Choose a lamp, pipe or soil bag, then a square. You can drag too. Press a placed piece to pick it up again." },
    { selector: "#beds-panel", title: "What each bed wants", text: "A bed grows a step for each need met, and the best step is kept for good. When every bed is in full bloom at once, the section is Restored." },
    { selector: "#hint-button", title: "Hints are free", text: "A nudge, then one piece, then the whole answer. Only when you press." },
    { selector: "#goals", title: "Your goals", text: "Three goals stay in view, in any order." },
    { selector: "#book-toggle-button", title: "Greenhouse Book", text: "A card fills the first time its plant blooms. Sixty plants to find." },
    { title: "You are ready", text: "Set your first lamp. It saves as you go." }
  ];
  A.TUTORIAL_STEPS = TUTORIAL_STEPS;
  A.initTutorial = function () {
    if (window.GameTutorial) window.GameTutorial.init(window.derelictGardenTutorialSteps ? window.derelictGardenTutorialSteps(TUTORIAL_STEPS) : TUTORIAL_STEPS, { gameId: "derelict-garden" });
  };
  A.wireKit = function () {
    ["achievements", "changelog", "info-page"].forEach(function (name) { A.wirePanelToggle(name + "-toggle-button", name + "-panel"); });
    if (window.NoyvjSfx) $("sfx-slot").appendChild(window.NoyvjSfx.control());
  };
  A.renderers.push(renderInfo, renderAchievements);
})();
