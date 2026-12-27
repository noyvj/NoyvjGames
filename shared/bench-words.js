/* The workshop and robotics bench puzzles (planning/bench-plan.md): a thin layer over shared/workshop-kit.js so the bench reuses the workshop's page glue
 * unchanged. A game's board.js calls NoyvjBench.start(config) with the workshop config plus words: {done, locked}. It adds the bench engine module, and
 * after each draw swaps the workshop's words and little buildings for the bench's words and cog badges. */
(function () {
  "use strict";
  var NS = "http://www.w3.org/2000/svg";

  function hash(text) { var h = 7; for (var i = 0; i < text.length; i++) h = (h * 31 + text.charCodeAt(i)) % 2147483647; return h; }

  function node(tag, attrs, parent) {
    var n = document.createElementNS(NS, tag);
    Object.keys(attrs || {}).forEach(function (k) { n.setAttribute(k, attrs[k]); });
    if (parent) parent.appendChild(n);
    return n;
  }

  /* A cog badge drawn from the reward's name, so it is the same on every visit. */
  function cog(name) {
    var h = hash(name);
    var root = node("svg", { viewBox: "0 0 64 64", "aria-hidden": "true", focusable: "false", "class": "cog-icon" });
    var tones = [["#c98f52", "#ffd998"], ["#8fb8a4", "#cfeade"], ["#a7a3d0", "#ddd9f4"], ["#c97f6a", "#f0bfae"]][h % 4];
    var teeth = 7 + (Math.floor(h / 4) % 5), d = "";
    for (var i = 0; i < teeth * 2; i++) {
      var radius = i % 2 ? 22 : 29, a0 = (i / (teeth * 2)) * Math.PI * 2, a1 = ((i + 0.7) / (teeth * 2)) * Math.PI * 2;
      d += (i ? " L" : "M") + (32 + radius * Math.cos(a0)).toFixed(1) + " " + (32 + radius * Math.sin(a0)).toFixed(1) +
        " L" + (32 + radius * Math.cos(a1)).toFixed(1) + " " + (32 + radius * Math.sin(a1)).toFixed(1);
    }
    node("path", { d: d + " Z", fill: tones[0] }, root);
    node("circle", { cx: 32, cy: 32, r: 14, fill: "#2b2119" }, root);
    var mark = Math.floor(h / 23) % 3;
    if (mark === 0) node("path", { d: "M26 34 L32 24 L38 34 Z", fill: tones[1] }, root);
    else if (mark === 1) { node("circle", { cx: 28, cy: 30, r: 3, fill: tones[1] }, root); node("circle", { cx: 36, cy: 30, r: 3, fill: tones[1] }, root); node("rect", { x: 26, y: 36, width: 12, height: 3, fill: tones[1] }, root); }
    else node("rect", { x: 26, y: 26, width: 12, height: 12, fill: tones[1], transform: "rotate(45 32 32)" }, root);
    return root;
  }

  function relabel(view, words) {
    var done = document.getElementById("done-title"), icon = document.getElementById("done-icon");
    if (view.level.done_now && done) {
      done.textContent = (words.done || "Done.") + " " + view.level.reward + ".";
      if (icon && (icon.dataset.cog !== view.level.reward || !icon.querySelector(".cog-icon"))) { icon.dataset.cog = view.level.reward; icon.textContent = ""; icon.appendChild(cog(view.level.reward)); }
    }
    var items = document.querySelectorAll("#collection-list li");
    Array.prototype.forEach.call(items, function (li, i) {
      var item = view.rewards.items[i];
      if (!item || li.querySelector(".cog-icon")) return;
      li.textContent = "";
      li.appendChild(cog(item.name));
      var label = document.createElement("div");
      label.textContent = item.got ? item.name : (words.locked || "Not yet made");
      li.appendChild(label);
    });
  }

  window.NoyvjBench = {
    cog: cog,
    node: node,
    start: function (cfg) {
      var words = cfg.words || {}, draw = cfg.draw;
      cfg.modules = ["../../shared/bench_core.py"].concat(cfg.modules);
      cfg.draw = function (holder, view, api) {
        draw(holder, view, api);
        Promise.resolve().then(function () { relabel(view, words); });   // after the kit has finished its own words
      };
      window.NoyvjWorkshop.start(cfg);
    }
  };
})();
