/* Zero-G Shift, part 4 of 5: the standard kit pieces of the page: the About panel, What's New, achievements, the difficulty picker and the tutorial steps. Glue only. */
(function () {
  "use strict";

  var A = window.ZeroGShiftApp;
  var $ = A.$, el = A.el, setText = A.setText;
  var DIFF_GAME = "zero-g-shift";
  var DIFF_TEXT = {
    easy: "The first hint press opens the nudge and the hint together, and Play it needs no question first.",
    normal: "The game as designed: a nudge, then a hint, then the whole answer, and Play it asks first.",
    hard: "No answer step: the nudge and the hint are all the help there is. Bays, medals and records are the same on all three; nothing is locked."
  };

  function fillList(list, lines) {
    list.textContent = "";
    lines.forEach(function (t) { list.appendChild(el("li", null, t)); });
  }

  function renderInfo() {
    var info = A.view.info;
    if (!info) return;
    setText($("info-page-framing"), info.framing);
    setText($("how-heading"), info.how_heading);
    setText($("pledge-heading"), info.pledge_heading);
    if ($("info-page-sources").dataset.built === "1") return;
    $("info-page-sources").dataset.built = "1";
    fillList($("how-list"), info.how);
    fillList($("pledge-list"), info.pledge);
    var list = $("info-page-sources");
    list.textContent = "";
    info.inspiration.forEach(function (item) {
      var li = el("li", "info-page-source");
      li.appendChild(el("strong", null, item.title));
      li.appendChild(el("p", "info-page-framing", item.note));
      if (item.by) li.appendChild(el("p", "info-page-source-note", "By " + item.by + ". Named as inspiration only."));
      list.appendChild(li);
    });
  }

  function renderAchievements() {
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
      earnedNow.filter(function (id) { return A.knownEarned.indexOf(id) === -1; }).forEach(function (id) {
        var a = v.achievements.filter(function (x) { return x.id === id; })[0];
        A.showToast("Achievement unlocked: " + a.label + ".");
        A.announce("Achievement unlocked: " + a.label + ".");
      });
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

  // ---- difficulty (shared/difficulty.js): the page keeps the choice, the engine applies it and is never told to save it ----
  A.sendDifficulty = function () {
    if (!A.engine) return null;
    if (!window.NoyvjDifficulty) return A.send({ action: "open" });
    return A.send({ action: "difficulty", level: window.NoyvjDifficulty.get(DIFF_GAME) });
  };
  A.wireDifficulty = function () {
    if (!window.NoyvjDifficulty) return;
    window.NoyvjDifficulty.mount("#difficulty-slot", { game: DIFF_GAME, collapsible: true, descriptions: DIFF_TEXT });
    window.NoyvjDifficulty.onChange(function (d) { if (d.game === DIFF_GAME) A.sendDifficulty(); });
  };

  var TUTORIAL_STEPS = [
    { title: "Welcome aboard the Marrow", text: "You are a loader in a bay with no gravity. Every thrust sends you or a crate gliding until something stops it. Dock every crate. Nothing is timed and nothing is lost. Skip any time and reopen this from the Tutorial button." },
    { selector: "#bay-holder", title: "The bay", text: "You are the round suit. A crate has a shape and a letter, and its pad is a dashed outline of the same shape and letter. Slide into a loose crate and you stop while it glides on. A pad catches a crate of its own kind." },
    { selector: ".thrust-pad", title: "Thrusting", text: "Swipe on the bay, press the arrow keys or W, A, S and D, or use these four buttons. Every thrust goes until something blocks the way." },
    { selector: "#back-button", title: "Step back and Restart", text: "Both are free and unlimited. Step back undoes one move; Restart puts the bay back at its start, and Step back straight after it brings your attempt back." },
    { selector: "#check-button", title: "Can I still win?", text: "Some thrusts make a bay impossible to clear. This tells you whether the bay can still be cleared and, if not, which move broke it. It never changes anything." },
    { selector: "#hint-button", title: "Hints are free", text: "A nudge says which crate to look at, a hint draws an arrow for the first thrust, and the answer draws the whole way. They only come when you press, and the bay still counts." },
    { selector: "#goals", title: "Your goals", text: "Three goals stay in view, in any order. Moves you make and bays you deliver all count toward something on the screen." },
    { selector: "#bays-toggle-button", title: "The Cargo Manifest", text: "Every deck and every bay is open from the start. The manifest shows the ship as a cutaway: a tick for a delivered bay and a gold ring for par." },
    { selector: "#difficulty-panel", title: "Easy, Normal or Hard", text: "Normal is the game as designed. Easy and Hard only change how much help the hint ladder gives. Nothing is locked by any choice." },
    { title: "You are ready", text: "Take your time. Your bays are saved as you go." }
  ];
  A.TUTORIAL_STEPS = TUTORIAL_STEPS;
  A.initTutorial = function () {
    if (window.GameTutorial) window.GameTutorial.init(window.zeroGShiftTutorialSteps ? window.zeroGShiftTutorialSteps(TUTORIAL_STEPS) : TUTORIAL_STEPS, { gameId: "zero-g-shift" });
  };
  A.wireKit = function () {
    ["achievements", "changelog", "info-page"].forEach(function (name) { A.wirePanelToggle(name + "-toggle-button", name + "-panel"); });
    A.wireDifficulty();
  };
  A.renderers.push(renderInfo, renderAchievements);
})();
