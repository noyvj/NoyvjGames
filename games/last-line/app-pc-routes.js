/* Last Line, Desktop: R lays each gate's route over the garden in its own line pattern, with its length. The shortest one arrives first, so it
   is the gate to watch. Routes and lengths are the engine's. */
(function () {
  "use strict";

  var A = window.LastLineApp;
  if (!A.isPc) return;
  var $ = A.$, setText = A.setText;
  var on = false;
  var PATTERNS = [["none", "solid"], ["0.7 0.35", "dashed"], ["0.18 0.3", "dotted"]];

  function draw() {
    var v = A.view, g = A.marks("routes"), note = $("routes-note");
    var show = on && !A.replay && !v.run.over;
    $("routes-button").setAttribute("aria-pressed", String(on));
    note.hidden = !show;
    if (!show) return;
    var size = v.board.size, gates = v.board.gates;
    var shortest = Math.min.apply(null, gates.map(function (x) { return x.length; }));
    var words = gates.map(function (gate, n) {
      var pattern = PATTERNS[n % PATTERNS.length];
      var points = v.board.routes[n].map(function (c) { return (c % size + 0.5) + "," + (Math.floor(c / size) + 0.5); }).join(" ");
      A.svg(g, "polyline", { points: points, class: "route-under" });
      A.svg(g, "polyline", { points: points, class: "route-line route-" + (n + 1), "stroke-dasharray": pattern[0] });
      var short = gates.length > 1 && gate.length === shortest;
      return "Gate " + gate.n + " (" + pattern[1] + " line): " + gate.length + " steps" + (short ? ", the shortest" : "");
    });
    gates.forEach(function (gate) {
      var x = Math.min(size - 3.4, Math.max(3.4, gate.x + 0.5));
      var y = gate.y === 0 ? 2 : gate.y === size - 1 ? size - 1.4 : gate.y + (gate.y > size / 2 ? -0.9 : 1.9);
      A.svg(g, "text", { x: x, y: y, class: "route-label", "text-anchor": "middle" }, "Gate " + gate.n + ": " + gate.length);
    });
    setText(note, words.join("; ") + ".");
  }

  A.toggleRoutes = function () {
    on = !on;
    draw();
    A.announce(on ? $("routes-note").textContent || "Gate routes on." : "Gate routes off.");
  };
  $("routes-button").addEventListener("click", A.toggleRoutes);
  document.addEventListener("keydown", function (e) {
    if (e.defaultPrevented || e.repeat || e.key.toLowerCase() !== "r" || A.keysBusy(e) || A.replay) return;
    e.preventDefault();
    A.toggleRoutes();
  });
  A.renderers.push(draw);
})();
