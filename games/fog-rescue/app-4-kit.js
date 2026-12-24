/* Fog Rescue, part 4: the standard kit pieces of the page: the About panel, What's New, achievements, the difficulty choice, the sound control and the
   tutorial steps. Glue only. */
(function () {
  "use strict";

  var A = window.FogRescueApp;
  var $ = A.$, el = A.el, setText = A.setText;
  var GAME = "fog-rescue";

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
    easy: "Point at a lantern to see where everyone would walk, drawn on the wood. A flame mark allows two extra lanterns.",
    normal: "Point at a lantern to see who would move. A flame mark needs the fewest lanterns.",
    hard: "No look-ahead, and Can I still reach home? answers only yes or no. A flame mark needs the fewest lanterns."
  };
  A.sendDifficulty = function () {
    return A.send({ action: window.NoyvjDifficulty ? "difficulty" : "open", level: window.NoyvjDifficulty ? window.NoyvjDifficulty.get(GAME) : undefined });
  };

  var TUTORIAL_STEPS = [
    { title: "The Thornwick Wood", text: "Lost animals and travellers follow lantern light. Lead them all to the cabin. Nothing is timed and nothing is lost. Skip any time and reopen this from the Tutorial button." },
    { selector: "#board", title: "Your flame", text: "It stands on one lantern. Press another lantern inside its reach and the flame moves there. Dotted lanterns are in reach; numbers work too." },
    { selector: "#legend-list", title: "Each walks their own way", text: "Who sees the light moves. This list says how, for everyone in this wood." },
    { selector: "#back-button", title: "Nothing is lost", text: "Step back, restore the wood, or ask whether everyone can still get home. All free." },
    { selector: "#hint-button", title: "Hints are free", text: "A nudge, then which lantern, then the whole route. Only when you press." },
    { selector: "#goals", title: "Your goals", text: "Three goals stay in view, in any order." },
    { selector: "#found-toggle-button", title: "Lost and Found", text: "Every wood you finish gets a card, a lit window and a stretch of the forest map. The Cast book keeps who you met." },
    { title: "You are ready", text: "Light your first lantern. It saves as you go." }
  ];
  A.TUTORIAL_STEPS = TUTORIAL_STEPS;
  A.initTutorial = function () {
    if (window.GameTutorial) window.GameTutorial.init(window.fogRescueTutorialSteps ? window.fogRescueTutorialSteps(TUTORIAL_STEPS) : TUTORIAL_STEPS, { gameId: GAME });
  };
  A.wireKit = function () {
    ["achievements", "changelog", "info-page"].forEach(function (name) { A.wirePanelToggle(name + "-toggle-button", name + "-panel"); });
    if (window.NoyvjSfx) $("sfx-slot").appendChild(window.NoyvjSfx.control());
    if (window.NoyvjDifficulty) {
      window.NoyvjDifficulty.mount("#difficulty-slot", { game: GAME, collapsible: true, descriptions: DIFF_TEXT });
      window.NoyvjDifficulty.onChange(function (d) { if (d.game === GAME) A.sendDifficulty(); });
    }
  };
  A.renderers.push(renderInfo, renderAchievements);
})();
