/* Hammer Order: draws the jobs, the line they are in and the rules of the piece. Glue only: whether a rule is kept is the engine's answer (rules.py).
 * Every rule's state is written in words. */
(function () {
  "use strict";
  var WORDS = { kept: "\u2713 kept", broken: "\u2717 cracked", waiting: "waiting" };

  function draw(holder, view, api) {
    var board = view.board, marks = board.marks || {};
    holder.appendChild(api.el("h3", null, "The line (" + board.walks + " walk" + (board.walks === 1 ? "" : "s") + ")"));
    var line = api.el("ol", "line");
    line.setAttribute("aria-label", "Jobs in order");
    board.line.forEach(function (job, at) {
      var li = api.el("li");
      var b = api.el("button", marks.at === at ? "mark" : "");
      b.type = "button";
      b.dataset.key = "line-" + at;
      b.dataset.at = at;
      b.setAttribute("aria-label", "Take job " + (at + 1) + " out: " + job.name);
      b.appendChild(api.el("strong", null, (at + 1) + ". " + job.name));
      b.appendChild(api.el("span", "station", "at the " + job.at + (at && board.line[at - 1].at !== job.at ? " (walk)" : "")));
      if (marks.at === at) b.appendChild(api.el("span", "station", "take out"));
      b.addEventListener("click", function () { api.move({ do: "remove", at: at }); });
      li.appendChild(b);
      line.appendChild(li);
    });
    holder.appendChild(line);
    if (!board.line.length) holder.appendChild(api.el("p", "note", "Nothing in line yet."));

    var jobs = api.el("div", "jobs");
    jobs.setAttribute("role", "group");
    jobs.setAttribute("aria-label", "Jobs still to place");
    board.steps.forEach(function (job, i) {
      if (job.used) return;
      var b = api.el("button", "job" + (marks.step === i ? " mark" : ""));
      b.type = "button";
      b.dataset.key = "job-" + i;
      b.dataset.step = i + 1;
      b.appendChild(api.el("strong", null, (i + 1) + ". " + job.name));
      b.appendChild(api.el("span", "station", "at the " + job.at));
      if (marks.step === i) b.appendChild(api.el("span", "station", "suggested"));
      b.addEventListener("click", function () { api.move({ do: "add", step: i }); });
      jobs.appendChild(b);
    });
    holder.appendChild(jobs);

    holder.appendChild(api.el("h3", null, "The rules of this piece"));
    var rules = api.el("ul", "rules");
    board.rules.forEach(function (rule) {
      var li = api.el("li", rule.state);
      li.appendChild(api.el("strong", "rule-state", WORDS[rule.state]));
      li.appendChild(api.el("span", null, " " + rule.words));
      rules.appendChild(li);
    });
    holder.appendChild(rules);
  }

  window.NoyvjSmithy.start({
    slug: "smithy-order",
    modules: ["levels.py", "rules.py"],
    words: { done: "Forged:", locked: "Not yet forged" },
    draw: draw,
    key: function (event) {
      if (!/^[1-8]$/.test(event.key)) return false;
      var button = document.querySelector('[data-step="' + event.key + '"]');
      if (!button) return false;
      button.click();
      return true;
    },
    tutorial: [
      { title: "Order the work", text: "Put every job in line without breaking a rule of the iron. Skip any time." },
      { selector: "#board", title: "Jobs, line and rules", text: "Tap a job to add it, tap it in the line to take it out. Each rule shows kept, cracked or waiting." },
      { selector: "#undo-button", title: "Free to change", text: "Undo takes back one change. Clear empties the line." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then the next job, then a whole sound order. Only when you ask." },
      { title: "Begin", text: "Start with the door latch. Your work is saved as you go." }
    ]
  });
})();
