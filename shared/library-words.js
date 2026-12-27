/* The library puzzles (planning/library-plan.md): a thin layer over shared/workshop-kit.js, the same way shared/sawmill-words.js is. A game's board.js
 * calls NoyvjLibrary.start(config) with the workshop config plus words: {done, locked}. It adds the library engine module, and after each draw swaps the
 * workshop's words and little buildings for the library's words and little bound books. */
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

  /* A bound book drawn from the reward's name, so it looks the same on every visit. */
  function bound(name) {
    var h = hash(name);
    var covers = ["#8a3f33", "#3f6b4d", "#3c587c", "#8a6a2c", "#6a4a73", "#5d6468"];
    var root = node("svg", { viewBox: "0 0 64 64", "aria-hidden": "true", focusable: "false", "class": "bound-book" });
    var w = 30 + (h % 12), x = (64 - w) / 2;
    node("rect", { x: x, y: 8, width: w, height: 48, rx: 3, fill: covers[h % covers.length] }, root);
    node("rect", { x: x + w - 4, y: 10, width: 6, height: 44, fill: "#e8dcc0" }, root);
    node("rect", { x: x, y: 8, width: 6, height: 48, fill: "#1f150e", opacity: 0.45 }, root);
    var bands = 2 + (Math.floor(h / 13) % 3);
    for (var i = 0; i < bands; i++) node("rect", { x: x, y: 16 + i * (30 / bands), width: w - 4, height: 2.5, fill: "#f2bb66" }, root);
    var mark = Math.floor(h / 101) % 3, cx = x + w / 2, cy = 46;
    if (mark === 0) node("circle", { cx: cx, cy: cy, r: 4, fill: "#f2bb66" }, root);
    else if (mark === 1) node("path", { d: "M" + cx + " " + (cy - 5) + " L" + (cx + 5) + " " + (cy + 4) + " L" + (cx - 5) + " " + (cy + 4) + " Z", fill: "#f2bb66" }, root);
    else node("rect", { x: cx - 4, y: cy - 4, width: 8, height: 8, fill: "#f2bb66" }, root);
    return root;
  }

  function relabel(view, words) {
    var done = document.getElementById("done-title"), icon = document.getElementById("done-icon");
    if (view.level.done_now && done) {
      done.textContent = (words.done || "Done.") + " " + view.level.reward + ".";
      if (icon && (icon.dataset.bound !== view.level.reward || !icon.querySelector(".bound-book"))) { icon.dataset.bound = view.level.reward; icon.textContent = ""; icon.appendChild(bound(view.level.reward)); }
    }
    var items = document.querySelectorAll("#collection-list li");
    Array.prototype.forEach.call(items, function (li, i) {
      var item = view.rewards.items[i];
      if (!item || li.querySelector(".bound-book")) return;
      li.textContent = "";
      li.appendChild(bound(item.name));
      var label = document.createElement("div");
      label.textContent = item.got ? item.name : (words.locked || "Not yet found");
      li.appendChild(label);
    });
  }

  window.NoyvjLibrary = {
    bound: bound,
    start: function (cfg) {
      var words = cfg.words || {}, draw = cfg.draw;
      cfg.modules = ["../../shared/library_core.py"].concat(cfg.modules);
      cfg.draw = function (holder, view, api) {
        draw(holder, view, api);
        Promise.resolve().then(function () { relabel(view, words); });   // after the kit has finished its own words
      };
      window.NoyvjWorkshop.start(cfg);
    }
  };
})();
