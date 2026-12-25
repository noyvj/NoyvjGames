// R4-THMO-7 and R4-THMO-1: the phone's bottom tab bar (style-4-features.css shows it under 600px). "All" is the normal
// page; A, B, C and D show one region at a time, and a sideways swipe moves to the next or the previous tab. D shows
// the worst-case section with its own reveal button, so the bar never reveals Region D for you. The choice is a
// per-device setting in localStorage, never in a save, and nothing in the game changes. Keyboard: the tabs are
// buttons, and the left and right arrow keys move along the bar.
(function () {
  "use strict";
  var KEY = "thaw-focus-region";
  var VALID = ["all", "a", "b", "c", "d"];
  var TARGETS = { a: "status", b: "b-region-card", c: "c-region-card", d: "worst-case-section" };
  // A swipe that starts on one of these belongs to that control (or has a gesture of its own), not to the tabs.
  var OWN_GESTURE = "input, select, textarea, [role='slider'], [data-pts], .log-entry, .board-scroll, " +
    ".mobile-invest-track, #info-page-panel, #landscape-board, #archive-panel";
  var game = document.getElementById("game");
  var bar = document.getElementById("focus-mode-dots");
  var buttons = Array.prototype.slice.call(document.querySelectorAll(".focus-dot[data-region]"));
  if (!game || !bar || !buttons.length) return;
  var root = document.documentElement;
  var phone = window.matchMedia("(max-width: 600px)");
  var current = "all";

  function isPhone() {
    return phone.matches && root.getAttribute("data-layout") !== "pc";
  }

  function read() {
    try {
      var value = window.localStorage.getItem(KEY);
      return VALID.indexOf(value) >= 0 ? value : "all";
    } catch (e) {
      return "all";
    }
  }

  function write(value) {
    try {
      window.localStorage.setItem(KEY, value);
    } catch (e) {
      // The choice just will not survive a reload.
    }
  }

  function setFocus(region) {
    if (VALID.indexOf(region) < 0) region = "all";
    current = region;
    if (region === "all") {
      game.removeAttribute("data-focus");
    } else {
      game.setAttribute("data-focus", region);
    }
    buttons.forEach(function (button) {
      var on = button.getAttribute("data-region") === region;
      button.classList.toggle("focus-dot--active", on);
      button.setAttribute("aria-pressed", on ? "true" : "false");
    });
  }

  function reveal(region) {
    var target = document.getElementById(TARGETS[region] || "");
    if (!target || !isPhone()) return;
    var still = root.getAttribute("data-reduced-motion") === "true" || root.getAttribute("data-lite") === "true" ||
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    target.scrollIntoView({ block: "start", behavior: still ? "auto" : "smooth" });
  }

  function choose(region) {
    setFocus(region);
    write(current);
    reveal(current);
  }

  function step(delta) {
    var next = VALID[VALID.indexOf(current) + delta];
    if (next) choose(next);
  }

  buttons.forEach(function (button) {
    button.addEventListener("click", function () { choose(button.getAttribute("data-region")); });
  });

  bar.addEventListener("keydown", function (event) {
    var delta = event.key === "ArrowRight" ? 1 : event.key === "ArrowLeft" ? -1 : 0;
    if (!delta) return;
    event.preventDefault();
    step(delta);
    var now = bar.querySelector(".focus-dot--active");
    if (now) now.focus();
  });

  var start = null;
  game.addEventListener("touchstart", function (event) {
    start = null;
    if (!isPhone() || event.touches.length !== 1) return;
    var touch = event.touches[0];
    // Starts near a screen edge are the browser's own back and forward swipes.
    if (touch.clientX < 24 || touch.clientX > window.innerWidth - 24) return;
    if (event.target.closest && event.target.closest(OWN_GESTURE)) return;
    start = { x: touch.clientX, y: touch.clientY, at: Date.now() };
  }, { passive: true });
  game.addEventListener("touchend", function (event) {
    if (!start || event.changedTouches.length !== 1 || event.touches.length) return;
    var dx = event.changedTouches[0].clientX - start.x;
    var dy = event.changedTouches[0].clientY - start.y;
    var quick = Date.now() - start.at < 900;
    start = null;
    if (quick && Math.abs(dx) >= 70 && Math.abs(dx) > 2 * Math.abs(dy)) step(dx < 0 ? 1 : -1);
  }, { passive: true });
  game.addEventListener("touchcancel", function () { start = null; }, { passive: true });

  window.ThawFocus = { set: choose, get: function () { return current; } };
  setFocus(read());
})();
