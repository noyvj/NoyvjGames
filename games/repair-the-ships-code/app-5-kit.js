/* Repair the Ship's Code, part 5: the standard kit pieces of the page: the About panel (with its live Wikipedia read), the Afterward card, What's New,
   achievements, the sound control and the tutorial steps. Glue only. */
(function () {
  "use strict";

  var A = window.ShipCodeApp;
  var $ = A.$, el = A.el, setText = A.setText;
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
  function sourceLine(node, source) {
    node.textContent = "";
    node.appendChild(link(source));
    node.appendChild(document.createTextNode(", " + source.publisher + ". Read on " + source.date_read + "."));
  }
  function today() {
    var d = new Date();
    return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
  }
  function firstSentences(text, limit) {
    var parts = text.split(/(?<=\.)\s+/), out = "";
    for (var i = 0; i < parts.length && (out + parts[i]).length <= limit; i++) out += (out ? " " : "") + parts[i];
    return out || text.slice(0, limit);
  }

  function renderAfterward() {
    var card = A.view.level.afterward;
    $("afterward-box").hidden = !card;
    if (!card) return;
    setText($("afterward-heading"), "Afterward: " + card.heading);
    setText($("afterward-text"), card.fact + " " + card.tie_in);
    sourceLine($("afterward-source"), card.source);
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
      sourceLine(src, fact.source);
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
        part.appendChild(el("p", "info-live-text", firstSentences(data.extract, 420)));
        var src = el("p", "info-page-source-note");
        src.appendChild(link(source));
        src.appendChild(document.createTextNode(", " + source.publisher + ", text under CC BY-SA. Read live on " + today() + "."));
        part.appendChild(src);
      }).catch(function () {
        part.textContent = "";
        part.appendChild(el("p", "note", source.title + " could not be read from Wikipedia just now, so the notes above stand. They were read on " + A.view.info.date_read + "."));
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
        var words = (fresh.length === 1 ? "Achievement unlocked: " : "Achievements unlocked: ") + fresh.map(function (a) { return a.label; }).join(", ") + ".";
        A.showToast(words);
        setTimeout(function () { A.announce(words + " " + (A.view.message || "")); }, 80);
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
    { title: "The Wren needs you", text: "The ship is limping home on broken code. Each system is one short function with something wrong in it. Nothing is timed and nothing is lost. Skip any time and reopen this from the Tutorial button." },
    { selector: "#ship-map", title: "Thirty-six systems", text: "Six chapters of six. Press any one to open it. A repaired system lights up with a tick." },
    { selector: "#level-system", title: "What it should do", text: "Read this first. It is the whole rule the function has to follow." },
    { selector: "#test-list", title: "The tests", text: "Each says what is asked and what should come back. Open one to see the details, and any error in plain words." },
    { selector: ".mode-row", title: "Type or tap", text: "Type the fix, or switch to Tap words and swap one word at a time. Small screens start in Tap words." },
    { selector: "#run-button", title: "Run is free", text: "Run as often as you like. Reset code brings the broken version back. An endless loop is stopped safely." },
    { selector: "#hint-button", title: "Hints are free", text: "A nudge names the line, a hint names the kind of bug, and the answer shows the change. Only when you press." },
    { selector: "#goals", title: "Your goals", text: "Three goals stay in view, in any order." },
    { title: "You are ready", text: "Start with the Fuel gauge, or anywhere you like. Your repairs are saved as you go." }
  ];
  A.TUTORIAL_STEPS = TUTORIAL_STEPS;
  A.initTutorial = function () {
    if (window.GameTutorial) window.GameTutorial.init(window.shipCodeTutorialSteps ? window.shipCodeTutorialSteps(TUTORIAL_STEPS) : TUTORIAL_STEPS, { gameId: "repair-the-ships-code" });
  };
  A.wireKit = function () {
    ["achievements", "changelog", "info-page"].forEach(function (name) { A.wirePanelToggle(name + "-toggle-button", name + "-panel"); });
    $("info-page-toggle-button").addEventListener("click", function () { if (!$("info-page-panel").hidden) readLive(); });
    if (window.NoyvjSfx) $("sfx-slot").appendChild(window.NoyvjSfx.control());
  };
  A.renderers.push(renderAfterward, renderInfo, renderAchievements);
})();
