/* Boil Down: draws the pot, the heat steps and the trail of what has been done. Glue only: what a step does is the engine's answer (rules.py). */
(function () {
  "use strict";

  function pot(board, holder, api) {
    var s = api.svg("svg", { viewBox: "0 0 200 130", "class": "pot-art", role: "img",
      "aria-label": "Pot with " + board.amount + " ladles. The card asks for " + board.target + "." }, holder);
    var full = Math.max(board.rim > 90 ? board.start : Math.max(board.start, board.rim), board.amount, 1);
    function y(v) { return 112 - 88 * Math.min(v, full) / full; }
    api.svg("path", { d: "M40 18 H160 V100 Q160 118 142 118 H58 Q40 118 40 100 Z", "class": "pot-body" }, s);
    api.svg("path", { d: "M43 " + y(board.amount) + " H157 V100 Q157 115 142 115 H58 Q43 115 43 100 Z", "class": "pot-liquid" }, s);
    api.svg("path", { d: "M34 " + y(board.target) + " H166", "class": "pot-target" }, s);
    api.svg("text", { x: 168, y: y(board.target) + 4, "class": "pot-label" }, s).textContent = board.target;
    api.svg("text", { x: 100, y: 84, "class": "pot-number" }, s).textContent = board.amount;
    api.svg("path", { d: "M66 126 q6 -10 12 0 q6 -10 12 0 q6 -10 12 0 q6 -10 12 0 q6 -10 12 0", "class": "flame" }, s);
  }

  function draw(holder, view, api) {
    var board = view.board, marks = board.marks || {};
    pot(board, holder, api);
    holder.appendChild(api.el("p", "note", "Start " + board.start + ". Target " + board.target + ". Scorch line " + board.floor +
      ", rim " + board.rim + "." + (board.no_repeat ? " Never the same step twice running." : "")));
    var steps = api.el("div", "heats");
    steps.setAttribute("role", "group");
    steps.setAttribute("aria-label", "Heat steps");
    board.steps.forEach(function (step, i) {
      var b = api.el("button", "heat" + (marks.step === i ? " mark" : ""));
      b.type = "button";
      b.dataset.key = "heat-" + i;
      b.dataset.step = i;
      b.appendChild(api.el("strong", null, step.name));
      b.appendChild(api.el("span", "heat-words", step.words + (step.left === null ? "" : ", " + step.left + " left")));
      if (step.why) b.appendChild(api.el("span", "heat-why", step.why));
      if (marks.step === i) b.appendChild(api.el("span", "heat-why", "suggested"));
      b.disabled = Boolean(step.why);
      b.addEventListener("click", function () { api.move({ do: "heat", step: i }); });
      steps.appendChild(b);
    });
    holder.appendChild(steps);
    var trail = api.el("ol", "trail");
    trail.setAttribute("aria-label", "Steps taken");
    board.trail.forEach(function (t) { trail.appendChild(api.el("li", null, t.name + " \u2192 " + t.amount)); });
    holder.appendChild(trail);
    if (!board.trail.length) holder.appendChild(api.el("p", "note", "No steps yet."));
  }

  window.NoyvjApothecary.start({
    slug: "apothecary-boil",
    modules: ["levels.py", "rules.py"],
    words: { done: "Bottled:", locked: "Still empty" },
    draw: draw,
    key: function (event, api) {
      var i = "123456".indexOf(event.key);
      var button = i < 0 ? null : document.querySelector('[data-step="' + i + '"]');
      if (!button || button.disabled) return false;
      button.click();
      return true;
    },
    tutorial: [
      { title: "Boil it down", text: "Leave exactly the right number of ladles. Nothing boils until you choose. Skip any time." },
      { selector: "#board", title: "Heat steps", text: "Each button says what it does. A greyed one says why it cannot be chosen." },
      { selector: "#undo-button", title: "Free to change", text: "Undo takes back a step. Clear starts the pot again." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then the next step, then the whole way. Only when you ask." },
      { title: "Begin", text: "Start with the bone broth. Your work is saved as you go." }
    ]
  });
})();
