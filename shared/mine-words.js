/* The mine and bunker puzzles (planning/mine-plan.md): a thin layer over shared/workshop-kit.js so the mine reuses the workshop's page glue unchanged.
 * A game's board.js calls NoyvjMine.start(config) with the workshop config plus words: {done, locked}. It adds the mine engine module, and after each
 * draw swaps the workshop's words and little buildings for the mine's words and ore crystals. */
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

  /* A small cluster of ore crystals on a rock, drawn from the reward's name so it is the same on every visit. */
  function crystal(name) {
    var h = hash(name);
    var root = node("svg", { viewBox: "0 0 64 64", "aria-hidden": "true", focusable: "false", "class": "ore-icon" });
    var tones = [["#e0b15a", "#f6d995"], ["#7fb6c9", "#bfe4ef"], ["#b79ad6", "#dccbf0"], ["#c97f5a", "#eab398"]][h % 4];
    node("path", { d: "M6 58 L14 46 L30 50 L46 44 L58 58 Z", fill: "#4a4038" }, root);
    var count = 2 + (Math.floor(h / 4) % 2);
    for (var i = 0; i < count; i++) {
      var x = 14 + i * (36 / count) + (Math.floor(h / (7 + i * 5)) % 6), top = 8 + (Math.floor(h / (11 + i * 13)) % 20), w = 7 + (Math.floor(h / (3 + i)) % 4);
      node("path", { d: "M" + x + " 50 L" + x + " " + (top + 8) + " L" + (x + w) + " " + top + " L" + (x + w * 2) + " " + (top + 8) + " L" + (x + w * 2) + " 50 Z", fill: tones[0] }, root);
      node("path", { d: "M" + x + " " + (top + 8) + " L" + (x + w) + " " + top + " L" + (x + w) + " 50 L" + x + " 50 Z", fill: tones[1] }, root);
    }
    return root;
  }

  function relabel(view, words) {
    var done = document.getElementById("done-title"), icon = document.getElementById("done-icon");
    if (view.level.done_now && done) {
      done.textContent = (words.done || "Done.") + " " + view.level.reward + ".";
      if (icon && (icon.dataset.ore !== view.level.reward || !icon.querySelector(".ore-icon"))) { icon.dataset.ore = view.level.reward; icon.textContent = ""; icon.appendChild(crystal(view.level.reward)); }
    }
    var items = document.querySelectorAll("#collection-list li");
    Array.prototype.forEach.call(items, function (li, i) {
      var item = view.rewards.items[i];
      if (!item || li.querySelector(".ore-icon")) return;
      li.textContent = "";
      li.appendChild(crystal(item.name));
      var label = document.createElement("div");
      label.textContent = item.got ? item.name : (words.locked || "Not yet found");
      li.appendChild(label);
    });
  }

  window.NoyvjMine = {
    crystal: crystal,
    start: function (cfg) {
      var words = cfg.words || {}, draw = cfg.draw;
      cfg.modules = ["../../shared/mine_core.py"].concat(cfg.modules);
      cfg.draw = function (holder, view, api) {
        draw(holder, view, api);
        Promise.resolve().then(function () { relabel(view, words); });   // after the kit has finished its own words
      };
      window.NoyvjWorkshop.start(cfg);
    }
  };
})();
