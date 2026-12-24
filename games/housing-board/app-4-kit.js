/* Housing Board, part 4: the standard kit pieces of the page: the About panel (with its live Wikipedia and Eurostat reads), the chapter facts, What's New,
   achievements, the sound control and the tutorial steps. Glue only. */
(function () {
  "use strict";

  var A = window.HousingBoardApp;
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
    setText($("how-heading"), info.how_heading);
    setText($("facts-heading"), info.facts_heading);
    setText($("pledge-heading"), info.pledge_heading);
    setText($("made-up"), info.made_up);
    setText($("voices-about-heading"), info.voices_heading);
    fillList($("voices-about"), info.voices);
    fillList($("how-list"), info.how);
    fillList($("pledge-list"), info.pledge);
    info.facts.forEach(function (chapter, i) {
      chapter.forEach(function (fact) {
        var li = el("li", "info-page-source");
        li.appendChild(el("strong", null, A.view.chapters[i].name));
        li.appendChild(el("p", "info-page-framing", fact.fact));
        var src = el("p", "info-page-source-note");
        src.appendChild(link(fact.source));
        src.appendChild(document.createTextNode(", " + fact.source.publisher + ". Read on " + fact.source.date_read + "."));
        li.appendChild(src);
        body.appendChild(li);
      });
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
    { title: "The clerk's desk", text: "You are the clerk of Linden Reach. Homes come free and households wait. Nothing is timed and nothing is lost. Skip any time and reopen this from the Tutorial button." },
    { selector: "#homes-list", title: "Homes free", text: "Each card says its bedrooms, whether there are stairs, what it is near and its rent band. The letters are keys." },
    { selector: "#households-list", title: "The list", text: "Choose a household, then a home, or drag one onto the other. Numbers are keys. You can take anyone out again." },
    { selector: "#voices-list", title: "The board", text: "Five voices say Pleased, Mixed or Concerned, in words, with a reason and the rule that decided it." },
    { selector: "#stamp-line", title: "Stamps", text: "Settlement: no one Concerned. Good Fit: three Pleased. Common Ground: all five Pleased." },
    { selector: "#hint-button", title: "Suggestions are free", text: "A nudge, then one placement, then a whole plan. Only when you press." },
    { selector: "#difficulty-slot", title: "Difficulty", text: "Normal is the game as designed. Easy and Hard only change how the suggestions open." },
    { title: "You are ready", text: "Choose someone and give them a home. It saves as you go." }
  ];
  A.TUTORIAL_STEPS = TUTORIAL_STEPS;
  A.initTutorial = function () {
    if (window.GameTutorial) window.GameTutorial.init(window.housingBoardTutorialSteps ? window.housingBoardTutorialSteps(TUTORIAL_STEPS) : TUTORIAL_STEPS, { gameId: "housing-board" });
  };
  // ---- chapter facts: the bundled sentences, with any Eurostat figure read again when the box is opened ----
  var liveFacts = {};      // api address -> the sentence with the newest figure
  function factText(fact) { return (fact.live && liveFacts[fact.live.api]) || fact.fact; }
  function readFact(fact, done) {
    var spec = fact.live;
    if (!spec || liveFacts[spec.api]) return;
    fetch(spec.api).then(function (r) { if (!r.ok) throw new Error("status " + r.status); return r.json(); }).then(function (data) {
      var value = data.value && data.value["0"];
      var year = data.dimension && data.dimension.time && Object.keys(data.dimension.time.category.index)[0];
      if (typeof value !== "number" || !/^\d{4}$/.test(year)) return;
      liveFacts[spec.api] = spec.template.replace("{year}", year).replace("{value}", String(value)) + " (Read live on " + today() + ".)";
      done();
    }).catch(function () { /* the bundled sentence, with its own date, stands */ });
  }
  function renderFacts() {
    var v = A.view, list = $("chapter-facts");
    var facts = v.info.facts[v.round.chapter];
    if ($("facts-box").open) facts.forEach(function (f) { readFact(f, renderFacts); });
    if (!A.changed(list, v.round.chapter + facts.map(factText).join())) return;
    facts.forEach(function (fact) {
      var li = el("li");
      li.appendChild(el("p", "fact", factText(fact)));
      var src = el("p", "info-page-source-note");
      src.appendChild(link(fact.source));
      src.appendChild(document.createTextNode(", " + fact.source.publisher + ". Read on " + fact.source.date_read + "."));
      li.appendChild(src);
      list.appendChild(li);
    });
  }

  A.wireKit = function () {
    ["achievements", "changelog", "info-page"].forEach(function (name) { A.wirePanelToggle(name + "-toggle-button", name + "-panel"); });
    $("info-page-toggle-button").addEventListener("click", function () { if (!$("info-page-panel").hidden) readLive(); });
    $("facts-box").addEventListener("toggle", function () { if (A.view) renderFacts(); });
    if (window.NoyvjSfx) $("sfx-slot").appendChild(window.NoyvjSfx.control());
  };
  A.renderers.push(renderInfo, renderFacts, renderAchievements);
})();
