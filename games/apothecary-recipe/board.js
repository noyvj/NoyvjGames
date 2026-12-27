/* Taste Pot: draws the taste gauges, the pot and a slider per jar. Glue only: the readings and the marks are the engine's answer (rules.py). */
(function () {
  "use strict";

  function spoons(n) { return n + (n === 1 ? " spoon" : " spoons"); }

  function draw(holder, view, api) {
    var board = view.board, marks = board.marks || {};
    var gauges = api.el("ul", "gauges");
    gauges.setAttribute("aria-label", "Tastes in the pot");
    var top = Math.max.apply(null, board.tastes.map(function (t) { return Math.max(t.hi, t.now); })) + 2;
    board.tastes.forEach(function (t) {
      var li = api.el("li", t.ok ? "ok" : "");
      li.appendChild(api.el("span", "gauge-name", t.name));
      var bar = api.el("span", "gauge-bar");
      bar.setAttribute("aria-hidden", "true");
      var band = api.el("span", "gauge-mark");
      band.style.left = (t.lo / top * 100) + "%";
      band.style.width = (Math.max(t.hi - t.lo, 0.25) / top * 100) + "%";
      var fill = api.el("span", "gauge-fill");
      fill.style.width = (Math.max(0, Math.min(t.now, top)) / top * 100) + "%";
      bar.appendChild(fill);
      bar.appendChild(band);
      li.appendChild(bar);
      li.appendChild(api.el("span", "gauge-words", String(t.now).replace("-", "\u2212") + " of " + t.mark + (t.ok ? " \u2713" : "")));
      gauges.appendChild(li);
    });
    holder.appendChild(gauges);
    holder.appendChild(api.el("p", "note pot-line", "Pot: " + board.used + " of " + spoons(board.pot) + "."));

    var jars = api.el("ul", "jars");
    board.items.forEach(function (item, i) {
      var li = api.el("li", marks.item === i ? "mark" : "");
      var head = api.el("p", "jar-head");
      head.appendChild(api.el("strong", null, item.name));
      head.appendChild(api.el("span", "note", " per spoon: " + item.effect + (marks.item === i ? " (suggested)" : "")));
      li.appendChild(head);
      var row = api.el("div", "jar-row");
      function step(label, word, kind, off) {
        var b = api.el("button", "step", label);
        b.type = "button";
        b.dataset.key = kind + "-" + i;
        b.setAttribute("aria-label", word + " " + item.name);
        b.disabled = off;
        b.addEventListener("click", function () { api.move({ do: kind, item: i }); });
        return b;
      }
      row.appendChild(step("\u2212", "One spoon less of", "take", item.count === 0));
      var slider = document.createElement("input");
      slider.type = "range";
      slider.min = 0;
      slider.max = item.max;
      slider.value = item.count;
      slider.dataset.key = "slider-" + i;
      slider.setAttribute("aria-label", "Spoons of " + item.name);
      slider.addEventListener("change", function () {
        var done = api.move({ do: "set", item: i, amount: +slider.value });
        if (done && !done.ok) api.redraw();
      });
      row.appendChild(slider);
      row.appendChild(step("+", "One spoon more of", "add", item.count >= item.max || board.used >= board.pot));
      row.appendChild(api.el("output", "count", String(item.count)));
      li.appendChild(row);
      jars.appendChild(li);
    });
    holder.appendChild(jars);

    if (board.pairs.length) {
      var box = api.el("div", "blends");
      box.appendChild(api.el("h3", null, "Blends"));
      var list = api.el("ul");
      board.pairs.forEach(function (p) { list.appendChild(api.el("li", p.on ? "on" : "", p.words + (p.on ? " (blending now)" : ""))); });
      box.appendChild(list);
      holder.appendChild(box);
    }
  }

  window.NoyvjApothecary.start({
    slug: "apothecary-recipe",
    modules: ["levels.py", "rules.py"],
    words: { done: "Written down:", locked: "Not yet cooked" },
    draw: draw,
    tutorial: [
      { title: "A pot to taste", text: "Add spoons until every taste lands inside its mark. Nothing is timed. Skip any time." },
      { selector: "#board", title: "Jars and sliders", text: "Each jar says what one spoon does. Slide it, or use + and \u2212." },
      { selector: "#board", title: "Watch the gauges", text: "A tick shows a taste inside its mark. Later, some pairs blend." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one jar, then a whole recipe. Only when you ask." },
      { title: "Begin", text: "Start with Bram's porridge. Your work is saved as you go." }
    ]
  });
})();
