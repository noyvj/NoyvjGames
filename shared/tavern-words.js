/* The tavern and meeting hall puzzles (planning/tavern-plan.md): a thin layer over shared/workshop-kit.js, the same way shared/library-words.js is. A game's
 * board.js calls NoyvjTavern.start(config) with the workshop config plus words: {done, locked}. It adds the tavern engine module, puts a lamp-lit inn with a
 * hanging sign among the pines, and after each draw swaps the workshop's words and little buildings for the tavern's words and little mugs. */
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

  /* A little mug drawn from the reward's name, so it looks the same on every visit. */
  function mug(name) {
    var h = hash(name), kind = h % 3;
    var glazes = ["#b9783f", "#7f9a72", "#8a6aa0", "#5f86a8", "#a8503f", "#c2a34a"];
    var glaze = glazes[Math.floor(h / 7) % glazes.length];
    var root = node("svg", { viewBox: "0 0 64 64", "aria-hidden": "true", focusable: "false", "class": "tavern-mug" });
    var w = 26 + Math.floor(h / 13) % 10, x = 29 - w / 2, top = kind === 2 ? 20 : 16;
    node("path", { d: "M" + (x + w) + " " + (top + 8) + " q14 2 12 12 q-2 9 -12 9", fill: "none", stroke: glaze, "stroke-width": 5 }, root);
    if (kind === 2) node("path", { d: "M" + x + " " + top + " h" + w + " l-4 38 h" + (-(w - 8)) + " Z", fill: glaze }, root);
    else node("rect", { x: x, y: top, width: w, height: 58 - top, rx: kind === 0 ? 3 : 9, fill: glaze }, root);
    node("path", { d: "M" + x + " " + (top + 2) + " q" + (w / 4) + " -10 " + (w / 2) + " -3 q" + (w / 4) + " -7 " + (w / 2) + " 3 Z", fill: "#f4ecd8" }, root);
    var band = Math.floor(h / 101) % 3, cx = x + w / 2;
    if (band === 0) node("path", { d: "M" + x + " " + (top + 16) + " h" + w + " M" + x + " " + (top + 26) + " h" + w, stroke: "#2b1b0e", "stroke-width": 2, fill: "none" }, root);
    else if (band === 1) node("circle", { cx: cx, cy: top + 21, r: 6, fill: "#f2bb66" }, root);
    else node("path", { d: "M" + cx + " " + (top + 13) + " l6 9 l-6 9 l-6 -9 Z", fill: "#f4ecd8" }, root);
    return root;
  }

  /* The inn among the pines. */
  function skyline() {
    var svg = document.querySelector("#forest svg");
    if (!svg || svg.querySelector(".tavern-skyline")) return;
    var g = node("g", { "class": "tavern-skyline" }, svg);
    node("path", { d: "M420 550 V485 L410 488 L500 420 L590 488 L580 485 V550 Z", "class": "pine-near" }, g);
    node("rect", { x: 548, y: 430, width: 16, height: 34, "class": "pine-near" }, g);
    [438, 470, 520, 552].forEach(function (x) { node("rect", { x: x, y: 500, width: 13, height: 15, "class": "lamp" }, g); });
    node("rect", { x: 490, y: 514, width: 20, height: 36, fill: "#f2bb66", opacity: 0.55 }, g);
    node("path", { d: "M584 488 H626 V496", stroke: "#3d5c4c", "stroke-width": 4, fill: "none" }, g);
    node("rect", { x: 612, y: 496, width: 28, height: 20, rx: 3, fill: "#8a6236" }, g);
    node("circle", { cx: 626, cy: 506, r: 5, "class": "lamp" }, g);
    node("path", { d: "M556 430 q-12 -18 6 -32 q14 -12 2 -30", stroke: "#9fc4b0", "stroke-width": 6, fill: "none", opacity: 0.2, "stroke-linecap": "round" }, g);
  }

  function relabel(view, words) {
    var done = document.getElementById("done-title"), icon = document.getElementById("done-icon");
    if (view.level.done_now && done) {
      done.textContent = (words.done || "Done.") + " " + view.level.reward + ".";
      if (icon && (icon.dataset.made !== view.level.reward || !icon.querySelector(".tavern-mug"))) { icon.dataset.made = view.level.reward; icon.textContent = ""; icon.appendChild(mug(view.level.reward)); }
    }
    var items = document.querySelectorAll("#collection-list li");
    Array.prototype.forEach.call(items, function (li, i) {
      var item = view.rewards.items[i];
      if (!item || li.querySelector(".tavern-mug")) return;
      li.textContent = "";
      li.appendChild(mug(item.name));
      var label = document.createElement("div");
      label.textContent = item.got ? item.name : (words.locked || "Not yet earned");
      li.appendChild(label);
    });
  }

  window.NoyvjTavern = {
    mug: mug,
    start: function (cfg) {
      var words = cfg.words || {}, draw = cfg.draw;
      cfg.modules = ["../../shared/tavern_core.py"].concat(cfg.modules);
      cfg.draw = function (holder, view, api) {
        draw(holder, view, api);
        Promise.resolve().then(function () { relabel(view, words); });   // after the kit has finished its own words
      };
      window.NoyvjWorkshop.start(cfg);
      skyline();
    }
  };
})();
