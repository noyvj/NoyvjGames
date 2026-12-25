/* Chronicle, extra part 27: the shortest chain between two moments. Browser glue only. */
(function () {
  "use strict";

  var A = window.ChronicleApp;
  var $ = A.$, el = A.el, clear = A.clear, panel = A.panel, button = A.button, exercise = A.exercise;

  var MEDALS = { gold: "\u2605\u2605\u2605 Gold: the shortest way", silver: "\u2605\u2605 Silver: one step longer", bronze: "\u2605 Bronze: you got there" };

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
