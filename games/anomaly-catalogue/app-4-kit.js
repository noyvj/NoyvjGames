/* Anomaly Catalogue, part 4: the standard kit pieces of the page: the About panel (with its live Wikipedia read), What's New, achievements, the sound control
   and the tutorial steps. Glue only. */
(function () {
  "use strict";

  var A = window.AnomalyCatalogueApp;
  var $ = A.$, el = A.el, setText = A.setText;

  function fillList(list, lines) {
    list.textContent = "";
    lines.forEach(function (t) { list.appendChild(el("li", null, t)); });
  }

  function today() {
    var d = new Date();
    return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
  }

  // The bundled note stays on screen; a successful live read adds Wikipedia's own current summary under it.
  function readLive(button, out, fact) {
    button.disabled = true;
    setText(out, "Reading Wikipedia...");
    fetch(fact.api, { headers: { Accept: "application/json" } }).then(function (r) {
      if (!r.ok) throw new Error("status " + r.status);
      return r.json();
    }).then(function (data) {
      if (!data || !data.extract) throw new Error("no extract");
      setText(out, "Wikipedia today (" + today() + "): " + data.extract);
    }).catch(function () {
      button.disabled = false;
      setText(out, "Wikipedia could not be read just now, so the note above stands. It was read on " + fact.source.date_read + ".");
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
      src.appendChild(document.createTextNode(", " + fact.source.publisher + ". Read on " + fact.source.date_read + "."));
      li.appendChild(src);
      var button = el("button", "live-button", "Read from Wikipedia now");
      button.type = "button";
      var out = el("p", "note live-text");
      out.setAttribute("role", "status");
      button.addEventListener("click", function () { readLive(button, out, fact); });
      li.appendChild(button);
      li.appendChild(out);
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
    { title: "Night survey", text: "Station Ninefold is empty, and slightly wrong. Compare each room with the last survey and file what changed. Nothing is timed and nothing can be lost. Skip any time and reopen this from the Tutorial button." },
    { selector: "#frames", title: "The room", text: "Now is what is there tonight. Tap anything that differs." },
    { selector: ".view-row", title: "Compare and look closer", text: "Flip to the Last Survey as often as you like, show both side by side, or magnify a spot." },
    { selector: "#list-view", title: "In words", text: "The list view names every object in both frames. It works with a screen reader." },
    { selector: "#hint-button", title: "Hints are free", text: "A nudge, then the kind, then the answer circled. Only when you press." },
    { selector: "#station-panel", title: "Twenty-four rooms", text: "Six floors. A floor opens when three rooms below it are surveyed." },
    { selector: "#goals", title: "Your goals", text: "Three goals stay in view, in any order." },
    { selector: "#catalogue-toggle-button", title: "Field Catalogue", text: "Every anomaly you file gets its own page." },
    { title: "You are ready", text: "Start at the Front Desk. It saves as you go." }
  ];
  A.TUTORIAL_STEPS = TUTORIAL_STEPS;
  A.initTutorial = function () {
    if (window.GameTutorial) window.GameTutorial.init(window.anomalyCatalogueTutorialSteps ? window.anomalyCatalogueTutorialSteps(TUTORIAL_STEPS) : TUTORIAL_STEPS, { gameId: "anomaly-catalogue" });
  };
  A.wireKit = function () {
    ["achievements", "changelog", "info-page"].forEach(function (name) { A.wirePanelToggle(name + "-toggle-button", name + "-panel"); });
    if (window.NoyvjSfx) $("sfx-slot").appendChild(window.NoyvjSfx.control());
  };
  A.renderers.push(renderInfo, renderAchievements);
})();
