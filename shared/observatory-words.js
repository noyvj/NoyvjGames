/* The observatory puzzles (planning/observatory-plan.md): a thin layer over shared/workshop-kit.js, the same way shared/library-words.js is. A game's
 * board.js calls NoyvjObservatory.start(config) with the workshop config plus words: {done, locked}. It adds the observatory engine module, puts a dome
 * and a radio mast among the pines, and after each draw swaps the workshop's words and little buildings for the observatory's words and little
 * instruments. */
(function () {
  "use strict";
  var NS = "http://www.w3.org/2000/svg";

  function hash(text) { var h = 7; for (var i = 0; i < text.length; i++) h = (h * 31 + text.charCodeAt(i)) % 2147483647; return h; }

  function node(tag, attrs, parent) {
    var n = document.createElementNS(NS, tag);
    Object.keys(attrs).forEach(function (k) { n.setAttribute(k, attrs[k]); });
    if (parent) parent.appendChild(n);
    return n;
  }

  /* A small brass instrument drawn from the reward's name, so it looks the same on every visit. */
  function instrument(name) {
    var h = hash(name), kind = h % 4;
    var tones = ["#f2bb66", "#9fc4e8", "#c9b37a", "#b8d8b0", "#e3a98a"];
    var tone = tones[Math.floor(h / 7) % tones.length], tilt = (Math.floor(h / 31) % 50) - 25;
    var root = node("svg", { viewBox: "0 0 64 64", "aria-hidden": "true", focusable: "false", "class": "instrument" });
    node("path", { d: "M14 58 H50 L44 52 H20 Z", fill: "#6a4a2c" }, root);
    var g = node("g", { transform: "rotate(" + tilt + " 32 34)", fill: "none", stroke: tone, "stroke-width": 3, "stroke-linecap": "round" }, root);
    if (kind === 0) {        // a dish on its post
      node("path", { d: "M14 22 A20 20 0 0 0 50 22 Z", fill: tone, "fill-opacity": 0.35 }, g);
      node("path", { d: "M32 32 V52 M32 30 L40 12" }, g);
      node("circle", { cx: 40, cy: 12, r: 3, fill: tone }, g);
    } else if (kind === 1) { // a little dome
      node("path", { d: "M12 46 A20 20 0 0 1 52 46 Z", fill: tone, "fill-opacity": 0.35 }, g);
      node("path", { d: "M28 46 A20 24 0 0 1 36 22 M12 46 H52 M20 52 V46 M44 52 V46" }, g);
    } else if (kind === 2) { // a telescope
      node("path", { d: "M14 36 L46 16 L52 26 L20 44 Z", fill: tone, "fill-opacity": 0.35 }, g);
      node("path", { d: "M30 36 L22 52 M30 36 L40 52" }, g);
    } else {                 // a lamp-topped mast
      node("path", { d: "M24 52 L32 14 L40 52 M26 42 H38 M28 32 H36" }, g);
      node("circle", { cx: 32, cy: 12, r: 4, fill: tone }, g);
      node("path", { d: "M20 8 A14 14 0 0 0 20 18 M44 8 A14 14 0 0 1 44 18" }, g);
    }
    var dots = 1 + Math.floor(h / 101) % 3;
    for (var i = 0; i < dots; i++) node("circle", { cx: 8 + ((h >> (i * 3)) % 48), cy: 6 + ((h >> (i * 5)) % 10), r: 1.6, fill: "#ffe39a" }, root);
    return root;
  }

  /* The dome and the mast among the pines. */
  function skyline() {
    var svg = document.querySelector("#forest svg");
    if (!svg || svg.querySelector(".observatory-skyline")) return;
    var g = node("g", { "class": "observatory-skyline" }, svg);
    for (var i = 0; i < 40; i++) node("circle", { cx: (i * 263 + 41) % 1000, cy: (i * 97 + 13) % 300, r: i % 7 === 0 ? 1.8 : 1, fill: "#dfe8ff", opacity: 0.6 }, g);
    node("path", { d: "M400 540 V490 A45 45 0 0 1 490 490 V540 Z", "class": "pine-near" }, g);
    node("path", { d: "M448 446 L466 466", stroke: "#f2bb66", "stroke-width": 5, "stroke-linecap": "round" }, g);
    node("rect", { x: 420, y: 505, width: 10, height: 12, "class": "lamp" }, g);
    node("path", { d: "M560 545 L580 380 L600 545 M566 500 H594 M571 460 H589 M575 420 H585", stroke: "#3d5c4c", "stroke-width": 4, fill: "none" }, g);
    node("circle", { cx: 580, cy: 376, r: 4, "class": "lamp" }, g);
  }

  function relabel(view, words) {
    var done = document.getElementById("done-title"), icon = document.getElementById("done-icon");
    if (view.level.done_now && done) {
      done.textContent = (words.done || "Done.") + " " + view.level.reward + ".";
      if (icon && (icon.dataset.made !== view.level.reward || !icon.querySelector(".instrument"))) { icon.dataset.made = view.level.reward; icon.textContent = ""; icon.appendChild(instrument(view.level.reward)); }
    }
    var items = document.querySelectorAll("#collection-list li");
    Array.prototype.forEach.call(items, function (li, i) {
      var item = view.rewards.items[i];
      if (!item || li.querySelector(".instrument")) return;
      li.textContent = "";
      li.appendChild(instrument(item.name));
      var label = document.createElement("div");
      label.textContent = item.got ? item.name : (words.locked || "Not yet recorded");
      li.appendChild(label);
    });
  }

  window.NoyvjObservatory = {
    instrument: instrument,
    start: function (cfg) {
      var words = cfg.words || {}, draw = cfg.draw;
      cfg.modules = ["../../shared/observatory_core.py"].concat(cfg.modules);
      cfg.draw = function (holder, view, api) {
        draw(holder, view, api);
        Promise.resolve().then(function () { relabel(view, words); });   // after the kit has finished its own words
      };
      window.NoyvjWorkshop.start(cfg);
      skyline();
    }
  };
})();
