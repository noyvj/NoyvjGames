/* Signal, part 5 (loads before app.js): phone-only gestures. R4-SIMO-3 (tap pings, hold marks, a Settings option)
   and R4-SIMO-7 (Today, Archive and Practice as three full-screen tabs you can swipe between). */
(function () {
  "use strict";

  var A = window.SignalPage;
  var $ = A.$, lsGet = A.lsGet, lsSet = A.lsSet, openArchive = A.openArchive, renderStatus = A.renderStatus,
      saveResumeState = A.saveResumeState, setMessage = A.setMessage, utcToday = A.utcToday;

  // ---- hold to mark (R4-SIMO-3) ----------------------------------------------------------------------------
  // Off by default and kept on this device. With it on, a tap still uses the tool (Ping unless you switch), and holding a
  // tile with a finger marks or unmarks it, in place of the radial menu. The tool buttons and Space stay as other ways in.
  var HOLD_KEY = "signal-hold-mark";
  var HOLD_MS = 450;
  var timer = null, held = null, swallowClick = false, lastPointer = "";

  function holdMarks() { return lsGet(HOLD_KEY) === "on"; }

  function cancelHold() { clearTimeout(timer); timer = null; held = null; }

  function fireHold() {
    var cell = held && held.cell;
    cancelHold();
    if (!cell || !A.view || A.view.status !== "inprogress") return;
    swallowClick = true;   // lifting the finger must not ping the tile that was just marked
    A.cursor = { r: Number(cell.getAttribute("data-r")), c: Number(cell.getAttribute("data-c")) };
    saveResumeState();
    if (navigator.vibrate && document.documentElement.getAttribute("data-reduced-motion") !== "true") navigator.vibrate(30);
    A.act({ action: "mark", r: A.cursor.r, c: A.cursor.c });
  }

  function wireHold(board) {
    board.addEventListener("pointerdown", function (ev) {
      lastPointer = ev.pointerType;
      swallowClick = false;
      cancelHold();
      if (ev.pointerType !== "touch" || !ev.isPrimary || !holdMarks()) return;
      var cell = ev.target.closest(".cell");
      if (!cell) return;
      held = { cell: cell, x: ev.clientX, y: ev.clientY };
      timer = setTimeout(fireHold, HOLD_MS);
    }, true);
    board.addEventListener("pointermove", function (ev) {
      if (held && (Math.abs(ev.clientX - held.x) > 12 || Math.abs(ev.clientY - held.y) > 12)) cancelHold();
    });
    ["pointerup", "pointercancel"].forEach(function (name) { board.addEventListener(name, cancelHold); });
    document.addEventListener("pointerdown", function (ev) { if (!ev.isPrimary) cancelHold(); });   // a second finger is a pinch
    board.addEventListener("click", function (ev) {
      if (!swallowClick) return;
      swallowClick = false;
      ev.stopPropagation();
      ev.preventDefault();
    }, true);
    // A long press also raises "contextmenu" on many phones, which would mark a second time.
    board.addEventListener("contextmenu", function (ev) {
      if (lastPointer !== "touch" || !holdMarks()) return;
      ev.preventDefault();
      ev.stopPropagation();
      if (held) fireHold();
    }, true);
  }

  function wireHoldSetting() {
    var box = $("hold-mark-checkbox");
    if (!box) return;
    box.checked = holdMarks();
    box.addEventListener("change", function () {
      lsSet(HOLD_KEY, box.checked ? "on" : "off");
      if (box.checked && A.view) { A.tool = "ping"; saveResumeState(); renderStatus(); }
      setMessage(box.checked ? "Tap a tile to ping it; hold it to mark it." : "Holding a tile opens the small menu again.");
    });
    $("display-reset-button").addEventListener("click", function () { lsSet(HOLD_KEY, "off"); box.checked = false; });
  }

  // ---- Today / Archive / Practice tabs (R4-SIMO-7) -----------------------------------------------------------
  // Phone widths only. The three tabs reuse the page's own controls: style.css hides what a tab does not need, from
  // the body's data-phone-tab (and data-phone-calendar while the Archive tab shows the month). Swiping sideways moves one
  // tab; the tab buttons (and the left and right arrow keys on them) do the same without a swipe.
  var TABS = [["today", "Today"], ["archive", "Archive"], ["practice", "Practice"]];
  var narrow = null, bar = null, currentTab = "today", lastDaily = "easy", sessionType = "", swipedAt = 0;

  function phoneOn() { return Boolean(narrow && narrow.matches); }

  function paintTabs() {
    var body = document.body;
    if (!phoneOn()) { body.removeAttribute("data-phone-tab"); body.removeAttribute("data-phone-calendar"); return; }
    body.setAttribute("data-phone-tab", currentTab);
    body.toggleAttribute("data-phone-calendar", currentTab === "archive" && !$("archive-panel").hidden);
    var buttons = bar.querySelectorAll("[role=tab]");
    for (var i = 0; i < buttons.length; i++) {
      var on = buttons[i].getAttribute("data-phone-tab-button") === currentTab;
      buttons[i].setAttribute("aria-selected", String(on));
      buttons[i].tabIndex = on ? 0 : -1;
    }
  }

  function showTab(tab) {
    currentTab = tab;
    var panel = $("archive-panel");
    var type = A.view && A.view.session.type;
    if (tab === "archive") {
      panel.hidden = false;
      openArchive();
    } else {
      panel.hidden = true;
      if (tab === "today") {
        $("practice-controls").hidden = true;
        if (type !== "daily") A.act({ action: "open", date: utcToday(), mode: lastDaily });
      } else {
        document.querySelector('[data-mode-tab="practice"]').click();   // app.js: resumes or starts a practice puzzle
      }
    }
    paintTabs();
    window.scrollTo(0, 0);
  }

  function step(by) {
    var at = TABS.map(function (t) { return t[0]; }).indexOf(currentTab);
    var next = TABS[at + by];
    if (!next) return false;
    showTab(next[0]);
    var game = $("game");
    game.classList.remove("swipe-left", "swipe-right");
    if (document.documentElement.getAttribute("data-reduced-motion") !== "true") {
      void game.offsetWidth;   // restart the slide
      game.classList.add(by > 0 ? "swipe-left" : "swipe-right");
    }
    return true;
  }

  // The puzzle on screen can change on its own (a calendar day, a challenge link, a loaded save): follow it.
  function followSession() {
    if (!A.view) return;
    var s = A.view.session;
    if (s.type === "daily") lastDaily = s.mode;
    var key = s.type + ":" + (s.type === "practice" ? s.code : s.date + ":" + s.mode);
    if (key === sessionType) return;
    sessionType = key;
    if (s.type === "practice") $("practice-controls").hidden = false;
    currentTab = s.type === "daily" ? "today" : s.type;
    paintTabs();
  }

  function scrollsSideways(node) {
    for (; node && node !== document.body; node = node.parentElement) {
      if (node.scrollWidth > node.clientWidth + 2 && /(auto|scroll)/.test(getComputedStyle(node).overflowX)) return true;
    }
    return false;
  }

  function wireSwipe(game) {
    var start = null;
    game.addEventListener("touchstart", function (e) {
      start = null;
      if (!phoneOn() || e.touches.length !== 1) return;
      var t = e.target;
      if (t.closest("input, textarea, select, #radial-menu, #action-bar") || scrollsSideways(t)) return;
      var zoom = parseFloat(lsGet("signal-zoom-scale") || "1");
      if (zoom !== 1 && !isNaN(zoom) && t.closest("#board")) return;   // a zoomed board is for looking around
      start = { x: e.touches[0].clientX, y: e.touches[0].clientY, at: Date.now() };
    }, { passive: true });
    game.addEventListener("touchmove", function (e) { if (e.touches.length !== 1) start = null; }, { passive: true });
    game.addEventListener("touchcancel", function () { start = null; });
    game.addEventListener("touchend", function (e) {
      if (!start) return;
      var dx = e.changedTouches[0].clientX - start.x;
      var dy = e.changedTouches[0].clientY - start.y;
      var quick = Date.now() - start.at < 700;
      start = null;
      var menu = document.getElementById("radial-menu");   // built by app.js on phones
      if (!quick || Math.abs(dx) < 60 || Math.abs(dx) < 2 * Math.abs(dy) || (menu && menu.style.display === "flex")) return;
      if (step(dx < 0 ? 1 : -1)) swipedAt = Date.now();
    });
    game.addEventListener("click", function (e) {   // a swipe that began on a tile must not ping it
      if (Date.now() - swipedAt < 350 && e.target.closest("#board")) { e.stopPropagation(); e.preventDefault(); }
    }, true);
  }

  function wireTabs() {
    if (window.SIGNAL_PC_TUTORIAL_STEPS || !window.matchMedia) return;   // the Desktop page has its own layout
    narrow = window.matchMedia("(max-width: 600px)");
    var game = $("game");
    bar = document.createElement("div");
    bar.id = "phone-tabs";
    bar.setAttribute("role", "tablist");
    bar.setAttribute("aria-label", "Today, Archive or Practice. Swipe sideways to move between them.");
    TABS.forEach(function (tab) {
      var b = document.createElement("button");
      b.type = "button";
      b.setAttribute("role", "tab");
      b.setAttribute("data-phone-tab-button", tab[0]);
      b.textContent = tab[1];
      b.addEventListener("click", function () { showTab(tab[0]); });
      bar.appendChild(b);
    });
    bar.addEventListener("keydown", function (e) {
      if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
      e.preventDefault();
      step(e.key === "ArrowRight" ? 1 : -1);
      bar.querySelector('[aria-selected="true"]').focus();
    });
    game.insertBefore(bar, game.querySelector(".game-toolbar"));
    wireSwipe(game);
    new MutationObserver(followSession).observe($("session-line"), { childList: true, characterData: true, subtree: true });
    new MutationObserver(function () {
      if (!$("archive-panel").hidden) currentTab = "archive";
      paintTabs();
    }).observe($("archive-panel"), { attributes: true, attributeFilter: ["hidden"] });
    narrow.addEventListener("change", paintTabs);
    followSession();
    paintTabs();
  }

  function start() {
    wireHold($("board"));
    wireHoldSetting();
    wireTabs();
  }

  // what the other parts use (see the File map in CLAUDE.md)
  A.holdMarks = holdMarks;

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
