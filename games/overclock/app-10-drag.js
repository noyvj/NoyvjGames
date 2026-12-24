/* Overclock, part 10: pointer ways of arranging the ring. On Desktop the mouse wheel over a slot cycles the modules you own (the [ and ] keys do the same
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

  if (PC) {
    $("ring").addEventListener("wheel", onWheel, { passive: false });
    document.addEventListener("keydown", onKey);
  }
})();
