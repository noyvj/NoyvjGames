/* Gear Train: draws the train of wheels and the drawer. Glue only: every judgement is the engine's answer (rules.py, train.py). */
(function () {
  "use strict";

  function gearPath(cx, cy, r, teeth) {
    var d = "", inner = r - Math.max(3, r * 0.14);
    for (var i = 0; i < teeth; i++) {
      var a = (i / teeth) * Math.PI * 2, step = Math.PI * 2 / teeth;
      [[inner, a], [r, a + step * 0.18], [r, a + step * 0.5], [inner, a + step * 0.68]].forEach(function (p, k) {
        d += (i === 0 && k === 0 ? "M" : " L") + (cx + p[0] * Math.cos(p[1])).toFixed(1) + " " + (cy + p[0] * Math.sin(p[1])).toFixed(1);
      });
    }
    return d + " Z";
  }

  function pitchLetter(p) { return p === "coarse" ? "c" : "f"; }
  function label(wheel, pitched) {
    return wheel.teeth.map(function (t, i) { return t + (pitched ? pitchLetter(wheel.pitch[i]) : ""); }).join(" + ");
  }

  /* The chain as one picture: each axle sits where its near face touches the wheel before it. Radius is in proportion to teeth. */
  function picture(holder, b) {
    var n = window.NoyvjBench.node, K = 1.5;
    var axles = [{ name: "Driver", near: b.driver, far: b.driver }].concat(b.train.map(function (w) { return { name: w.letter, near: w.near, far: w.far, double: w.double }; }),
      [{ name: "Output", near: b.output, far: b.output }]);
    var x = 0, y = 0, places = [];
    axles.forEach(function (axle, i) {
      var reach = 0;
      if (i) {
        var dist = (axles[i - 1].far[0] + axle.near[0]) * K, lift = (i % 2 ? 1 : -1) * Math.min(dist * 0.45, 30);
        reach = Math.sqrt(Math.max(0, dist * dist - lift * lift));
        x += reach;
        y += lift;
      }
      places.push({ x: x, y: y });
    });
    var minX = 0, maxX = 0, minY = 0, maxY = 0;
    axles.forEach(function (axle, i) {
      var r = Math.max(axle.near[0], axle.far[0]) * K;
      minX = Math.min(minX, places[i].x - r); maxX = Math.max(maxX, places[i].x + r);
      minY = Math.min(minY, places[i].y - r); maxY = Math.max(maxY, places[i].y + r);
    });
    var W = Math.max(maxX - minX + 20, 260), H = maxY - minY + 40;
    var root = n("svg", { viewBox: (minX - 10 - (W - (maxX - minX + 20)) / 2) + " " + (minY - 10) + " " + W + " " + H, "class": "bench-svg gears", role: "img" }, holder);
    root.setAttribute("aria-label", "The train: " + axles.map(function (a) { return a.name + " " + a.near[0] + (a.double ? " then " + a.far[0] : "") + " teeth"; }).join(", "));
    var turning = b.done, way = 1, speed = 1, prev = null;
    axles.forEach(function (axle, i) {
      if (prev) { speed = speed * prev.far[0] / axle.near[0]; way = -way; }
      prev = axle;
      var at = places[i], faces = axle.double ? [axle.near, axle.far] : [axle.near];
      var g = n("g", { "class": "axle" + (turning ? " turn" : "") }, root);
      g.style.transformOrigin = at.x + "px " + at.y + "px";
      g.style.animationDuration = Math.min(20, Math.max(1.5, 6 / speed)) + "s";
      g.style.animationDirection = way > 0 ? "normal" : "reverse";
      faces.slice().sort(function (p, q) { return q[0] - p[0]; }).forEach(function (face) {
        n("path", { d: gearPath(at.x, at.y, face[0] * K + 2, face[0]), "class": "wheel " + face[1] + (i === 0 || i === axles.length - 1 ? " end" : "") + (face === axle.far && axle.double ? " far" : "") }, g);
      });
      n("circle", { cx: at.x, cy: at.y, r: 3.5, "class": "hub" }, g);
      n("text", { x: at.x, y: maxY + 20, "text-anchor": "middle" }, root).textContent = axle.name;
    });
  }

  function draw(holder, view, api) {
    var b = view.board, marks = b.marks || {};
    holder.className = "beside";
    var scroll = api.el("div", "gear-picture");
    picture(scroll, b);
    holder.appendChild(scroll);
    holder.appendChild(api.el("p", "note", "Wheels in the train: " + b.train.length + " of " + b.axles + " axles" + (b.budget ? ". Teeth used: " + b.teeth + " of " + b.budget : "") +
      (b.meshes.some(function (ok) { return !ok; }) ? ". A mesh is broken: the pitches differ." : ".")));

    var list = api.el("ol", "rows train-rows");
    b.train.forEach(function (w, i) {
      var li = api.el("li", (marks.at || []).indexOf(i) !== -1 ? "suggested" : "");
      li.appendChild(api.el("span", null, (i + 1) + ". Wheel " + w.letter + ": " + (w.double ? w.near[0] + (b.pitched ? pitchLetter(w.near[1]) : "") + " in, " + w.far[0] + (b.pitched ? pitchLetter(w.far[1]) : "") + " out" : w.near[0] + (b.pitched ? pitchLetter(w.near[1]) : "") + " teeth")));
      var buttons = api.el("span", "chips");
      if (w.double) {
        var flip = api.el("button", null, "Flip");
        flip.type = "button";
        flip.dataset.key = "flip-" + i;
        flip.setAttribute("aria-label", "Flip wheel " + w.letter);
        flip.addEventListener("click", function () { api.move({ do: "flip", at: i }); });
        buttons.appendChild(flip);
      }
      var out = api.el("button", null, "Take out");
      out.type = "button";
      out.dataset.key = "out-" + i;
      out.setAttribute("aria-label", "Take out wheel " + w.letter);
      out.addEventListener("click", function () { api.move({ do: "remove", at: i }); });
      buttons.appendChild(out);
      li.appendChild(buttons);
      list.appendChild(li);
    });
    holder.appendChild(list);

    var tray = api.el("div", "tray");
    tray.setAttribute("role", "group");
    tray.setAttribute("aria-label", "Wheel drawer");
    b.wheels.forEach(function (w, i) {
      var button = api.el("button", (marks.wheels || []).indexOf(i) !== -1 ? "suggested" : "");
      button.type = "button";
      button.dataset.key = "wheel-" + i;
      button.dataset.wheel = i;
      button.disabled = w.used || b.train.length >= b.axles;
      button.appendChild(api.el("span", null, "Wheel " + w.letter));
      button.appendChild(api.el("span", "note", label(w, b.pitched) + (w.teeth.length > 1 ? " double" : " single") + (w.used ? ", in use" : "")));
      button.addEventListener("click", function () { api.move({ do: "add", wheel: i }); });
      tray.appendChild(button);
    });
    holder.appendChild(tray);
  }

  window.NoyvjBench.start({
    slug: "bench-gears",
    modules: ["train.py", "levels.py", "rules.py"],
    words: { done: "Turning true.", locked: "Not yet built" },
    draw: draw,
    tutorial: [
      { title: "The drive", text: "Line up wheels so the output turns at the asked speed and direction. Skip any time." },
      { selector: "#board", title: "The drawer", text: "Tap a wheel to add it next to the output. Flip turns a double wheel round; Take out removes it." },
      { selector: "#board", title: "Speed and direction", text: "More teeth driving fewer goes faster. Every mesh turns the direction round." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge says what the output does now, then names a wheel. Only when you ask." },
      { title: "Begin", text: "Start with the kitchen timer. Your work is saved as you go." }
    ]
  });
})();
