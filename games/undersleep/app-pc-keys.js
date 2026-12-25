/* Undersleep, Desktop layout only: arrows nudge the block in hand (Shift for an hour), and Tab on the ring or strip picks the next
   block. Tab leaves the ring after the last block, so focus is never trapped. Glue only. */
(function () {
  "use strict";

  if (window.NOYVJ_LAYOUT !== "pc") return;
  var A = window.UndersleepApp;
  var $ = A.$;

  var surfaces = [$("ring-holder"), $("strip-holder")];
  surfaces.forEach(function (node) {
    node.tabIndex = 0;
    node.setAttribute("role", "group");
    node.setAttribute("aria-label", "Your day. Tab picks the next block, Left and Right move it by 15 minutes, Shift adds an hour, Escape lets go.");
  });

  function movable() {
    return A.view.blocks.filter(function (b) { return b.i >= 0; });       // already in order of start time
  }
  function select(block) {
    A.selected = block ? block.i : null;
    A.send({ action: "open" });
    if (block) A.announce(block.label + " " + block.time + " picked.");
  }

  surfaces.forEach(function (node) {
    node.addEventListener("keydown", function (event) {
      if (event.key !== "Tab" || !A.view || event.ctrlKey || event.metaKey || event.altKey) return;
      var list = movable();
      var at = list.map(function (b) { return b.i; }).indexOf(A.selected);
      var next = event.shiftKey ? (at === -1 ? list.length - 1 : at - 1) : at + 1;
      if (next < 0 || next >= list.length) return;           // past the end: let Tab move on
      event.preventDefault();
      select(list[next]);
    });
  });

  document.addEventListener("keydown", function (event) {
    if (!A.view || event.defaultPrevented || A.selected === null || event.ctrlKey || event.metaKey || event.altKey) return;
    var target = event.target;
    if (/INPUT|SELECT|TEXTAREA/.test(target.tagName) || (target.closest && target.closest("#block-menu, #week-panel, .pc-window:not([hidden])"))) return;
    if (event.key === "Escape" && surfaces.indexOf(target) !== -1) {
      event.preventDefault();
      event.stopPropagation();
      select(null);
    } else if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
      event.preventDefault();
      var by = (event.key === "ArrowLeft" ? -1 : 1) * (event.shiftKey ? 4 : 1);
      var result = A.send({ action: "nudge", i: A.selected, by: by });
      if (result && !result.ok) A.showToast(result.message);
    }
  });
  // Escape on the ring lets go of the block, rather than opening the Desktop menu (which listens in the capture phase).
  window.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && A.view && A.selected !== null && surfaces.indexOf(event.target) !== -1) {
      event.preventDefault();
      event.stopPropagation();
      select(null);
    }
  }, true);
})();
