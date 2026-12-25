/* Chronicle, extra part 33: the diplomat's seat and the letters from a witness. Browser glue only. */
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

  panel("letters-toggle-button", "letters-panel", function () {
    var v = A.view.letters, box = clear($("letters-body")), letter = v.letter, end = v.ending;
    if (letter) {
      if (letter.after) box.appendChild(el("p", "note", "Last time you said: " + letter.after));
      box.appendChild(el("h3", null, letter.heading + " (letter " + (letter.n + 1) + " of " + v.of + ")"));
      box.appendChild(el("p", "story-letter", letter.text));
      choices(box, "letters", letter.choices, letter.chosen, "letters_choose");
      if (letter.did) {
        box.appendChild(el("p", "message-line", letter.reply));
        box.appendChild(el("h4", null, "What his diary says he did"));
        claim(box, letter.did);
        box.appendChild(button(letter.n + 1 < v.of ? "Next letter" : "See your path beside his", "letters-next", function () { exercise.ask({ action: "letters_next" }, box); }, "primary"));
      }
    }
    if (end) {
      box.appendChild(el("p", "checklist-total", end.line));
      var ol = el("ol", "note-list");
      end.path.forEach(function (p) {
        var li = el("li");
        li.appendChild(el("strong", null, p.heading));
        li.appendChild(el("p", "source-meta", "You: " + p.yours));
        claim(li, p.did);
        ol.appendChild(li);
      });
      box.appendChild(ol);
      claim(box, end.start);
    }
    if (!letter) box.appendChild(button(end ? "Read the letters again" : "Open the first letter", "letters-start", function () { exercise.ask({ action: "letters_start" }, box); }, "primary"));
  });
})();
