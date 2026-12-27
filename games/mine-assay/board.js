/* Assay Bench: draws the balance, the samples and the weighing log. Glue only: every judgement is the engine's answer (rules.py, scales.py). */
(function () {
  "use strict";
  var NS = "http://www.w3.org/2000/svg";
  var naming = false;
  var COULD = { either: "?", heavy: "heavy?", light: "light?", "true": "true", standard: "standard" };
  var SPOKEN = { either: "could be heavier or lighter", heavy: "could be the heavy one", light: "could be the light one", "true": "is true", standard: "is a standard weight" };
  var TIPS = { "1": "Left down", "0": "Level", "-1": "Right down" };

  function node(tag, attrs, parent) {
    var n = document.createElementNS(NS, tag);
    Object.keys(attrs).forEach(function (k) { n.setAttribute(k, attrs[k]); });
    if (parent) parent.appendChild(n);
    return n;
  }

  /* The balance leans the way the last weighing went. */
  function balance(result) {
    var root = node("svg", { viewBox: "0 0 160 76", role: "img", "class": "balance", "aria-label": result === null ? "An empty balance" : "Balance: " + TIPS[result] });
    var lean = result === 1 ? -11 : result === -1 ? 11 : 0;
    node("path", { d: "M74 70 H86 L82 22 H78 Z M52 72 H108", "class": "stand" }, root);
    var arm = node("g", { transform: "rotate(" + lean + " 80 22)", "class": "arm" }, root);
    node("path", { d: "M24 22 H136", "class": "beam" }, arm);
    [24, 136].forEach(function (x) {
      node("path", { d: "M" + x + " 22 L" + (x - 15) + " 46 H" + (x + 15) + " Z", "class": "chain" }, arm);
      node("path", { d: "M" + (x - 18) + " 46 Q" + x + " 58 " + (x + 18) + " 46 Z", "class": "pan" }, arm);
    });
    node("circle", { cx: 80, cy: 22, r: 4, "class": "pivot" }, root);
    return root;
  }

  function setMode(api, name) {
    naming = name;
    api.redraw();
    api.announce(name ? "Naming the odd sample." : "Placing samples.");
  }

  function modeButton(api, label, name) {
    var b = api.el("button", null, label);
    b.type = "button";
    b.id = name ? "mode-name" : "mode-put";
    b.dataset.key = b.id;
    b.setAttribute("aria-pressed", String(naming === name));
    b.addEventListener("click", function () { setMode(api, name); });
    return b;
  }

  function draw(holder, view, api) {
    var board = view.board, marks = board.marks || {};
    var last = board.history.length ? board.history[board.history.length - 1].result : null;
    holder.appendChild(balance(last));
    var row = api.el("div", "modes");
    row.setAttribute("role", "group");
    row.setAttribute("aria-label", "What a tap on a sample does");
    row.appendChild(modeButton(api, "Weigh samples", false));
    row.appendChild(modeButton(api, "Name it (M)", true));
    holder.appendChild(row);
    var list = api.el("div", "samples");
    list.setAttribute("role", "group");
    list.setAttribute("aria-label", "Samples");
    board.samples.forEach(function (s, i) {
      var suggested = (marks.left || []).indexOf(i) !== -1 ? "left" : (marks.right || []).indexOf(i) !== -1 ? "right" : marks.name === i ? "name" : "";
      var b = api.el("button", "sample " + s.could + (s.pan ? " on-" + s.pan : "") + (board.named === i ? " named" : "") + (suggested ? " suggested" : ""));
      b.type = "button";
      b.dataset.key = "sample-" + i;
      b.dataset.sample = i;
      b.appendChild(api.el("strong", null, s.label));
      b.appendChild(api.el("span", "could", board.named === i ? "odd!" : COULD[s.could]));
      b.appendChild(api.el("span", "where", s.pan ? (s.pan === "left" ? "◀ left" : "right ▶") : " "));
      b.setAttribute("aria-label", "Sample " + s.label + ", " + SPOKEN[s.could] + (s.pan ? ", on the " + s.pan + " pan" : "") +
        (suggested ? ", suggested" + (suggested === "name" ? "" : " for the " + suggested + " pan") : ""));
      b.addEventListener("click", function () { api.move({ do: naming ? "name" : "put", sample: i }); });
      list.appendChild(b);
    });
    holder.appendChild(list);
    var weigh = api.el("button", "primary", "Weigh (W)");
    weigh.type = "button";
    weigh.id = "weigh-button";
    weigh.dataset.key = "weigh";
    weigh.disabled = !board.can_weigh;
    weigh.addEventListener("click", function () { api.move({ do: "weigh" }); });
    holder.appendChild(weigh);
    var log = api.el("ol", "weigh-log");
    log.setAttribute("aria-label", "Weighings so far");
    board.history.forEach(function (h) {
      log.appendChild(api.el("li", null, h.left.join(" ") + " | " + h.right.join(" ") + " : " + TIPS[h.result]));
    });
    holder.appendChild(log);
  }

  window.NoyvjMine.start({
    slug: "mine-assay",
    modules: ["scales.py", "levels.py", "rules.py"],
    words: { done: "Assayed.", locked: "Not yet stamped" },
    draw: draw,
    key: function (event, api) {
      var key = event.key.toLowerCase();
      if (key === "m") { setMode(api, !naming); return true; }
      if (key === "w") { api.move({ do: "weigh" }); return true; }
      return false;
    },
    tutorial: [
      { title: "The assay bench", text: "One sample in the tray is odd. Weigh, then name it. Skip any time." },
      { selector: "#board", title: "Pans", text: "Tap a sample for the left pan, again for the right, again to take it off. Then press Weigh." },
      { selector: "#board", title: "No luck", text: "The balance always gives the hardest result that could be true, so plan for every result." },
      { selector: "#undo-button", title: "Free to change", text: "Undo takes a weighing back, and Clear starts the tray again." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then how many to weigh, then which. Only when you ask." },
      { title: "Begin", text: "Start with three stones. Your work is saved as you go." }
    ]
  });
})();
