/*
 * What happens during one visit to a game (planning/TODO-NEXT.md section PW). shared/site-extras.js loads it after
 * shared/pw-game.js. Nothing here is timed: everything is counted in what you do, never in minutes.
 *
 *   note      R4-PW-3: a sentence you write for yourself, shown on your next visit
 *   goal      R4-PW-2: your own goal for this visit (quick or all night), with a note when you reach it
 *   overlay   R4-PW-11: a small corner panel with this visit's progress (off until you switch it on)
 *   stopping  R4-PW-26: when something finishes (a level, an achievement), a quiet "good place to stop"
 *   stuck     R4-PW-25: after many actions with nothing new, one offer of a nudge, an easier setting or parking it
 *
 * A "visit" is one open tab: its counts live in memory, its goal in sessionStorage, and nothing is part of a save.
 */
(function () {
  "use strict";
  const extras = window.NoyvjExtras;
  const pw = window.NoyvjPW;
  const game = window.NoyvjPWGame;
  if (!extras || !pw || !game || window.NoyvjSession) return;

  const slug = extras.slug;

  // ---- R4-PW-3: a note for tomorrow --------------------------------------------------------------------------------

  const NOTE_MAX = 140;
  const loadId = `${Date.now()}-${Math.round(performance.now() * 1000)}`;
  const noteKey = "tomorrow:" + slug;
  const savedNote = () => { const n = pw.get(noteKey, null); return n && typeof n.text === "string" && n.text ? n : null; };
  const tidy = (text) => String(text || "").replace(/\s+/g, " ").trim().slice(0, NOTE_MAX);

  function saveNote(text) {
    const value = tidy(text);
    pw.set(noteKey, value ? { text: value, visit: loadId } : null);
    return value;
  }

  function openNote() {
    const panel = extras.dialog("Note for tomorrow");
    panel.body.appendChild(extras.el("p", {}, "One sentence to yourself. It says hello the next time you open this game, on this device."));
    const input = extras.el("input", { type: "text", id: "noyvj-tomorrow", maxlength: String(NOTE_MAX) });
    input.style.width = "100%";
    input.value = savedNote() ? savedNote().text : "";
    const label = extras.el("label", { for: "noyvj-tomorrow" }, "Your note");
    const status = extras.el("p", { role: "status" });
    const save = extras.el("button", { type: "button", id: "noyvj-tomorrow-save" }, "Keep it");
    const keep = () => { status.textContent = saveNote(input.value) ? "Kept. See you next time." : "No note kept."; };
    save.addEventListener("click", keep);
    input.addEventListener("keydown", (event) => { if (event.key === "Enter") keep(); });
    panel.body.append(label, input, save, status);
    input.focus();
  }

  function showNote() {
    const note = savedNote();
    if (!note || note.visit === loadId) return;
    pw.notice("tomorrow", { heading: "A note from last time", text: note.text,
      actions: [{ label: "Got it", run: () => pw.set(noteKey, null) }, { label: "Keep for next time" }] });
  }

  extras.tool({ id: "note", label: "Note for tomorrow", order: 25, run: openNote });

  // ---- what you have done this visit --------------------------------------------------------------------------------

  const visit = { actions: 0, levels: 0, earned: new Set() };
  const listeners = [];
  const changed = (kind) => listeners.forEach((fn) => fn(kind));
  // Ids already earned before this visit (from this device's record), so a loaded save is not "this visit".
  const before = new Set(pw.game(slug).earned);
  let pending = null;

  const OUTSIDE = ".game-toolbar, dialog, #save-widget, #opening-screen, .noyvj-pw-stack, #noyvj-tools-button, #next-up-chip, .noyvj-nextup";
  function isAction(target) {
    if (!target || !target.closest || target.closest(OUTSIDE)) return false;
    return Boolean(target.closest("button, [role=button], [role=gridcell], input[type=checkbox], input[type=radio], select, canvas, td, svg"));
  }

  function act() {
    visit.actions += 1;
    pw.record(slug, { actions: 1 });
    changed("action");
    look();
  }

  // Shortly after an action, see what has been earned.
  function look() {
    if (pending) return;
    pending = setTimeout(() => { pending = null; take(game.achievements()); }, 250);
  }

  function take(list) {
    const fresh = list.filter((a) => game.done(a) && a.id && !before.has(a.id) && !visit.earned.has(a.id)).map((a) => a.id);
    if (!list.length) return;
    // Several at once, or before anything was done, is a save being loaded rather than something just earned.
    if (!visit.actions || fresh.length > 3) fresh.forEach((id) => before.add(id));
    else if (fresh.length) { fresh.forEach((id) => visit.earned.add(id)); changed("earned"); }
    if (fresh.length) pw.record(slug, { earned: fresh });
  }

  document.addEventListener("click", (event) => { if (isAction(event.target)) act(); }, true);
  document.addEventListener("keydown", (event) => {
    if (/^(Arrow|[wasd]$)/i.test(event.key) && !event.repeat && !event.ctrlKey && !event.metaKey && event.target &&
        !event.target.closest("input, textarea, select, dialog")) act();
  }, true);
  document.addEventListener("noyvj-achievements", (event) => take((event.detail && event.detail.list) || []));
  document.addEventListener("noyvj-level-cue", () => { visit.levels += 1; pw.record(slug, { levels: 1 }); changed("level"); });
  game.catalog().then((all) => { if (all.length) pw.record(slug, { total: all.length }); });

  // ---- R4-PW-2: your own goal for this visit ------------------------------------------------------------------------

  const GOAL_KEY = "noyvj-goal:" + slug;
  const KINDS = {
    achievements: { label: "Earn new achievements", unit: "new achievement", quick: 1, night: 5, now: () => visit.earned.size },
    actions: { label: "Take actions", unit: "action", quick: 40, night: 400, now: () => visit.actions },
    levels: { label: "Finish levels", unit: "level", quick: 1, night: 8, now: () => visit.levels },
    own: { label: "My own goal", unit: "", quick: 1, night: 1, now: () => 0 },
  };
  let goal = null;
  try { goal = JSON.parse(sessionStorage.getItem(GOAL_KEY) || "null"); } catch (e) { goal = null; }
  if (goal && !KINDS[goal.kind]) goal = null;

  function keepGoal() {
    try {
      if (goal) sessionStorage.setItem(GOAL_KEY, JSON.stringify(goal));
      else sessionStorage.removeItem(GOAL_KEY);
    } catch (e) { /* the goal lasts this page */ }
  }
  const progress = () => (goal ? Math.min(goal.target, Math.max(0, goal.carried + KINDS[goal.kind].now() - goal.start)) : 0);
  function goalText() {
    if (!goal) return "";
    if (goal.kind === "own") return goal.text;
    const unit = KINDS[goal.kind].unit + (goal.target === 1 ? "" : "s");
    return `${goal.target} ${unit}: ${progress()} so far`;
  }

  function setGoal(length, kind, target, text) {
    const what = KINDS[kind] ? kind : "achievements";
    const size = what === "own" ? 1 : Math.max(1, Math.min(100000, Math.floor(Number(target) || KINDS[what][length === "night" ? "night" : "quick"])));
    goal = { length: length === "night" ? "night" : "quick", kind: what, target: size, start: KINDS[what].now(), carried: 0,
      text: what === "own" ? (tidy(text) || "My goal") : "", reached: false };
    keepGoal();
    changed("goal");
  }
  const clearGoal = () => { goal = null; keepGoal(); pw.clear("goal-done"); changed("goal"); };

  function reached() {
    goal.reached = true;
    keepGoal();
    const what = goal.kind === "own" ? goal.text : `${goal.target} ${KINDS[goal.kind].unit}${goal.target === 1 ? "" : "s"}`;
    pw.notice("goal-done", { heading: "You hit your goal", text: `${what}. You set it and you got there. Stop here whenever you like.`,
      actions: [{ label: "Nice" }, { label: "Set another", run: openGoal }] });
    changed("goal");
  }
  function checkGoal() {
    if (goal && !goal.reached && goal.kind !== "own" && progress() >= goal.target) reached();
  }
  listeners.push((kind) => {
    if (kind === "goal") return;
    checkGoal();
  });
  // Progress made before a reload of this tab still counts.
  window.addEventListener("pagehide", () => {
    if (!goal || goal.reached || goal.kind === "own") return;
    goal.carried = progress();
    goal.start = 0;
    keepGoal();
  });

  function openGoal() {
    const panel = extras.dialog("A goal for this visit");
    const body = panel.body;
    const status = extras.el("p", { role: "status" }, goal ? `Now: ${goalText()}${goal.reached ? " (reached)" : ""}` : "You choose it. Nothing happens if you do not reach it.");
    body.appendChild(status);
    const row = (labelText, id, control) => {
      const line = extras.el("div", { class: "noyvj-row" });
      line.append(extras.el("label", { for: id }, labelText), control);
      body.appendChild(line);
    };
    const select = (id, options) => {
      const node = extras.el("select", { id });
      options.forEach(([value, text]) => node.appendChild(extras.el("option", { value }, text)));
      return node;
    };
    const length = select("noyvj-goal-length", [["quick", "A quick visit"], ["night", "All night"]]);
    const kind = select("noyvj-goal-kind", Object.keys(KINDS).map((k) => [k, KINDS[k].label]));
    const amount = extras.el("input", { type: "text", inputmode: "numeric", id: "noyvj-goal-target", maxlength: "6" });
    amount.style.width = "6rem";
    const own = extras.el("input", { type: "text", id: "noyvj-goal-own", maxlength: String(NOTE_MAX) });
    row("How long", "noyvj-goal-length", length);
    row("What", "noyvj-goal-kind", kind);
    row("How many", "noyvj-goal-target", amount);
    row("In your words", "noyvj-goal-own", own);
    const suggest = () => {
      const isOwn = kind.value === "own";
      amount.parentNode.hidden = isOwn;
      own.parentNode.hidden = !isOwn;
      amount.value = String(KINDS[kind.value][length.value === "night" ? "night" : "quick"]);
    };
    length.addEventListener("change", suggest);
    kind.addEventListener("change", suggest);
    suggest();
    const buttons = extras.el("div", { class: "noyvj-row" });
    const start = extras.el("button", { type: "button", id: "noyvj-goal-set" }, "Set this goal");
    start.addEventListener("click", () => { setGoal(length.value, kind.value, amount.value, own.value); panel.close(); });
    buttons.appendChild(start);
    if (goal && goal.kind === "own" && !goal.reached) {
      const did = extras.el("button", { type: "button", id: "noyvj-goal-did" }, "I did it");
      did.addEventListener("click", () => { panel.close(); reached(); });
      buttons.appendChild(did);
    }
    if (goal) {
      const drop = extras.el("button", { type: "button", id: "noyvj-goal-drop" }, "Drop the goal");
      drop.addEventListener("click", () => { clearGoal(); panel.close(); });
      buttons.appendChild(drop);
    }
    body.appendChild(buttons);
  }

  // Offered when a game is opened only if you asked for that.
  function offerGoal() {
    if (!pw.get("goal-ask", false) || goal) return;
    pw.notice("goal-ask", { heading: "A goal for this visit?", text: "Quick, or all night? Only if you like.",
      actions: [{ label: "Quick", run: () => setGoal("quick", "achievements") },
        { label: "All night", run: () => setGoal("night", "achievements") },
        { label: "Choose", run: openGoal }, { label: "No thanks" }] });
  }

  extras.tool({ id: "goal", label: "Set a goal for this visit", order: 26, run: openGoal });
  extras.toggle({ id: "goal-ask", label: "Offer me a goal when I open a game", order: 70, key: "pw-goal-ask", fallback: false });

  // ---- R4-PW-11: the corner panel ------------------------------------------------------------------------------------

  let overlayList = null;

  const overlayLines = () => {
    const lines = [`New achievements: ${visit.earned.size}`, `Actions taken: ${visit.actions}`];
    if (visit.levels) lines.push(`Levels finished: ${visit.levels}`);
    if (goal) lines.push(`Your goal: ${goalText()}${goal.reached ? " \u2713" : ""}`);
    const next = game.nearest(game.achievements(), 1)[0];
    if (next) lines.push(`Closest: ${next.label}${game.progressText(next) ? ", " + game.progressText(next) : ""}`);
    return lines;
  };

  function paintOverlay() {
    if (!overlayList) return;
    overlayList.textContent = "";
    overlayLines().forEach((line) => overlayList.appendChild(extras.el("li", {}, line)));
  }

  function showOverlay(on) {
    overlayList = null;
    pw.clear("overlay");
    if (!on) return;
    overlayList = extras.el("ul", { class: "noyvj-overlay-list" });
    overlayList.style.margin = "0.25rem 0 0";
    overlayList.style.paddingLeft = "1.1rem";
    pw.notice("overlay", { heading: "This visit", node: overlayList,
      onClose: () => { pw.set("overlay", false); overlayList = null; } });
    paintOverlay();
  }
  listeners.push(paintOverlay);

  extras.toggle({ id: "overlay", label: "Session panel in the corner", order: 71, key: "pw-overlay", fallback: false,
    onChange: showOverlay });

  // ---- R4-PW-26 and R4-PW-25 ----------------------------------------------------------------------------------------

  const STOP_GAP = 25;                          // actions between two stopping-point notes
  const CLICKERS = ["sol", "trade-empire", "continuum", "canopy", "champ-de-mots", "pocket-bazaar"];
  const STUCK_AFTER = CLICKERS.indexOf(slug) >= 0 ? 600 : 150;
  const STUCK_KEY = "noyvj-stuck-offered:" + slug;
  let lastStop = 0;
  let lastProgress = 0;                         // visit.actions at the last new achievement or finished level

  function stoppingPoint() {
    if (!pw.get("stopping", true) || visit.actions - lastStop < STOP_GAP || (goal && goal.reached)) return;
    lastStop = visit.actions;
    pw.notice("stopping", { heading: "A good place to stop", text: "You just finished something. Stop here if you like, or carry on.",
      actions: [{ label: "Carry on" }, { label: "Do not show these", run: () => pw.set("stopping", false) }] });
  }

  const offered = () => { try { return sessionStorage.getItem(STUCK_KEY) === "1"; } catch (e) { return false; } };

  function easier() {
    const settings = document.getElementById("settings-toggle-button");
    if (settings) settings.click();
    const control = document.querySelector(".noyvj-diff input:checked, .noyvj-diff select, [data-difficulty], #difficulty-select");
    if (control && control.focus) control.focus();
  }

  function stuckCheck() {
    if (!pw.get("stuck", true) || visit.actions - lastProgress < STUCK_AFTER || offered()) return;
    try { sessionStorage.setItem(STUCK_KEY, "1"); } catch (e) { /* offered again after a reload */ }
    lastProgress = visit.actions;
    const actions = [{ label: "A nudge", run: () => game.openSuggestion() },
      { label: "Park it with a note", run: openNote }];
    if (document.getElementById("settings-toggle-button")) actions.splice(1, 0, { label: "Easier setting", run: easier });
    actions.push({ label: "No thanks" }, { label: "Do not offer again", run: () => pw.set("stuck", false) });
    pw.notice("stuck", { heading: "Want a hand?", text: "It has been a while since anything new. Only if it helps:", actions });
  }

  listeners.push((kind) => {
    if (kind === "action") stuckCheck();
    if (kind === "earned" || kind === "level") {
      lastProgress = visit.actions;
      pw.clear("stuck");
      stoppingPoint();
    }
  });
  extras.toggle({ id: "stopping", label: "Tell me about good places to stop", order: 72, key: "pw-stopping", fallback: true,
    onChange: (on) => { if (!on) pw.clear("stopping"); } });
  extras.toggle({ id: "stuck", label: "Offer help if I seem stuck", order: 73, key: "pw-stuck", fallback: true,
    onChange: (on) => { if (!on) pw.clear("stuck"); } });

  document.addEventListener("noyvj-pw-preset", () => showOverlay(pw.get("overlay", false)));

  // R4-PW-5: "played together". Only asks the server when this device knows the player switched it on (corner.html).
  let checkedIn = false;
  async function together() {
    const token = (() => { try { return localStorage.getItem("hub_bearer_token"); } catch (e) { return null; } })();
    if (checkedIn || !token || !(pw.get("kind", {}) || {}).play_together) return;
    checkedIn = true;
    try {
      const res = await fetch("https://noyvjgames.fastapicloud.dev/users/me/kind/played", { method: "POST",
        headers: { Authorization: "Bearer " + token, "Content-Type": "application/json" }, body: JSON.stringify({ game: slug }) });
      if (!res.ok || !(await res.json()).together) return;
    } catch (e) { return; }
    const shown = "noyvj-together-shown:" + slug;
    try { if (sessionStorage.getItem(shown)) return; sessionStorage.setItem(shown, "1"); } catch (e) { /* private mode */ }
    pw.notice("together", { heading: "Played together", text: "You and a friend both played this today. A badge for it is on your corner page." });
  }
  listeners.push((kind) => { if (kind === "action") together(); });

  window.NoyvjSession = { STUCK_AFTER, STOP_GAP, showOverlay, openNote, saveNote, savedNote, visit, take, act, listeners,
    openGoal, setGoal, clearGoal, goalText, goal: () => goal };
  extras.ready(() => { showNote(); offerGoal(); if (pw.get("overlay", false)) showOverlay(true); });
})();
