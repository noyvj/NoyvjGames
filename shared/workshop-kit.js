/* The builder's workshop puzzles (planning/workshop-plan.md): the page glue all six share. Glue only: every rule and judgement is the Python engine's
 * answer (shared/workshop_core.py plus the game's rules.py). A game's board.js calls NoyvjWorkshop.start({
 *   slug, modules: [".py files, dependencies first"], draw(boardElement, view, api), key(event, api) -> handled, tutorial: [steps], easy, hard })
 */
(function () {
  "use strict";

  var W = window.NoyvjWorkshop = {};
  var cfg = null, engine = null, view = null, knownEarned = null;
  var $ = function (id) { return document.getElementById(id); };
  var SVG = "http://www.w3.org/2000/svg";

  function lsGet(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function lsSet(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* convenience only */ } }
  function el(tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  }
  function svg(tag, attrs, parent) {
    var node = document.createElementNS(SVG, tag);
    Object.keys(attrs || {}).forEach(function (k) { node.setAttribute(k, attrs[k]); });
    if (parent) parent.appendChild(node);
    return node;
  }
  function setText(id, text) { var n = $(id); if (n && n.textContent !== String(text)) n.textContent = text; }

  /* A small seeded sequence, so the drawings are the same on every visit (the site uses no unseeded randomness). */
  function sequence(seed) {
    var s = seed % 2147483646 || 1;
    return function () { s = (s * 48271) % 2147483647; return s / 2147483647; };
  }
  function hash(text) { var h = 7; for (var i = 0; i < text.length; i++) h = (h * 31 + text.charCodeAt(i)) % 2147483647; return h; }

  // ---- the forest behind the workbench, drawn in code -----------------------------------------------------------------------------------------------
  function pines(rand, baseY, height, spread) {
    var d = "M0 600 L0 " + baseY, x = -20;
    while (x < 1020) {
      var w = spread * (0.6 + rand() * 0.8), h = height * (0.55 + rand() * 0.6), y = baseY + rand() * 14;
      var tiers = 3, step = h / tiers;
      d += " L" + x.toFixed(0) + " " + y.toFixed(0);
      for (var i = 1; i <= tiers; i++) {
        var half = w * 0.5 * (1 - i / (tiers + 1));
        d += " L" + (x + w / 2 - half).toFixed(0) + " " + (y - step * i + step * 0.35).toFixed(0);
        if (i < tiers) d += " L" + (x + w / 2 - half * 0.45).toFixed(0) + " " + (y - step * i).toFixed(0);
      }
      d += " L" + (x + w / 2).toFixed(0) + " " + (y - h - 8).toFixed(0);
      for (var j = tiers; j >= 1; j--) {
        var half2 = w * 0.5 * (1 - j / (tiers + 1));
        if (j < tiers) d += " L" + (x + w / 2 + half2 * 0.45).toFixed(0) + " " + (y - step * j).toFixed(0);
        d += " L" + (x + w / 2 + half2).toFixed(0) + " " + (y - step * j + step * 0.35).toFixed(0);
      }
      d += " L" + (x + w).toFixed(0) + " " + y.toFixed(0);
      x += w * 0.8;
    }
    return d + " L1000 " + baseY + " L1000 600 Z";
  }

  function drawForest() {
    var holder = $("forest");
    if (!holder || holder.firstChild) return;
    var rand = sequence(hash(cfg.slug));
    var root = svg("svg", { viewBox: "0 0 1000 600", preserveAspectRatio: "xMidYMax slice", focusable: "false" }, holder);
    svg("path", { d: pines(rand, 430, 150, 60), "class": "pine-far" }, root);
    svg("ellipse", { cx: 320, cy: 450, rx: 460, ry: 42, "class": "fog" }, root);
    svg("path", { d: pines(rand, 505, 190, 80), "class": "pine-mid" }, root);
    svg("ellipse", { cx: 700, cy: 520, rx: 500, ry: 34, "class": "fog" }, root);
    // a small cabin with one lit window
    var cabin = svg("g", { transform: "translate(" + (70 + Math.floor(rand() * 140)) + " 498)" }, root);
    svg("path", { d: "M0 24 L34 0 L68 24 L60 24 L60 62 L8 62 L8 24 Z", "class": "pine-near" }, cabin);
    svg("rect", { x: 22, y: 34, width: 11, height: 11, "class": "lamp" }, cabin);
    svg("path", { d: pines(rand, 585, 120, 90), "class": "pine-near" }, root);
    for (var i = 0; i < 9; i++) {
      var fly = svg("circle", { cx: (rand() * 1000).toFixed(0), cy: (380 + rand() * 200).toFixed(0), r: 2, "class": "fly" }, root);
      fly.style.animationDelay = "-" + (rand() * 7).toFixed(1) + "s";
    }
  }

  /* A little building drawn from its name: what a solved level adds to the collection. */
  function building(name) {
    var rand = sequence(hash(name));
    var root = svg("svg", { viewBox: "0 0 64 64", "aria-hidden": "true", focusable: "false" });
    var w = 30 + Math.floor(rand() * 22), h = 18 + Math.floor(rand() * 20), x = (64 - w) / 2, y = 58 - h;
    svg("rect", { x: x, y: y, width: w, height: h, "class": "icon-body" }, root);
    var kind = Math.floor(rand() * 3), peak = 8 + Math.floor(rand() * 10);
    var roof = kind === 0 ? "M" + (x - 4) + " " + y + " L32 " + (y - peak - 4) + " L" + (x + w + 4) + " " + y + " Z"
      : kind === 1 ? "M" + (x - 3) + " " + y + " L" + (x + w * 0.2) + " " + (y - peak) + " L" + (x + w * 0.8) + " " + (y - peak) + " L" + (x + w + 3) + " " + y + " Z"
        : "M" + (x - 3) + " " + y + " L" + (x - 3) + " " + (y - 4) + " L" + (x + w + 3) + " " + (y - peak) + " L" + (x + w + 3) + " " + y + " Z";
    svg("path", { d: roof, "class": "icon-roof" }, root);
    var windows = 1 + Math.floor(rand() * 2);
    for (var i = 0; i < windows; i++) svg("rect", { x: x + 4 + i * (w - 14), y: y + 5, width: 6, height: 6, "class": "icon-light" }, root);
    svg("rect", { x: 28, y: 58 - 11, width: 8, height: 11, "class": "icon-light" }, root);
    for (var j = 1; j < 3; j++) svg("path", { d: "M" + x + " " + (y + j * h / 3) + " H" + (x + w), "class": "icon-line", opacity: 0.35 }, root);
    return root;
  }

  // ---- messages -------------------------------------------------------------------------------------------------------------------------------------
  function announce(text) {
    if (!text) return;
    var live = $("announce");
    live.textContent = "";
    setTimeout(function () { live.textContent = text; }, 40);
  }
  function toast(text) {
    var t = $("toast");
    t.textContent = text;
    t.classList.toggle("on", Boolean(text));
  }
  function askThen(id, message, confirmLabel, go) {
    if (window.ConfirmDialog) window.ConfirmDialog.ask({ id: id, message: message, confirmLabel: confirmLabel, allowSkip: false, onConfirm: go });
    else go();
  }

  // ---- talking to the engine ------------------------------------------------------------------------------------------------------------------------
  function persist() {
    try {
      var proxy = engine.getState();
      var obj = proxy.toJs({ dict_converter: Object.fromEntries });
      if (proxy.destroy) proxy.destroy();
      // toJs turns Python's None into undefined, which JSON.stringify would drop with its key; keep it as null.
      lsSet(cfg.slug + ":state", JSON.stringify(obj, function (k, v) { return v === undefined ? null : v; }));
    } catch (e) { /* the save widget keeps the real copy */ }
  }
  function send(request) {
    if (!engine) return null;
    var result = JSON.parse(engine.handle(JSON.stringify(request)));
    if (result.error) { setText("engine-status", "Something went wrong: " + result.error); return null; }
    view = result;
    var unlocked = render();
    var quiet = request.action === "open" || request.action === "difficulty";
    var parts = !quiet && result.message ? [result.message] : [];
    if (unlocked.length) parts.push("Achievement unlocked: " + unlocked.join(", ") + ".");
    toast(parts.join(" "));
    announce(parts.join(" "));
    if (!quiet) persist();
    return result;
  }
  function move(fields) {
    var request = { action: "move" };
    Object.keys(fields).forEach(function (k) { request[k] = fields[k]; });
    return send(request);
  }

  /* A board of square buttons. spec(r, c) returns {text, label, cls, disabled, pressed}; press(r, c) is called on a tap or Enter. */
  function grid(parent, rows, cols, spec, press, name) {
    var box = el("div", "grid");
    box.style.setProperty("--cols", cols);
    box.style.setProperty("--rows", rows);
    box.setAttribute("role", "group");
    box.setAttribute("aria-label", name);
    for (var r = 0; r < rows; r++) {
      for (var c = 0; c < cols; c++) {
        var s = spec(r, c);
        var b = el("button", "cell" + (s.cls ? " " + s.cls : ""), s.text || "");
        b.type = "button";
        b.setAttribute("aria-label", s.label || "Row " + (r + 1) + ", column " + (c + 1));
        b.dataset.key = (s.key || "cell") + "-" + r + "-" + c;
        b.dataset.r = r; b.dataset.c = c;
        if (s.disabled) b.disabled = true;
        if (s.pressed !== undefined) b.setAttribute("aria-pressed", String(s.pressed));
        (function (rr, cc) { b.addEventListener("click", function () { press(rr, cc); }); })(r, c);
        box.appendChild(b);
      }
    }
    box.addEventListener("keydown", function (event) {
      var d = { ArrowUp: [-1, 0], ArrowDown: [1, 0], ArrowLeft: [0, -1], ArrowRight: [0, 1] }[event.key];
      var from = event.target;
      if (!d || from.dataset.r === undefined) return;
      event.preventDefault();
      var r2 = +from.dataset.r + d[0], c2 = +from.dataset.c + d[1];
      while (r2 >= 0 && r2 < rows && c2 >= 0 && c2 < cols) {
        var next = box.children[r2 * cols + c2];
        if (!next.disabled && !next.classList.contains("outside")) { next.focus(); return; }
        r2 += d[0]; c2 += d[1];
      }
    });
    parent.appendChild(box);
    return box;
  }

  var api = W.api = { el: el, svg: svg, send: send, move: move, grid: grid, announce: announce, toast: toast, building: building,
    redraw: function () { drawBoard(); }, view: function () { return view; } };

  // ---- drawing the page -----------------------------------------------------------------------------------------------------------------------------
  function drawBoard() {
    var board = $("board");
    var active = document.activeElement, key = active && board.contains(active) ? active.dataset.key : null;
    board.textContent = "";
    cfg.draw(board, view, api);
    if (key) {
      var again = board.querySelector('[data-key="' + key + '"]');
      if (again && !again.disabled) again.focus({ preventScroll: true });
    }
  }

  function renderLevels() {
    var holder = $("level-chapters");
    var active = document.activeElement, key = active && holder.contains(active) ? active.dataset.key : null;
    holder.textContent = "";
    view.chapters.forEach(function (chapter) {
      var box = el("div", "chapter");
      box.appendChild(el("h3", null, chapter.title));
      box.appendChild(el("p", "note story-text", chapter.blurb));
      var list = el("ul", "level-list");
      chapter.levels.forEach(function (level) {
        var li = el("li");
        var b = el("button");
        b.type = "button";
        b.dataset.key = "level-" + level.id;
        b.dataset.level = level.id;
        b.appendChild(el("span", null, level.number + ". " + level.name));
        b.appendChild(el("span", "mark-line", level.best ? "★ Solved, best" : level.solved ? "✓ Solved" : "Open"));
        if (level.current) b.setAttribute("aria-current", "true");
        b.addEventListener("click", function () { send({ action: "level", id: level.id }); if (window.NOYVJ_LAYOUT !== "pc") $("board-panel").scrollIntoView({ block: "start" }); });
        li.appendChild(b);
        list.appendChild(li);
      });
      box.appendChild(list);
      holder.appendChild(box);
    });
    if (key) { var again = holder.querySelector('[data-key="' + key + '"]'); if (again) again.focus({ preventScroll: true }); }
  }

  function renderCollection() {
    var list = $("collection-list");
    var sig = view.rewards.items.map(function (i) { return i.got ? 1 : 0; }).join("");
    setText("collection-heading", view.rewards.title);
    var got = view.rewards.items.filter(function (i) { return i.got; }).length;
    setText("collection-summary", got + " of " + view.rewards.items.length + " so far. Each solved level adds one.");
    if (list.dataset.sig === sig) return;
    list.dataset.sig = sig;
    list.textContent = "";
    view.rewards.items.forEach(function (item) {
      var li = el("li", item.got ? "got" : "");
      li.appendChild(building(item.name));
      li.appendChild(el("div", null, item.got ? item.name : "Not yet built"));
      list.appendChild(li);
    });
  }

  function renderAchievements() {
    var list = $("achievements-list");
    var sig = view.achievements.map(function (a) { return a.id + a.have; }).join(",");
    if (list.dataset.sig !== sig) {
      list.dataset.sig = sig;
      list.textContent = "";
      view.achievements.forEach(function (a) {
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
    var earned = view.achievements.filter(function (a) { return a.earned; });
    setText("achievements-count", view.achievements_summary);
    setText("achievements-toggle-button", "Achievements (" + earned.length + "/" + view.achievements.length + ")");
    var fresh = knownEarned === null ? [] : earned.filter(function (a) { return knownEarned.indexOf(a.id) === -1; });
    knownEarned = earned.map(function (a) { return a.id; });
    return fresh.map(function (a) { return a.label; });
  }

  function renderAbout() {
    var list = $("how-list");
    if (list.dataset.built) return;
    list.dataset.built = "1";
    var about = view.about;
    setText("info-page-framing", about.framing);
    about.how.forEach(function (t) { list.appendChild(el("li", null, t)); $("legend-list").appendChild(el("li", null, t)); });
    about.pledge.forEach(function (t) { $("pledge-list").appendChild(el("li", null, t)); });
  }

  function render() {
    var level = view.level, t = view.totals, hint = view.hint;
    setText("level-number", "Level " + level.number + " of " + level.total);
    setText("level-title", level.name);
    setText("level-note", level.note);
    drawBoard();
    setText("status", view.status);
    setText("best-line", view.best);
    $("undo-button").disabled = !view.can_undo;
    var done = $("done-card");
    done.hidden = !level.done_now;
    if (level.done_now) {
      setText("done-title", "Built. " + level.reward + ".");
      var icon = $("done-icon");
      if (icon.dataset.name !== level.reward) { icon.dataset.name = level.reward; icon.textContent = ""; icon.appendChild(building(level.reward)); }
    }
    setText("stat-solved", t.solved + "/" + t.total);
    setText("stat-best", t.best + "/" + t.total);
    $("stat-best-box").hidden = !t.has_best;
    setText("stat-moves", t.moves);
    var goals = $("goals-list");
    goals.textContent = "";
    view.goals.forEach(function (a) { goals.appendChild(el("li", null, a.label + ": " + a.description + " (" + a.have + "/" + a.need + ")")); });
    if (!view.goals.length) goals.appendChild(el("li", null, "Every achievement is yours."));
    var button = $("hint-button");
    button.disabled = !hint.can_ask;
    button.textContent = hint.rung === 0 ? "Would you like a suggestion?" : hint.can_ask ? "A little more" : hint.rung < hint.max ? "Solved, nothing to suggest" : "That is every suggestion";
    ["nudge", "hint", "answer"].forEach(function (name) {
      var p = $("hint-" + name);
      p.hidden = !hint.shown || !hint[name];
      p.textContent = hint[name];
    });
    $("set-answer-button").hidden = !(hint.shown && hint.answer);
    renderLevels();
    renderCollection();
    renderAbout();
    return renderAchievements();
  }

  // ---- wiring ---------------------------------------------------------------------------------------------------------------------------------------
  function panelToggle(name) {
    var button = $(name + "-toggle-button"), panel = $(name + "-panel");
    button.addEventListener("click", function () {
      panel.hidden = !panel.hidden;
      button.setAttribute("aria-expanded", String(!panel.hidden));
    });
  }

  function wire() {
    ["collection", "achievements", "changelog", "info-page"].forEach(panelToggle);
    $("toast").addEventListener("click", function () { toast(""); });
    $("undo-button").addEventListener("click", function () { send({ action: "undo" }); });
    $("clear-button").addEventListener("click", function () { send({ action: "clear" }); });
    $("next-button").addEventListener("click", function () { send({ action: "next" }); });
    $("hint-button").addEventListener("click", function () { send({ action: "hint" }); });
    $("set-answer-button").addEventListener("click", function () { send({ action: "show" }); });
    $("reset-button").addEventListener("click", function () {
      askThen(cfg.slug + "-reset", "Start over? Every solved level and count will be erased.", "Erase it", function () {
        knownEarned = null;
        send({ action: "reset" });
      });
    });
    if (window.NoyvjSfx && window.NoyvjSfx.control) $("sfx-slot").appendChild(window.NoyvjSfx.control());
    // Python calls this after a save is loaded: draw it, and keep it for the next reload.
    window.workshopRefresh = function () { if (engine) { knownEarned = null; send({ action: "open" }); persist(); } };
    document.addEventListener("keydown", function (event) {
      if (!engine || !view || event.ctrlKey || event.metaKey || event.altKey || event.defaultPrevented) return;
      var tag = event.target && event.target.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      if (document.querySelector("[aria-modal='true']:not([hidden])")) return;
      var key = event.key.toLowerCase();
      var button = { u: "undo-button", c: "clear-button", n: "next-button", h: "hint-button" }[key];
      if (button) { if (!$(button).disabled) $(button).click(); event.preventDefault(); return; }
      if (cfg.key && cfg.key(event, api)) event.preventDefault();
    });
  }

  function loadChangelog() {
    return fetch("changelog.json").then(function (r) { return r.text(); }).then(function (text) {
      window.CHANGELOG_JSON = text;
      var data = JSON.parse(text);
      var list = (Array.isArray(data) ? data : data.changelog || []).slice().sort(function (a, b) { return a.date === b.date ? 0 : a.date < b.date ? 1 : -1; });
      var holder = $("changelog-entries");
      list.forEach(function (entry) {
        var row = el("article", "changelog-entry");
        row.appendChild(el("div", "changelog-date", entry.date));
        row.appendChild(el("p", null, entry.entry));
        holder.appendChild(row);
      });
      setText("changelog-toggle-button", "What's New (" + list.length + ")");
    }).catch(function () { /* the panel just stays empty */ });
  }

  function wireDifficulty() {
    var D = window.NoyvjDifficulty;
    if (!D) return;
    D.mount("#difficulty-slot", { game: cfg.slug, collapsible: true, descriptions: {
      easy: "The first suggestion opens the nudge and the hint together.",
      normal: "The puzzles as designed: nudge, then hint, then the answer.",
      hard: "Suggestions stop at the hint; there is no answer step." } });
    D.onChange(function (d) { if (d.game === cfg.slug) send({ action: "difficulty", level: d.level }); });
    send({ action: "difficulty", level: D.get(cfg.slug) });
  }

  function solvedCount(text) { try { return (JSON.parse(text).solved || []).length; } catch (e) { return 0; } }

  async function boot() {
    var changelog = loadChangelog();
    var pyodide = await window.loadPyodide();
    var modules = ["../../shared/workshop_core.py"].concat(cfg.modules);
    var sources = await Promise.all(modules.concat(["game.py"]).map(function (name) {
      return fetch(name, { cache: "no-cache" }).then(function (r) { return r.text(); });
    }));
    for (var i = 0; i < modules.length; i++) pyodide.FS.writeFile(modules[i].split("/").pop(), sources[i], { encoding: "utf8" });
    await pyodide.runPythonAsync(sources[modules.length]);
    window.pyodide = pyodide;   // the shared save widget looks for it
    setText("engine-status", "");
    var choice = "continue";
    try { if (window.NoyvjOpeningScreen && window.NoyvjOpeningScreen.choice) choice = await window.NoyvjOpeningScreen.choice; } catch (e) { choice = "continue"; }
    var saved = lsGet(cfg.slug + ":state");
    var count = solvedCount(saved);
    if (choice === "new" && !count) saved = null;
    engine = { handle: pyodide.globals.get("handle"), getState: pyodide.globals.get("get_state"), loadState: pyodide.globals.get("load_state") };
    if (saved && saved !== "{}") {
      lsSet(cfg.slug + ":state-backup", saved);
      try { engine.loadState(pyodide.toPy(JSON.parse(saved))); } catch (e) { /* a bad save never blocks play */ }
    }
    send({ action: "open" });
    wireDifficulty();
    if (choice === "new" && count) {
      askThen(cfg.slug + "-new-game", "This browser already has " + count + " solved. Start an empty one instead? Cancel keeps it.", "Start empty", function () {
        lsSet(cfg.slug + ":before-new", saved);
        knownEarned = null;
        send({ action: "reset" });
      });
    }
    await changelog;
    var steps = (window.NOYVJ_LAYOUT === "pc" && window.WORKSHOP_PC_TUTORIAL_STEPS) || cfg.tutorial;
    if (window.GameTutorial) window.GameTutorial.init(steps, { gameId: cfg.slug });
  }

  W.start = function (config) {
    cfg = config;
    drawForest();
    wire();
    boot().catch(function (err) {
      setText("engine-status", "The workshop could not open (" + err + "). Reload to try again.");
    });
  };
})();
