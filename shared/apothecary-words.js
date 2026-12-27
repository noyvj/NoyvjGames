/* The apothecary and kitchen puzzles (planning/apothecary-plan.md): a thin layer over shared/workshop-kit.js, the same way shared/library-words.js is.
 * A game's board.js calls NoyvjApothecary.start(config) with the workshop config plus words: {done, locked}. It adds the kitchen engine module, and after
 * each draw swaps the workshop's words and little buildings for the kitchen's words and little corked jars. */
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

  /* A stoppered jar drawn from the reward's name, so it looks the same on every visit. */
  function jar(name) {
    var h = hash(name);
    var fills = ["#c98a3a", "#6f9a55", "#a8503f", "#4f7f8f", "#8b6aa8", "#c2b04a"];
    var root = node("svg", { viewBox: "0 0 64 64", "aria-hidden": "true", focusable: "false", "class": "kitchen-jar" });
    var w = 30 + (h % 12), x = (64 - w) / 2, round = 6 + (Math.floor(h / 7) % 10), level = 26 + (Math.floor(h / 53) % 14);
    node("rect", { x: x + w * 0.22, y: 6, width: w * 0.56, height: 9, rx: 2, fill: "#8a6236" }, root);
    node("rect", { x: x, y: 14, width: w, height: 44, rx: round, fill: "#d8ece4", opacity: 0.28 }, root);
    node("rect", { x: x + 3, y: 58 - level, width: w - 6, height: level - 3, rx: Math.max(2, round - 3), fill: fills[h % fills.length] }, root);
    node("rect", { x: x, y: 14, width: w, height: 44, rx: round, fill: "none", stroke: "#e8f2ec", "stroke-width": 2 }, root);
    node("rect", { x: x + 6, y: 32, width: w - 12, height: 13, rx: 2, fill: "#efe3c4" }, root);
    var mark = Math.floor(h / 101) % 3, cx = x + w / 2;
    if (mark === 0) node("circle", { cx: cx, cy: 38.5, r: 4, fill: "#5a3d22" }, root);
    else if (mark === 1) node("path", { d: "M" + cx + " 34 L" + (cx + 5) + " 43 L" + (cx - 5) + " 43 Z", fill: "#5a3d22" }, root);
    else node("path", { d: "M" + (cx - 7) + " 39 q7 -8 14 0 q-7 8 -14 0 Z", fill: "#5a3d22" }, root);
    return root;
  }

  function relabel(view, words) {
    var done = document.getElementById("done-title"), icon = document.getElementById("done-icon");
    if (view.level.done_now && done) {
      done.textContent = (words.done || "Done.") + " " + view.level.reward + ".";
      if (icon && (icon.dataset.jar !== view.level.reward || !icon.querySelector(".kitchen-jar"))) { icon.dataset.jar = view.level.reward; icon.textContent = ""; icon.appendChild(jar(view.level.reward)); }
    }
    var items = document.querySelectorAll("#collection-list li");
    Array.prototype.forEach.call(items, function (li, i) {
      var item = view.rewards.items[i];
      if (!item || li.querySelector(".kitchen-jar")) return;
      li.textContent = "";
      li.appendChild(jar(item.name));
      var label = document.createElement("div");
      label.textContent = item.got ? item.name : (words.locked || "Not yet made");
      li.appendChild(label);
    });
  }

  window.NoyvjApothecary = {
    jar: jar,
    start: function (cfg) {
      var words = cfg.words || {}, draw = cfg.draw;
      cfg.modules = ["../../shared/apothecary_core.py"].concat(cfg.modules);
      cfg.draw = function (holder, view, api) {
        draw(holder, view, api);
        Promise.resolve().then(function () { relabel(view, words); });   // after the kit has finished its own words
      };
      window.NoyvjWorkshop.start(cfg);
    }
  };
})();
