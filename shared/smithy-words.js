/* The smithy and metalwork puzzles (planning/smithy-plan.md): a thin layer over shared/workshop-kit.js, the same way shared/observatory-words.js is. A
 * game's board.js calls NoyvjSmithy.start(config) with the workshop config plus words: {done, locked}. It adds the smithy engine module, puts a forge
 * with a glowing hearth and an anvil among the pines, and after each draw swaps the workshop's words and little buildings for the forge's words and
 * little pieces of ironwork. */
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

  /* A small piece of ironwork drawn from the reward's name, so it looks the same on every visit. */
  function ironwork(name) {
    var h = hash(name), kind = h % 5;
    var tones = ["#c9d1d8", "#b9a48a", "#d8a36a", "#a8bfc4", "#c7b7d0"];
    var tone = tones[Math.floor(h / 7) % tones.length], tilt = (Math.floor(h / 31) % 40) - 20;
    var root = node("svg", { viewBox: "0 0 64 64", "aria-hidden": "true", focusable: "false", "class": "ironwork" });
    node("path", { d: "M10 60 H54 L48 54 H16 Z", fill: "#6a4a2c" }, root);
    var g = node("g", { transform: "rotate(" + tilt + " 32 30)", fill: "none", stroke: tone, "stroke-width": 5, "stroke-linecap": "round", "stroke-linejoin": "round" }, root);
    if (kind === 0) {        // a horseshoe
      node("path", { d: "M18 46 C8 26 16 10 32 10 C48 10 56 26 46 46" }, g);
      node("path", { d: "M14 26 h1 M49 26 h1 M20 16 h1 M43 16 h1", stroke: "#3a2a1a", "stroke-width": 3 }, g);
    } else if (kind === 1) { // a hammer
      node("path", { d: "M32 24 V50", stroke: "#8a6236" }, g);
      node("path", { d: "M18 14 H46 V24 H18 Z", fill: tone, "fill-opacity": 0.8 }, g);
    } else if (kind === 2) { // a hook
      node("path", { d: "M32 8 V36 C32 48 46 48 46 36" }, g);
      node("circle", { cx: 32, cy: 10, r: 4 }, g);
    } else if (kind === 3) { // a key
      node("circle", { cx: 32, cy: 16, r: 8 }, g);
      node("path", { d: "M32 24 V50 M32 40 H42 M32 48 H40" }, g);
    } else {                 // a small bell
      node("path", { d: "M18 42 C22 36 20 16 32 14 C44 16 42 36 46 42 Z", fill: tone, "fill-opacity": 0.5 }, g);
      node("path", { d: "M32 14 V8 M32 46 v3" }, g);
    }
    var sparks = 1 + Math.floor(h / 101) % 3;
    for (var i = 0; i < sparks; i++) node("circle", { cx: 6 + ((h >> (i * 3)) % 52), cy: 4 + ((h >> (i * 5)) % 10), r: 1.6, fill: "#ffb347" }, root);
    return root;
  }

  /* The forge with its glowing hearth, and an anvil, among the pines. */
  function skyline() {
    var svg = document.querySelector("#forest svg");
    if (!svg || svg.querySelector(".smithy-skyline")) return;
    var g = node("g", { "class": "smithy-skyline" }, svg);
    node("path", { d: "M420 545 V470 L470 436 L520 470 V545 Z M490 450 V404 H508 V462 Z", "class": "pine-near" }, g);
    node("path", { d: "M444 545 V506 A20 20 0 0 1 484 506 V545 Z", fill: "#e2762a" }, g);
    node("path", { d: "M452 545 V516 A12 12 0 0 1 476 516 V545 Z", "class": "lamp" }, g);
    node("path", { d: "M548 520 H600 Q588 530 578 531 L582 545 H556 L560 531 Q552 530 540 522 Z", "class": "pine-near" }, g);
    for (var i = 0; i < 14; i++) node("circle", { cx: 488 + (i * 29) % 30, cy: 400 - (i * 41) % 120, r: i % 4 === 0 ? 2 : 1.2, fill: "#ffb347", opacity: 0.75 }, g);
  }

  function relabel(view, words) {
    var done = document.getElementById("done-title"), icon = document.getElementById("done-icon");
    if (view.level.done_now && done) {
      done.textContent = (words.done || "Forged:") + " " + view.level.reward + ".";
      if (icon && (icon.dataset.made !== view.level.reward || !icon.querySelector(".ironwork"))) { icon.dataset.made = view.level.reward; icon.textContent = ""; icon.appendChild(ironwork(view.level.reward)); }
    }
    var items = document.querySelectorAll("#collection-list li");
    Array.prototype.forEach.call(items, function (li, i) {
      var item = view.rewards.items[i];
      if (!item || li.querySelector(".ironwork")) return;
      li.textContent = "";
      li.appendChild(ironwork(item.name));
      var label = document.createElement("div");
      label.textContent = item.got ? item.name : (words.locked || "Not yet forged");
      li.appendChild(label);
    });
  }

  window.NoyvjSmithy = {
    ironwork: ironwork,
    start: function (cfg) {
      var words = cfg.words || {}, draw = cfg.draw;
      cfg.modules = ["../../shared/smithy_core.py"].concat(cfg.modules);
      cfg.draw = function (holder, view, api) {
        draw(holder, view, api);
        Promise.resolve().then(function () { relabel(view, words); });   // after the kit has finished its own words
      };
      window.NoyvjWorkshop.start(cfg);
      skyline();
    }
  };
})();
