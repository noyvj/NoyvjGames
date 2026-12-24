/* Robot Script -- R4-RSMO-3: on an upright phone the screen is split, the room on top and your list below, with a divider
 * you drag to choose how much of each you see. The divider also takes the arrow keys, and the two buttons beside it do the
 * same with a tap. The choice is kept on this device only; it never touches a save. Elsewhere (wide screens, a phone on its
 * side, the Desktop boot) the page is left exactly as it was: the moved elements go back to where they came from. */
(function () {
  "use strict";
  var KEY = "robot-script:split";
  var PHONE = "(max-width: 600px) and (orientation: portrait)";
  var MIN = 25, MAX = 80, STEP = 5, DEFAULT = 55;
  var TOTAL_VH = 60;                               // the room and the list share this much of the screen height
  var MOVED = ["size-line", "routine-tabs", "program"];

  function load() {
    var v;
    try { v = Number(localStorage.getItem(KEY)); } catch (e) { v = 0; }
    return v >= MIN && v <= MAX ? v : DEFAULT;
  }

  function start() {
    var holder = document.getElementById("room-holder");
    if (!holder || !document.getElementById("program")) return;
    if (document.documentElement.getAttribute("data-layout") === "pc" || !window.matchMedia) return;
    var share = load(), on = false, marks = [], drag = null;

    var bar = document.createElement("div");
    bar.id = "split-bar";
    bar.className = "split-bar";
    function sizeButton(id, text, label, delta) {
      var b = document.createElement("button");
      b.type = "button";
      b.id = id;
      b.textContent = text;
      b.setAttribute("aria-label", label);
      b.addEventListener("click", function () { set(share + delta, true); });
      return b;
    }
    var handle = document.createElement("div");
    handle.id = "split-divider";
    handle.className = "split-divider";
    handle.tabIndex = 0;
    handle.setAttribute("role", "separator");
    handle.setAttribute("aria-orientation", "horizontal");
    handle.setAttribute("aria-label", "Room and list divider. Drag it, or use the up and down arrow keys.");
    handle.setAttribute("aria-valuemin", String(MIN));
    handle.setAttribute("aria-valuemax", String(MAX));
    handle.textContent = "drag";
    bar.appendChild(sizeButton("split-list-button", "List +", "Show more of the list", -STEP * 2));
    bar.appendChild(handle);
    bar.appendChild(sizeButton("split-room-button", "Room +", "Show more of the room", STEP * 2));

    function set(value, keep) {
      share = Math.max(MIN, Math.min(MAX, Math.round(value)));
      var root = document.documentElement.style;
      root.setProperty("--split-room", (TOTAL_VH * share / 100).toFixed(1) + "vh");
      root.setProperty("--split-list", (TOTAL_VH * (100 - share) / 100).toFixed(1) + "vh");
      handle.setAttribute("aria-valuenow", String(share));
      handle.setAttribute("aria-valuetext", "Room " + share + " percent, list " + (100 - share) + " percent");
      if (keep) { try { localStorage.setItem(KEY, String(share)); } catch (e) { /* convenience only */ } }
    }

    handle.addEventListener("pointerdown", function (e) {
      drag = { id: e.pointerId, y: e.clientY, share: share };
      try { handle.setPointerCapture(e.pointerId); } catch (err) { /* only keeps the drag alive off the handle */ }
      e.preventDefault();
    });
    handle.addEventListener("pointermove", function (e) {
      if (!drag || e.pointerId !== drag.id) return;
      set(drag.share + (e.clientY - drag.y) * 100 / (window.innerHeight * TOTAL_VH / 100), false);
    });
    function drop(e) { if (drag && e.pointerId === drag.id) { drag = null; set(share, true); } }
    handle.addEventListener("pointerup", drop);
    handle.addEventListener("pointercancel", drop);
    handle.addEventListener("keydown", function (e) {
      var to = { ArrowUp: share - STEP, ArrowDown: share + STEP, Home: MIN, End: MAX }[e.key];
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); e.stopPropagation(); return; }   // Enter must not run the list
      if (to === undefined) return;
      e.preventDefault();
      e.stopPropagation();
      set(to, true);
    });

    function apply(want) {
      if (want === on) return;
      on = want;
      if (on) {
        var after = document.getElementById("zoom-fit-button") || holder;
        after.parentNode.insertBefore(bar, after.nextSibling);
        var last = bar;
        MOVED.forEach(function (id) {
          var node = document.getElementById(id);
          var mark = document.createComment("split:" + id);
          node.parentNode.insertBefore(mark, node);
          marks.push([mark, node]);
          last.parentNode.insertBefore(node, last.nextSibling);
          last = node;
        });
        set(share, false);
      } else {
        marks.forEach(function (pair) { pair[0].parentNode.replaceChild(pair[1], pair[0]); });
        marks = [];
        bar.parentNode.removeChild(bar);
      }
      document.documentElement.toggleAttribute("data-split", on);
    }

    var query = window.matchMedia(PHONE);
    apply(query.matches);
    if (query.addEventListener) query.addEventListener("change", function (e) { apply(e.matches); });
    else if (query.addListener) query.addListener(function (e) { apply(e.matches); });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
