/* Herd, phone-view helpers (loaded at the end of index.html and pc.html, after the DOM exists).
   Plain JS, no Pyodide: each piece only reads text the game already writes into the page.
   - R4-HEMO-2: the thin top strip (round, funds, methane, and a word for how hard methane is pressing).
   - R4-HEMO-4: the methane thermometer on the screen edge; a tap opens "Why this number?" on methane.
   - R4-HEMO-7: Calm barn, a quiet bedtime view (a per-device setting in localStorage, never in a save).
   The layout of all three lives in style.css inside the max-width 600px block, so they do nothing on
   a wide screen. */
(function () {
  "use strict";

  function text(id) {
    var el = document.getElementById(id);
    return el ? el.textContent || "" : "";
  }

  // The first number in a readout such as "Methane: 12.5" or "Market/regulatory pressure: 8% income loss".
  function numberIn(value) {
    var match = /-?\d+(?:\.\d+)?/.exec(value);
    return match ? parseFloat(match[0]) : NaN;
  }

  function reducedMotion() {
    var root = document.documentElement;
    if (root.getAttribute("data-reduced-motion") === "true" || root.getAttribute("data-lite") === "true") return true;
    return !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  }

  function watch(ids, callback) {
    if (!window.MutationObserver) return;
    var observer = new MutationObserver(callback);
    ids.forEach(function (id) {
      var el = document.getElementById(id);
      if (el) observer.observe(el, { childList: true, characterData: true, subtree: true });
    });
  }

  // How hard methane is pressing on income: three bands (Stable, Rising, High), read from the
  // pressure line the game already writes. 25 percent is the same line the pressure nudge uses.
  function pressureBand(percent) {
    if (isNaN(percent) || percent < 10) return { name: "Stable", css: "band-low" };
    if (percent < 25) return { name: "Rising", css: "band-mid" };
    return { name: "High", css: "band-high" };
  }

  // ---- R4-HEMO-2: top strip ----
  function initTopStrip() {
    var round = document.getElementById("mobile-round");
    var funds = document.getElementById("mobile-funds");
    var methane = document.getElementById("mobile-methane");
    var label = document.getElementById("mobile-strip-label");
    if (!round || !funds || !methane || !label) return;
    function update() {
      round.textContent = text("round-display") || "Round 1";
      funds.textContent = text("funds-display") || "Funds: 300";
      methane.textContent = text("methane-display") || "Methane: 0";
      var band = pressureBand(numberIn(text("pressure-display")));
      if (label.textContent !== band.name) label.textContent = band.name;
      label.className = "mobile-strip-label " + band.css;
      label.title = "Methane pressure on income: " + band.name.toLowerCase();
    }
    watch(["round-display", "funds-display", "methane-display", "pressure-display"], update);
    update();
  }

  // ---- R4-HEMO-4: methane thermometer ----
  function initThermometer() {
    var thermo = document.getElementById("methane-thermometer");
    var fill = document.getElementById("methane-thermo-fill");
    if (!thermo || !fill) return;
    // Pressure stops growing at this income loss (the game's own cap), so the tube is full there.
    var FULL_AT_PERCENT = 80;
    function update() {
      var methane = numberIn(text("methane-display"));
      if (isNaN(methane)) methane = 0;
      var percent = numberIn(text("pressure-display"));
      if (isNaN(percent)) percent = 0;
      thermo.hidden = methane <= 0;
      fill.style.height = Math.max(0, Math.min(100, (percent / FULL_AT_PERCENT) * 100)) + "%";
      var words = "Methane " + Math.round(methane) + ", " + pressureBand(percent).name.toLowerCase() +
        " pressure on income. Open the methane breakdown";
      thermo.setAttribute("aria-label", words);
      thermo.title = words;
    }
    thermo.addEventListener("click", function () {
      var panel = document.getElementById("explain-panel");
      var button = document.getElementById("explain-methane-button");
      if (!panel) return;
      panel.open = true;
      if (button) button.click();
      panel.scrollIntoView({ block: "start", behavior: reducedMotion() ? "auto" : "smooth" });
    });
    watch(["methane-display", "pressure-display"], update);
    update();
  }

  // ---- R4-HEMO-7: Calm barn ----
  var CALM_KEY = "herd-calm-barn";

  function storedCalm() {
    try { return localStorage.getItem(CALM_KEY) === "true"; } catch (e) { return false; }
  }

  function storeCalm(on) {
    try {
      if (on) localStorage.setItem(CALM_KEY, "true"); else localStorage.removeItem(CALM_KEY);
    } catch (e) { /* private browsing: the mode just does not persist */ }
  }

  function initCalmBarn() {
    var game = document.getElementById("game");
    var toggle = document.getElementById("calm-barn-toggle");
    var exit = document.getElementById("calm-barn-exit");
    var word = document.getElementById("calm-barn-word");
    if (!game || !toggle) return;
    function setCalm(on) {
      game.classList.toggle("calm-barn-mode", on);
      toggle.setAttribute("aria-pressed", on ? "true" : "false");
      storeCalm(on);
      if (on) { updateWord(); if (exit) exit.focus(); } else { toggle.focus(); }
    }
    // One honest word: the farm is healthy while methane pressure on income is below 25 percent.
    function updateWord() {
      if (!word) return;
      var healthy = !(numberIn(text("pressure-display")) >= 25);
      var next = healthy ? "Healthy farm" : "Methane is rising";
      if (word.textContent !== next) word.textContent = next;
    }
    toggle.addEventListener("click", function () { setCalm(!game.classList.contains("calm-barn-mode")); });
    if (exit) exit.addEventListener("click", function () { setCalm(false); });
    // Settings > Reset to Default also leaves the calm barn.
    document.addEventListener("click", function (e) {
      if (e.target.closest && e.target.closest("#settings-reset-button") && game.classList.contains("calm-barn-mode")) {
        game.classList.remove("calm-barn-mode");
        toggle.setAttribute("aria-pressed", "false");
        storeCalm(false);
      }
    });
    watch(["pressure-display"], updateWord);
    updateWord();
    if (storedCalm()) {
      game.classList.add("calm-barn-mode");
      toggle.setAttribute("aria-pressed", "true");
    }
  }

  // ---- R4-HEMO-10: undo bar for the last lever bought (phone) ----
  // The engine keeps the record (herd_buyundo.py); this bar only shows it and asks for it back.
  function engine(name) {
    try { return window.pyodide && window.pyodide.globals.get(name); } catch (e) { return null; }
  }
  function make(tag, id, className, words) {
    var node = document.createElement(tag);
    if (id) node.id = id;
    if (className) node.className = className;
    if (words) node.textContent = words;
    if (tag === "button") node.type = "button";
    return node;
  }
  function initUndoBar() {
    var bar = make("div", "buy-undo-bar", "buy-undo-bar calm-keep");
    bar.setAttribute("role", "group");
    bar.setAttribute("aria-label", "Take back the last purchase");
    bar.hidden = true;
    var words = make("span", "buy-undo-text");
    words.setAttribute("aria-live", "polite");
    var undo = make("button", "buy-undo-button", "secondary", "Undo");
    bar.appendChild(words);
    bar.appendChild(undo);
    document.body.appendChild(bar);
    function update() {
      var label = engine("buy_undo_label");
      var line = label ? label() : "";
      if (words.textContent !== line) words.textContent = line;
      bar.hidden = !line;
    }
    undo.addEventListener("click", function () {
      var back = engine("on_undo_buy");
      if (back) back();
    });
    watch(["round-display", "funds-display", "herd-display"], update);
    window.herdPhoneRefresh = update;
  }

  // ---- R4-HEMO-5: the baseline comparison as a flip card (phone) ----
  // A tap turns "Your farm" into the unchecked-growth farm (and greys the pasture); another tap turns it back.
  // Both faces only repeat numbers the page already shows, so a blind run stays blind.
  function initFlipCard() {
    var home = document.getElementById("baseline-farm-card");
    if (!home) return;
    var card = make("button", "farm-flip", "farm-flip");
    card.setAttribute("aria-pressed", "false");
    var title = make("strong", "farm-flip-title");
    var numbers = make("span", "farm-flip-numbers", "farm-flip-numbers");
    var hint = make("span", null, "farm-flip-hint");
    card.appendChild(title);
    card.appendChild(numbers);
    card.appendChild(hint);
    home.insertBefore(card, home.firstChild);
    var flipped = false;
    function update() {
      var base = flipped ? "baseline-" : "";
      title.textContent = flipped ? "Unchecked farm: same herd, nothing invested" : "Your farm";
      numbers.textContent = [base + "herd-display", base + "funds-display", base + "methane-display", base + "score-display"].map(text).join("  ·  ");
      hint.textContent = flipped ? "Tap to flip back to your farm" : "Tap to see the unchecked-growth farm";
    }
    card.addEventListener("click", function () {
      flipped = !flipped;
      card.setAttribute("aria-pressed", String(flipped));
      var pasture = document.getElementById("pasture-visual");
      if (pasture) pasture.classList.toggle("pasture-unchecked", flipped);
      if (!reducedMotion()) {
        card.classList.remove("flipping");
        void card.offsetWidth;
        card.classList.add("flipping");
      }
      update();
    });
    watch(["herd-display", "funds-display", "methane-display", "score-display", "baseline-score-display", "baseline-methane-display"], update);
    update();
  }

  // ---- R4-HEMO-6: pull down on the farm, then tick to advance (phone) ----
  // The pull only brings up the tick: nothing advances until it is tapped, and the Advance Round button stays.
  var PULL_PX = 60;
  function initPullToAdvance() {
    var pasture = document.getElementById("pasture-visual");
    var advance = document.getElementById("advance-round-button");
    if (!pasture || !advance) return;
    var bar = make("div", "pull-confirm", "pull-confirm calm-keep");
    bar.setAttribute("role", "group");
    bar.setAttribute("aria-label", "Advance the round?");
    bar.hidden = true;
    var yes = make("button", "pull-confirm-yes", "primary", "\u2713 Advance round");
    var no = make("button", "pull-confirm-no", "secondary", "Not yet");
    bar.appendChild(yes);
    bar.appendChild(no);
    document.body.appendChild(bar);
    var start = null, pulled = 0;
    function reset() { start = null; pulled = 0; pasture.classList.remove("pasture-pulling"); }
    pasture.addEventListener("touchstart", function (e) {
      reset();
      if (e.touches.length === 1) start = { x: e.touches[0].clientX, y: e.touches[0].clientY };
    }, { passive: true });
    pasture.addEventListener("touchmove", function (e) {
      if (!start || e.touches.length !== 1) return;
      var dx = e.touches[0].clientX - start.x, dy = e.touches[0].clientY - start.y;
      if (dy <= 0 || dy < Math.abs(dx)) { pulled = 0; return; }     // an upward or sideways drag scrolls as usual
      e.preventDefault();
      pulled = dy;
      pasture.classList.toggle("pasture-pulling", dy >= PULL_PX);
    }, { passive: false });
    pasture.addEventListener("touchend", function () {
      var far = pulled >= PULL_PX;
      reset();
      if (far && !advance.disabled) { bar.hidden = false; yes.focus({ preventScroll: true }); }
    });
    pasture.addEventListener("touchcancel", reset);
    yes.addEventListener("click", function () { bar.hidden = true; advance.click(); });
    no.addEventListener("click", function () { bar.hidden = true; });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") bar.hidden = true; });
    advance.addEventListener("click", function () { bar.hidden = true; });
  }

  // ---- R4-HEMO-9: the Report Card as a stack of cards (phone) ----
  // The engine writes the four groups (herd_summary.py); this moves between them and keeps your place when the card
  // is written again (it redraws after every action).
  function initReportStack() {
    var panel = document.getElementById("report-card-panel");
    if (!panel) return;
    var at = 0;
    function stack() { return panel.querySelector(".report-stack"); }
    function count() {
      var label = panel.querySelector(".report-count");
      if (label) label.textContent = "Card " + (at + 1) + " of " + panel.querySelectorAll(".report-page").length;
    }
    function show(smooth) {
      var box = stack();
      var page = box && box.querySelectorAll(".report-page")[at];
      if (page) box.scrollTo({ left: page.offsetLeft - box.offsetLeft, behavior: smooth && !reducedMotion() ? "smooth" : "auto" });
      count();
    }
    panel.addEventListener("click", function (e) {
      var button = e.target.closest && e.target.closest("[data-report-step]");
      if (!button) return;
      at = Math.max(0, Math.min(panel.querySelectorAll(".report-page").length - 1, at + Number(button.getAttribute("data-report-step"))));
      show(true);
    });
    // a swipe scrolls the stack itself: read the place back from it ("scroll" does not bubble, hence the capture)
    panel.addEventListener("scroll", function (e) {
      var box = stack();
      if (e.target !== box || !box.clientWidth) return;
      at = Math.round(box.scrollLeft / box.clientWidth);
      count();
    }, true);
    if (window.MutationObserver) new MutationObserver(function () { show(false); }).observe(panel, { childList: true });
  }

  // ---- R4-HEMO-1: the one-thumb view (phone) ----
  // A portrait farm with each lever as a large card under it. A card's Buy button presses the real button (so the x1/x5/Max
  // choice, the limits and any "are you sure" still apply). A long press or "Costs ahead" shows what the next units cost.
  // Swiping a card left to right buys only when the player turns that on (off at first), and the Undo bar takes it back.
  var THUMB_KEY = "herd-thumb-view", SWIPE_KEY = "herd-swipe-buy";
  var LEVERS = [
    { key: "herd", button: "grow-herd-button", name: null, count: "herd-display", note: "grow-consequence-preview" },
    { key: "feed", button: "feed-invest-button", name: "feed-name", count: "feed-count", note: "feed-efficiency" },
    { key: "caps", button: "caps-invest-button", name: "caps-name", count: "caps-count", note: "caps-efficiency" },
    { key: "capture", button: "capture-invest-button", name: "capture-name", count: "capture-count", note: "capture-efficiency" },
    { key: "pivot", button: "plant-pivot-invest-button", name: null, count: "plant-pivot-count", note: "plant-pivot-display" }
  ];
  var SWIPE_PX = 90, HOLD_MS = 500;

  function stored(key) { try { return localStorage.getItem(key) === "true"; } catch (e) { return false; } }
  function store(key, on) {
    try { if (on) localStorage.setItem(key, "true"); else localStorage.removeItem(key); } catch (e) { /* this visit only */ }
  }

  function leverCard(lever, swipeOn) {
    var card = make("article", "thumb-card-" + lever.key, "thumb-card");
    var head = make("h3", null, "thumb-card-name");
    var count = make("p", null, "thumb-card-count");
    var note = make("p", null, "thumb-card-note");
    var buy = make("button", "thumb-buy-" + lever.key, "primary thumb-buy");
    var costs = make("button", "thumb-costs-" + lever.key, "secondary thumb-costs", "Costs ahead");
    var ahead = make("p", null, "thumb-card-ahead");
    ahead.setAttribute("role", "status");
    ahead.hidden = true;
    costs.setAttribute("aria-expanded", "false");
    [head, count, note, buy, costs, ahead].forEach(function (n) { card.appendChild(n); });
    var real = document.getElementById(lever.button);

    function showCosts(show) {
      var line = engine("lever_costs_line");
      ahead.hidden = !show || !line;
      if (!ahead.hidden) ahead.textContent = line(lever.key);
      costs.setAttribute("aria-expanded", String(!ahead.hidden));
    }
    function update() {
      head.textContent = lever.name ? text(lever.name) : (lever.key === "herd" ? "\ud83d\udc04 Herd" : "\ud83c\udf3f Plant-Based Pivot");
      count.textContent = lever.key === "herd" ? text(lever.count) : "Bought: " + (text(lever.count) || "0");
      note.textContent = text(lever.note);
      buy.textContent = real.textContent;
      buy.disabled = real.disabled;
      if (!ahead.hidden) showCosts(true);
    }
    buy.addEventListener("click", function () { real.click(); });
    costs.addEventListener("click", function () { showCosts(ahead.hidden); });
    watch([lever.button, lever.count, lever.note, "funds-display"], update);

    // long press = the cost list; left-to-right swipe = buy, if turned on
    var start = null, timer = 0;
    function drop() { clearTimeout(timer); start = null; card.style.transform = ""; card.classList.remove("thumb-card--ready"); }
    card.addEventListener("touchstart", function (e) {
      drop();
      if (e.touches.length !== 1 || (e.target.closest && e.target.closest("button"))) return;
      start = { x: e.touches[0].clientX, y: e.touches[0].clientY };
      timer = setTimeout(function () { showCosts(true); start = null; }, HOLD_MS);
    }, { passive: true });
    card.addEventListener("touchmove", function (e) {
      if (!start) return;
      var dx = e.touches[0].clientX - start.x, dy = e.touches[0].clientY - start.y;
      if (Math.abs(dx) + Math.abs(dy) > 10) clearTimeout(timer);
      if (!swipeOn() || Math.abs(dy) > 40) { card.style.transform = ""; card.classList.remove("thumb-card--ready"); return; }
      var move = Math.max(0, Math.min(SWIPE_PX + 30, dx));      // rightwards only
      card.style.transform = move > 10 ? "translateX(" + move + "px)" : "";
      card.classList.toggle("thumb-card--ready", move >= SWIPE_PX);
    }, { passive: true });
    card.addEventListener("touchend", function (e) {
      var was = start;
      drop();
      if (!was || !swipeOn() || real.disabled) return;
      var t = e.changedTouches[0];
      if (t.clientX - was.x >= SWIPE_PX && Math.abs(t.clientY - was.y) <= 40) real.click();
    });
    card.addEventListener("touchcancel", drop);
    card.addEventListener("contextmenu", function (e) { e.preventDefault(); });   // a long press is ours here
    update();
    return card;
  }

  function initThumbView() {
    var game = document.getElementById("game");
    var after = document.getElementById("calm-barn-toggle");
    var pasture = document.getElementById("pasture-visual");
    if (!game || !after || !pasture) return;
    var toggle = make("button", "thumb-view-toggle", "secondary thumb-view-toggle calm-keep", "\u261d\ufe0f One-thumb view");
    toggle.setAttribute("aria-pressed", "false");
    var deck = make("div", "thumb-deck", "thumb-deck");
    deck.setAttribute("role", "group");
    deck.setAttribute("aria-label", "Levers");

    var bulk = make("div", null, "thumb-bulk");
    bulk.setAttribute("role", "group");
    bulk.setAttribute("aria-label", "How many each Buy button buys");
    ["1", "5", "max"].forEach(function (mode) {
      var real = document.getElementById("bulk-" + mode + "-button");
      var b = make("button", "thumb-bulk-" + mode, "secondary", mode === "max" ? "Max" : "x" + mode);
      function update() { b.setAttribute("aria-pressed", real.getAttribute("aria-pressed") || "false"); }
      b.addEventListener("click", function () { real.click(); update(); });
      watch(["grow-herd-button"], update);
      update();
      bulk.appendChild(b);
    });
    deck.appendChild(bulk);

    var label = make("label", null, "thumb-swipe-choice");
    var swipe = make("input", "thumb-swipe-checkbox");
    swipe.type = "checkbox";
    swipe.checked = stored(SWIPE_KEY);
    swipe.addEventListener("change", function () { store(SWIPE_KEY, swipe.checked); });
    label.appendChild(swipe);
    label.appendChild(document.createTextNode(" Swipe a card to the right to buy it (Undo takes it back)"));
    deck.appendChild(label);
    LEVERS.forEach(function (lever) { deck.appendChild(leverCard(lever, function () { return swipe.checked; })); });

    after.parentNode.insertBefore(toggle, after);
    pasture.parentNode.insertBefore(deck, pasture.nextSibling);
    function set(on) {
      game.classList.toggle("thumb-mode", on);
      toggle.setAttribute("aria-pressed", String(on));
      toggle.textContent = on ? "Show the whole farm page" : "\u261d\ufe0f One-thumb view";
      store(THUMB_KEY, on);
    }
    toggle.addEventListener("click", function () { set(!game.classList.contains("thumb-mode")); });
    if (stored(THUMB_KEY)) set(true);
  }

  function init() {
    initThumbView();
    initReportStack();
    initFlipCard();
    initPullToAdvance();
    initUndoBar();
    initTopStrip();
    initThermometer();
    initCalmBarn();
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
