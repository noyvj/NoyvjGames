/* Robot Script, R4-RSPC-1 (Desktop page): drag an instruction from the palette into the list, drag a step (or a whole block) to reorder
   it, and drop either inside a repeat, until or if block. A marker shows where it will land. Everything also works without dragging: click
   a gap and then an instruction, and each step has a "move to the marked gap" button. Glue only: it sends the same engine actions.
   It talks to the page through events (robotScriptSend, robotScriptRendered). */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT !== "pc") return;
  var program = document.getElementById("program");
  var palette = document.getElementById("palette");
  if (!program || !palette) return;
  var SLOP = 6;
  var drag = null;           // {kind: "new"|"move"|"snippet", value, from, x, y, live, ghost, target}
  var swallowClick = false;

  function send(request) {
    var detail = { request: request, edit: true };
    document.dispatchEvent(new CustomEvent("robotScriptSend", { detail: detail }));
    return detail.result;
  }

  // The gap under the pointer: a gap itself, or the one just before or after the step under it.
  function gapAt(x, y) {
    var under = document.elementFromPoint(x, y);
    if (!under || !program.contains(under)) return null;
    var gap = under.closest(".gap");
    if (gap) return gap;
    var node = under.closest(".node, .block");
    if (node) {
      var row = node.closest("li");
      var box = node.getBoundingClientRect();
      var next = y < box.top + box.height / 2 ? row.previousElementSibling : row.nextElementSibling;
      return next && next.querySelector(":scope > .gap");
    }
    var list = under.closest(".plist");
    var gaps = list ? list.querySelectorAll(":scope > li > .gap") : [];
    return gaps.length ? gaps[gaps.length - 1] : null;
  }

  function mark(gap) {
    Array.prototype.forEach.call(program.querySelectorAll(".gap.drop-here"), function (g) { if (g !== gap) g.classList.remove("drop-here"); });
    if (gap) gap.classList.add("drop-here");
  }

  function start(e, kind, value, label) {
    if (e.button || !e.isPrimary) return;
    drag = { kind: kind, value: value, label: label, id: e.pointerId, x: e.clientX, y: e.clientY, live: false, ghost: null };
  }
  function end(drop) {
    var d = drag;
    drag = null;
    if (!d || !d.live) return;
    d.ghost.remove();
    document.body.classList.remove("rs-dragging");
    var gap = program.querySelector(".gap.drop-here");
    mark(null);
    swallowClick = true;
    setTimeout(function () { swallowClick = false; }, 0);      // the click a drag leaves behind is not a press
    if (!drop || !gap) return;
    var cut = gap.dataset.gap.lastIndexOf(":");
    var list = gap.dataset.gap.slice(0, cut), index = Number(gap.dataset.gap.slice(cut + 1));
    if (d.kind === "move") {
      send({ action: "move_to", at: d.value, list: list, index: index });
      return;
    }
    send({ action: "cursor", list: list, index: index });
    send(d.kind === "new" ? { action: "insert", kind: d.value } : { action: "insert_text", text: d.value });
  }

  palette.addEventListener("pointerdown", function (e) {
    var b = e.target.closest("button");
    if (b && b.getAttribute("aria-disabled") !== "true") start(e, "new", b.dataset.testid.replace("robot-script-add-", ""), b.textContent);
  });
  program.addEventListener("pointerdown", function (e) {
    if (e.target.closest("button, select")) return;
    var node = e.target.closest(".node");
    if (node && node.dataset.a) start(e, "move", node.dataset.a, (node.querySelector(".node-label") || node).textContent);
  });
  // the snippets drawer (pc-snippets.js) marks its draggable entries with data-snippet
  document.addEventListener("pointerdown", function (e) {
    var item = e.target.closest && e.target.closest("[data-snippet]");
    if (item) start(e, "snippet", item.getAttribute("data-snippet"), item.textContent);
  });

  document.addEventListener("pointermove", function (e) {
    if (!drag || e.pointerId !== drag.id) return;
    if (!drag.live) {
      if (Math.hypot(e.clientX - drag.x, e.clientY - drag.y) < SLOP) return;
      drag.live = true;
      drag.ghost = document.createElement("div");
      drag.ghost.className = "drag-ghost";
      drag.ghost.setAttribute("aria-hidden", "true");
      drag.ghost.textContent = drag.label;
      document.body.appendChild(drag.ghost);
      document.body.classList.add("rs-dragging");
    }
    drag.ghost.style.left = (e.clientX + 12) + "px";
    drag.ghost.style.top = (e.clientY + 8) + "px";
    mark(gapAt(e.clientX, e.clientY));
    var box = program.getBoundingClientRect();           // dragging near the edge scrolls a long list
    if (e.clientY > box.bottom - 24) program.scrollTop += 10;
    else if (e.clientY < box.top + 24) program.scrollTop -= 10;
  });
  document.addEventListener("pointerup", function (e) { if (drag && e.pointerId === drag.id) end(true); });
  document.addEventListener("pointercancel", function () { end(false); });
  document.addEventListener("keydown", function (e) {
    if (e.key !== "Escape" || !drag || !drag.live) return;
    e.__pcMenuOpened = true;
    e.stopPropagation();
    end(false);
  }, true);
  document.addEventListener("click", function (e) {
    if (swallowClick) { e.stopPropagation(); e.preventDefault(); swallowClick = false; }
  }, true);

  // The keyboard and click way to move a step anywhere, including into a block: pick the gap, then press this on the step.
  function addButtons() {
    Array.prototype.forEach.call(program.querySelectorAll(".node[data-a]"), function (node) {
      if (node.querySelector(".node-here")) return;
      var b = document.createElement("button");
      b.type = "button";
      b.className = "node-here";
      b.textContent = "⇲";
      b.title = "Move to the marked gap";
      b.setAttribute("aria-label", "Move this step to the marked gap");
      b.addEventListener("click", function () {
        var gap = program.querySelector(".gap.current");
        if (!gap) return;
        var cut = gap.dataset.gap.lastIndexOf(":");
        send({ action: "move_to", at: node.dataset.a, list: gap.dataset.gap.slice(0, cut), index: Number(gap.dataset.gap.slice(cut + 1)) });
      });
      node.insertBefore(b, node.querySelector(".node-x"));
    });
  }
  new MutationObserver(addButtons).observe(program, { childList: true });
  addButtons();
})();
