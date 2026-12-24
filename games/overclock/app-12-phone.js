/* Overclock, part 12: what is different on a phone (the Classic page no wider than 600px). The same ring and rules; only how you touch them changes. Glue only. */
(function () {
  "use strict";

  var A = window.OverclockApp;
  var $ = A.$, el = A.el, setText = A.setText;
  if (window.NOYVJ_LAYOUT === "pc") return;
  var narrow = window.matchMedia("(max-width: 600px)");

  A.isPhone = function () { return narrow.matches; };
  // Tap a slot and then its neighbour, or drag one onto the other.
  A.dragAllowed = A.isPhone;

  function redraw() { if (A.view) A.render(); }
  if (narrow.addEventListener) narrow.addEventListener("change", redraw);
  else if (narrow.addListener) narrow.addListener(redraw);

  // The ring takes the whole width when there is height for it, and shrinks only as far as needed for the fight to fit the screen. It is sized once per fight
  // and screen size, so it never moves under a finger in the middle of a turn.
  var sized = "";
  function fitRing() {
    var ringEl = $("ring");
    if (!A.view || !A.isPhone() || A.view.phase !== "fight" || document.documentElement.getAttribute("data-list-view") === "on") {
      ringEl.style.width = "";
      sized = "";
      return;
    }
    var run = A.view.run;
    var key = [run.sector.id, run.fight_no, window.innerWidth, window.innerHeight, document.documentElement.getAttribute("data-text-scale")].join();
    if (key === sized) return;
    var ad = document.querySelector(".ad-bar");
    document.documentElement.style.setProperty("--dock-h", $("action-main").offsetHeight + "px");
    var dock = $("action-main").offsetHeight + (ad ? ad.offsetHeight : 0);
    var room = window.innerHeight - 52 - $("mission-panel").offsetHeight - dock - 16;
    var width = $("ring-panel").clientWidth;
    ringEl.style.width = Math.max(Math.min(240, width), Math.min(width, room)) + "px";
    sized = key;
  }
  var pending = false;
  function fitSoon() {
    if (pending) return;
    pending = true;
    window.requestAnimationFrame(function () { pending = false; fitRing(); });
  }
  A.fitRing = fitSoon;
  window.addEventListener("resize", fitSoon);
  A.renderers.push(fitSoon);

  // The enemy's moves are a row of cards to swipe through; a tap opens a card into what that move would do to the ring you have now.
  var opened = null, openedFight = "";
  function renderPreview() {
    var box = $("intent-preview");
    var v = A.view;
    var fight = v.run && v.phase !== "cleared" && v.phase !== "map" ? v.run.sector.id + v.run.fight_no + v.phase : "";
    if (fight !== openedFight) { opened = null; openedFight = fight; }
    var buttons = $("intents").querySelectorAll("[data-intent]");
    if (opened !== null && opened >= buttons.length) opened = null;
    Array.prototype.forEach.call(buttons, function (b) { b.setAttribute("aria-expanded", String(Number(b.getAttribute("data-intent")) === opened)); });
    var data = opened === null || !A.isPhone() || !fight ? null : A.peek({ about: "intent", k: opened, overclock: A.ui.overclock });
    box.hidden = !data;
    if (!data) { box.textContent = ""; return; }
    A.fillCard(box, data);
    var close = A.button("intent-close", "Close", function () { var k = opened; opened = null; renderPreview(); var b = $("intents").querySelector('[data-intent="' + k + '"]'); if (b) b.focus(); });
    box.appendChild(close);
  }
  $("intents").addEventListener("click", function (event) {
    var b = event.target.closest("[data-intent]");
    if (!b || !A.isPhone()) return;
    var k = Number(b.getAttribute("data-intent"));
    opened = opened === k ? null : k;
    renderPreview();
  });
  document.addEventListener("keydown", function (event) {
    if (event.key !== "Escape" || opened === null) return;
    opened = null;
    renderPreview();
  });
  A.renderers.push(renderPreview);

  A.renderers.push(function () {
    $("game").setAttribute("data-phone", String(A.isPhone()));
    if (!A.isPhone() || A.view.phase === "cleared") return;
    setText($("ring-help"), A.editing() ? "Slot 1 fires first. Tap two slots, or drag one onto another, to swap them."
      : "Tap a slot then its neighbour, or drag between them. " + A.view.run.swaps_left + " of " + A.view.run.swaps_max + " swaps left.");
  });
})();
