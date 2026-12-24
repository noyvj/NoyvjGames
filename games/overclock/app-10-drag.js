/* Overclock, part 10: pointer ways of arranging the ring. A module can be dragged onto another slot (in a fight only a neighbour), with a ring-shaped
   drop zone that shows the Amp and Coolant effects before you let go; picking two slots still does the same. On Desktop the mouse wheel over a slot cycles the modules you own (the [ and ] keys do the same
   for the picked slot). Changing modules is only possible between fights, costs nothing and can always be changed back. Glue only. */
(function () {
  "use strict";

  var A = window.OverclockApp;
  var $ = A.$;
  var PC = window.NOYVJ_LAYOUT === "pc";
  var wheel = 0, lastStep = 0;

  function slotOf(node) {
    var t = node && node.closest ? node.closest("#ring [data-slot]") : null;
    return t ? Number(t.getAttribute("data-slot")) : null;
  }

  // Step the module in a slot to the next (or previous) one you own that there is room for.
  A.cycleModule = function (slot, step) {
    if (!A.editing()) return;
    var hangar = A.view.hangar;
    var current = hangar.ring[slot];
    var owned = hangar.modules.filter(function (m) { return m.owned && (m.id === current || m.used < m.max); });
    if (owned.length < 2) { A.showToast("No other module of yours fits there."); return; }
    var at = owned.map(function (m) { return m.id; }).indexOf(current);
    var next = owned[(at + step + owned.length) % owned.length];
    A.send({ action: "set", slot: slot, module: next.id });
    A.announce(next.name + " in slot " + (slot + 1) + ".");
    var button = $("ring").querySelector('[data-key="slot-' + slot + '"]');
    if (button && A.showCard) A.showCard(button, A.cardFor(button));
  };

  function onWheel(event) {
    var slot = slotOf(event.target);
    if (slot === null || !A.view || !A.editing() || event.ctrlKey) return;
    event.preventDefault();
    wheel += event.deltaY;
    var now = Date.now();
    // A touchpad sends many small movements: one step per notch or per short push.
    if (Math.abs(wheel) < (event.deltaMode ? 1 : 40) || now - lastStep < 140) return;
    var step = wheel > 0 ? 1 : -1;
    wheel = 0;
    lastStep = now;
    A.cycleModule(slot, step);
  }

  function onKey(event) {
    if ((event.key !== "[" && event.key !== "]") || event.ctrlKey || event.metaKey || event.altKey || A.deskBlocked(event)) return;
    if (!A.editing() || A.ui.selected === null) return;
    event.preventDefault();
    A.cycleModule(A.ui.selected, event.key === "]" ? 1 : -1);
  }

  // ---- dragging --------------------------------------------------------------------------------------------------
  var drag = null;                    // {from, module, node, x, y, on, over, ghost}
  var swallowClick = false;

  A.dragAllowed = function () { return PC; };
  A.cancelDrag = function () { finish(false); };

  function canDrop(from, to) {
    var n = A.ringSize();
    if (to === null || to === from) return false;
    if (from === null || A.editing()) return true;
    return A.view.run.swaps_left > 0 && ((from + 1) % n === to || (to + 1) % n === from);
  }

  function clearPreview() {
    Array.prototype.forEach.call($("ring").querySelectorAll(".would-amp, .would-cheap, .drop-over"), function (node) {
      node.classList.remove("would-amp", "would-cheap", "drop-over");
    });
    $("drop-info").hidden = true;
  }

  function preview(to) {
    clearPreview();
    drag.over = to;
    if (to === null || !canDrop(drag.from, to)) return;
    var request = drag.from === null ? { about: "arrange", b: to, module: drag.module } : { about: "arrange", a: drag.from, b: to };
    var data = A.peek(request);
    if (!data) return;
    var slots = $("ring").querySelectorAll("[data-slot]");
    slots[to].classList.add("drop-over");
    data.amp.forEach(function (i) { slots[i].classList.add("would-amp"); });
    data.cheap.forEach(function (i) { slots[i].classList.add("would-cheap"); });
    A.fillCard($("drop-info"), data);
    $("drop-info").hidden = false;
  }

  function begin() {
    drag.on = true;
    A.dragging = true;
    A.hideCard();
    var ghost = drag.node.cloneNode(true);
    ghost.removeAttribute("data-key");
    ghost.removeAttribute("data-slot");
    ghost.className = "drag-ghost";
    ghost.removeAttribute("style");
    ghost.setAttribute("aria-hidden", "true");
    document.body.appendChild(ghost);
    drag.ghost = ghost;
    $("ring").classList.add("dragging");
    Array.prototype.forEach.call($("ring").querySelectorAll("[data-slot]"), function (node) {
      node.classList.toggle("can-drop", canDrop(drag.from, Number(node.getAttribute("data-slot"))));
    });
  }

  function finish(drop) {
    if (!drag) return;
    var done = drag;
    drag = null;
    if (!done.on) return;
    A.dragging = false;
    done.ghost.remove();
    $("ring").classList.remove("dragging");
    Array.prototype.forEach.call($("ring").querySelectorAll(".can-drop"), function (node) { node.classList.remove("can-drop"); });
    clearPreview();
    // The click a browser sends after a drag must not also pick the slot.
    swallowClick = true;
    setTimeout(function () { swallowClick = false; }, 0);
    if (!drop || !canDrop(done.from, done.over)) {
      if (drop && done.over !== null && done.over !== done.from) A.showToast(A.view.run && !A.view.run.swaps_left ? "No swaps left this turn." : "In a fight only neighbours swap.");
      return;
    }
    if (done.from === null) A.send({ action: "set", slot: done.over, module: done.module });
    else A.swapPair(done.from, done.over);
  }

  function onDown(event) {
    if (!A.view || !A.dragAllowed() || event.button !== 0 || A.view.phase === "cleared") return;
    var node = event.target.closest("#ring [data-slot], #shelf [data-module]");
    if (!node) return;
    var from = node.hasAttribute("data-slot") ? Number(node.getAttribute("data-slot")) : null;
    // From the shelf (Desktop only, between fights): a module you own that there is still room for.
    if (from === null && (!PC || !A.editing() || node.getAttribute("aria-disabled") === "true")) return;
    drag = { from: from, module: node.getAttribute("data-module"), node: node, x: event.clientX, y: event.clientY, on: false, over: null, id: event.pointerId };
  }

  function onMove(event) {
    if (!drag || event.pointerId !== drag.id) return;
    if (!drag.on) {
      if (Math.abs(event.clientX - drag.x) + Math.abs(event.clientY - drag.y) < 10) return;
      begin();
    }
    drag.ghost.style.left = event.clientX + "px";
    drag.ghost.style.top = event.clientY + "px";
    var to = slotOf(document.elementFromPoint(event.clientX, event.clientY));
    if (to !== drag.over) preview(to);
  }

  document.addEventListener("pointerdown", onDown);
  window.addEventListener("pointermove", onMove);
  window.addEventListener("pointerup", function (e) { if (drag && e.pointerId === drag.id) finish(true); });
  window.addEventListener("pointercancel", function () { finish(false); });
  document.addEventListener("click", function (e) { if (swallowClick) { e.stopPropagation(); e.preventDefault(); } }, true);
  document.addEventListener("keydown", function (e) {
    if (e.key !== "Escape" || !drag || !drag.on) return;
    finish(false);
    e.__pcMenuOpened = true;
    e.preventDefault();
  }, true);
  document.addEventListener("dragstart", function (e) { if (e.target.closest && e.target.closest("#ring, #shelf")) e.preventDefault(); });
  A.renderers.push(function () { $("ring").classList.toggle("draggable", A.dragAllowed()); });

  if (PC) {
    $("ring").addEventListener("wheel", onWheel, { passive: false });
    document.addEventListener("keydown", onKey);
  }
})();
