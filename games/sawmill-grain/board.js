/* Grain Reading: draws the offcut, your own board and the dials. Glue only: every ring path comes from the engine (grain.py). */
(function () {
  "use strict";
  var uid = 0;

  function picture(api, face, turn, title) {
    var box = api.el("figure", "face");
    var caption = api.el("figcaption", null, title);
    box.appendChild(caption);
    var root = api.svg("svg", { viewBox: "-76 -76 152 152", role: "img", "aria-label": title + ". " + face.words });
    var clip = "clip-" + (++uid);
    var defs = api.svg("defs", {}, root);
    var path = api.svg("clipPath", { id: clip }, defs);
    api.svg("path", { d: face.outline }, path);
    var g = api.svg("g", { transform: "rotate(" + turn + ")" }, root);
    api.svg("path", { d: face.outline, "class": "wood-face" }, g);
    var inner = api.svg("g", { "clip-path": "url(#" + clip + ")" }, g);
    face.marks.forEach(function (d) { api.svg("path", { d: d, "class": "tool-mark mark-" + face.tool }, inner); });
    face.rings.forEach(function (d) { if (d) api.svg("path", { d: d, "class": "ring" }, inner); });
    api.svg("path", { d: face.outline, "class": "bark" }, g);
    box.appendChild(root);
    box.appendChild(api.el("p", "note", face.words));
    return box;
  }

  function dial(api, spec, mark) {
    var group = api.el("div", "dial");
    group.setAttribute("role", "group");
    group.setAttribute("aria-label", spec.name);
    group.appendChild(api.el("span", "dial-name", spec.name));
    spec.options.forEach(function (option) {
      var b = api.el("button", mark === option.id ? "suggested" : "", option.label);
      b.type = "button";
      b.dataset.key = spec.id + "-" + option.id;
      b.dataset.dial = spec.id;
      b.dataset.value = option.id;
      b.setAttribute("aria-pressed", String(spec.value === option.id));
      b.addEventListener("click", function () { api.move({ do: "set", dial: spec.id, value: option.id }); });
      group.appendChild(b);
    });
    return group;
  }

  function draw(holder, view, api) {
    var board = view.board;
    var faces = api.el("div", "faces");
    faces.appendChild(picture(api, board.target, board.turn, "The offcut"));
    if (board.last) faces.appendChild(picture(api, board.last, board.turn, "Your last board"));
    else {
      var empty = api.el("figure", "face empty");
      empty.appendChild(api.el("figcaption", null, "Your board"));
      empty.appendChild(api.el("p", "note", "Nothing cut yet."));
      faces.appendChild(empty);
    }
    holder.appendChild(faces);
    board.dials.forEach(function (spec) { holder.appendChild(dial(api, spec, board.marks && board.marks[spec.id])); });
    if (board.fixed.length) holder.appendChild(api.el("p", "note", "Set for you. " + board.fixed.join(". ") + "."));
    var cut = api.el("button", "primary", "Make the cut");
    cut.type = "button";
    cut.id = "cut-button";
    cut.dataset.key = "cut";
    cut.addEventListener("click", function () { api.move({ do: "cut" }); });
    holder.appendChild(cut);
  }

  window.NoyvjSawmill.start({
    slug: "sawmill-grain",
    modules: ["grain.py", "levels.py", "rules.py"],
    words: { done: "Sawn.", locked: "Not yet sawn" },
    draw: draw,
    tutorial: [
      { title: "Reading the grain", text: "Each offcut shows how it was made. Set the saw the same way and cut a board to match. Nothing is timed. Skip any time." },
      { selector: "#board", title: "Rings and marks", text: "The ring shape tells the angle of the saw. The surface marks tell the tool. Words under each face say the same." },
      { selector: "#board", title: "Cut and compare", text: "Set the dials, then Make the cut. Your board appears beside the offcut." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then the angle, then the whole setting. Only when you ask." },
      { title: "Begin", text: "Start with the stool offcut. Your work is saved as you go." }
    ]
  });
})();
