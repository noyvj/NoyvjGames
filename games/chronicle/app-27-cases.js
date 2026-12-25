/* Chronicle, extra part 27: the shortest chain between two moments, the case file, and the timeline for two friends. Browser glue only. */
(function () {
  "use strict";

  var A = window.ChronicleApp;
  var $ = A.$, el = A.el, clear = A.clear, panel = A.panel, button = A.button, exercise = A.exercise;

  var MEDALS = { gold: "\u2605\u2605\u2605 Gold: the shortest way", silver: "\u2605\u2605 Silver: one step longer", bronze: "\u2605 Bronze: you got there" };

  var holding = null;           // the card of yours picked up on the shared timeline
  function pairAsk(request) {
    var res = A.act(request);
    $("pair-error").textContent = res && !res.ok ? res.error : "";
    return !!(res && res.ok);
  }

  var drawPair = panel("pair-toggle-button", "pair-panel", function () {
    var p = A.view.pair, box = clear($("pair-body"));
    box.appendChild(el("p", "note", "Shared timelines solved: " + p.count + "."));
    if (!p.slots) return;
    var seats = el("div", "builder");
    seats.appendChild(el("span", null, "I am"));
    [1, 2].forEach(function (n) {
      var b = button("Player " + n, "pair-seat-" + n, function () { holding = null; pairAsk({ action: "pair_seat", seat: n }); });
      b.setAttribute("aria-pressed", String(p.seat === n));
      b.disabled = p.solved;
      seats.appendChild(b);
    });
    box.appendChild(seats);
    var ol = el("ol", "pair-slots");
    p.slots.forEach(function (s) {
      var li = el("li");
      var label = s.title ? (s.locked ? "\u2714 " : "") + s.title + (s.mine ? " (yours)" : " (friend's)") : "Empty place " + (s.n + 1) + ", earlier to later";
      var b = button(label, "pair-slot-" + s.n, function () {
        if (s.card === null) {
          if (holding !== null && pairAsk({ action: "pair_place", card: holding, slot: s.n })) holding = null;
          else if (holding === null) $("pair-error").textContent = "Pick up one of your cards first.";
          drawPair();
        } else if (s.mine && !s.locked) pairAsk({ action: "pair_take", slot: s.n });
      }, "opt-btn");
      b.disabled = p.solved || (s.card !== null && (s.locked || !s.mine));
      li.appendChild(b);
      ol.appendChild(li);
    });
    box.appendChild(ol);
    var hand = el("div", "class-options");
    p.cards.filter(function (c) { return c.mine && !c.placed; }).forEach(function (c) {
      var b = button("Your card: " + c.title, "pair-card-" + c.n, function () { holding = holding === c.n ? null : c.n; drawPair(); var again = $("pair-body").querySelector('[data-fk="pair-card-' + c.n + '"]'); if (again) again.focus(); }, "opt-btn");
      b.setAttribute("aria-pressed", String(holding === c.n));
      hand.appendChild(b);
    });
    box.appendChild(hand);
    if (p.full && !p.solved) box.appendChild(button("Check our order", "pair-check", function () { pairAsk({ action: "pair_check" }); }, "primary"));
    if (p.message) box.appendChild(el("p", "message-line", p.message));
    box.appendChild(el("p", "note", "Your code to send:"));
    box.appendChild(el("p", "pair-code", p.code));
    box.appendChild(button("Copy code", "pair-copy", function () {
      var fail = function () { $("pair-error").textContent = "Select the code above and copy it by hand."; };
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(p.code).then(function () { $("pair-error").textContent = "Code copied."; }, fail);
      else fail();
    }));
  });
  $("pair-new-button").addEventListener("click", function () { holding = null; pairAsk({ action: "pair_new" }); });
  function join() {
    holding = null;
    if (pairAsk({ action: "pair_join", code: $("pair-code-input").value })) $("pair-code-input").value = "";
  }
  $("pair-join-button").addEventListener("click", join);
  $("pair-code-input").addEventListener("keydown", function (ev) { if (ev.key === "Enter") join(); });

  panel("case-toggle-button", "case-panel", function () {
    var c = A.view["case"], box = clear($("case-body"));
    box.appendChild(el("p", "note", "Cases closed: " + c.count + "."));
    if (c.suspects) {
      var clues = el("div", "case-clues");
      c.clues.forEach(function (clue) {
        if (clue.text) clues.appendChild(el("p", "case-clue", clue.heading + ": " + clue.text));
        else clues.appendChild(button("Open clue: " + clue.heading, "case-clue-" + clue.n, function () { exercise.ask({ action: "case_open", clue: clue.n }, box); }));
      });
      box.appendChild(clues);
      box.appendChild(el("p", "note", "Which moment is it?"));
      var row = el("div", "class-options");
      c.suspects.forEach(function (s) {
        var b = button(s.ruled ? "\u2715 Ruled out: " + s.title : s.title, "case-" + s.id, function () {
          exercise.ask({ action: "case_name", event: s.id }, box);
        }, "opt-btn");
        b.disabled = s.ruled || c.status === "solved";
        row.appendChild(b);
      });
      box.appendChild(row);
      if (c.message) box.appendChild(el("p", "message-line", c.message));
      if (c.answer) {
        box.appendChild(el("p", "checklist-total", "\u2605".repeat(c.stars) + " " + c.stars + (c.stars === 1 ? " star" : " stars") + ": " + c.answer.title));
        box.appendChild(el("p", null, c.answer.text));
        box.appendChild(exercise.sources(c.answer.sources));
      }
    }
    exercise.starter(box, c, "case_start", c.suspects ? "Another case" : "Open a case", "Find six moments in the timeline first: they are the suspects.");
  });

  panel("chain-toggle-button", "chain-panel", function () {
    var c = A.view.chain, box = clear($("chain-body"));
    box.appendChild(el("p", "note", "Chains made: " + c.count + "."));
    if (c.path) {
      box.appendChild(el("p", "checklist-total", "Goal: " + c.goal));
      var ol = el("ol", "note-list");
      c.path.forEach(function (step) {
        var li = el("li");
        li.appendChild(el("strong", null, step.title));
        if (step.why) li.appendChild(el("span", "source-meta", "Joined because " + step.why));
        ol.appendChild(li);
      });
      box.appendChild(ol);
      if (c.message) box.appendChild(el("p", "message-line", c.message));
      if (c.medal) box.appendChild(el("p", "checklist-total", MEDALS[c.medal]));
      if (c.can_back) box.appendChild(button("Take a step back", "chain-back", function () { exercise.ask({ action: "chain_back" }, box); }));
      if (c.status === "playing") {
        box.appendChild(el("p", "note", "Next moment:"));
        var row = el("div", "class-options");
        c.choices.forEach(function (m) {
          row.appendChild(button(m.title, "chain-" + m.id, function () { exercise.ask({ action: "chain_step", event: m.id }, box); }, "opt-btn"));
        });
        box.appendChild(row);
      }
    }
    exercise.starter(box, c, "chain_start", c.path ? "Another pair" : "Start a chain",
      "A chain needs two moments that are two or more steps apart. Find more moments and they appear.");
  });
})();
