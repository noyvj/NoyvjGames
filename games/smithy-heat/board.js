/* Colour of Heat: draws the piece, the list of jobs and the eight colours to work at. Glue only: what each colour costs and whether it will do is the
 * engine's answer (rules.py). Every colour is named and numbered, so nothing is told by colour alone. */
(function () {
  "use strict";

  function windowWords(colours, job) {
    return job.lo === job.hi ? colours[job.lo].toLowerCase() : colours[job.lo].toLowerCase() + " to " + colours[job.hi].toLowerCase();
  }

  function bar(board, holder, api) {
    var s = api.svg("svg", { viewBox: "0 0 240 70", "class": "bar-art", role: "img", "aria-label": "The piece is " + board.colours[board.heat].toLowerCase() + "." }, holder);
    api.svg("path", { d: "M18 56 H222 L206 66 H34 Z", "class": "anvil-art" }, s);
    api.svg("rect", { x: 30, y: 34, width: 150, height: 18, rx: 3, "class": "heat-fill heat" + board.heat }, s);
    api.svg("path", { d: "M180 34 L224 43 L180 52 Z", "class": "heat-fill heat" + board.heat }, s);
    api.svg("text", { x: 120, y: 22, "class": "bar-label" }, s).textContent = board.colours[board.heat] + " (" + board.heat + ")";
  }

  function draw(holder, view, api) {
    var board = view.board, marks = board.marks || {}, names = board.colours;
    bar(board, holder, api);
    var words = "A trip to the fire costs 2 coal, and 1 more for each colour step up.";
    if (board.fine) words += " Above " + board.fine.above.toLowerCase() + " only " + board.fine.times + " time" + (board.fine.times === 1 ? "" : "s") + " (" + board.fine.used + " used).";
    holder.appendChild(api.el("p", "note", words));

    var jobs = api.el("ol", "jobs");
    board.stages.forEach(function (job) {
      var li = api.el("li", "job " + job.state);
      li.appendChild(api.el("strong", null, job.name));
      li.appendChild(api.el("span", "job-words", " " + windowWords(names, job) + " (" + job.lo + (job.hi > job.lo ? "-" + job.hi : "") + "), " +
        (job.quench ? "quenched black after" : "cools " + job.cool + " after")));
      if (job.worked !== null) li.appendChild(api.el("span", "job-done", " \u2713 worked at " + names[job.worked].toLowerCase()));
      if (job.state === "now") { li.setAttribute("aria-current", "step"); li.appendChild(api.el("span", "job-done", " \u2190 next")); }
      jobs.appendChild(li);
    });
    holder.appendChild(jobs);

    if (!board.choices.length) return;
    var row = api.el("div", "colours");
    row.setAttribute("role", "group");
    row.setAttribute("aria-label", "Work the next job at");
    board.choices.forEach(function (c) {
      var b = api.el("button", "colour" + (marks.heat === c.heat ? " mark" : ""));
      b.type = "button";
      b.dataset.key = "heat-" + c.heat;
      b.dataset.heat = c.heat;
      b.appendChild(api.el("span", "swatch heat" + c.heat));
      b.appendChild(api.el("strong", null, c.heat + " " + c.name));
      b.appendChild(api.el("span", "colour-why", c.why ? c.why : c.cost ? c.cost + " coal" : "no coal"));
      if (marks.heat === c.heat) b.appendChild(api.el("span", "colour-why", "suggested"));
      b.disabled = Boolean(c.why);
      b.addEventListener("click", function () { api.move({ do: "work", heat: c.heat }); });
      row.appendChild(b);
    });
    holder.appendChild(row);
  }

  window.NoyvjSmithy.start({
    slug: "smithy-heat",
    modules: ["levels.py", "rules.py"],
    words: { done: "Forged:", locked: "Not yet forged" },
    draw: draw,
    key: function (event, api) {
      if (!/^[0-7]$/.test(event.key)) return false;
      var button = document.querySelector('[data-heat="' + event.key + '"]');
      if (!button || button.disabled) return false;
      button.click();
      return true;
    },
    tutorial: [
      { title: "Read the colour", text: "Each job on a piece needs iron of the right colour. Choose it job by job. Skip any time." },
      { selector: "#board", title: "The jobs and the colours", text: "The list shows the colour each job needs and how much it cools the piece. A greyed colour says why it will not do." },
      { selector: "#undo-button", title: "Free to change", text: "Undo takes back a job. Clear starts the piece again." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then the next colour, then the whole plan. Only when you ask." },
      { title: "Begin", text: "Start with the door nail. Your work is saved as you go." }
    ]
  });
})();
