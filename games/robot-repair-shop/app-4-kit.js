/* Robot Repair Shop, part 4: the standard kit pieces of the page: the About panel, What's New, the difficulty picker and the tutorial steps.
   Glue only. */
(function () {
  "use strict";

  var A = window.RobotRepairApp;
  var $ = A.$, el = A.el, setText = A.setText;
  var DIFF_GAME = "robot-repair-shop";
  var DIFF_TEXT = {
    easy: "The first hint press opens the nudge and the hint together, and Wire it for me needs no question first.",
    normal: "The game as designed: a nudge, then a hint, then the whole wiring.",
    hard: "No answer step: the nudge and the hint are all the help there is. Robots, gifts and tags are the same on all three; nothing is locked."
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
    var list = $("info-page-sources");
    if (list.dataset.built === "1") return;
    list.dataset.built = "1";
    fillList($("how-list"), info.how);
    fillList($("pledge-list"), info.pledge);
    list.textContent = "";
    info.facts.forEach(function (f) {
      var li = el("li", "info-page-source");
      li.appendChild(el("strong", null, f.heading));
      li.appendChild(el("p", "info-page-framing", f.fact));
      li.appendChild(el("p", "info-page-framing", f.tie_in));
      var note = el("p", "info-page-source-note", "Source: ");
      var a = el("a", null, f.source.title);
      a.href = f.source.url;
      a.rel = "noopener";
      a.target = "_blank";
      note.appendChild(a);
      note.appendChild(document.createTextNode(" (" + f.source.publisher + "), read " + info.date_read + "."));
      li.appendChild(note);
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
    { title: "Welcome to Sparrow Row", text: "Quirky robots roll in with their wires crossed. Your job is to put them right. Nothing is timed and nothing is lost. Skip any time and reopen this from the Tutorial button." },
    { selector: "#figure-holder", title: "The robot", text: "This is whoever is on the bench. When you press a command, the part that moves wiggles, is outlined, and is named underneath." },
    { selector: "#probe-buttons", title: "Probes are free", text: "Press a command to see what it does now. Probing tells you where each port leads. Press as often as you like." },
    { selector: "#wanted-heading", title: "The Wanted card", text: "This lists what each command should make the robot do." },
    { selector: "#bays-holder", title: "The patch bay", text: "Every command has one cable into one port. Click or drag a cable and then a port, press the port's number, or use the lists below. The other cable takes the old port." },
    { selector: "#test-button", title: "The Test Rig", text: "When you think every command is right, run it. It says Right or Wrong for each. A wrong run costs nothing but the few-probes tag." },
    { selector: "#hint-button", title: "Hints are free", text: "A nudge says what to press, a hint names one right cable, and the answer draws them all. They only come when you press." },
    { selector: "#goals", title: "Your goals", text: "Three goals stay in view, in any order. Every repair counts toward something on the screen." },
    { selector: "#friends-toggle-button", title: "Friends", text: "Each mended robot comes back after your next repair and waits at the door with a gift. Some gifts are tools." },
    { title: "You are ready", text: "Take your time. The shop is saved as you go." }
  ];
  A.TUTORIAL_STEPS = TUTORIAL_STEPS;
  A.initTutorial = function () {
    if (window.GameTutorial) window.GameTutorial.init(window.robotRepairTutorialSteps ? window.robotRepairTutorialSteps(TUTORIAL_STEPS) : TUTORIAL_STEPS, { gameId: "robot-repair-shop" });
  };
  A.wireKit = function () {
    ["achievements", "changelog", "info-page"].forEach(function (name) { A.wirePanelToggle(name + "-toggle-button", name + "-panel"); });
    A.wireDifficulty();
  };
  A.renderers.push(renderInfo, renderAchievements);
})();
