/* The sawmill puzzles (planning/sawmill-plan.md): a thin layer over shared/workshop-kit.js so the sawmill reuses the workshop's page glue unchanged.
 * A game's board.js calls NoyvjSawmill.start(config) with the workshop config plus words: {done, locked}. It adds the sawmill engine module, and after
 * each draw swaps the workshop's words and little buildings for the sawmill's words and log ends. */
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

  /* The sawn end of a log, drawn from the reward's name so it is the same on every visit. */
  function logEnd(name) {
    var h = hash(name);
    var root = node("svg", { viewBox: "0 0 64 64", "aria-hidden": "true", focusable: "false", "class": "log-end" });
    node("circle", { cx: 32, cy: 32, r: 29, fill: "#5a3b22" }, root);
    node("circle", { cx: 32, cy: 32, r: 24, fill: "#d9a96a" }, root);
    var dx = (h % 7) - 3, dy = (Math.floor(h / 7) % 7) - 3, rings = 3 + (Math.floor(h / 49) % 3);
    for (var i = 1; i <= rings; i++) {
      node("circle", { cx: 32 + dx * (1 - i / (rings + 1)), cy: 32 + dy * (1 - i / (rings + 1)), r: 21 * i / (rings + 0.5), fill: "none", stroke: "#8a5f3c", "stroke-width": 1.8 }, root);
    }
    var angle = (h % 360) * Math.PI / 180;
    node("line", { x1: 32 + dx, y1: 32 + dy, x2: 32 + Math.cos(angle) * 24, y2: 32 + Math.sin(angle) * 24, stroke: "#8a5f3c", "stroke-width": 1.5 }, root);
    return root;
  }

  function relabel(view, words) {
    var done = document.getElementById("done-title"), icon = document.getElementById("done-icon");
    if (view.level.done_now && done) {
      done.textContent = (words.done || "Done.") + " " + view.level.reward + ".";
      if (icon && (icon.dataset.sawn !== view.level.reward || !icon.querySelector(".log-end"))) { icon.dataset.sawn = view.level.reward; icon.textContent = ""; icon.appendChild(logEnd(view.level.reward)); }
    }
    var items = document.querySelectorAll("#collection-list li");
    Array.prototype.forEach.call(items, function (li, i) {
      var item = view.rewards.items[i];
      if (!item || li.querySelector(".log-end")) return;
      li.textContent = "";
      li.appendChild(logEnd(item.name));
      var label = document.createElement("div");
      label.textContent = item.got ? item.name : (words.locked || "Not yet cut");
      li.appendChild(label);
    });
  }

  window.NoyvjSawmill = {
    logEnd: logEnd,
    start: function (cfg) {
      var words = cfg.words || {}, draw = cfg.draw;
      cfg.modules = ["../../shared/sawmill_core.py"].concat(cfg.modules);
      cfg.draw = function (holder, view, api) {
        draw(holder, view, api);
        Promise.resolve().then(function () { relabel(view, words); });   // after the kit has finished its own words
      };
      window.NoyvjWorkshop.start(cfg);
    }
  };
})();
