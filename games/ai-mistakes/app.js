/* AI Mistakes view, part 3: boots the Python engine, sends requests and wires the buttons and keys. */
(function () {
  "use strict";
  var ENGINE_MODULES = ["casekit.py", "models.py", "kinds.py", "rubric.py", "fix.py", "cases_c1.py", "cases_c2.py", "cases_c3.py", "cases_c4.py", "cases_c5.py", "cases_c6.py", "cases.py", "fieldguide.py", "achievements.py", "progress.py", "render.py"];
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
  var PANELS = ["cases", "guide"];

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
    persist();
    return view;
  }
  A.send = send;

  function goTo(action) {
    if (!send({ action: action })) return;
    $("case-panel").focus({ preventScroll: true });
    $("case-panel").scrollIntoView({ block: "start" });
  }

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
    PANELS.forEach(function (name) {
      $(name + "-toggle-button").addEventListener("click", function () { A.setPanel(name + "-panel", name + "-toggle-button", $(name + "-panel").hidden); });
    });
    if (window.NoyvjGoals) goalsPanel = window.NoyvjGoals.mount("#goals", { game: "ai-mistakes", title: "Goals", getGoals: function () { return view ? view.goals : []; } });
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
      if (engine) { A.resetPanels(); attemptSerial += 1; send({ action: "open" }); }
    };
    document.addEventListener("keydown", onKey);
    if (window.NoyvjHints) {
      ladder = window.NoyvjHints.mount("#hints", {
        game: "ai-mistakes", title: "Suggestions",
        getPuzzle: function () {
          if (!view) return null;
          var c = view.case;
          return { id: c.id + "@" + attemptSerial, nudge: c.hints.nudge, hint: c.hints.hint, answer: c.hints.answer };
        },
        onReveal: function (rung) { send({ action: "hint", rung: rung }); },
      });
    }
  }

  async function boot() {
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
  }

  wire();
  boot().catch(function (err) {
    $("engine-status").textContent = "The lab could not open (" + err + "). Reload to try again.";
  });
})();
