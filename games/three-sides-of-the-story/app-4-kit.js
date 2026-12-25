/* Three Sides of the Story, part 4: the standard kit pieces of the page: the About panel, What's New, achievements, the difficulty choice, the sound
   control and the tutorial steps. Glue only. */
(function () {
  "use strict";

  var A = window.ThreeSidesApp;
  var $ = A.$, el = A.el, setText = A.setText;
  var GAME = "three-sides-of-the-story";

  function fillList(list, lines) {
    list.textContent = "";
    lines.forEach(function (t) { list.appendChild(el("li", null, t)); });
  }

  function renderInfo() {
    var info = A.view.info, body = $("info-page-sources");
    if (!info || body.dataset.built === "1") return;
    body.dataset.built = "1";
    setText($("info-page-framing"), info.framing);
    fillList($("how-list"), info.how);
    fillList($("pledge-list"), info.pledge);
    info.sources.forEach(function (source) {
      var li = el("li", "info-page-source");
      var a = el("a", null, source.title);
      a.href = source.url; a.target = "_blank"; a.rel = "noopener noreferrer";
      li.appendChild(a);
      li.appendChild(document.createTextNode(", " + source.publisher + ". Read on " + source.date_read + "."));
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
    easy: "Each answer shows what it changes, and whether it makes things harder for someone else.",
    normal: "Answers show their changes after you choose. Closed answers say why.",
    hard: "The numbers stay hidden and closed answers are not shown. The story is the same."
  };
  A.sendDifficulty = function () {
    return A.send({ action: window.NoyvjDifficulty ? "difficulty" : "open", level: window.NoyvjDifficulty ? window.NoyvjDifficulty.get(GAME) : undefined });
  };

  var TUTORIAL_STEPS = [
    { title: "Calder Weir", text: "One dry week, lived three times. Nothing is timed and nothing is lost. Skip any time and reopen this from the Tutorial button." },
    { selector: "#thread-tabs", title: "Three people and a council", text: "Pick whose week you are in. Every thread is open from the start." },
    { selector: "#choices", title: "Answer", text: "Read, then choose. The number keys work too." },
    { selector: "#week-map", title: "The week map", text: "Three lanes of seven days. Press a day behind you to rewind to it." },
    { selector: "#gauge-box", title: "The reservoir", text: "It is shared: what one person did earlier in the week changes what the others are told." },
    { selector: "#back-button", title: "Rewind freely", text: "Change any answer. What you have collected stays." },
    { selector: "#compare-toggle-button", title: "Compare", text: "Ten moments happen to all three. Play a moment from two sides, then put them together." },
    { selector: "#hint-button", title: "Suggestions", text: "A nudge, then the day, then the answer. Only when you press." },
    { title: "You are ready", text: "Start with Ilse on the terraces, or anyone you like. It saves as you go." }
  ];
  A.initTutorial = function () {
    if (window.GameTutorial) window.GameTutorial.init(window.threeSidesTutorialSteps ? window.threeSidesTutorialSteps(TUTORIAL_STEPS) : TUTORIAL_STEPS, { gameId: GAME });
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
