/* The healer's hut and shrine puzzles (planning/healer-plan.md): a thin layer over shared/workshop-kit.js, the same way shared/apothecary-words.js is.
 * A game's board.js calls NoyvjHealer.start(config) with the workshop config plus words: {done, locked}. After each draw it swaps the workshop's words
 * and little buildings for the hut's words and little paper lanterns. The healer's engine module is added for it. */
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

  /* A paper lantern drawn from the reward's name, so it looks the same on every visit. */
  function lantern(name) {
    var h = hash(name);
    var papers = ["#e0a458", "#c96f5a", "#7fa66a", "#6b93b0", "#a17fb5", "#d4bd63"];
    var root = node("svg", { viewBox: "0 0 64 64", "aria-hidden": "true", focusable: "false", "class": "healer-lantern" });
    var rx = 14 + (h % 9), ry = 17 + (Math.floor(h / 11) % 7), paper = papers[Math.floor(h / 53) % papers.length];
    node("path", { d: "M32 2 V" + (34 - ry), stroke: "#8a6236", "stroke-width": 2 }, root);
    node("ellipse", { cx: 32, cy: 34, rx: rx + 6, ry: ry + 5, fill: paper, opacity: 0.16 }, root);
    node("ellipse", { cx: 32, cy: 34, rx: rx, ry: ry, fill: paper }, root);
    var ribs = 1 + (Math.floor(h / 101) % 3);
    for (var i = 1; i <= ribs; i++) node("ellipse", { cx: 32, cy: 34, rx: Math.max(2, rx - (rx * i) / (ribs + 1)), ry: ry, fill: "none", stroke: "#3b2a17", "stroke-width": 1, opacity: 0.5 }, root);
    node("rect", { x: 26, y: 34 - ry - 2, width: 12, height: 4, rx: 1, fill: "#5a3d22" }, root);
    node("rect", { x: 26, y: 34 + ry - 2, width: 12, height: 4, rx: 1, fill: "#5a3d22" }, root);
    var mark = Math.floor(h / 7) % 3;
    if (mark === 0) node("circle", { cx: 32, cy: 34, r: 4, fill: "#fff3cf" }, root);
    else if (mark === 1) node("path", { d: "M32 28 L37 38 L27 38 Z", fill: "#fff3cf" }, root);
    else node("path", { d: "M24 34 q8 -9 16 0 q-8 9 -16 0 Z", fill: "#fff3cf" }, root);
    node("path", { d: "M32 " + (36 + ry) + " v" + (6 + (h % 4)), stroke: "#c2524a", "stroke-width": 3 }, root);
    return root;
  }

  function relabel(view, words) {
    var done = document.getElementById("done-title"), icon = document.getElementById("done-icon");
    if (view.level.done_now && done) {
      done.textContent = (words.done || "Done.") + " " + view.level.reward + ".";
      if (icon && (icon.dataset.lantern !== view.level.reward || !icon.querySelector(".healer-lantern"))) { icon.dataset.lantern = view.level.reward; icon.textContent = ""; icon.appendChild(lantern(view.level.reward)); }
    }
    var items = document.querySelectorAll("#collection-list li");
    Array.prototype.forEach.call(items, function (li, i) {
      var item = view.rewards.items[i];
      if (!item || li.querySelector(".healer-lantern")) return;
      li.textContent = "";
      li.appendChild(lantern(item.name));
      var label = document.createElement("div");
      label.textContent = item.got ? item.name : (words.locked || "Not yet lit");
      li.appendChild(label);
    });
  }

  window.NoyvjHealer = {
    lantern: lantern,
    start: function (cfg) {
      var words = cfg.words || {}, draw = cfg.draw;
      cfg.modules = ["../../shared/healer_core.py"].concat(cfg.modules);
      cfg.draw = function (holder, view, api) {
        draw(holder, view, api);
        Promise.resolve().then(function () { relabel(view, words); });   // after the kit has finished its own words
      };
      window.NoyvjWorkshop.start(cfg);
    }
  };
})();
