/*
 * Canopy phone features (R4-CAMO). Page-level only: no game state lives here; buttons here press the buttons the
 * game already wires up, or call a named Python function.
 */
(function () {
  "use strict";

  var grid = document.getElementById("plot-grid");
  if (!grid) return;

  function store(key, value) {
    try { window.localStorage.setItem(key, value); } catch (e) { /* storage off */ }
  }
  function stored(key) {
    try { return window.localStorage.getItem(key); } catch (e) { return null; }
  }

  // --- R4-CAMO-3: an optional light buzz for a good action ------------------------------------------------------
  var BUZZ_KEY = "canopy-buzz";

  function buzzSetting() {
    var panel = document.getElementById("settings-panel");
    if (!panel || typeof window.navigator.vibrate !== "function") return; // not supported: no setting, no buzz
    var row = document.createElement("div");
    row.className = "settings-row";
    row.innerHTML = '<label class="settings-checkbox-label" for="buzz-checkbox"><input type="checkbox" id="buzz-checkbox"> ' +
      "Buzz on good actions (a light phone buzz when you replant a plot or catch a golden seedling; off until you turn it on)</label>";
    var reset = document.getElementById("settings-reset-button");
    panel.insertBefore(row, reset ? reset.parentNode : null);
    var box = row.querySelector("input");
    box.checked = stored(BUZZ_KEY) === "true";
    box.addEventListener("change", function () {
      store(BUZZ_KEY, box.checked ? "true" : "false");
      if (box.checked) window.canopyBuzz();
    });
    if (reset) reset.addEventListener("click", function () { box.checked = false; store(BUZZ_KEY, "false"); });
  }

  // game.py calls this after a replant or a caught golden seedling.
  window.canopyBuzz = function () {
    if (stored(BUZZ_KEY) !== "true" || typeof window.navigator.vibrate !== "function") return;
    try { window.navigator.vibrate(25); } catch (e) { /* refused by the browser */ }
  };

  // --- R4-CAMO-4: scroll to the plot the game reopened on -------------------------------------------------------
  function showResumedPlot() {
    var fn = window.pyodide && window.pyodide.globals.get("resumed_plot");
    if (!fn) return false;
    var index = fn();
    var tile = typeof index === "number" ? document.getElementById("plot-" + index) : null;
    if (tile) tile.scrollIntoView({ block: "center", inline: "center" });
    return true;
  }
  var waitForEngine = window.setInterval(function () {
    if (showResumedPlot()) window.clearInterval(waitForEngine);
  }, 300);

  // --- R4-CAMO-5: the three most useful buttons in a thumb arc --------------------------------------------------
  var PHONE = window.matchMedia("(max-width: 640px)");
  var SIDE_KEY = "canopy-arc-side";
  var arc = null;
  var forestInView = true;

  function makeButton(spec, label, name, onClick) {
    var el = document.createElement("button");
    el.type = "button";
    el.id = spec.id;
    el.textContent = label;
    el.setAttribute("aria-label", name);
    el.title = name;
    el.addEventListener("click", onClick);
    return el;
  }

  function press(id) {
    var button = document.getElementById(id);
    if (button && !button.disabled && !button.hidden) button.click();
  }

  function goldenTile() { return grid.querySelector(".plot-golden-seedling"); }

  function setSide(side) {
    arc.setAttribute("data-side", side);
    arc.querySelector("#arc-swap").setAttribute("aria-label",
      "Move these buttons to the " + (side === "right" ? "left" : "right"));
  }

  function mountArc() {
    if (arc || window.NOYVJ_LAYOUT === "pc") return;
    arc = document.createElement("div");
    arc.id = "thumb-arc";
    arc.className = "thumb-arc";
    arc.setAttribute("role", "group");
    arc.setAttribute("aria-label", "Quick actions");
    arc.appendChild(makeButton({ id: "arc-tend" }, "\ud83c\udf3f Tend", "Tend the selected plot", function () { press("tend-button"); }));
    arc.appendChild(makeButton({ id: "arc-golden" }, "\u2728 Golden", "Catch the golden seedling", function () {
      var tile = goldenTile();
      if (tile) tile.click();
    }));
    arc.appendChild(makeButton({ id: "arc-replant" }, "\ud83c\udf31 Replant", "Replant the selected plot", function () { press("replant-button"); }));
    arc.appendChild(makeButton({ id: "arc-swap" }, "\u21c4", "Move these buttons to the other side", function () {
      var side = arc.getAttribute("data-side") === "right" ? "left" : "right";
      store(SIDE_KEY, side);
      setSide(side);
    }));
    document.body.appendChild(arc);
    setSide(stored(SIDE_KEY) === "left" ? "left" : "right");
    document.documentElement.classList.add("canopy-has-arc");
    syncArc();
  }

  function unmountArc() {
    if (arc) arc.remove();
    arc = null;
    document.documentElement.classList.remove("canopy-has-arc");
  }

  // The arc mirrors the real buttons, and only floats while the forest is on screen.
  function syncArc() {
    if (!arc) return;
    var sheet = document.getElementById("plot-sheet");
    arc.hidden = !forestInView || Boolean(sheet && !sheet.hidden);
    [["arc-tend", "tend-button"], ["arc-replant", "replant-button"]].forEach(function (pair) {
      var real = document.getElementById(pair[1]);
      var mine = arc.querySelector("#" + pair[0]);
      mine.disabled = !real || real.disabled;
    });
    var tend = document.getElementById("tend-button");
    var wait = tend && /\((\d+)\)/.exec(tend.textContent);
    arc.querySelector("#arc-tend").textContent = "\ud83c\udf3f Tend" + (wait ? " " + wait[1] : "");
    arc.querySelector("#arc-golden").disabled = !goldenTile();
  }

  function applyArc() {
    if (PHONE.matches) mountArc(); else unmountArc();
  }

  new MutationObserver(syncArc).observe(grid, { childList: true });
  var sheetEl = document.getElementById("plot-sheet");
  if (sheetEl) new MutationObserver(syncArc).observe(sheetEl, { attributes: true, attributeFilter: ["hidden"] });
  if (window.IntersectionObserver) {
    new IntersectionObserver(function (entries) {
      forestInView = entries[entries.length - 1].isIntersecting;
      syncArc();
    }, { rootMargin: "0px 0px -35% 0px" }).observe(grid);
  }
  PHONE.addEventListener("change", applyArc);
  applyArc();

  // --- R4-CAMO-6: the installed app shows the forest's last state before the game boots ---------------------------
  var CARD_KEY = "canopy-summary-v1";

  function installed() {
    return window.navigator.standalone === true || window.matchMedia("(display-mode: standalone)").matches;
  }

  function showSummaryCard() {
    if (!PHONE.matches || !installed()) return;
    var data = null;
    try { data = JSON.parse(stored(CARD_KEY)); } catch (e) { data = null; }
    if (!data || typeof data.standing !== "number") return; // nothing saved yet on this phone
    var card = document.createElement("div");
    card.id = "summary-card";
    card.className = "summary-card";
    card.setAttribute("role", "dialog");
    card.setAttribute("aria-modal", "true");
    card.setAttribute("aria-labelledby", "summary-card-title");
    card.innerHTML = '<div class="summary-card-box"><h2 id="summary-card-title">Your forest, last time</h2>' +
      "<dl><dt>Standing forest value</dt><dd data-part=\"standing\"></dd>" +
      "<dt>Forest health</dt><dd data-part=\"health\"></dd>" +
      "<dt>Next contract</dt><dd data-part=\"contract\"></dd></dl>" +
      '<button type="button">Go to the forest</button></div>';
    function fill(part, text) { card.querySelector('[data-part="' + part + '"]').textContent = text; }
    fill("standing", data.standing.toFixed(1));
    fill("health", Number(data.upright) + " of " + Number(data.plots) + " plots standing");
    fill("contract", typeof data.contract === "string" && data.contract ? data.contract : "No open contract");
    var close = card.querySelector("button");
    function dismiss() {
      card.remove();
      document.removeEventListener("keydown", onKey, true);
    }
    function onKey(e) {
      if (e.key !== "Escape") return;
      e.stopPropagation();
      dismiss();
    }
    close.addEventListener("click", dismiss);
    document.addEventListener("keydown", onKey, true);
    document.body.appendChild(card);
    close.focus();
  }

  function keepSummary() {
    var fn = window.pyodide && window.pyodide.globals.get("summary_card_json");
    if (fn) store(CARD_KEY, fn());
  }
  showSummaryCard();
  // The first write waits, so a signed-in save has had time to load over the fresh forest.
  window.setTimeout(function () {
    keepSummary();
    window.setInterval(keepSummary, 5000);
    document.addEventListener("visibilitychange", function () { if (document.hidden) keepSummary(); });
    window.addEventListener("pagehide", keepSummary);
  }, 12000);

  // --- R4-CAMO-7: the calm bed-time forest ----------------------------------------------------------------------
  var night = null;
  var nightTimer = 0;

  function paintNight() {
    var fn = window.pyodide && window.pyodide.globals.get("night_view_json");
    if (!night || !fn) return;
    var view = JSON.parse(fn());
    var season = night.querySelector(".night-season");
    var value = night.querySelector(".night-value");
    if (season.textContent !== view.season) season.textContent = view.season;
    value.textContent = view.value;
  }

  function closeNight() {
    if (!night) return;
    window.clearInterval(nightTimer);
    night.remove();
    night = null;
    document.removeEventListener("keydown", nightKey, true);
    var opener = document.getElementById("night-forest-button");
    if (opener) opener.focus();
  }

  function nightKey(e) {
    if (e.key === "Tab") { // only one button to reach
      e.preventDefault();
      night.querySelector("button").focus();
      return;
    }
    e.stopPropagation(); // the game's keys do nothing behind the night view
    if (e.key === "Escape") { e.preventDefault(); closeNight(); }
  }

  function openNight() {
    if (night) return;
    night = document.createElement("div");
    night.id = "night-forest";
    night.className = "night-forest";
    night.setAttribute("role", "dialog");
    night.setAttribute("aria-modal", "true");
    night.setAttribute("aria-label", "Night forest");
    var trees = "";
    for (var i = 0; i < 9; i += 1) trees += '<span class="night-tree night-tree--' + i + '"></span>';
    night.innerHTML = '<div class="night-canopy" aria-hidden="true">' + trees + "</div>" +
      '<p class="night-season"></p><p class="night-label">Standing forest</p><p class="night-value"></p>' +
      '<button type="button">Leave the night forest</button>';
    night.querySelector("button").addEventListener("click", closeNight);
    document.body.appendChild(night);
    document.addEventListener("keydown", nightKey, true);
    night.querySelector("button").focus();
    paintNight();
    nightTimer = window.setInterval(paintNight, 2000);
  }

  function addNightButton(tools) {
    var button = makeButton({ id: "night-forest-button" }, "\ud83c\udf19 Night", "Night forest: a calm view to fall asleep to", openNight);
    button.className = "secondary";
    tools.appendChild(button);
  }
  window.addEventListener("canopy-forest-mounted", function (e) { addNightButton(e.detail.tools); });
  var mountedTools = document.getElementById("forest-tools"); // phone-forest.js ran first
  if (mountedTools) addNightButton(mountedTools);
  PHONE.addEventListener("change", function () { if (!PHONE.matches) closeNight(); });

  // --- R4-CAMO-8: the poacher alert as a banner at the screen's edge ---------------------------------------------
  var banner = null;
  var dismissedPoacher = "";

  function buildBanner() {
    banner = document.createElement("div");
    banner.id = "poacher-banner";
    banner.className = "poacher-banner";
    banner.setAttribute("role", "group");
    banner.setAttribute("aria-label", "Poacher alert");
    banner.hidden = true;
    var drive = makeButton({ id: "poacher-drive" }, "", "Drive the poacher off", function () {
      var fn = window.pyodide && window.pyodide.globals.get("hotkey_drive_off_poacher");
      if (fn) fn();
      syncBanner();
    });
    var away = makeButton({ id: "poacher-dismiss" }, "\u2715", "Hide this alert", dismissBanner);
    banner.appendChild(drive);
    banner.appendChild(away);
    // Swiping the banner sideways only puts it away: driving off stays a tap.
    var startX = null;
    banner.addEventListener("touchstart", function (e) { startX = e.touches[0].clientX; }, { passive: true });
    banner.addEventListener("touchend", function (e) {
      if (startX !== null && Math.abs(e.changedTouches[0].clientX - startX) > 60) {
        e.preventDefault();
        dismissBanner();
      }
      startX = null;
    });
    document.body.appendChild(banner);
  }

  function dismissBanner() {
    dismissedPoacher = banner.getAttribute("data-key") || "";
    banner.hidden = true;
  }

  function syncBanner() {
    var fn = window.pyodide && window.pyodide.globals.get("poacher_alert_json");
    if (!fn) return;
    var raw = PHONE.matches ? fn() : "";
    if (!raw) {
      if (banner) banner.hidden = true;
      return;
    }
    var alert = JSON.parse(raw);
    if (!banner) buildBanner();
    banner.setAttribute("data-key", alert.key);
    var drive = banner.querySelector("#poacher-drive");
    drive.textContent = "\ud83e\ude93 Poacher at " + alert.plot + ": tap to drive off (" + alert.ticks + ")";
    drive.setAttribute("aria-label", "Drive the poacher off " + alert.plot);
    banner.hidden = alert.key === dismissedPoacher;
  }
  new MutationObserver(syncBanner).observe(grid, { childList: true });

  // --- R4-CAMO-9: a bottom tab strip, one card-sized screen at a time -------------------------------------------
  var TABS = [
    { id: "plots", icon: "\ud83c\udf33", label: "Plots" },
    { id: "contracts", icon: "\ud83d\udcdc", label: "Contracts" },
    { id: "vault", icon: "\ud83c\udf30", label: "Vault" },
    { id: "almanac", icon: "\ud83d\udcda", label: "Almanac" },
  ];
  var strip = null;
  var activeTab = "plots";
  var plotsScroll = 0;
  var game = document.getElementById("game");

  function panelOf(id) { return document.getElementById(id + "-panel"); }

  function paintTabs() {
    TABS.forEach(function (tab) {
      document.documentElement.classList.toggle("canopy-tab-" + tab.id, activeTab === tab.id && tab.id !== "plots");
      var button = strip && strip.querySelector("#tab-" + tab.id);
      if (!button) return;
      if (tab.id === activeTab) button.setAttribute("aria-current", "page"); else button.removeAttribute("aria-current");
    });
    document.documentElement.classList.toggle("canopy-on-card", activeTab !== "plots");
  }

  function showTab(id) {
    var from = activeTab;
    if (id === from) return;
    if (from === "plots") plotsScroll = window.scrollY;
    activeTab = id;
    TABS.forEach(function (tab) {
      var panel = panelOf(tab.id);
      var toggle = document.getElementById(tab.id + "-toggle-button");
      // The panels' open state belongs to the game, so their own buttons open and close them.
      if (panel && toggle && panel.hidden === (tab.id === id)) toggle.click();
    });
    paintTabs();
    window.scrollTo(0, id === "plots" ? plotsScroll : 0);
  }

  function stepTab(step) {
    var at = TABS.findIndex(function (tab) { return tab.id === activeTab; });
    var next = TABS[at + step];
    if (next) showTab(next.id);
  }

  // A sideways flick moves between cards (it only changes the view). The forest keeps its own gestures.
  var flick = null;
  function flickStart(e) {
    flick = null;
    if (!strip || e.touches.length !== 1 ||
        e.target.closest("input, select, textarea, .forest-viewport, .vault-tree, .forest-log-list, table")) return;
    flick = { x: e.touches[0].clientX, y: e.touches[0].clientY };
  }
  function flickEnd(e) {
    if (!flick) return;
    var dx = e.changedTouches[0].clientX - flick.x;
    var dy = e.changedTouches[0].clientY - flick.y;
    flick = null;
    if (Math.abs(dx) > 70 && Math.abs(dx) > 2 * Math.abs(dy)) stepTab(dx < 0 ? 1 : -1);
  }

  function mountTabs() {
    if (strip || window.NOYVJ_LAYOUT === "pc") return;
    strip = document.createElement("nav");
    strip.id = "tab-strip";
    strip.className = "tab-strip";
    strip.setAttribute("aria-label", "Screens");
    TABS.forEach(function (tab) {
      var button = makeButton({ id: "tab-" + tab.id }, "", tab.label, function () { showTab(tab.id); });
      button.removeAttribute("title");
      button.innerHTML = '<span aria-hidden="true">' + tab.icon + "</span><span>" + tab.label + "</span>";
      strip.appendChild(button);
    });
    document.body.appendChild(strip);
    document.documentElement.classList.add("canopy-has-tabs");
    paintTabs();
  }

  function unmountTabs() {
    if (!strip) return;
    showTab("plots");
    strip.remove();
    strip = null;
    document.documentElement.classList.remove("canopy-has-tabs");
  }

  function applyTabs() {
    if (PHONE.matches) mountTabs(); else unmountTabs();
  }

  // Closing a card with its own button (or Esc) goes back to the plots.
  TABS.slice(1).forEach(function (tab) {
    var panel = panelOf(tab.id);
    if (!panel) return;
    new MutationObserver(function () {
      if (strip && activeTab === tab.id && panel.hidden) { activeTab = "plots"; paintTabs(); }
    }).observe(panel, { attributes: true, attributeFilter: ["hidden"] });
  });
  if (game) {
    game.addEventListener("touchstart", flickStart, { passive: true });
    game.addEventListener("touchend", flickEnd, { passive: true });
  }
  PHONE.addEventListener("change", applyTabs);
  // The panels' buttons work once the engine has loaded.
  var waitForTabs = window.setInterval(function () {
    if (!window.pyodide || !window.pyodide.globals.get("get_state")) return;
    window.clearInterval(waitForTabs);
    applyTabs();
  }, 300);

  buzzSetting();
})();
