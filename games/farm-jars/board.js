/* Pantry Shelves: draws the shelves and the jars. Glue only: every judgement is the engine's answer (rules.py, jars.py). */
(function () {
  "use strict";
  var NS = "http://www.w3.org/2000/svg";
  var chosen = -1, shown = "";
  var TONES = 6;
  var TALL = ["", "short", "medium", "tall"];

  function node(tag, attrs, parent) {
    var n = document.createElementNS(NS, tag);
    Object.keys(attrs).forEach(function (k) { n.setAttribute(k, attrs[k]); });
    if (parent) parent.appendChild(n);
    return n;
  }
  function jarArt(i, h) {
    var root = node("svg", { viewBox: "0 0 24 32", "aria-hidden": "true", focusable: "false", "class": "jar-art tone" + (i % TONES) });
    var top = 30 - (10 + h * 6);
    node("rect", { x: 4, y: top + 3, width: 16, height: 30 - top - 3, rx: 4, "class": "glass" }, root);
    node("rect", { x: 6, y: top, width: 12, height: 4, rx: 1, "class": "lid" }, root);
    node("rect", { x: 7, y: 21, width: 10, height: 6, "class": "label-card" }, root);
    return root;
  }

  function pick(api, i) {
    chosen = chosen === i ? -1 : i;
    api.redraw();
    api.announce(chosen < 0 ? "Jar put down" : "Jar " + api.view().board.jars[chosen].name);
  }

  function draw(holder, view, api) {
    var board = view.board;
    holder.classList.add("beside");              // wide Desktop windows put the pieces beside the board
    if (shown !== view.level.id) { shown = view.level.id; chosen = -1; }
    if (chosen >= board.jars.length) chosen = -1;
    var suggested = (board.marks && board.marks.squares) || [];
    var tray = api.el("div", "tray jar-tray");
    tray.setAttribute("role", "group");
    tray.setAttribute("aria-label", "Jars");
    board.jars.forEach(function (jar, i) {
      var b = api.el("button", "jar-button" + (jar.placed ? " used" : "") + (jar.stuck ? " stuck" : ""));
      b.type = "button";
      b.id = "jar-" + i;
      b.dataset.key = b.id;
      b.appendChild(jarArt(i, jar.h));
      var text = api.el("span", "jar-text");
      text.appendChild(api.el("strong", null, (i + 1) + " " + jar.name + (jar.stuck ? " ✗" : jar.placed ? " ✓" : "")));
      text.appendChild(api.el("span", "facts", "week " + jar.week + " · " + TALL[jar.h] + (jar.w > 1 ? " · wide" : "")));
      b.appendChild(text);
      b.setAttribute("aria-pressed", String(chosen === i));
      b.addEventListener("click", function () { pick(api, i); });
      tray.appendChild(b);
    });
    holder.appendChild(tray);
    var wrap = api.el("div", "shelves");
    board.shelves.forEach(function (shelf, s) {
      var box = api.el("div", "shelf");
      box.appendChild(api.el("p", "shelf-name", "Shelf " + (s + 1) + " · headroom for " + TALL[shelf.h] + " jars"));
      var grid = api.grid(box, shelf.d, shelf.w, function (r, c) {
        var d = shelf.d - 1 - r, held = shelf.rows[d][c], jar = held ? board.jars[held.jar] : null;
        var mark = suggested.some(function (q) { return q[0] === s && q[1] === d && q[2] === c; });
        var row = d === 0 ? "front" : d === shelf.d - 1 ? "back" : "middle";
        var words = jar ? jar.name + ", week " + jar.week + ", " + TALL[jar.h] + (jar.stuck ? ", stuck behind another" : "") : "empty";
        return { key: "shelf" + s, cls: "space" + (jar ? " filled" : "") + (jar && jar.stuck ? " stuck" : "") + (mark ? " mark" : "")
            + (jar && jar.w > 1 ? (held.first ? " wide-left" : " wide-right") : ""),
          label: "Shelf " + (s + 1) + ", " + row + " row, space " + (c + 1) + ", " + words + (mark ? ", suggested" : "") };
      }, function (r, c) {
        var d = shelf.d - 1 - r;
        if (chosen >= 0) {
          var jar = chosen;
          chosen = -1;
          api.move({ do: "place", jar: jar, s: s, d: d, c: c });
        } else if (shelf.rows[d][c]) api.move({ do: "lift", s: s, d: d, c: c });
        else api.toast("Choose a jar first, then tap a space.");
      }, "Shelf " + (s + 1) + ", back row at the top, front row at the bottom");
      Array.prototype.forEach.call(grid.children, function (b) {
        var held = shelf.rows[shelf.d - 1 - +b.dataset.r][+b.dataset.c];
        if (!held) return;
        var jar = board.jars[held.jar];
        b.appendChild(jarArt(held.jar, jar.h));
        b.appendChild(api.el("span", "space-facts", (held.first ? (held.jar + 1) + " · wk " + jar.week : "↔") + (jar.stuck ? " ✗" : "")));
      });
      box.appendChild(api.el("p", "front-edge", "front of the shelf"));
      wrap.appendChild(box);
    });
    holder.appendChild(wrap);
  }

  window.NoyvjFarm.start({
    slug: "farm-jars",
    modules: ["jars.py", "levels.py", "rules.py"],
    words: { done: "Stocked.", locked: "Not yet filled" },
    draw: draw,
    key: function (event, api) {
      var i = "123456789".indexOf(event.key);
      if (i >= 0 && api.view() && i < api.view().board.jars.length) { pick(api, i); return true; }
      return false;
    },
    tutorial: [
      { title: "Stock the pantry", text: "Stand every jar on a shelf so it can be reached when its week comes. Skip any time." },
      { selector: "#board", title: "Shelve", text: "Pick a jar, then tap a space. The bottom row of a shelf is the front." },
      { selector: "#board", title: "Reaching", text: "You can reach over a shorter jar, or past one that will be eaten first. Otherwise the jar behind is stuck." },
      { selector: "#undo-button", title: "Free to change", text: "Tap a shelved jar to take it down. Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge names a jar, then a space. Only when you ask." },
      { title: "Begin", text: "Start with the first batch. Your work is saved as you go." }
    ]
  });
})();
