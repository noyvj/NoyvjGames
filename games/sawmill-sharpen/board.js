/* Sharpening: draws the blade on the stone, its sparks, the dials and the list of touches. Glue only: what the sparks do is the engine's answer. */
(function () {
  "use strict";
  var COLOURS = ["#8a8f8c", "#d65a3a", "#f08a3c", "#f2c14e", "#ffe9a3", "#ffffff"];

  function fan(api, root, gauge, x, y) {
    var count = [1, 3, 6, 10, 15, 22][gauge.band], reach = 14 + gauge.band * 13;
    for (var i = 0; i < count; i++) {
      var spread = count === 1 ? 0 : (i / (count - 1) - 0.5);
      var angle = (-90 + gauge.lean * 45 + spread * (gauge.lean ? 40 : 110)) * Math.PI / 180;
      var length = reach * (0.7 + 0.3 * ((i * 7) % 5) / 4);
      api.svg("line", { x1: x + Math.cos(angle) * 6, y1: y + Math.sin(angle) * 6, x2: x + Math.cos(angle) * length, y2: y + Math.sin(angle) * length,
        stroke: COLOURS[gauge.band], "class": "spark" }, root);
    }
  }

  function scene(api, board) {
    var said = board.gauges.length ? board.gauges.map(function (g) {
      return g.words + (g.lean ? (g.lean > 0 ? ", leaning to the steep side" : ", leaning to the shallow side") : "");
    }).join("; ") : "not touched yet";
    var root = api.svg("svg", { viewBox: "0 0 320 170", "class": "scene", role: "img", "aria-label": "Blade on the whetstone at " + board.dials[0].value + " degrees. Sparks: " + said });
    api.svg("rect", { x: 10, y: 130, width: 300, height: 30, rx: 6, "class": "stone" }, root);
    var angle = board.dials[0].value;
    var blade = api.svg("g", { transform: "translate(120 130) rotate(" + (-angle) + ")" }, root);
    api.svg("path", { d: "M0 0 L70 -20 L120 -20 L120 0 Z", "class": "steel" }, blade);
    api.svg("rect", { x: 118, y: -17, width: 60, height: 13, rx: 5, "class": "handle" }, blade);
    var gauges = board.gauges.length ? board.gauges : [];
    gauges.forEach(function (gauge, i) { fan(api, root, gauge, 120 - (gauges.length - 1) * 45 + i * 90, 127); });
    return root;
  }

  function meter(api, gauge) {
    var row = api.el("div", "spark-row");
    row.appendChild(api.el("span", "spark-name", gauge.name));
    var bar = api.el("span", "bar");
    bar.setAttribute("aria-hidden", "true");
    for (var i = 1; i <= 5; i++) bar.appendChild(api.el("span", i <= gauge.band ? "lit" : ""));
    row.appendChild(bar);
    var lean = gauge.lean > 0 ? " · leans steep ▶" : gauge.lean < 0 ? " · ◀ leans shallow" : "";
    row.appendChild(api.el("span", "spark-words", gauge.band + " of 5: " + gauge.words + lean));
    return row;
  }

  function dial(api, spec, i, mark) {
    var row = api.el("div", "dial");
    var label = api.el("label", "dial-name", spec.name + ": " + spec.value + "°" + (mark !== undefined ? " (try " + mark + "°)" : ""));
    label.setAttribute("for", "dial-" + i);
    row.appendChild(label);
    function step(by) { return function () { api.move({ do: "dial", dial: i, value: Math.max(spec.low, Math.min(spec.high, spec.value + by)) }); }; }
    var down = api.el("button", null, "−");
    down.type = "button";
    down.id = "down-" + i;
    down.dataset.key = "down-" + i;
    down.setAttribute("aria-label", "Turn " + spec.name.toLowerCase() + " down");
    down.disabled = spec.value <= spec.low;
    down.addEventListener("click", step(-1));
    var slider = api.el("input");
    slider.type = "range";
    slider.id = "dial-" + i;
    slider.min = spec.low;
    slider.max = spec.high;
    slider.step = 1;
    slider.value = spec.value;
    slider.dataset.key = "dial-" + i;
    slider.addEventListener("input", function () { label.textContent = spec.name + ": " + slider.value + "°"; });
    slider.addEventListener("change", function () { api.move({ do: "dial", dial: i, value: Number(slider.value) }); });
    var up = api.el("button", null, "+");
    up.type = "button";
    up.id = "up-" + i;
    up.dataset.key = "up-" + i;
    up.setAttribute("aria-label", "Turn " + spec.name.toLowerCase() + " up");
    up.disabled = spec.value >= spec.high;
    up.addEventListener("click", step(1));
    row.appendChild(down);
    row.appendChild(slider);
    row.appendChild(up);
    return row;
  }

  function draw(holder, view, api) {
    var board = view.board;
    holder.appendChild(scene(api, board));
    board.gauges.forEach(function (gauge) { holder.appendChild(meter(api, gauge)); });
    board.dials.forEach(function (spec, i) { holder.appendChild(dial(api, spec, i, board.marks && board.marks.dial ? board.marks.dial[i] : undefined)); });
    var touch = api.el("button", "primary", "Touch the stone (T)");
    touch.type = "button";
    touch.id = "touch-button";
    touch.dataset.key = "touch";
    touch.addEventListener("click", function () { api.move({ do: "touch" }); });
    holder.appendChild(touch);
    if (board.history.length) {
      var list = api.el("ol", "history");
      list.setAttribute("aria-label", "Touches so far");
      board.history.forEach(function (entry) { list.appendChild(api.el("li", null, entry.setting + ": " + entry.words)); });
      holder.appendChild(list);
    }
  }

  window.NoyvjSawmill.start({
    slug: "sawmill-sharpen",
    modules: ["stone.py", "levels.py", "rules.py"],
    words: { done: "Sharpened.", locked: "Still blunt" },
    draw: draw,
    key: function (event) {
      var id = { t: "touch-button", "[": "down-0", "]": "up-0" }[event.key.toLowerCase()];
      var node = id && document.getElementById(id);
      if (node && !node.disabled) { node.click(); return true; }
      return false;
    },
    tutorial: [
      { title: "The whetstone", text: "Each blade has one true angle. Read the sparks to find it. Nothing is timed and nothing wears away. Skip any time." },
      { selector: "#board", title: "Set and touch", text: "Turn the dial, then touch the stone. Stronger, whiter sparks mean you are nearer." },
      { selector: "#board", title: "Read the list", text: "Every touch is written down, so you can reason from all of them." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge says what your touches already tell you, then a setting to try. Only when you ask." },
      { title: "Begin", text: "Start with the kindling hatchet. Your work is saved as you go." }
    ]
  });
})();
