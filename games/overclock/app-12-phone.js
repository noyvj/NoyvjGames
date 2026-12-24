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
  // ---- the lock-in bar: swaps show at once, but count only once locked in; Undo takes back the last one. Fire waits, so a mis-tap costs nothing. ----
  var locked = 0, lockedTurn = "";
  function lockinOn() { return A.isPhone() && document.documentElement.getAttribute("data-lockin") !== "off"; }
  function pendingSwaps() {
    var v = A.view;
    if (!v || v.phase !== "fight" || !lockinOn() || !v.run.can_undo) return 0;
    return Math.max(0, v.run.swaps_max - v.run.swaps_left - locked);
  }
  A.holdFire = function () {
    if (!pendingSwaps()) return false;
    A.showToast("Lock in your swap, or undo it, before you fire.");
    A.announce("Lock in your swap, or undo it, before you fire.");
    return true;
  };
  function renderLockin() {
    var v = A.view, fight = v.phase === "fight";
    var turn = fight ? [v.run.sector.id, v.run.fight_no, v.run.turns].join() : "";
    if (turn !== lockedTurn) { lockedTurn = turn; locked = 0; }
    if (fight) locked = Math.min(locked, v.run.swaps_max - v.run.swaps_left);
    var pending = pendingSwaps();
    $("dock-row").hidden = !(fight && lockinOn());
    $("lockin-bar").hidden = !pending;
    if (pending) setText($("lockin-text"), pending + (pending === 1 ? " swap" : " swaps") + " waiting");
    var fire = $("fire-button");
    fire.setAttribute("aria-disabled", String(pending > 0));
    setText(fire, pending ? "Lock in first" : "Fire");
    fitSoon();
  }
  $("undo-swap-button").addEventListener("click", function () {
    A.ui.selected = null;
    A.send({ action: "undo_swap" });
    if (!pendingSwaps()) $("fire-button").focus({ preventScroll: true });
  });
  $("lock-button").addEventListener("click", function () {
    locked = A.view.run.swaps_max - A.view.run.swaps_left;
    A.ui.selected = null;
    A.render();
    A.announce("Swaps locked in.");
    $("fire-button").focus({ preventScroll: true });
  });
  A.renderers.push(renderLockin);

  // ---- vibration, where the browser allows it: a thump as the module fires, then pulses that grow longer and more the hotter the reactor is ----
  A.heatBuzz = function (fired, heat, melted) {
    var pattern = [fired ? 35 : 10];
    if (melted) return pattern.concat([50, 60, 40, 100, 40, 160]);
    for (var k = 1; k <= Math.min(5, Math.ceil(heat / 2)); k++) pattern.push(k === 1 ? 70 : 30, 8 + k * 9);
    return pattern;
  };
  A.onFired = function (before, next) {
    var root = document.documentElement;
    if (!A.isPhone() || !navigator.vibrate || root.getAttribute("data-haptics") === "off" || root.getAttribute("data-reduced-motion") === "true") return;
    var heat = next.run && next.phase !== "cleared" ? next.run.heat : 0;
    var melted = Boolean(next.run && next.run.log.some(function (line) { return line.indexOf("Meltdown") === 0; }));
    try { navigator.vibrate(A.heatBuzz(!before.slots[0].off, heat, melted)); } catch (e) { /* a buzz is only a nicety */ }
  };
  if (!navigator.vibrate) $("haptics-row").hidden = true;

  // ---- fast fights: nothing moves and a turn is told in one line of results, in the thumb bar, instead of the list ----
  function fast() { return A.isPhone() && document.documentElement.getAttribute("data-fast") === "on"; }
  var result = null;
  var buzz = A.onFired;
  A.onFired = function (before, next) {
    buzz(before, next);
    var after = next.phase === "cleared" ? null : next.run;
    var hit = after && after.fight_no === before.fight_no ? before.enemy.hp - after.enemy.hp : before.enemy.hp;
    result = next.phase === "cleared" ? "Sector clear, score " + next.result.score + "."
      : after.fight_no !== before.fight_no ? before.enemy.name + " is down. Next: " + after.enemy.name + "."
        : "Turn " + after.turns + ": hit " + Math.max(0, hit) + ", took " + Math.max(0, before.hull - after.hull) + ", heat " + after.heat + (next.phase === "lost" ? ". Hull gave out." : ".");
    renderFast();
  };
  function renderFast() {
    var v = A.view;
    if (!v.run || v.phase === "map" || v.run.turns === 0 && v.run.fight_no === 1 && v.phase === "refit") result = null;
    $("game").classList.toggle("fast-fights", fast());
    $("fast-result").hidden = !fast() || !result || v.phase === "cleared";
    setText($("fast-result"), result || "");
  }
  A.renderers.push(renderFast);
  document.addEventListener("overclock-settings", redraw);
  function fitRing() {
    var ringEl = $("ring");
    if (!A.view || !A.isPhone() || A.view.phase !== "fight" || document.documentElement.getAttribute("data-list-view") === "on") {
      ringEl.style.width = "";
      sized = "";
      return;
    }
    var run = A.view.run;
    var key = [run.sector.id, run.fight_no, $("action-main").offsetHeight, window.innerWidth, window.innerHeight, document.documentElement.getAttribute("data-text-scale")].join();
    if (key === sized) return;
    var ad = document.querySelector(".ad-bar");
    document.documentElement.style.setProperty("--dock-h", $("action-main").offsetHeight + "px");
    var dock = $("action-main").offsetHeight + (ad ? ad.offsetHeight : 0);
    var room = window.innerHeight - 52 - $("mission-panel").offsetHeight - dock - 16;
    var width = $("ring-panel").clientWidth;
    // Never so small that the slots crowd each other: an eight slot ship needs the whole of a narrow screen.
    var floor = Math.min(width, A.ringSize() > 6 ? 300 : 250);
    ringEl.style.width = Math.max(floor, Math.min(width, room)) + "px";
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
