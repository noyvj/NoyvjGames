/* Two Needles: draws the receiver's two needles and two knobs. Glue only: every number on the dials comes from the engine (radio.py). */
(function () {
  "use strict";

  function needle(api, n, parent) {
    var box = api.el("div", "meter");
    var s = api.svg("svg", { viewBox: "0 0 120 74", "aria-hidden": "true", focusable: "false" }, box);
    api.svg("path", { d: "M10 66 A50 50 0 0 1 110 66", "class": "meter-arc" }, s);
    for (var i = 0; i <= n.full; i++) {
      var a = Math.PI * (1 - i / n.full);
      api.svg("circle", { cx: 60 + 50 * Math.cos(a), cy: 66 - 50 * Math.sin(a), r: 3.4, "class": i && i <= n.show ? "tick lit" : "tick" }, s);
    }
    var angle = Math.PI * (1 - n.show / n.full);
    api.svg("line", { x1: 60, y1: 66, x2: 60 + 42 * Math.cos(angle), y2: 66 - 42 * Math.sin(angle), "class": "pointer" }, s);
    api.svg("circle", { cx: 60, cy: 66, r: 6, "class": "hub" }, s);
    box.appendChild(api.el("strong", null, n.name + " " + n.show + " of " + n.full));
    box.appendChild(api.el("span", "setting", "setting " + n.setting));
    parent.appendChild(box);
  }

  function turn(api, knob, by) {
    api.move({ do: "turn", knob: knob, by: by });
  }

  function knob(api, board, which, parent) {
    var name = which ? "Right" : "Left", value = board.dials[which];
    var box = api.el("div", "knob" + (board.marks.knob === which ? " mark" : ""));
    box.setAttribute("role", "group");
    box.setAttribute("aria-label", name + " knob, at " + value);
    box.appendChild(api.el("span", "knob-name", name + " knob"));
    var s = api.svg("svg", { viewBox: "0 0 90 90", "aria-hidden": "true", focusable: "false" }, box);
    api.svg("circle", { cx: 45, cy: 45, r: 34, "class": "knob-face" }, s);
    for (var i = 0; i < 12; i++) {
      var a = i * Math.PI / 6;
      api.svg("circle", { cx: 45 + 40 * Math.sin(a), cy: 45 - 40 * Math.cos(a), r: 1.8, "class": "knob-tick" }, s);
    }
    var at = value * Math.PI / 6;
    api.svg("line", { x1: 45 + 20 * Math.sin(at), y1: 45 - 20 * Math.cos(at), x2: 45 + 33 * Math.sin(at), y2: 45 - 33 * Math.cos(at), "class": "knob-mark" }, s);
    api.svg("text", { x: 45, y: 53, "class": "knob-value" }, s).textContent = value;
    var row = api.el("div", "knob-buttons");
    [[-1, "−", "down"], [1, "+", "up"]].forEach(function (d) {
      var b = api.el("button", board.marks.knob === which && board.marks.by === d[0] ? "mark" : null, d[1]);
      b.type = "button";
      b.dataset.key = "knob-" + which + "-" + d[2];
      b.dataset.knob = which;
      b.dataset.by = d[0];
      b.setAttribute("aria-label", "Turn the " + name.toLowerCase() + " knob " + d[2] + " one click");
      b.addEventListener("click", function () { turn(api, which, d[0]); });
      row.appendChild(b);
    });
    box.appendChild(row);
    parent.appendChild(box);
  }

  function draw(holder, view, api) {
    var board = view.board;
    var set = api.el("div", "receiver" + (board.solved ? " tuned" : ""));
    var meters = api.el("div", "pair");
    board.needles.forEach(function (n) { needle(api, n, meters); });
    set.appendChild(meters);
    var card = api.el("ul", "mix-card");
    board.needles.forEach(function (n) { card.appendChild(api.el("li", null, n.mix)); });
    set.appendChild(card);
    var knobs = api.el("div", "pair");
    knob(api, board, 0, knobs);
    knob(api, board, 1, knobs);
    set.appendChild(knobs);
    holder.appendChild(set);
  }

  window.NoyvjObservatory.start({
    slug: "observatory-tuning",
    modules: ["radio.py", "levels.py", "rules.py"],
    words: { done: "Tuned in.", locked: "Not yet heard" },
    draw: draw,
    key: function (event, api) {
      var turns = { ArrowLeft: [0, -1], ArrowRight: [0, 1], ArrowDown: [1, -1], ArrowUp: [1, 1] }[event.key];
      if (!turns) return false;
      turn(api, turns[0], turns[1]);
      return true;
    },
    tutorial: [
      { title: "The tower's receiver", text: "Turn the two knobs until both needles are full. Nothing is timed. Skip any time." },
      { selector: "#board", title: "Two needles", text: "Each needle shows how close its setting is to the station. The card says which knobs each setting follows." },
      { selector: "#board", title: "Two knobs", text: "Turn a knob one click at a time and watch both needles. Fewer clicks is the careful way." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one knob to turn, then both positions. Only when you ask." },
      { title: "Begin", text: "Listen. Your work is saved as you go." }
    ]
  });
})();
