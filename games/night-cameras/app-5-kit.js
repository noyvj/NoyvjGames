/* Night Cameras, part 5: the standard kit pieces of the page: the About panel, What's New, achievements, the difficulty choice, the sound control, the
   page settings the engine needs not know about and the tutorial steps. Glue only. */
(function () {
  "use strict";

  var A = window.NightCamerasApp;
  var $ = A.$, el = A.el, setText = A.setText;
  var GAME = "night-cameras";

  function fillList(list, lines) {
    list.textContent = "";
    lines.forEach(function (t) { list.appendChild(el("li", null, t)); });
  }

  function renderInfo() {
    var info = A.view.info, box = $("info-page-panel");
    if (!info || box.dataset.built === "1") return;
    box.dataset.built = "1";
    setText($("info-page-framing"), info.framing);
    setText($("how-heading"), info.how_heading);
    setText($("pledge-heading"), info.pledge_heading);
    fillList($("how-list"), info.how);
    fillList($("pledge-list"), info.pledge);
  }

  function renderAchievements() {
    var v = A.view;
    var list = $("achievements-list");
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
    var earnedNow = v.achievements.filter(function (a) { return a.earned; }).map(function (a) { return a.id; });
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

  // ---- page settings: each is a checkbox whose state lives on this device and only changes how things look ----
  function effect(id, key, attribute) {
    var box = $(id);
    var on = A.lsGet(key) !== "false";
    function apply() { document.documentElement.setAttribute(attribute, on ? "on" : "off"); }
    box.checked = on;
    apply();
    box.addEventListener("change", function () { on = box.checked; A.lsSet(key, String(on)); apply(); });
    return function () { on = true; box.checked = true; A.lsSet(key, "true"); apply(); };
  }

  // ---- difficulty (shared/difficulty.js): the page keeps the choice, the engine applies it and never saves it ----
  var DIFF_TEXT = {
    easy: "The case sheet says between which frames each thing changed, and cameras are labelled with what they show.",
    normal: "Cameras are labelled with what they show. Finding when it changed is part of the work.",
    hard: "No camera labels, no time span on the sheet, and a wrong answer only names the frame that goes against it."
  };
  A.sendDifficulty = function () {
    return A.send({ action: window.NoyvjDifficulty ? "difficulty" : "open", level: window.NoyvjDifficulty ? window.NoyvjDifficulty.get(GAME) : undefined });
  };

  var TUTORIAL_STEPS = [
    { title: "The night desk", text: "Something small happened at Hollis Cold Annex. Eight cameras saw parts of it. Nothing is timed and nothing is lost. Skip any time and reopen this from the Tutorial button." },
    { selector: "#case-panel", title: "The case sheet", text: "What changed, where people started, rooms they never enter and who could have done it." },
    { selector: "#camera-wall", title: "Cameras", text: "Press one to look through it. Some can see a thing but not who is beside it." },
    { selector: "#frame-row", title: "Twelve frames", text: "Step through the night. A walker goes at most one room per frame, so where someone was not is a clue too." },
    { selector: "#plan-holder", title: "The floor plan", text: "Which rooms join which, and which cameras film each room." },
    { selector: "#notes-scroll", title: "Your notes", text: "Mark who was where. The game never writes here." },
    { selector: "#answer-panel", title: "Who, and when", text: "Name them and the first frame the thing is changed. A wrong answer says which frame goes against it." },
    { selector: "#hint-button", title: "Suggestions are free", text: "A nudge, then which camera, then the answer. Only when you press." },
    { title: "You are ready", text: "Look through your first camera. It saves as you go." }
  ];
  A.TUTORIAL_STEPS = TUTORIAL_STEPS;
  A.initTutorial = function () {
    if (window.GameTutorial) window.GameTutorial.init(window.nightCamerasTutorialSteps ? window.nightCamerasTutorialSteps(TUTORIAL_STEPS) : TUTORIAL_STEPS, { gameId: GAME });
  };

  A.wireKit = function () {
    ["achievements", "changelog", "info-page"].forEach(function (name) { A.wirePanelToggle(name + "-toggle-button", name + "-panel"); });
    var resets = [effect("scanlines-checkbox", "night-cameras-scanlines", "data-scanlines"),
      effect("glow-checkbox", "night-cameras-glow", "data-glow"), effect("fade-checkbox", "night-cameras-fade", "data-fade")];
    var outline = $("outline-checkbox");
    outline.checked = A.outlineOn();
    outline.addEventListener("change", function () { A.setOutline(outline.checked); });
    $("display-reset-button").addEventListener("click", function () {
      resets.forEach(function (fn) { fn(); });
      outline.checked = true;
      A.setOutline(true);
    });
    if (window.NoyvjSfx) $("sfx-slot").appendChild(window.NoyvjSfx.control());
    if (window.NoyvjDifficulty) {
      window.NoyvjDifficulty.mount("#difficulty-slot", { game: GAME, collapsible: true, descriptions: DIFF_TEXT });
      window.NoyvjDifficulty.onChange(function (d) { if (d.game === GAME) A.sendDifficulty(); });
    }
  };
  A.renderers.push(renderInfo, renderAchievements);
})();
