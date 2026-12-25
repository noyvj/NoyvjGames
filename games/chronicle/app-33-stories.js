/* Chronicle, extra part 33: the diplomat's seat. Browser glue only. */
(function () {
  "use strict";

  var A = window.ChronicleApp;
  var $ = A.$, el = A.el, clear = A.clear, panel = A.panel, button = A.button, exercise = A.exercise;

  function claim(box, c) {
    box.appendChild(el("p", null, c.text));
    box.appendChild(exercise.sources(c.sources));
  }
  function choices(box, id, list, chosen, action) {
    var row = el("div", "class-options");
    list.forEach(function (text, n) {
      var b = button(text, id + "-" + n, function () { exercise.ask({ action: action, choice: n }, box); }, "opt-btn");
      b.setAttribute("aria-pressed", String(chosen === n));
      row.appendChild(b);
    });
    box.appendChild(row);
  }

  panel("seat-toggle-button", "seat-panel", function () {
    var s = A.view.seat, box = clear($("seat-body")), step = s.step;
    if (step) {
      box.appendChild(el("h3", null, step.heading + " (" + (step.n + 1) + " of " + step.of + ")"));
      box.appendChild(el("p", "story-letter", step.framing));
      step.claims.forEach(function (c) { claim(box, c); });
      if (step.choices.length) choices(box, "seat", step.choices, step.chosen, "seat_choose");
      if (step.last) box.appendChild(el("p", "note", "You would have pushed for: " + step.yours + "."));
      else box.appendChild(button("Carry on", "seat-next", function () { exercise.ask({ action: "seat_next" }, box); }, "primary"));
    }
    if (!step || step.last) box.appendChild(button(step ? "Sit down again" : "Take a seat", "seat-start", function () { exercise.ask({ action: "seat_start" }, box); }, step ? null : "primary"));
  });
})();
