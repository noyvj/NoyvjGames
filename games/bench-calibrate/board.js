/* Calibration Bench: draws the gauges and the knobs. Glue only: every judgement is the engine's answer (rules.py, knobs.py). */
(function () {
  "use strict";

  function point(v, r) {
    var a = Math.PI * (1 - v / 12);
    return { x: 60 + r * Math.cos(a), y: 62 - r * Math.sin(a) };
  }

  function dial(api, g) {
    var n = window.NoyvjBench.node, box = api.el("div", "gauge" + (g.value === g.target ? " on" : ""));
    var root = n("svg", { viewBox: "0 0 120 74", "class": "bench-svg", role: "img" }, box);
    root.setAttribute("aria-label", g.name + " reads " + g.value + ", mark " + g.target);
    n("path", { d: "M10 62 A50 50 0 0 1 110 62", "class": "arc" }, root);
    for (var i = 0; i <= 12; i++) {
      var a = point(i, 50), b = point(i, i % 3 ? 45 : 41);
      n("line", { x1: a.x, y1: a.y, x2: b.x, y2: b.y, "class": "tick" }, root);
    }
    var t = point(g.target, 53), l = point(g.target - 0.45, 62), r = point(g.target + 0.45, 62);
    n("path", { d: "M" + t.x + " " + t.y + " L" + l.x + " " + l.y + " L" + r.x + " " + r.y + " Z", "class": "goal" }, root);
    var tip = point(g.value, 42);
    n("line", { x1: 60, y1: 62, x2: tip.x, y2: tip.y, "class": "needle" }, root);
    n("circle", { cx: 60, cy: 62, r: 4, "class": "pin" }, root);
    box.appendChild(api.el("div", "gauge-words", g.name + ": " + g.value + " / " + g.target + (g.value === g.target ? " ✓" : "")));
    return box;
  }

  function effects(side) {
    if (!side) return "stop";
    if (!side.effects.length) return "nothing";
    return side.effects.map(function (e) { return e[0] + " " + (e[1] > 0 ? "+" : "−") + Math.abs(e[1]); }).join(", ");
  }

  function face(api, turn) {
    var n = window.NoyvjBench.node;
    var root = n("svg", { viewBox: "-24 -24 48 48", "class": "knob-face", "aria-hidden": "true", focusable: "false" });
    var g = n("g", { transform: "rotate(" + turn * 40 + ")" }, root);
    n("circle", { r: 20, "class": "cap" }, g);
    for (var i = 0; i < 10; i++) n("line", { x1: 0, y1: -20, x2: 0, y2: -23, transform: "rotate(" + i * 36 + ")", "class": "tick" }, g);
    n("line", { x1: 0, y1: -4, x2: 0, y2: -17, "class": "needle" }, g);
    return root;
  }

  function draw(holder, view, api) {
    var b = view.board, mark = b.marks && b.marks.turn;
    var panel = api.el("div", "gauges");
    b.gauges.forEach(function (g) { panel.appendChild(dial(api, g)); });
    holder.appendChild(panel);
    var list = api.el("ul", "rows knob-rows");
    b.knobs.forEach(function (k, i) {
      var li = api.el("li");
      var head = api.el("div", "knob-head");
      head.appendChild(face(api, k.turn));
      head.appendChild(api.el("strong", null, "Knob " + k.letter + (k.cam ? " (cam)" : "") + " " + (k.turn > 0 ? "+" : "") + k.turn));
      li.appendChild(head);
      var buttons = api.el("div", "chips");
      [["down", -1, "− down"], ["up", 1, "+ up"]].forEach(function (side) {
        var info = k[side[0]];
        var button = api.el("button", mark && mark[0] === i && mark[1] === side[1] ? "suggested" : "");
        button.type = "button";
        button.dataset.key = "knob-" + i + "-" + side[0];
        button.disabled = !info || !info.can;
        button.appendChild(api.el("span", null, side[2]));
        button.appendChild(api.el("span", "note", effects(info) + (info && !info.can ? " (pin)" : "")));
        button.addEventListener("click", function () { api.move({ do: "turn", knob: i, by: side[1] }); });
        buttons.appendChild(button);
      });
      li.appendChild(buttons);
      list.appendChild(li);
    });
    holder.appendChild(list);
  }

  window.NoyvjBench.start({
    slug: "bench-calibrate",
    modules: ["knobs.py", "levels.py", "rules.py"],
    words: { done: "Calibrated.", locked: "Still drifting" },
    draw: draw,
    tutorial: [
      { title: "Reading wrong", text: "Turn the knobs until every needle sits on its mark. Skip any time." },
      { selector: "#board", title: "Linked knobs", text: "Each button says what that click will do to the gauges." },
      { selector: "#board", title: "The pins", text: "A needle cannot leave the dial. If a click is greyed out, try another knob first." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge names the worst needle, then a click. Only when you ask." },
      { title: "Begin", text: "Start with the toaster. Your work is saved as you go." }
    ]
  });
})();
