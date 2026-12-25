/* Chronicle, extra part 25: side exercises. The five-card class review. Browser glue only. */
(function () {
  "use strict";

  var A = window.ChronicleApp;
  var $ = A.$, el = A.el, clear = A.clear, act = A.act, announce = A.announce, panel = A.panel,
      button = A.button, claimBlock = A.claimBlock;

  // send one exercise action; the engine's sentence is shown where the player is looking when it is refused
  function ask(request, box) {
    var res = act(request);
    if (res && !res.ok) { box.appendChild(el("p", "note", res.error)); announce(res.error); }
    return !!(res && res.ok);
  }

  function focusFirst(box) {
    var next = box.querySelector("button:not([disabled])");
    if (next) next.focus({ preventScroll: true });
  }

  panel("class-toggle-button", "class-panel", function () {
    var run = A.view.classrun, box = clear($("class-body"));
    function start(label) {
      box.appendChild(button(label, "class-start", function () {
        if (ask({ action: "class_start" }, box)) focusFirst($("class-body"));
      }, "primary"));
    }
    box.appendChild(el("p", "note", "Class reviews finished: " + run.count + "."));
    if (run.finished) {
      box.appendChild(el("p", "checklist-total", "Done: " + run.finished.right + " of " + run.finished.total + " matched the sources."));
      start("Five more cards");
      return;
    }
    var card = run.card;
    if (!card) {
      if (run.can_start) start("Start five cards");
      else box.appendChild(el("p", "note", "Learn a few facts in the other modes first: they become the cards."));
      return;
    }
    box.appendChild(el("p", "note", "Card " + card.n + " of " + card.total));
    box.appendChild(el("p", "class-context", card.context));
    box.appendChild(el("p", "checklist-total", card.prompt));
    var row = el("div", "class-options");
    card.options.forEach(function (o, i) {
      var b = button(o.label, "class-opt-" + i, function () {
        if (!card.answered && ask({ action: "class_answer", choice: o.id }, box)) focusFirst($("class-body"));
      }, "opt-btn");
      if (card.answered) b.disabled = true;
      row.appendChild(b);
    });
    box.appendChild(row);
    if (card.answered) {
      box.appendChild(el("p", "message-line", card.message));
      box.appendChild(button("Next card", "class-next", function () {
        if (ask({ action: "class_next" }, box)) focusFirst($("class-body"));
      }, "primary"));
      if (card.claim) box.appendChild(claimBlock(card.claim, true));
    }
  });

  // what the other parts use (see the File map in CLAUDE.md)
  A.exercise = { ask: ask, focusFirst: focusFirst };
})();
