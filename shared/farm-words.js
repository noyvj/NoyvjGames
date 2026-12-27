/* The farm and greenhouse puzzles (planning/farm-plan.md): a thin layer over shared/workshop-kit.js so the farm reuses the workshop's page glue
 * unchanged. A game's board.js calls NoyvjFarm.start(config) with the workshop config plus words: {done, locked}. It adds the farm engine module, and
 * after each draw swaps the workshop's words and little buildings for the farm's words and potted plants. */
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

  /* A potted plant drawn from the reward's name, so it is the same on every visit. */
  function plant(name) {
    var h = hash(name);
    var root = node("svg", { viewBox: "0 0 64 64", "aria-hidden": "true", focusable: "false", "class": "plant-icon" });
    var leaf = [["#6fa85a", "#9fd28a"], ["#4f9a78", "#8fd0b0"], ["#8a9a4a", "#c4d27f"], ["#5c8f5c", "#a8cf9a"]][h % 4];
    var flower = ["#f2bb66", "#e88f8f", "#c9a0e8", "#f4efe0"][Math.floor(h / 4) % 4];
    node("path", { d: "M18 44 H46 L42 60 H22 Z", fill: "#a8603c" }, root);
    node("rect", { x: 16, y: 40, width: 32, height: 6, rx: 2, fill: "#c07a50" }, root);
    var top = 10 + (Math.floor(h / 7) % 12), pairs = 2 + (Math.floor(h / 11) % 2);
    node("path", { d: "M32 40 V" + top, stroke: leaf[0], "stroke-width": 3, fill: "none" }, root);
    for (var i = 0; i < pairs; i++) {
      var y = 38 - i * ((36 - top) / pairs), reach = 14 - i * 3;
      node("path", { d: "M32 " + y + " Q" + (32 - reach) + " " + (y - 2) + " " + (32 - reach - 2) + " " + (y - 11) + " Q" + (32 - 4) + " " + (y - 10) + " 32 " + y + " Z", fill: leaf[0] }, root);
      node("path", { d: "M32 " + (y - 3) + " Q" + (32 + reach) + " " + (y - 5) + " " + (32 + reach + 2) + " " + (y - 14) + " Q" + (32 + 4) + " " + (y - 13) + " 32 " + (y - 3) + " Z", fill: leaf[1] }, root);
    }
    for (var p = 0; p < 5; p++) {
      var a = p * Math.PI * 2 / 5 - Math.PI / 2;
      node("circle", { cx: 32 + 5 * Math.cos(a), cy: top + 5 * Math.sin(a), r: 3.6, fill: flower }, root);
    }
    node("circle", { cx: 32, cy: top, r: 3, fill: "#5a3a10" }, root);
    return root;
  }

  function relabel(view, words) {
    var done = document.getElementById("done-title"), icon = document.getElementById("done-icon");
    if (view.level.done_now && done) {
      done.textContent = (words.done || "Grown.") + " " + view.level.reward + ".";
      if (icon && (icon.dataset.plant !== view.level.reward || !icon.querySelector(".plant-icon"))) { icon.dataset.plant = view.level.reward; icon.textContent = ""; icon.appendChild(plant(view.level.reward)); }
    }
    var items = document.querySelectorAll("#collection-list li");
    Array.prototype.forEach.call(items, function (li, i) {
      var item = view.rewards.items[i];
      if (!item || li.querySelector(".plant-icon")) return;
      li.textContent = "";
      li.appendChild(plant(item.name));
      var label = document.createElement("div");
      label.textContent = item.got ? item.name : (words.locked || "Not yet grown");
      li.appendChild(label);
    });
  }

  window.NoyvjFarm = {
    plant: plant,
    start: function (cfg) {
      var words = cfg.words || {}, draw = cfg.draw;
      cfg.modules = ["../../shared/farm_core.py"].concat(cfg.modules);
      cfg.draw = function (holder, view, api) {
        draw(holder, view, api);
        Promise.resolve().then(function () { relabel(view, words); });   // after the kit has finished its own words
      };
      window.NoyvjWorkshop.start(cfg);
    }
  };
})();
