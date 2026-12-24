/* Overclock, part 7: the Desktop layout's own keys. Arrows pick a slot, Enter swaps it with the next one, O overclocks and Space ends the turn, so a whole
   fight can be played from the keyboard. The Classic page is untouched. Glue only. */
(function () {
  "use strict";

  var A = window.OverclockApp;
  var $ = A.$;
  var PC = window.NOYVJ_LAYOUT === "pc";
  var ARROWS = { arrowright: 1, arrowdown: 1, arrowleft: -1, arrowup: -1 };

  // Nothing happens while the engine is loading or something is in front of the game. The hover card is not "in front".
  A.deskBlocked = function (event) {
    if (!A.engine || !A.view || A.view.phase === "cleared") return true;
    var t = event.target;
    if (t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.tagName === "SELECT" || t.isContentEditable)) return true;
    return Array.prototype.some.call(document.querySelectorAll('#tutorial-overlay, #opening-screen, [aria-modal="true"]:not([hidden]), .pc-window-frame:not([hidden]), #kb-shortcuts-panel:not([hidden])'), function (node) {
      return node.getClientRects().length > 0;
    });
  };

  A.selectSlot = function (i) {
    A.ui.selected = i;
    A.render();
    A.focusSlot(i);
  };

  // Keys are only taken when the ring (or nothing at all) has the focus, so Enter and Space still press every other button as usual.
  function onRing(node) { return node === document.body || node === document.documentElement || !node || $("ring").contains(node); }

  function onKey(event) {
    if (event.ctrlKey || event.metaKey || event.altKey || event.defaultPrevented || A.deskBlocked(event)) return;
    if (!onRing(document.activeElement)) return;
    var key = event.key === " " ? "space" : event.key.toLowerCase();
    var n = A.ringSize();
    if (ARROWS[key]) {
      var from = A.ui.selected === null ? (ARROWS[key] > 0 ? n - 1 : 0) : A.ui.selected;
      A.selectSlot((from + ARROWS[key] + n) % n);
    } else if (key === "enter") {
      var at = A.ui.selected;
      var focused = document.activeElement && document.activeElement.getAttribute("data-slot");
      if (at === null && focused !== null && focused !== undefined) at = Number(focused);
      if (at === null) return;
      A.swapPair(at, (at + 1) % n);
      A.selectSlot((at + 1) % n);                 // the selection follows the module you moved
    } else if (key === "space") {
      if (A.view.phase !== "fight") return;
      if (!event.repeat) A.fire();
    } else return;
    event.preventDefault();
  }

  // A button presses itself on the release of Space, so that release is swallowed too.
  function onKeyUp(event) {
    if (event.key === " " && $("ring").contains(event.target)) event.preventDefault();
  }

  // Ctrl+Z (Cmd+Z) takes back the last swap of this turn, from anywhere on the page but a text box.
  A.undoSwap = function () {
    if (!A.view || A.view.phase !== "fight") return;
    if (!A.view.run.can_undo) { A.showToast("No swap to take back this turn."); return; }
    A.ui.selected = null;
    A.send({ action: "undo_swap" });
  };

  function onUndo(event) {
    if (!(event.ctrlKey || event.metaKey) || event.shiftKey || event.altKey || event.key.toLowerCase() !== "z" || A.deskBlocked(event)) return;
    event.preventDefault();
    A.undoSwap();
  }

  // The three modules that will reach the top next, updated by every swap. A jam coming this turn is flagged.
  function renderNext() {
    var box = $("next-strip");
    box.hidden = A.view.phase === "cleared";
    if (box.hidden) return;
    var slots = A.ringSlots(), n = slots.length;
    var run = A.view.phase === "fight" ? A.view.run : null;
    var jam = run && !run.decoy && run.intents[0].kind === "jam" ? run.intents[0].value % n : -1;
    var rows = [0, 1, 2].map(function (i) {
      var s = slots[i % n];
      var flag = s.off ? "offline" : jam === i && i > 0 ? "will be jammed" : s.amp ? "boosted" : "";
      return { id: s.id, name: s.name, flag: flag, off: s.off };
    });
    var list = $("next-three");
    A.rebuild(list, JSON.stringify(rows), function () {
      rows.forEach(function (row, i) {
        var li = A.el("li", row.off ? "off" : "");
        li.setAttribute("data-module", row.id);
        li.appendChild(A.glyph(row.id));
        li.appendChild(A.el("span", null, (i + 1) + ". " + row.name));
        if (row.flag) li.appendChild(A.el("span", "next-flag", row.flag));
        list.appendChild(li);
      });
    });
  }
  if (PC) A.renderers.push(renderNext);

  if (PC) {
    document.addEventListener("keydown", onUndo);
    document.addEventListener("keydown", onKey, true);
    document.addEventListener("keyup", onKeyUp, true);
  }
})();
