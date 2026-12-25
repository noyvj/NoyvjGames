/* AI Mistakes view, part 3: boots the Python engine, sends requests and wires the buttons and keys. */
(function () {
  "use strict";
  var ENGINE_MODULES = ["casekit.py", "models.py", "kinds.py", "rubric.py", "fix.py", "cases_c1.py", "cases_c2.py", "cases_c3.py", "cases_c4.py", "cases_c5.py", "cases_c6.py", "cases.py", "fieldguide.py", "achievements.py", "info.py", "progress.py", "render.py"];
  var STORE_KEY = "ai-mistakes:state";
  var BACKUP_KEY = "ai-mistakes:state-backup";
  var BEFORE_NEW_KEY = "ai-mistakes:state-before-new-game";
  var A = window.AIM;
  var $ = A.$;
  var engine = null;
  var view = null;
  var ladder = null;
  var attemptSerial = 0;
  var goalsPanel = null;
  var PANELS = ["cases", "guide", "achievements", "changelog", "settings", "info-page"];
  var HINTS_KEY = "ai-mistakes:hints";

  function lsGet(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function lsSet(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* convenience only */ } }
  function announce(text) {
    if (!text) return;
    if (window.NoyvjAnnounce) { window.NoyvjAnnounce.say(text); return; }
    var live = $("announce");
    live.textContent = "";
    setTimeout(function () { live.textContent = text; }, 40);
  }
  function showToast(text) {
    var t = $("toast");
    t.textContent = text;
    t.classList.toggle("on", Boolean(text));
  }

  function render() {
    A.renderCase(view);
    A.renderPanels(view);
    var fresh = A.renderAchievements(view);
    showToast(fresh);
    if (fresh) announce(fresh);
    if (ladder) ladder.refresh();
    if (goalsPanel) goalsPanel.refresh();
    A.setText($("status-line"), view.message || "");
  }

  function persist() {
    try {
      var proxy = engine.getState();
      var obj = proxy.toJs({ dict_converter: Object.fromEntries });
      if (proxy.destroy) proxy.destroy();
      lsSet(STORE_KEY, JSON.stringify(obj));
    } catch (e) { /* the save widget keeps the real copy */ }
  }

  function send(request) {
    if (!engine) return null;
    var reply;
    try { reply = JSON.parse(engine.handle(JSON.stringify(request))); } catch (err) { showToast("Something went wrong. Reload to try again."); return null; }
    if (reply.error) { showToast(reply.error); return null; }
    if (request.action === "retry" || (view && reply.case.id !== view.case.id)) {
      attemptSerial += 1;
      $("working-details").open = false;
      $("spare-details").open = false;
      $("train-details").open = true;
    }
    view = reply;
    render();
    var text = view.say || view.message;
    if (request.action === "pick" || request.action === "next" || request.action === "prev") {
      var c = view.case;
      text = c.chapter + ", case " + c.number + ", " + c.title + ". " + c.question + " Pip says " + c.answer.label + ", " + c.answer.conf + " percent.";
    } else if (view.case.result && (request.action === "verdict" || request.action === "kind")) {
      text = view.message + " " + view.case.result.why;
    }
    announce(text);
    // the pressed button is disabled once a case is solved, so the keyboard goes to the next step
    if (view.case.solved && (request.action === "verdict" || request.action === "kind")) {
      $("result-card").scrollIntoView({ block: "nearest" });
      $("result-next-button").focus({ preventScroll: true });
    }
    if (request.action !== "difficulty") persist();
    return view;
  }
  A.send = send;

  function goTo(action) {
    if (!send({ action: action })) return;
    $("case-panel").focus({ preventScroll: true });
    $("case-panel").scrollIntoView({ block: "start" });
  }

  function askThen(id, message, confirmLabel, go) {
    if (window.ConfirmDialog) window.ConfirmDialog.ask({ id: id, message: message, confirmLabel: confirmLabel, allowSkip: false, onConfirm: go });
    else go();
  }

  function loadChangelog() {
    return fetch("changelog.json").then(function (r) { return r.text(); }).then(function (text) {
      window.CHANGELOG_JSON = text;       // shared/whats-new-banner.js reads this to show a returning player only what is new
      var data = JSON.parse(text);
      var list = Array.isArray(data) ? data : (data && data.changelog) || [];
      A.renderChangelog(list.slice().sort(function (a, b) { return a.date < b.date ? 1 : a.date > b.date ? -1 : 0; }));
    }).catch(function () { A.renderChangelog([]); });
  }

  // The tutorial (shared/tutorial.js; offered from the opening screen, restartable from the toolbar).
  var TUTORIAL_STEPS = [
    { title: "Welcome to the lab", text: "Pip is a very small machine in a desk lamp. It has learned from a tiny pile of examples that you can read, and now it guesses. Your job is to check the guess. Nothing is timed, nothing can fail and nothing is lost. You can skip this tour at any time." },
    { selector: "#pip-label", title: "Pip's guess", text: "This is Pip's answer to the new one, with how sure it says it is. The three lights on the lamp show the same thing, and so do the words." },
    { selector: "#train-list", title: "What Pip learned from", text: "These are all the examples Pip has ever seen. Each has its details and the answer it was filed under. Remove or relabel one to see Pip answer again: that is the Fix step, it is free and it never changes your mark." },
    { selector: "#working-details", title: "Pip's working", text: "Open this to see exactly how Pip reached its answer. It is often where the trouble shows." },
    { selector: "#verdict-box", title: "Fine or Mistake?", text: "Mistake means the answer is wrong, or Pip got there for a bad reason. If it is a mistake, you then pick the kind. A wrong pick only means look again." },
    { selector: "#hints", title: "Stuck? Ask", text: "The suggestion button never opens by itself. A nudge, then a hint that marks examples, then, after a question, the answer." },
    { selector: "#goals", title: "Your goals", text: "Three goals stay in view, in any order. Everything you do counts toward something here." },
    { selector: "#cases-toggle-button", title: "The Lab Wall", text: "All 36 cases in six chapters, every one open from the start. A checked case keeps its best mark: Clean, Steady or Rough." },
    { selector: "#achievements-toggle-button", title: "Achievements", text: "Fourteen achievements, each with a number that shows how close you are. None is timed or luck, and a small message tells you when one is earned." },
    { selector: "#guide-toggle-button", title: "The Field Guide", text: "Each kind of mistake you spot opens three pages about it, with a note from the real world and where it was read." },
    { selector: "#settings-toggle-button", title: "Settings", text: "Text size, reduced motion, effects, high contrast and the light theme are in Settings, and Start over asks before it clears anything." },
    { title: "That is all", text: "Press ? at any time for the keyboard help. The Tutorial button brings this tour back." }
  ];

  // True while something modal is on screen, so the bench's own keys stay quiet.
  function modalOpen() {
    var nodes = document.querySelectorAll("[role='dialog'], #tutorial-overlay, #confirm-dialog-overlay, .confirm-dialog");
    for (var i = 0; i < nodes.length; i++) {
      var n = nodes[i];
      if (n.hidden) continue;
      var cs = window.getComputedStyle(n);
      if (cs.display !== "none" && cs.visibility !== "hidden") return true;
    }
    return false;
  }

  function onKey(e) {
    if (modalOpen() || e.ctrlKey || e.metaKey || e.altKey || !view) return;
    if (e.key === "Escape") {
      PANELS.forEach(function (name) { if (!$(name + "-panel").hidden) A.setPanel(name + "-panel", name + "-toggle-button", false); });
      return;
    }
    var tag = e.target && e.target.tagName;
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
    var key = e.key.toLowerCase();
    var c = view.case;
    if (key >= "1" && key <= "4") {
      var k = c.choices[parseInt(key, 10) - 1];
      if (k && !k.tried && !c.solved) { e.preventDefault(); send({ action: "kind", kind: k.id }); }
    } else if ((key === "f" || key === "m") && !c.solved && !c.verdict_ok) {
      e.preventDefault(); send({ action: "verdict", mistake: key === "m" });
    } else if (key === "w") {
      e.preventDefault(); $("working-details").open = !$("working-details").open;
    } else if (key === "h") {
      var ask = document.querySelector("#hints .noyvj-hints-ask");
      if (ask && !ask.hidden) { e.preventDefault(); ask.focus(); ask.click(); }
    } else if (key === "r" && c.after) {
      e.preventDefault(); send({ action: "change", op: "reset" });
    } else if (key === "n") {
      e.preventDefault(); goTo("next");
    } else if (key === "p") {
      e.preventDefault(); goTo("prev");
    }
  }

  function wire() {
    PANELS.filter(function (name) { return name !== "settings"; }).forEach(function (name) {
      $(name + "-toggle-button").addEventListener("click", function () { A.setPanel(name + "-panel", name + "-toggle-button", $(name + "-panel").hidden); });
    });
    if (window.NoyvjGoals) {
      goalsPanel = window.NoyvjGoals.mount("#goals", { game: "ai-mistakes", title: "Goals", getGoals: function () { return view ? view.goals : []; } });
      if (goalsPanel && window.NoyvjGoals.bindCheckbox) window.NoyvjGoals.bindCheckbox(goalsPanel, "#goals-checkbox");
    }
    $("info-page-toggle-button").addEventListener("click", function () { if (!$("info-page-panel").hidden) A.loadInfoLive(view); });
    $("reset-button").addEventListener("click", function () {
      askThen("ai-mistakes-reset", "Start over? Every checked case, your marks and your tally will be cleared.", "Clear it all", function () {
        A.resetPanels(); A.forgetEarned(); attemptSerial += 1; send({ action: "reset" });
      });
    });
    $("toast").addEventListener("click", function () { showToast(""); });
    $("fine-button").addEventListener("click", function () { send({ action: "verdict", mistake: false }); });
    $("mistake-button").addEventListener("click", function () {
      send({ action: "verdict", mistake: true });
      var first = document.querySelector("#kind-list button");
      if (first) first.focus();
    });
    $("reset-change-button").addEventListener("click", function () { send({ action: "change", op: "reset" }); });
    $("show-me-button").addEventListener("click", function () { send({ action: "show_me" }); $("after-box").scrollIntoView({ block: "nearest" }); });
    $("retry-button").addEventListener("click", function () { send({ action: "retry" }); $("case-panel").focus({ preventScroll: true }); });
    $("result-next-button").addEventListener("click", function () { goTo("next"); });
    $("next-button").addEventListener("click", function () { goTo("next"); });
    $("prev-button").addEventListener("click", function () { goTo("prev"); });
    // The save widget loads a save straight into the engine; this redraws afterwards.
    window.aiMistakesRefresh = function () {
      if (engine) { A.resetPanels(); A.forgetEarned(); attemptSerial += 1; send({ action: "open" }); }
    };
    document.addEventListener("keydown", onKey);
    if (window.NoyvjHints) {
      ladder = window.NoyvjHints.mount("#hints", {
        game: "ai-mistakes", title: "Suggestions",
        getPuzzle: function () {
          if (!view) return null;
          var c = view.case;
          // AN-17: on Easy the first press shows the nudge and the hint together; on Hard there is no answer step.
          var easy = view.difficulty === "easy";
          return { id: c.id + "@" + attemptSerial + "@" + view.difficulty, nudge: easy ? c.hints.nudge + " " + c.hints.hint : c.hints.nudge,
            hint: easy ? "" : c.hints.hint, answer: view.difficulty === "hard" ? "" : c.hints.answer };
        },
        onReveal: function (rung) { send({ action: "hint", rung: rung }); },
      });
      if (ladder) window.NoyvjHints.bindCheckbox(ladder, "#hints-checkbox");
    }
  }

  // ---- difficulty (shared/difficulty.js keeps the choice; the engine is told and only changes the suggestion ladder) ----
  var DIFF_TEXT = {
    easy: "The first suggestion opens the nudge and the hint together.",
    normal: "The game as designed: nudge, then hint, then the answer.",
    hard: "Suggestions stop at the hint; there is no answer step."
  };
  function wireDifficulty() {
    if (!window.NoyvjDifficulty) return;
    window.NoyvjDifficulty.mount("#difficulty-slot", { game: "ai-mistakes", collapsible: true, descriptions: DIFF_TEXT });
    window.NoyvjDifficulty.onChange(function (d) { if (d.game === "ai-mistakes") send({ action: "difficulty", level: d.level }); });
    send({ action: "difficulty", level: window.NoyvjDifficulty.get("ai-mistakes") });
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
    engine = { handle: pyodide.globals.get("handle"), getState: pyodide.globals.get("get_state"), loadState: pyodide.globals.get("load_state") };
    var choice = "continue";
    try { if (window.NoyvjOpeningScreen && window.NoyvjOpeningScreen.choice) choice = await window.NoyvjOpeningScreen.choice; } catch (e) { choice = "continue"; }
    var saved = lsGet(STORE_KEY);
    if (choice === "new") {
      if (saved && saved !== "{}") lsSet(BEFORE_NEW_KEY, saved);
      try { localStorage.removeItem(STORE_KEY); } catch (e) { /* ok */ }
      saved = null;
    }
    if (saved && saved !== "{}") {
      lsSet(BACKUP_KEY, saved);      // kept until the next good save, so a load problem can never cost the player a game
      try { engine.loadState(pyodide.toPy(JSON.parse(saved))); } catch (e) { /* a bad save never blocks play */ }
    }
    $("engine-status").textContent = "";
    send({ action: "open" });
    wireDifficulty();
    await changelog;
    if (window.GameTutorial) window.GameTutorial.init(window.aiMistakesTutorialSteps ? window.aiMistakesTutorialSteps(TUTORIAL_STEPS) : TUTORIAL_STEPS, { gameId: "ai-mistakes" });
  }

  wire();
  boot().catch(function (err) {
    $("engine-status").textContent = "The lab could not open (" + err + "). Reload to try again.";
  });
})();
