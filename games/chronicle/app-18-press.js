/* Chronicle, extra part 18: long press on a phone. On a claim it opens the claim's sources in the bottom sheet. */
(function () {
  "use strict";

  var A = window.ChronicleApp;
  var el = A.el, act = A.act, kit = A.kit, openSheet = A.openSheet, closeSheet = A.closeSheet, addNote = A.addNote;
  var HOLD_MS = 500;
  var handlers = [];       // [selector, function(node)], first match wins

  function onLongPress(selector, fn) { handlers.push([selector, fn]); }

  function sourcesSheet(claim) {
    if (!claim.viewed) { claim.viewed = true; act({ action: "view_claim", set: claim.set, claim: claim.id }, { render: false }); }
    openSheet("Sources", function (body) {
      body.appendChild(el("span", "conf " + claim.confidence, claim.symbol + " " + claim.confidence_label));
      body.appendChild(el("p", null, claim.text));
      var list = el("ol", "source-list");
      claim.sources.forEach(function (s) {
        var li = el("li");
        var a = el("a", null, s.title);
        a.href = s.url; a.target = "_blank"; a.rel = "noopener noreferrer";
        li.appendChild(a);
        li.appendChild(el("span", "source-meta", s.institution + " \u00b7 read " + s.read));
        if (s.note) li.appendChild(el("span", "source-meta", "Confirms: " + s.note));
        list.appendChild(li);
      });
      body.appendChild(list);
      var note = el("button", "small-btn", "Add note");
      note.type = "button";
      note.addEventListener("click", function () { closeSheet(); addNote(claim); });
      body.appendChild(note);
      return null;
    });
  }

  function match(target) {
    for (var i = 0; i < handlers.length; i++) {
      var node = target.closest ? target.closest(handlers[i][0]) : null;
      if (node) return { node: node, fn: handlers[i][1] };
    }
    return null;
  }

  var timer = null, from = null, fired = false;
  function cancel() { clearTimeout(timer); timer = null; }
  document.addEventListener("pointerdown", function (ev) {
    cancel();
    fired = false;
    if (ev.pointerType === "mouse" && !kit.isPhone()) return;
    if (!kit.isPhone() || ev.target.closest("a, input, textarea, select, summary, .sheet, .swipe-card")) return;
    var hit = match(ev.target);
    if (!hit) return;
    from = [ev.clientX, ev.clientY];
    timer = setTimeout(function () { fired = true; hit.fn(hit.node); }, HOLD_MS);
  });
  document.addEventListener("pointermove", function (ev) {
    if (timer && Math.abs(ev.clientX - from[0]) + Math.abs(ev.clientY - from[1]) > 12) cancel();
  });
  document.addEventListener("pointerup", cancel);
  document.addEventListener("pointercancel", cancel);
  // the tap that ends a long press must not also act on what is underneath
  document.addEventListener("click", function (ev) { if (fired) { fired = false; ev.stopPropagation(); ev.preventDefault(); } }, true);
  document.addEventListener("contextmenu", function (ev) { if (kit.isPhone() && match(ev.target) && !ev.target.closest("a")) ev.preventDefault(); });

  onLongPress(".claim", function (node) { if (node.chronicleClaim) sourcesSheet(node.chronicleClaim); });

  // what the other parts use (see the File map in CLAUDE.md)
  A.onLongPress = onLongPress; A.sourcesSheet = sourcesSheet;
})();
