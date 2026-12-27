/* Strip Down: draws the machine, layer on layer, and the list of parts. Glue only: every judgement is the engine's answer (rules.py, teardown.py). */
(function () {
  "use strict";
  var S = 52;

  function held(p) {
    var why = [];
    if (p.covered.length) why.push("under " + p.covered.join(", "));
    p.catches.forEach(function (group) { why.push("catch: take " + group.join(" or ") + " first"); });
    return why.length ? why.join("; ") : p.free ? "free to take" : "not its turn yet";
  }

  function draw(holder, view, api) {
    var b = view.board, n = window.NoyvjBench.node, marks = (b.marks && b.marks.parts) || [];
    holder.className = "beside";
    var picture = api.el("div", "machine");
    var root = n("svg", { viewBox: "-4 -4 " + (6 * S + 14) + " " + (6 * S + 14), "class": "bench-svg", "aria-hidden": "true", focusable: "false" }, picture);
    b.parts.forEach(function (p, i) {
      if (p.out) return;
      var x = p.rect[1] * S + i % 3, y = p.rect[0] * S + i % 3, w = p.rect[3] * S - 4, h = p.rect[2] * S - 4;
      var g = n("g", { "class": "plate tone" + (i % 6) + (p.free ? " free" : "") + (marks.indexOf(p.id) !== -1 ? " mark" : "") }, root);
      n("rect", { x: x + 4, y: y + 5, width: w, height: h, rx: 8, "class": "shadow" }, g);
      n("rect", { x: x, y: y, width: w, height: h, rx: 8, "class": "face" }, g);
      [[x + 7, y + 7], [x + w - 7, y + 7], [x + 7, y + h - 7], [x + w - 7, y + h - 7]].forEach(function (s) { n("circle", { cx: s[0], cy: s[1], r: 2.5, "class": "screw" }, g); });
      n("text", { x: x + w / 2, y: y + h / 2 + 5, "text-anchor": "middle" }, g).textContent = p.letter + (p.wanted ? " ★" : "");
      g.addEventListener("click", function () { api.move({ do: "pull", part: p.id }); });
    });
    holder.appendChild(picture);
    holder.appendChild(api.el("p", "note", "In your hand: the " + b.tool + ". Tray: " + (b.tray.length ? b.tray.join(", ") : "empty") + "."));

    var list = api.el("div", "tray parts");
    list.setAttribute("role", "group");
    list.setAttribute("aria-label", "Parts");
    b.parts.forEach(function (p) {
      var button = api.el("button", marks.indexOf(p.id) !== -1 ? "suggested" : "");
      button.type = "button";
      button.dataset.key = "part-" + p.id;
      button.dataset.part = p.id;
      button.disabled = p.out;
      button.appendChild(api.el("strong", null, p.letter + " " + p.name + (p.wanted ? " ★" + (b.ordered ? p.wanted : "") : "")));
      button.appendChild(api.el("span", "note", p.out ? "out, in the tray" : p.tool + " · " + held(p)));
      button.addEventListener("click", function () { api.move({ do: "pull", part: p.id }); });
      list.appendChild(button);
    });
    holder.appendChild(list);
  }

  window.NoyvjBench.start({
    slug: "bench-salvage",
    modules: ["teardown.py", "levels.py", "rules.py"],
    words: { done: "Saved.", locked: "Still in the scrap" },
    draw: draw,
    tutorial: [
      { title: "Scrap on the bench", text: "Take the machine apart until the starred parts are out. Skip any time." },
      { selector: "#board", title: "Layers", text: "Parts lie on each other. Tap one in the picture or the list to take it out; the list says what still holds it." },
      { selector: "#board", title: "Tools", text: "Each part has its tool. Changing tool costs a move, so group your pulls." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge says what holds a wanted part, then names the next pull. Only when you ask." },
      { title: "Begin", text: "Start with the dead radio. Your work is saved as you go." }
    ]
  });
})();
