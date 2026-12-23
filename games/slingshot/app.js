/* Slingshot, part 4 of 4 (loads last): render(), wire() and boot(). Glue only; every rule is in the engine. */
(function () {
  "use strict";

  var A = window.SlingshotApp;
  var $ = A.$,
      ENGINE_MODULES = A.ENGINE_MODULES,
      STORE_KEY = A.STORE_KEY,
      BACKUP_KEY = A.BACKUP_KEY,
      PANELS = A.PANELS,
      lsGet = A.lsGet,
      lsSet = A.lsSet,
      showToast = A.showToast,
      setPanel = A.setPanel,
      wirePanelToggle = A.wirePanelToggle,
      renderStats = A.renderStats,
      send = A.send,
      neighbourMission = A.neighbourMission,
      askThen = A.askThen,
      renderMission = A.renderMission,
      drawChart = A.drawChart,
      renderScrub = A.renderScrub,
      setScrubIdx = A.setScrubIdx,
      countScrub = A.countScrub,
      stopPlay = A.stopPlay,
      playFlight = A.playFlight,
      renderCloseups = A.renderCloseups,
      renderPlan = A.renderPlan,
      renderResults = A.renderResults,
      addBurn = A.addBurn,
      flyPlan = A.flyPlan,
      onChartKey = A.onChartKey,
      renderChapters = A.renderChapters,
      renderAtlas = A.renderAtlas,
      renderCards = A.renderCards,
      renderInfo = A.renderInfo,
      loadChangelog = A.loadChangelog,
      renderHints = A.renderHints,
      pressHint = A.pressHint,
      sendDifficulty = A.sendDifficulty,
      wireDifficulty = A.wireDifficulty,
      wireGoals = A.wireGoals,
      loadLiveNumbers = A.loadLiveNumbers,
      renderAchievements = A.renderAchievements;

  // ---- the tutorial (shared/tutorial.js; offered from the opening screen, restartable from the toolbar) ---------------
  var TUTORIAL_STEPS = [
    { title: "Welcome to Kestrel Desk", text: "You plan the burns; a probe called Wren flies them exactly as planned. Each mission names a goal and a fuel budget. Nothing is timed, nothing can go wrong, and you can skip this tour at any time." },
    { selector: "#chart", title: "The chart", text: "The whole flight is drawn as soon as the plan changes: the glowing line is the path, a numbered diamond is a burn, a dashed ring marks the goal. Drag the time slider to see where everything is at any moment." },
    { selector: "#plan-panel", title: "Burns", text: "A burn is three numbers: when, which way and how hard. The way is measured from Wren's own travel: 0 is straight ahead, 180 is backwards. Press Add a burn, or Burn here on the chart." },
    { selector: "#fly-button", title: "Fly this plan", text: "Fly makes the flight count. A miss is only a report in words: the plan stays on screen, the fuel is not lost, and you change it and fly again." },
    { selector: "#hint-box", title: "Stuck? Ask", text: "The suggestion button never opens by itself. A nudge says whose pull matters and about when, a hint shows the first burn as a ghost on the chart, and the last rung shows the whole plan. Every mission can be finished without guessing." },
    { selector: "#missions-toggle-button", title: "Missions", text: "Thirty-six missions in five chapters, from the Moon out to Jupiter's moons and Neptune's. Every mission is open from the start, in any order; the chapters are only a suggested order." },
    { selector: "#atlas-toggle-button", title: "The Moon Atlas", text: "Every place you reach is marked here with the fuel you used, and gets a card of real numbers with their sources and dates." },
    { selector: "#settings-toggle-button", title: "Settings and difficulty", text: "Text size, reduced motion, effects, high contrast and the light theme are in Settings. Difficulty (Easy, Normal, Hard) changes only how the suggestions open." },
    { title: "That is all", text: "Press ? at any time for the keyboard help. The Tutorial button in the toolbar brings this tour back." }
  ];

  // ---- render --------------------------------------------------------------------------------------------------
  function render() {
    var m = A.view.mission;
    if (m.id !== A.missionShown) {
      A.missionShown = m.id;
      A.planSig = "";
      A.scrubTime = Infinity;
      A.chaptersSig = "";
      A.atlasSig = "";
    }
    renderStats();
    renderMission();
    renderScrub();
    drawChart();
    renderCloseups();
    renderPlan();
    renderResults();
    renderChapters();
    renderAtlas();
    renderCards();
    renderInfo();
    renderHints();
    renderAchievements();
    if (A.goalsPanel) A.goalsPanel.refresh();
  }

  function wire() {
    $("toast").addEventListener("click", function () { showToast(""); });
    $("chart").addEventListener("keydown", onChartKey);
    var slider = $("scrub");
    slider.addEventListener("input", function () { stopPlay(); setScrubIdx(Number(slider.value), false); });
    slider.addEventListener("change", function () { countScrub(); });
    $("scrub-start-button").addEventListener("click", function () { stopPlay(); setScrubIdx(0, true); });
    $("scrub-back-button").addEventListener("click", function () { stopPlay(); setScrubIdx(A.scrubIdx - 1, true); });
    $("scrub-forward-button").addEventListener("click", function () { stopPlay(); setScrubIdx(A.scrubIdx + 1, true); });
    $("scrub-end-button").addEventListener("click", function () { stopPlay(); setScrubIdx(A.view.flight.path.x.length - 1, true); });
    $("scrub-play-button").addEventListener("click", function () { if (A.playTimer) stopPlay(); else playFlight(); });
    $("add-burn-button").addEventListener("click", function () { addBurn(false); });
    $("add-burn-here-button").addEventListener("click", function () { addBurn(true); });
    $("undo-button").addEventListener("click", function () { send({ action: "undo" }); });
    $("redo-button").addEventListener("click", function () { send({ action: "redo" }); });
    $("clear-button").addEventListener("click", function () { send({ action: "plan_clear" }); });
    $("fly-button").addEventListener("click", flyPlan);
    $("prev-mission-button").addEventListener("click", function () { neighbourMission(-1); });
    $("next-mission-button").addEventListener("click", function () { stopPlay(); A.scrubTime = Infinity; send({ action: "next" }); });
    $("done-next-button").addEventListener("click", function () { stopPlay(); A.scrubTime = Infinity; send({ action: "next" }); if ($("mission-panel").scrollIntoView) $("mission-panel").scrollIntoView({ block: "start" }); });
    $("done-atlas-button").addEventListener("click", function () {
      setPanel("atlas-panel", "atlas-toggle-button", true);
      if ($("atlas-panel").scrollIntoView) $("atlas-panel").scrollIntoView({ block: "start" });
    });
    wirePanelToggle("missions-toggle-button", "missions-panel");
    wirePanelToggle("atlas-toggle-button", "atlas-panel");
    wirePanelToggle("achievements-toggle-button", "achievements-panel");
    wirePanelToggle("changelog-toggle-button", "changelog-panel");
    wirePanelToggle("info-page-toggle-button", "info-page-panel");
    $("info-page-toggle-button").addEventListener("click", function () { if (!$("info-page-panel").hidden) loadLiveNumbers(); });
    $("hint-button").addEventListener("click", function () { pressHint(false); });
    $("hint-use-button").addEventListener("click", function () { send({ action: "hint_use" }); });
    $("hints-checkbox").addEventListener("change", function () { lsSet("slingshot:hints-hidden", $("hints-checkbox").checked ? "0" : "1"); if (A.view) renderHints(); });
    wireDifficulty();
    wireGoals();
    var labels = $("labels-checkbox");
    labels.checked = lsGet("slingshot:labels") !== "0";
    document.documentElement.setAttribute("data-labels", labels.checked ? "on" : "off");
    labels.addEventListener("change", function () {
      lsSet("slingshot:labels", labels.checked ? "1" : "0");
      document.documentElement.setAttribute("data-labels", labels.checked ? "on" : "off");
    });
    $("reset-button").addEventListener("click", function () {
      askThen("slingshot-reset", "Start over? Every mission will be cleared, with every plan and count.", "Clear it all", function () { A.chaptersSig = ""; A.atlasSig = ""; A.cardsSig = ""; A.scrubTime = Infinity; send({ action: "reset" }); });
    });
    // The save widget loads a save straight into the engine; this redraws afterwards.
    window.slingshotRefresh = function () { if (A.engine) { A.knownEarned = null; A.missionShown = null; A.chaptersSig = ""; A.atlasSig = ""; A.cardsSig = ""; A.scrubTime = Infinity; send({ action: "open" }); } };
    document.addEventListener("keydown", function (e) {
      // undo and redo work anywhere except while typing in a field (a field keeps its own undo)
      var tag = e.target && e.target.tagName;
      if ((e.ctrlKey || e.metaKey) && !e.altKey && tag !== "INPUT" && tag !== "SELECT" && tag !== "TEXTAREA" && e.target !== $("chart") && A.view) {
        if (e.key === "z" || e.key === "Z") { e.preventDefault(); send({ action: e.shiftKey ? "redo" : "undo" }); return; }
        if (e.key === "y" || e.key === "Y") { e.preventDefault(); send({ action: "redo" }); return; }
      }
      if (e.altKey && !e.ctrlKey && !e.metaKey && (e.key === "h" || e.key === "H" || e.code === "KeyH") && A.view) { e.preventDefault(); pressHint(false); return; }
      if (e.key === "Escape") {
        PANELS.forEach(function (name) {
          var panel = $(name + "-panel");
          if (panel && !panel.hidden) setPanel(name + "-panel", name + "-toggle-button", false);
        });
      }
    });
  }

  async function boot() {
    var changelog = loadChangelog();
    var pyodide = await window.loadPyodide();
    for (var i = 0; i < ENGINE_MODULES.length; i++) {
      var source = await (await fetch(ENGINE_MODULES[i], { cache: "no-cache" })).text();
      pyodide.FS.writeFile(ENGINE_MODULES[i], source, { encoding: "utf8" });
    }
    await pyodide.runPythonAsync(await (await fetch("game.py", { cache: "no-cache" })).text());
    window.pyodide = pyodide;   // the shared save widget looks for it
    A.engine = { handle: pyodide.globals.get("handle"), getState: pyodide.globals.get("get_state"), loadState: pyodide.globals.get("load_state") };
    var saved = lsGet(STORE_KEY);
    if (saved && saved !== "{}") {
      lsSet(BACKUP_KEY, saved);      // kept until the next good save, so a load problem can never cost the player a game
      try { A.engine.loadState(pyodide.toPy(JSON.parse(saved))); } catch (e) { /* a bad save never blocks play */ }
    }
    $("engine-status").textContent = "";
    send({ action: "open" });
    sendDifficulty();
    await changelog;
    if (window.GameTutorial) window.GameTutorial.init(window.slingshotTutorialSteps ? window.slingshotTutorialSteps(TUTORIAL_STEPS) : TUTORIAL_STEPS, { gameId: "slingshot" });
  }

  // what the later parts use
  A.render = render;
  A.wire = wire;
  A.boot = boot;

  wire();
  boot().catch(function (err) {
    $("engine-status").textContent = "Kestrel Desk could not open (" + err + "). Reload to try again.";
  });
})();
