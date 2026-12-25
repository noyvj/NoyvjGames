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

  function sources(list) {
    var d = el("details", "year-sources");
    d.appendChild(el("summary", null, "Sources (" + list.length + ")"));
    var ul = el("ul");
    list.forEach(function (s) {
      var li = el("li"), link = el("a", null, s.title);
      link.href = s.url;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      li.appendChild(link);
      li.appendChild(el("span", "source-meta", s.institution + ", read " + s.accessed));
      ul.appendChild(li);
    });
    d.appendChild(ul);
    return d;
  }

  // a "start a new one" button with the line that says what is needed when it cannot start
  function starter(box, data, action, label, need) {
    if (!data.can_start) { box.appendChild(el("p", "note", need)); return; }
    box.appendChild(button(label, action, function () {
      if (ask({ action: action }, box)) focusFirst(box);
    }, "primary"));
  }

  panel("drill-toggle-button", "drill-panel", function () {
    var d = A.view.drill, box = clear($("drill-body"));
    box.appendChild(el("p", "note", "Glitches caught: " + d.count + "."));
    if (d.lines) {
      var ol = el("ol", "note-list");
      d.lines.forEach(function (line) {
        var li = el("li");
        li.appendChild(el("p", "class-context", line.text));
        var pick = button(line.checked ? "Checked: this one is right" : "This is the wrong one", "drill-" + line.n, function () {
          ask({ action: "drill_pick", line: line.n }, box);
        });
        pick.setAttribute("aria-label", (line.checked ? "Checked and right: " : "Choose as wrong: ") + "sentence " + (line.n + 1));
        pick.disabled = line.checked || d.status === "solved";
        li.appendChild(pick);
        li.appendChild(sources(line.sources));
        ol.appendChild(li);
      });
      box.appendChild(ol);
    }
    if (d.answer) {
      box.appendChild(el("p", "checklist-total", "\u2714 Caught it: sentence " + (d.answer.n + 1) + " said " + d.answer.wrong + "; the sources say " + d.answer.year + "."));
      box.appendChild(el("p", null, d.answer.text));
    }
    starter(box, d, "drill_start", d.lines ? "Another passage" : "Start a passage", "Find three moments in the timeline first: the passage is built from them.");
  });

  // logic grid: the crosses and ticks are only the player's working, kept on the page
  var marks = {}, marksFor = null;
  var SYMBOL = ["", "\u2715", "\u2714"], WORD = ["blank", "crossed out", "ticked"];
  var drawLogic = panel("logic-toggle-button", "logic-panel", function () {
    var g = A.view.logic, box = clear($("logic-body"));
    box.appendChild(el("p", "note", "Grids solved: " + g.count + "."));
    if (g.events) {
      if (marksFor !== g.code + ":" + g.count) { if (g.status === "playing") marks = {}; marksFor = g.code + ":" + g.count; }
      var key = el("ul", "logic-key");
      g.events.forEach(function (e) { key.appendChild(el("li", null, e.letter + ": " + e.title)); });
      box.appendChild(key);
      var clues = el("ol", "logic-clues");
      g.clues.forEach(function (c) { clues.appendChild(el("li", null, c)); });
      box.appendChild(clues);
      var table = el("table", "logic-grid"), head = el("tr");
      head.appendChild(el("th", null, ""));
      for (var p = 1; p <= 5; p++) { var th = el("th", null, String(p)); th.scope = "col"; head.appendChild(th); }
      table.appendChild(head);
      g.events.forEach(function (e) {
        var tr = el("tr"), name = el("th", null, e.letter);
        name.scope = "row";
        tr.appendChild(name);
        [0, 1, 2, 3, 4].forEach(function (col) {
          var at = e.id + "|" + col, state = marks[at] || 0, td = el("td");
          var b = button(SYMBOL[state], "logic-" + at, function () {
            marks[at] = ((marks[at] || 0) + 1) % 3;
            drawLogic();
            var again = box.querySelector('[data-fk="logic-' + at + '"]');
            if (again) again.focus();
          }, "logic-cell");
          b.setAttribute("aria-label", e.letter + " in place " + (col + 1) + ": " + WORD[state]);
          b.disabled = g.status === "solved";
          td.appendChild(b);
          tr.appendChild(td);
        });
        table.appendChild(tr);
      });
      box.appendChild(table);
      if (g.status === "playing") box.appendChild(button("Check the ticks", "logic-check", function () {
        var order = [];
        g.events.forEach(function (e) {
          var ticked = [0, 1, 2, 3, 4].filter(function (c) { return marks[e.id + "|" + c] === 2; });
          if (ticked.length === 1) order[ticked[0]] = e.id;
        });
        var full = [0, 1, 2, 3, 4].map(function (i) { return order[i] || ""; });
        ask({ action: "logic_check", order: full }, box);
      }));
      if (g.message) box.appendChild(el("p", "message-line", g.message));
      (g.answer || []).forEach(function (row, i) {
        box.appendChild(el("p", null, (i + 1) + ". " + row.text));
        box.appendChild(sources(row.sources));
      });
    }
    starter(box, g, "logic_start", g.events ? "Another grid" : "Start a grid", "Find five moments in the timeline first: the grid is built from them.");
  });

  // what the other parts use (see the File map in CLAUDE.md)
  A.exercise = { ask: ask, focusFirst: focusFirst, sources: sources, starter: starter };
})();
