/* Scrap Crucible: draws the crucibles, their gauges and the scrap bin. Glue only: what fits and what is right is the engine's answer (rules.py). The
 * chosen crucible is the page's own choice and is not saved. Every gauge is written in words and figures. */
(function () {
  "use strict";
  var chosen = 0, levelSeen = "";

  function draw(holder, view, api) {
    var board = view.board, marks = board.marks || {};
    if (view.level.id !== levelSeen) { levelSeen = view.level.id; chosen = 0; }
    if (chosen >= board.pots.length) chosen = 0;

    var pots = api.el("div", "pots");
    pots.setAttribute("role", "group");
    pots.setAttribute("aria-label", "Crucibles");
    board.pots.forEach(function (pot, p) {
      var b = api.el("button", "pot" + (pot.right ? " right" : "") + (marks.pot === p ? " mark" : ""));
      b.type = "button";
      b.dataset.key = "pot-" + p;
      b.dataset.pot = p;
      b.setAttribute("aria-pressed", String(p === chosen));
      b.appendChild(api.el("strong", null, pot.name + (p === chosen ? " (chosen)" : "")));
      var meter = api.el("span", "meter");
      var fill = api.el("span", "meter-fill");
      fill.style.width = Math.min(100, Math.round(100 * pot.have / pot.w)) + "%";
      meter.appendChild(fill);
      b.appendChild(meter);
      b.appendChild(api.el("span", "line", (pot.have === pot.w ? "\u2713 " : "") + "Weight " + pot.have + " of " + pot.w));
      pot.metals.forEach(function (m) {
        b.appendChild(api.el("span", "line", (m.ok ? "\u2713 " : "\u2717 ") + m.name + " " + m.have + ", needs " + (m.lo === m.hi ? m.lo : m.lo + " to " + m.hi)));
      });
      b.addEventListener("click", function () { chosen = p; api.redraw(); });
      pots.appendChild(b);
    });
    holder.appendChild(pots);

    holder.appendChild(api.el("h3", null, "Scrap bin"));
    var bin = api.el("div", "bin");
    bin.setAttribute("role", "group");
    bin.setAttribute("aria-label", "Scrap bin");
    board.scraps.forEach(function (scrap, i) {
      var b = api.el("button", "scrap" + (scrap.in >= 0 ? " used" : "") + (marks.scrap === i ? " mark" : ""));
      b.type = "button";
      b.dataset.key = "scrap-" + i;
      b.dataset.scrap = i;
      b.setAttribute("aria-pressed", String(scrap.in >= 0));
      b.appendChild(api.el("strong", null, scrap.name));
      b.appendChild(api.el("span", "line", "weighs " + scrap.weight + ": " + scrap.parts.map(function (p) { return p[0] + " " + p[1]; }).join(", ")));
      if (scrap.in >= 0) b.appendChild(api.el("span", "line where", "in " + board.pots[scrap.in].name));
      if (marks.scrap === i) b.appendChild(api.el("span", "line where", "suggested"));
      b.addEventListener("click", function () { api.move({ do: "put", scrap: i, pot: scrap.in === chosen ? 0 : chosen + 1 }); });
      bin.appendChild(b);
    });
    holder.appendChild(bin);
  }

  window.NoyvjSmithy.start({
    slug: "smithy-alloy",
    modules: ["levels.py", "rules.py"],
    words: { done: "Poured:", locked: "Still in the bin" },
    draw: draw,
    key: function (event, api) {
      var p = "ab".indexOf(event.key.toLowerCase());
      var button = p < 0 ? null : document.querySelector('[data-pot="' + p + '"]');
      if (!button) return false;
      button.click();
      return true;
    },
    tutorial: [
      { title: "Fill the crucible", text: "Each order wants an exact weight and so much of each metal. Scraps go in whole. Skip any time." },
      { selector: "#board", title: "Crucibles and the bin", text: "Choose a crucible, then tap scraps into it. A tick marks each figure that is right." },
      { selector: "#undo-button", title: "Free to change", text: "Undo takes back one move. Clear empties every crucible." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one scrap to move, then the whole sharing. Only when you ask." },
      { title: "Begin", text: "Start with the door plate. Your work is saved as you go." }
    ]
  });
})();
