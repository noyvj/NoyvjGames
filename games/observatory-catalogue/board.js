/* Night Plates: draws one night's plate, the rings of night 1 behind it, the slide arrows and the marks. Glue only: whether the plates line up and
 * the marks are right is the engine's answer (plates.py and rules.py). */
(function () {
  "use strict";
  var night = 0, mark = "A", rings = true, lastLevel = null;
  var MARK_WORDS = { A: "wanderer A", B: "wanderer B", V: "flickering star" };
  var ARROWS = [["left", "◀"], ["up", "▲"], ["down", "▼"], ["right", "▶"]];

  function marks_for(board) { return ["A"].concat(board.wanderers > 1 ? ["B"] : [], board.flicker ? ["V"] : []); }

  function tagAt(board, n, r, c) {
    for (var i = 0; i < board.tags.length; i++) { var t = board.tags[i]; if (t[0] === n && t[1] === r && t[2] === c) return t[3]; }
    return "";
  }

  function go(api, n) { night = n; api.redraw(); api.announce("Night " + (n + 1) + " plate."); }
  function slide(api, way) {
    if (!night) return;
    var done = api.move({ do: "slide", night: night, way: way });
    if (done && !done.ok) api.announce(done.message);
  }

  function draw(holder, view, api) {
    var board = view.board, hint = board.marks || {};
    if (view.level.id !== lastLevel) { lastLevel = view.level.id; night = 0; mark = "A"; }
    if (night >= board.plates.length) night = 0;
    if (marks_for(board).indexOf(mark) === -1) mark = "A";
    var tabs = api.el("div", "nights");
    tabs.setAttribute("role", "group");
    tabs.setAttribute("aria-label", "Nights");
    board.plates.forEach(function (p, n) {
      var b = api.el("button", hint.night === n ? "mark" : null, "Night " + (n + 1));
      b.type = "button";
      b.dataset.key = "night-" + n;
      b.dataset.night = n;
      b.setAttribute("aria-pressed", String(n === night));
      b.addEventListener("click", function () { go(api, n); });
      tabs.appendChild(b);
    });
    holder.appendChild(tabs);

    var dots = {}, ring = {};
    board.plates[night].forEach(function (d) { dots[d[1] + "," + d[0]] = d[2]; });
    var off = board.offs[night];
    if (night && rings) board.plates[0].forEach(function (d) { ring[(d[1] - off[1]) + "," + (d[0] - off[0])] = d[2]; });
    var SIZES = ["", "small", "middle-sized", "large"];
    var plate = api.el("div", "plate");
    var box = api.grid(plate, board.size, board.size, function (r, c) {
      var size = dots[r + "," + c], under = ring[r + "," + c], tag = tagAt(board, night, r, c);
      var label = "Row " + (r + 1) + ", column " + (c + 1) + (size ? ", a " + SIZES[size] + " dot" : ", empty") + (under ? ", ring of night 1" : "") + (tag ? ", marked " + MARK_WORDS[tag] : "");
      return { key: "plate", cls: "sky-square" + (hint.night === night && hint.r === r && hint.c === c ? " mark" : "") + (tag ? " tagged tag" + tag : ""), label: label };
    }, function (r, c) {
      if (!dots[r + "," + c]) { api.toast("There is no dot there."); return; }
      var done = api.move({ do: "tag", night: night, r: r, c: c, as: mark });
      if (done && !done.ok) api.announce(done.message);
    }, "Night " + (night + 1) + " plate, 7 by 7");
    Array.prototype.forEach.call(box.children, function (b, i) {
      var r = Math.floor(i / board.size), c = i % board.size, size = dots[r + "," + c], under = ring[r + "," + c], tag = tagAt(board, night, r, c);
      if (!size && !under) return;
      var s = api.svg("svg", { viewBox: "0 0 40 40", "aria-hidden": "true", focusable: "false" }, b);
      if (under) api.svg("circle", { cx: 20, cy: 20, r: 14, "class": "ghost" }, s);
      if (size) api.svg("circle", { cx: 20, cy: 20, r: [0, 4, 7, 10.5][size], "class": "dot" }, s);
      if (tag) b.appendChild(api.el("span", "tag-letter", tag));
    });
    holder.appendChild(plate);

    var controls = api.el("div", "plate-controls");
    if (night) {
      var words = [];
      if (off[0]) words.push("1 " + (off[0] > 0 ? "right" : "left"));
      if (off[1]) words.push("1 " + (off[1] > 0 ? "down" : "up"));
      var pad = api.el("div", "slides");
      pad.setAttribute("role", "group");
      pad.setAttribute("aria-label", "Slide the plate of night " + (night + 1));
      ARROWS.forEach(function (a) {
        var b = api.el("button", "slide", a[1]);
        b.type = "button";
        b.dataset.key = "slide-" + a[0];
        b.dataset.way = a[0];
        b.setAttribute("aria-label", "Slide the plate " + a[0]);
        b.addEventListener("click", function () { slide(api, a[0]); });
        pad.appendChild(b);
      });
      controls.appendChild(pad);
      controls.appendChild(api.el("p", "note", "Slid: " + (words.join(", ") || "not yet") + ". Line the dots up with the rings."));
    } else {
      controls.appendChild(api.el("p", "note", "Night 1 is the reference plate. Its dots show as rings behind the other nights."));
    }
    holder.appendChild(controls);

    var chips = api.el("div", "tray chips");
    chips.setAttribute("role", "group");
    chips.setAttribute("aria-label", "Mark to put on a dot");
    marks_for(board).forEach(function (m) {
      var b = api.el("button", "chip", "Mark " + (m === "V" ? "V: flickering" : m + ": wanderer"));
      b.type = "button";
      b.dataset.key = "chip-" + m;
      b.dataset.mark = m;
      b.setAttribute("aria-pressed", String(mark === m));
      b.addEventListener("click", function () { mark = m; api.redraw(); });
      chips.appendChild(b);
    });
    var show = api.el("button", "chip", rings ? "Hide night 1 rings" : "Show night 1 rings");
    show.type = "button";
    show.dataset.key = "rings";
    show.addEventListener("click", function () { rings = !rings; api.redraw(); });
    chips.appendChild(show);
    holder.appendChild(chips);

    var list = api.el("ul", "marked");
    marks_for(board).forEach(function (m) {
      var on = board.tags.filter(function (t) { return t[3] === m; }).map(function (t) { return "night " + (t[0] + 1) + " (row " + (t[1] + 1) + ", col " + (t[2] + 1) + ")"; });
      list.appendChild(api.el("li", null, (m === "V" ? "Flickering star V" : "Wanderer " + m) + ": " + (on.join(", ") || "no marks yet")));
    });
    holder.appendChild(list);
  }

  window.NoyvjObservatory.start({
    slug: "observatory-catalogue",
    modules: ["plates.py", "levels.py", "rules.py"],
    words: { done: "Catalogued.", locked: "Not yet catalogued" },
    draw: draw,
    key: function (event, api) {
      var view = api.view(), n = Number(event.key);
      if (n && n <= view.board.plates.length) { go(api, n - 1); return true; }
      var way = { w: "up", a: "left", s: "down", d: "right" }[event.key.toLowerCase()];
      if (way) { slide(api, way); return true; }
      if (event.key.toLowerCase() === "q") {
        var all = marks_for(view.board);
        mark = all[(all.indexOf(mark) + 1) % all.length];
        api.redraw();
        api.announce("Now marking " + MARK_WORDS[mark] + ".");
        return true;
      }
      return false;
    },
    tutorial: [
      { title: "Night plates", text: "Lay each night's plate over the first, then mark what moved. Nothing is timed. Skip any time." },
      { selector: "#board", title: "Slide the plate", text: "Choose a later night and slide it until its dots sit on the rings of night 1." },
      { selector: "#board", title: "Mark the movers", text: "Choose a mark, then tap the dot on each night. A wanderer moves the same step every night." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one plate or one dot, then the whole answer. Only when you ask." },
      { title: "Begin", text: "Start with night 2. Your work is saved as you go." }
    ]
  });
})();
