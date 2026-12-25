/* The Quiet Program, part 4: the standard kit pieces of the page: the About panel, What's New, achievements, the difficulty choice, the sound control
   and the tutorial steps. Glue only. */
(function () {
  "use strict";

  var A = window.QuietProgramApp;
  var $ = A.$, el = A.el, setText = A.setText;
  var GAME = "the-quiet-program";
  var liveDone = false;

  function fillList(list, lines) {
    list.textContent = "";
    lines.forEach(function (t) { list.appendChild(el("li", null, t)); });
  }
  function link(source) {
    var a = el("a", null, source.title);
    a.href = source.url; a.target = "_blank"; a.rel = "noopener noreferrer";
    return a;
  }
  function today() {
    var d = new Date();
    return d.getFullYear() + "-" + ("0" + (d.getMonth() + 1)).slice(-2) + "-" + ("0" + d.getDate()).slice(-2);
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
      src.appendChild(link(fact.source));
      src.appendChild(document.createTextNode(", " + fact.source.publisher + ". Read on " + fact.source.date_read + "."));
      li.appendChild(src);
      body.appendChild(li);
    });
  }

  // The live read: once, the first time About is opened. If Wikipedia cannot be reached the bundled notes stand, with their own date.
  function readLive() {
    if (liveDone || !A.view || !A.view.info) return;
    liveDone = true;
    var box = $("info-live");
    A.view.info.live.forEach(function (source) {
      var part = el("div", "info-live-part");
      part.appendChild(el("p", "note", "Reading " + source.title + " from Wikipedia..."));
      box.appendChild(part);
      fetch(source.api, { headers: { Accept: "application/json" } }).then(function (r) {
        if (!r.ok) throw new Error("status " + r.status);
        return r.json();
      }).then(function (data) {
        if (!data || !data.extract) throw new Error("no summary");
        part.textContent = "";
        var text = data.extract.length > 420 ? data.extract.slice(0, 420).replace(/\s+\S*$/, "") + "..." : data.extract;
        part.appendChild(el("p", "info-live-text", text));
        var src = el("p", "info-page-source-note");
        src.appendChild(link(source));
        src.appendChild(document.createTextNode(", " + source.publisher + ", text under CC BY-SA. Read live on " + today() + "."));
        part.appendChild(src);
      }).catch(function () {
        part.textContent = "";
        part.appendChild(el("p", "note", source.title + " could not be read from Wikipedia just now, so the notes above stand. They were read on " +
          A.view.info.date_read + "."));
      });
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
    easy: "Before you send a beat, the page says exactly what Wick will do with it. A short-way mark allows two extra advice lines.",
    normal: "A line a habit of Wick's would lose is marked. A short-way mark needs the fewest advice lines.",
    hard: "No marks on your lines, and Can this still deliver? answers only yes or no. A short-way mark needs the fewest advice lines."
  };
  A.sendDifficulty = function () {
    return A.send({ action: window.NoyvjDifficulty ? "difficulty" : "open", level: window.NoyvjDifficulty ? window.NoyvjDifficulty.get(GAME) : undefined });
  };

  var TUTORIAL_STEPS = [
    { title: "A voice on the line", text: "Wick is an old program that carries post across the Harrow Net. It forgets things. You give it advice. Nothing is timed and nothing is lost. Skip any time and reopen this from the Tutorial button." },
    { selector: "#net", title: "Tonight's net", text: "Stations and lines. A circled letter under a station means a message wants to get there. Envelopes show where each message is now." },
    { selector: "#fault-list", title: "Wick's habits", text: "Whatever Wick will get wrong tonight is written here. It never changes and nothing is hidden." },
    { selector: "#advice", title: "Advice", text: "Press a line to add it to this beat. Each moves one message one step. Wick can only hold so many a beat." },
    { selector: "#send-button", title: "Send the beat", text: "Wick carries it out. An empty beat simply passes." },
    { selector: "#back-button", title: "Nothing is lost", text: "Take a beat back, restore the Evening, or ask whether everything can still arrive. All free." },
    { selector: "#hint-button", title: "Suggestions are free", text: "A nudge, then this beat's lines, then the whole plan. Only when you press." },
    { selector: "#goals", title: "Your goals", text: "Three goals stay in view, in any order. The Net map and Fragments fill as you deliver." },
    { title: "You are ready", text: "Give Wick its first line. It saves as you go." }
  ];
  A.TUTORIAL_STEPS = TUTORIAL_STEPS;
  A.initTutorial = function () {
    if (window.GameTutorial) window.GameTutorial.init(window.quietProgramTutorialSteps ? window.quietProgramTutorialSteps(TUTORIAL_STEPS) : TUTORIAL_STEPS, { gameId: GAME });
  };
  A.wireKit = function () {
    ["achievements", "changelog", "info-page"].forEach(function (name) { A.wirePanelToggle(name + "-toggle-button", name + "-panel"); });
    $("info-page-toggle-button").addEventListener("click", readLive);
    if (window.NoyvjSfx) $("sfx-slot").appendChild(window.NoyvjSfx.control());
    if (window.NoyvjDifficulty) {
      window.NoyvjDifficulty.mount("#difficulty-slot", { game: GAME, collapsible: true, descriptions: DIFF_TEXT });
      window.NoyvjDifficulty.onChange(function (d) { if (d.game === GAME) A.sendDifficulty(); });
    }
  };
  A.renderers.push(renderInfo, renderAchievements);
})();
