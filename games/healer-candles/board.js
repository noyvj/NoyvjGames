/* Candle Evening: draws the candles round the table and the customs. Glue only: whether a custom is kept is the engine's answer (customs.py). */
(function () {
  "use strict";
  var SHADES = { amber: "#c9892f", blue: "#3f6fb0", white: "#e9e4d4", rose: "#c1637d", moss: "#5f7f3d", violet: "#7b5aa6", gold: "#b59a2b", silver: "#98a4ad",
    russet: "#98482c", teal: "#2f7d78" };
  var MARK = { kept: "\u2713", broken: "\u2715", waiting: "\u2026" };

  /* Places go clockwise from the top. A table that is not a closed ring leaves a gap at the bottom, between the last place and the first. */
  function spot(i, count, ring) {
    var span = ring ? 360 : 300, step = ring ? span / count : span / (count - 1);
    var angle = (ring ? -90 : 120) + i * step;
    var rad = angle * Math.PI / 180;
    return { x: 50 + 39 * Math.cos(rad), y: 50 + 39 * Math.sin(rad) };
  }

  function draw(holder, view, api) {
    var board = view.board, marks = board.marks || {};
    var table = api.el("div", "table");
    table.setAttribute("role", "group");
    table.setAttribute("aria-label", board.ring ? "The candles, all the way round the table" : "The candles round the table, with a gap between the ends");
    var n = board.candles.length;
    board.candles.forEach(function (c) {
      var b = api.el("button", "candle " + c.size + (c.lit ? " burning" : "") + (marks.candle === c.id ? " mark" : ""));
      b.type = "button";
      b.dataset.key = "candle-" + c.id;
      b.dataset.candle = c.id;
      var at = spot(c.id, n, board.ring);
      b.style.left = at.x + "%";
      b.style.top = at.y + "%";
      b.setAttribute("aria-label", "Place " + (c.id + 1) + ", " + c.size + " " + c.name + " candle, " + (c.lit ? "lit " + c.lit + " in order" : "not lit") +
        (marks.candle === c.id ? ", suggested next" : ""));
      var flame = api.el("span", "flame");
      flame.setAttribute("aria-hidden", "true");
      var stick = api.el("span", "stick");
      stick.setAttribute("aria-hidden", "true");
      stick.style.background = SHADES[c.name] || "#ccc";
      b.appendChild(flame);
      b.appendChild(stick);
      b.appendChild(api.el("span", "candle-name", (c.lit ? c.lit + ". " : "") + c.name));
      b.addEventListener("click", function () { api.move({ do: c.lit ? "snuff" : "light", candle: c.id }); });
      table.appendChild(b);
    });
    table.addEventListener("keydown", function (event) {
      var step = { ArrowLeft: -1, ArrowUp: -1, ArrowRight: 1, ArrowDown: 1 }[event.key];
      if (!step || event.target.dataset.candle === undefined) return;
      event.preventDefault();
      var next = table.querySelector('[data-candle="' + ((+event.target.dataset.candle + step + n) % n) + '"]');
      if (next) next.focus();
    });
    holder.appendChild(table);
    holder.appendChild(api.el("p", "note", "Places count clockwise" + (board.ring ? ". The ring is closed: the last place stands beside the first." :
      ". There is a gap at the bottom: the two end candles are not neighbours.")));
    var list = api.el("ul", "customs");
    list.setAttribute("aria-label", "The customs of this evening");
    board.rules.forEach(function (rule) {
      var li = api.el("li", "custom " + rule.state);
      var tick = api.el("span", "tick", MARK[rule.state]);
      tick.setAttribute("aria-hidden", "true");
      li.appendChild(tick);
      li.appendChild(api.el("span", null, rule.text));
      li.appendChild(api.el("span", "sr-only", " (" + rule.state + ")"));
      list.appendChild(li);
    });
    holder.appendChild(list);
  }

  window.NoyvjHealer.start({
    slug: "healer-candles",
    modules: ["customs.py", "levels.py", "rules.py"],
    words: { done: "Kept:", locked: "Not yet kept" },
    draw: draw,
    tutorial: [
      { title: "A small gathering", text: "Light the candles in the one order the evening's customs allow. Nothing is timed. Skip any time." },
      { selector: "#board", title: "Light and put out", text: "Tap a candle to light it next. Tap a lit one to put it out, along with those after it." },
      { selector: "#board", title: "The customs", text: "A tick means kept, a cross broken, dots still waiting. All must show a tick." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then the next candle, then the whole order. Only when you ask." },
      { title: "Begin", text: "Start by welcoming a new neighbour. Your work is saved as you go." }
    ]
  });
})();
