/* Lens Stack: draws the tube, the two rays, the slots and the lens tray. Glue only: where the rays go and whether they land is the engine's answer
 * (optics.py). */
(function () {
  "use strict";
  var chosen = null, lastLevel = null;
  var SHORT = { s: "soft +", g: "strong +", n: "soft −", u: "tip up", d: "tip down" };

  function y(h) { return 110 - h * 22; }
  function x(b) { return 30 + b * 60; }

  /* A lens or wedge drawn round (0, 0), `tall` high either way. */
  function glass(api, kind, parent, tall) {
    if (kind === "s") api.svg("path", { d: "M0 -" + tall + " Q9 0 0 " + tall + " Q-9 0 0 -" + tall + " Z", "class": "glass" }, parent);
    else if (kind === "g") api.svg("path", { d: "M0 -" + tall + " Q19 0 0 " + tall + " Q-19 0 0 -" + tall + " Z", "class": "glass" }, parent);
    else if (kind === "n") api.svg("path", { d: "M-9 -" + tall + " L9 -" + tall + " Q0 0 9 " + tall + " L-9 " + tall + " Q0 0 -9 -" + tall + " Z", "class": "glass" }, parent);
    else if (kind === "u") api.svg("path", { d: "M-10 -" + tall + " L10 -" + tall + " L2 " + tall + " L-2 " + tall + " Z", "class": "glass wedge" }, parent);
    else if (kind === "d") api.svg("path", { d: "M-2 -" + tall + " L2 -" + tall + " L10 " + tall + " L-10 " + tall + " Z", "class": "glass wedge" }, parent);
  }

  function tube(api, board, parent) {
    var s = api.svg("svg", { viewBox: "0 0 420 220", "class": "tube", role: "img" }, parent);
    var ends = board.rays.map(function (r) { return r[r.length - 1]; });
    api.svg("title", {}, s).textContent = "The tube with " + (board.blocked ? "a ray stopped part way." : "the rays arriving at heights " + ends[0] + " and " + ends[1] + ".") + " Sensor from " + board.sensor[0] + " to " + board.sensor[1] + ".";
    for (var h = -board.wall; h <= board.wall; h++) {
      api.svg("line", { x1: 0, x2: 420, y1: y(h), y2: y(h), "class": Math.abs(h) === board.wall ? "wall" : h ? "level" : "middle" }, s);
      api.svg("text", { x: 416, y: y(h) + 4, "class": "height" }, s).textContent = h;
    }
    var sx = x(6);
    api.svg("line", { x1: sx, x2: sx, y1: y(board.wall), y2: y(-board.wall), "class": "screen" }, s);
    api.svg("line", { x1: sx, x2: sx, y1: y(board.sensor[1]), y2: y(board.sensor[0]), "class": "sensor" }, s);
    Object.keys(board.stops).forEach(function (b) {
      var gap = board.stops[b], bx = x(+b);
      api.svg("line", { x1: bx, x2: bx, y1: y(board.wall), y2: y(gap[1]) - 3, "class": "ring-stop" }, s);
      api.svg("line", { x1: bx, x2: bx, y1: y(gap[0]) + 3, y2: y(-board.wall), "class": "ring-stop" }, s);
    });
    board.rays.forEach(function (ray, which) {
      var pts = [(x(0) - 30) + "," + y(ray[0])];
      ray.forEach(function (h, i) { pts.push(x(i) + "," + y(h)); });
      api.svg("polyline", { points: pts.join(" "), "class": "ray ray" + which }, s);
      api.svg("circle", { cx: x(ray.length - 1), cy: y(ray[ray.length - 1]), r: 4, "class": "ray-end ray" + which }, s);
    });
    board.slots.forEach(function (kind, i) {
      if (!kind) return;
      var g = api.svg("g", { transform: "translate(" + x(i) + " 110)" }, s);
      glass(api, kind, g, 88);
    });
  }

  function choose(api, kind) {
    chosen = chosen === kind ? null : kind;
    api.redraw();
  }

  function press(board, api, i) {
    var there = board.slots[i];
    if (chosen === null || chosen === there) {
      if (!there) { api.toast("Choose a lens from the tray first."); api.announce("Choose a lens first."); return; }
      api.move({ do: "lift", slot: i });
      return;
    }
    var done = api.move({ do: "place", slot: i, lens: chosen });
    if (done && !done.ok) api.announce(done.message);
  }

  function draw(holder, view, api) {
    var board = view.board, marks = board.marks || {};
    if (view.level.id !== lastLevel) { lastLevel = view.level.id; chosen = null; }
    var frame = api.el("div", "bench");
    tube(api, board, frame);
    var slots = api.el("div", "slots");
    slots.setAttribute("role", "group");
    slots.setAttribute("aria-label", "Slots in the tube, left to right");
    board.slots.forEach(function (kind, i) {
      var b = api.el("button", "slot" + (kind ? " full" : "") + (marks.slot === i ? " mark" : ""));
      b.type = "button";
      b.dataset.key = "slot-" + i;
      b.dataset.slot = i;
      b.setAttribute("aria-label", "Slot " + (i + 1) + ", " + (kind ? board.names[kind] : "empty") + (marks.slot === i ? ", suggested" : ""));
      b.appendChild(api.el("span", "slot-number", String(i + 1)));
      b.appendChild(api.el("span", "slot-lens", kind ? SHORT[kind] : "+"));
      b.addEventListener("click", function () { press(board, api, i); });
      slots.appendChild(b);
    });
    slots.appendChild(api.el("span", "sensor-label", "sensor"));
    slots.addEventListener("keydown", function (event) {
      var d = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
      if (!d || event.target.dataset.slot === undefined) return;
      var next = slots.querySelector('[data-slot="' + (+event.target.dataset.slot + d) + '"]');
      if (next) { event.preventDefault(); next.focus(); }
    });
    frame.appendChild(slots);
    holder.appendChild(frame);

    var tray = api.el("div", "tray glasses");
    tray.setAttribute("role", "group");
    tray.setAttribute("aria-label", "Lens tray");
    board.tray.forEach(function (item, n) {
      var b = api.el("button", "lens" + (item.left ? "" : " used") + (marks.lens === item.kind ? " mark" : ""));
      b.type = "button";
      b.dataset.key = "lens-" + item.kind;
      b.dataset.lens = item.kind;
      b.setAttribute("aria-pressed", String(chosen === item.kind));
      b.setAttribute("aria-label", (n + 1) + ": " + item.name + ", " + item.left + " of " + item.all + " left");
      var s = api.svg("svg", { viewBox: "-20 -24 40 48", "aria-hidden": "true", focusable: "false" }, b);
      glass(api, item.kind, s, 20);
      b.appendChild(api.el("span", "lens-name", item.name));
      b.appendChild(api.el("span", "lens-count", item.left + " of " + item.all + " left"));
      b.addEventListener("click", function () { choose(api, item.kind); });
      tray.appendChild(b);
    });
    holder.appendChild(tray);

    var list = api.el("ul", "rules");
    board.rules.forEach(function (rule) {
      var li = api.el("li", "rule " + rule.state);
      li.appendChild(api.el("span", null, rule.text));
      li.appendChild(api.el("span", "rule-state", rule.state === "holds" ? "✓ yes" : "… not yet"));
      list.appendChild(li);
    });
    holder.appendChild(list);
  }

  window.NoyvjObservatory.start({
    slug: "observatory-lenses",
    modules: ["optics.py", "levels.py", "rules.py"],
    words: { done: "In focus.", locked: "Not yet working" },
    draw: draw,
    key: function (event, api) {
      var n = Number(event.key), view = api.view();
      if (!n || !view.board.tray[n - 1]) return false;
      choose(api, view.board.tray[n - 1].kind);
      return true;
    },
    tutorial: [
      { title: "An empty tube", text: "Put lenses in the tube so the beam lands on the sensor. Nothing is timed. Skip any time." },
      { selector: "#board", title: "Choose and place", text: "Tap a lens in the tray, then a slot under the tube. Tap a filled slot to take it back." },
      { selector: "#board", title: "The two rays", text: "The lines are the edges of the beam. The list below says what the sensor wants." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one slot, then a full arrangement. Only when you ask." },
      { title: "Begin", text: "Try a lens and see where the rays go. Your work is saved as you go." }
    ]
  });
})();
