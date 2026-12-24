/* Terminal Logs, part 4: the standard kit pieces of the page: the About panel (with its live Wikipedia read), What's New, achievements, the sound control
   and the tutorial steps. Glue only. */
(function () {
  "use strict";

  var A = window.TerminalLogsApp;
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
  function today() {
    var d = new Date();
    return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
  }
  function firstSentences(text, limit) {
    var parts = text.split(/(?<=\.)\s+/), out = "";
    for (var i = 0; i < parts.length && (out + parts[i]).length <= limit; i++) out += (out ? " " : "") + parts[i];
    return out || text.slice(0, limit);
  }

  function renderInfo() {
    var info = A.view.info, body = $("info-page-sources");
    if (!info || body.dataset.built === "1") return;
    body.dataset.built = "1";
    setText($("info-page-framing"), info.framing);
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
    { title: "ORRERY-7", text: "You have logged in to a survey ship's computer. Nothing is timed, nothing is lost and there is no luck. Skip any time and reopen this from the Tutorial button." },
    { selector: "#screen", title: "The terminal", text: "Everything the ship says appears here." },
    { selector: "#dir-row", title: "List a directory", text: "Nine directories. Press one to see its files." },
    { selector: "#file-row", title: "Read a file", text: "Press a file to open it. Codes and clues are written in them." },
    { selector: "#door-row", title: "Locked doors", text: "Once you have read a door's code, its button opens it." },
    { selector: "#command-input", title: "Typing is optional", text: "Every command has a button. You can type instead if you like." },
    { selector: "#hint-button", title: "Hints are free", text: "Where to look, what matters, then the exact command. Only when you press." },
    { selector: "#history-panel", title: "Rewind", text: "Go back to any step and choose again. What you have read is kept." },
    { selector: "#goals", title: "Your goals", text: "Three goals stay in view, in any order." },
    { title: "You are ready", text: "Start with the note in tmp. It saves as you go." }
  ];
  A.TUTORIAL_STEPS = TUTORIAL_STEPS;
  A.initTutorial = function () {
    if (window.GameTutorial) window.GameTutorial.init(window.terminalLogsTutorialSteps ? window.terminalLogsTutorialSteps(TUTORIAL_STEPS) : TUTORIAL_STEPS, { gameId: "terminal-logs" });
  };
  A.wireKit = function () {
    ["book", "index", "achievements", "changelog", "info-page"].forEach(function (name) { A.wirePanelToggle(name + "-toggle-button", name + "-panel"); });
    $("info-page-toggle-button").addEventListener("click", function () { if (!$("info-page-panel").hidden) readLive(); });
    if (window.NoyvjSfx) $("sfx-slot").appendChild(window.NoyvjSfx.control());
  };
  A.renderers.push(renderInfo, renderAchievements);
})();
