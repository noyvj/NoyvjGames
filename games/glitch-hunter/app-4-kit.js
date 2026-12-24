/* Glitch Hunter, part 4: the standard kit pieces of the page: the About panel (with the live source check), What's New, achievements, the sound
   control and the tutorial steps. Glue only. */
(function () {
  "use strict";

  var A = window.GlitchHunterApp;
  var $ = A.$, el = A.el, setText = A.setText;

  function fillList(list, lines) {
    list.textContent = "";
    lines.forEach(function (t) { list.appendChild(el("li", null, t)); });
  }

  /* Reads the named article again and says whether it still holds the phrase the card was written from. */
  function checkSource(fact, line, button) {
    button.disabled = true;
    line.textContent = "Reading the article...";
    fetch(fact.api).then(function (r) { if (!r.ok) throw new Error(); return r.json(); }).then(function (data) {
      var pages = data.query.pages, text = pages[Object.keys(pages)[0]].extract || "";
      var today = new Date().toISOString().slice(0, 10);
      line.textContent = text.toLowerCase().indexOf(fact.check.toLowerCase()) !== -1
        ? "Read just now, " + today + ": the article still speaks of “" + fact.check + "”."
        : "Read just now, " + today + ": the wording has changed, so check the article itself.";
      button.disabled = false;
    }).catch(function () {
      line.textContent = "Could not reach the article. The text above was read on " + fact.source.date_read + ".";
      button.disabled = false;
    });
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
      src.appendChild(document.createTextNode(", " + fact.source.publisher + " (CC BY-SA). Read on " + fact.source.date_read + "."));
      li.appendChild(src);
      var button = el("button", "source-check", "Check the source now");
      button.type = "button";
      var line = el("p", "info-page-source-note source-line");
      line.setAttribute("role", "status");
      button.addEventListener("click", function () { checkSource(fact, line, button); });
      li.appendChild(button);
      li.appendChild(line);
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

  var TUTORIAL_STEPS = [
    { title: "Night shift", text: "You are testing a dead company's build. Every room posts its rules, and your job is to make one of them untrue. Nothing is timed. Skip any time and reopen this from the Tutorial button." },
    { selector: "#board", title: "The room", text: "Move with the arrows, W A S D, the pad, or by tapping the square beside you." },
    { selector: "#rule-card", title: "The rule card", text: "These are the things that should be impossible. One of them usually is not." },
    { selector: "#reset-button", title: "Reset is free", text: "Put the room back whenever you like. Nothing you have logged is lost." },
    { selector: "#log-toggle-button", title: "Glitch Log", text: "56 pages. A blank one names the rule; a filled one replays your moves." },
    { selector: "#hint-button", title: "Hints are free", text: "A nudge, then two squares, then the whole answer. Only when you press." },
    { selector: "#goals", title: "Your goals", text: "Three goals stay in view, in any order." },
    { title: "Clock in", text: "Start with Room 1, or any other. It saves as you go." }
  ];
  A.TUTORIAL_STEPS = TUTORIAL_STEPS;
  A.initTutorial = function () {
    if (window.GameTutorial) window.GameTutorial.init(window.glitchHunterTutorialSteps ? window.glitchHunterTutorialSteps(TUTORIAL_STEPS) : TUTORIAL_STEPS, { gameId: "glitch-hunter" });
  };
  A.wireKit = function () {
    ["achievements", "changelog", "info-page"].forEach(function (name) { A.wirePanelToggle(name + "-toggle-button", name + "-panel"); });
    if (window.NoyvjSfx) $("sfx-slot").appendChild(window.NoyvjSfx.control());
  };
  A.renderers.push(renderInfo, renderAchievements);
})();
