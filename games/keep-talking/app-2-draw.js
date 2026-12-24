/* Tern Locker, part 2: the drawings. Every shape is made in code (flat low-poly plates, no image files) and every one has its name written beside it, so
   nothing is told by colour or by a picture alone. */
(function () {
  "use strict";

  var A = window.KeepTalkingApp;
  var el = A.el;
  var NS = "http://www.w3.org/2000/svg";

  // 24x24 outlines, one per glyph id in words.py.
  var SHAPES = {
    anchor: "M12 8V21M8 11H16M4 14c1 5 4 7 8 7s7-2 8-7M12 8a2.5 2.5 0 1 0-.01 0",
    bell: "M6 17V11a6 6 0 0 1 12 0v6l2 2H4zM10 22h4",
    comet: "M16 8a4 4 0 1 0 .01 0M13 14L4 21M11 10L3 14M14 16l-4 7",
    drop: "M12 3C9 8 6 11 6 15a6 6 0 0 0 12 0c0-4-3-7-6-12z",
    eye: "M2 12c4-8 16-8 20 0-4 8-16 8-20 0zM12 9a3 3 0 1 0 .01 0",
    fork: "M7 3v6a5 5 0 0 0 10 0V3M12 3v18",
    gear: "M12 8a4 4 0 1 0 .01 0M12 2v4M12 18v4M2 12h4M18 12h4M5 5l3 3M16 16l3 3M19 5l-3 3M8 16l-3 3",
    moon: "M15 3a9 9 0 1 0 6 13A8 8 0 0 1 15 3z",
    wave: "M2 9c3-4 5 4 8 0s5 4 8 0 3 0 4 0M2 16c3-4 5 4 8 0s5 4 8 0 3 0 4 0",
    star: "M12 2l3 7 7 .5-5.5 4.5 2 7.5L12 17l-6.5 4.5 2-7.5L2 9.5 9 9z",
    leaf: "M5 19C4 9 11 4 20 4c0 10-6 16-15 15zM5 19l9-9",
    ring: "M12 3a9 9 0 1 0 .01 0M12 8a4 4 0 1 0 .01 0",
    shell: "M12 21L3 10c2-9 16-9 18 0zM12 21V4M12 21L7 6M12 21l5-15",
    cross: "M9 3h6v6h6v6h-6v6H9v-6H3V9h6z",
    diamond: "M12 2l9 10-9 10-9-10z",
    arch: "M4 21V11a8 8 0 0 1 16 0v10h-5v-9a3 3 0 0 0-6 0v9z",
    circle: "M12 4a8 8 0 1 0 .01 0",
    square: "M5 5h14v14H5z",
    triangle: "M12 4l9 16H3z",
    heart: "M12 21C-2 12 5 0 12 8c7-8 14 4 0 13z"
  };

  function svg(tag, attrs, parent) {
    var node = document.createElementNS(NS, tag);
    Object.keys(attrs || {}).forEach(function (k) { node.setAttribute(k, attrs[k]); });
    if (parent) parent.appendChild(node);
    return node;
  }
  function text(parent, x, y, words, anchor) {
    var t = svg("text", { x: x, y: y, "text-anchor": anchor || "middle" }, parent);
    t.textContent = words;
    return t;
  }
  function glyph(id) {
    var s = svg("svg", { viewBox: "0 0 24 24", "class": "glyph", "aria-hidden": "true", focusable: "false" });
    svg("path", { d: SHAPES[id] || "" }, s);
    return s;
  }
  function placed(parent, id, x, y, size) {
    var g = svg("g", { transform: "translate(" + (x - size / 2) + " " + (y - size / 2) + ") scale(" + size / 24 + ")" }, parent);
    svg("path", { d: SHAPES[id], "class": "line-ink" }, g);
  }
  function name(id) { return (A.view && A.view.glyphs[id]) || id; }

  A.glyph = glyph;
  A.plain = function (words) { return String(words).replace(/\{(\w+)\}/g, function (m, id) { return name(id); }); };
  // "{bell}" in the engine's words becomes the bell outline followed by its name.
  A.rich = function (node, words) {
    String(words).split(/(\{\w+\})/).forEach(function (part) {
      var m = part.match(/^\{(\w+)\}$/);
      if (!m) { if (part) node.appendChild(document.createTextNode(part)); return; }
      var whole = el("span", "named");          // the outline and its name never break onto two lines
      whole.appendChild(glyph(m[1]));
      whole.appendChild(document.createTextNode("\u00a0" + name(m[1])));
      node.appendChild(whole);
    });
    return node;
  };
  A.richEl = function (tag, cls, words) { return A.rich(el(tag, cls), words); };

  function scene(w, h, label) {
    var s = svg("svg", { viewBox: "0 0 " + w + " " + h, "class": "art", role: "img", "aria-label": label });
    svg("rect", { x: 1, y: 1, width: w - 2, height: h - 2, rx: 10, "class": "face-a" }, s);
    svg("polygon", { points: "1,1 " + w * 0.55 + ",1 " + w * 0.2 + "," + h * 0.45 + " 1," + h * 0.3, "class": "face-b" }, s);
    svg("polygon", { points: (w - 1) + "," + (h - 1) + " " + w * 0.5 + "," + (h - 1) + " " + w * 0.82 + "," + h * 0.55 + " " + (w - 1) + "," + h * 0.68, "class": "face-b" }, s);
    return s;
  }
  function parts(box, lines) {
    var list = el("ul", "parts");
    lines.forEach(function (line) { list.appendChild(A.richEl("li", null, line)); });
    box.appendChild(list);
  }

  var DRAW = {
    lines: function (box, panel) {
      var n = panel.lines.length, gap = 300 / n, s = scene(320, 230, "A tangle of " + n + " mooring lines. The list below says where each one goes.");
      var x = function (i) { return 10 + gap * i + gap / 2; };
      panel.lines.forEach(function (ln, i) {
        var d = "M" + x(i) + " 52 C " + x(i) + " 120, " + x(ln.hook) + " 125, " + x(ln.hook) + " 196";
        svg("path", { d: d, "class": "rope-halo" }, s);
        var path = svg("path", { d: d, "class": "rope" }, s);
        if (ln.braid === "twisted") { path.setAttribute("style", "stroke-width:7"); svg("path", { d: d, "class": "rope-halo", style: "stroke-width:2.5" }, s); }
        if (ln.braid === "beaded") path.setAttribute("style", "stroke-width:6;stroke-dasharray:0.1 11");
        if (ln.braid === "knotted") {
          var total = path.getTotalLength ? path.getTotalLength() : 0;
          s._knots = s._knots || [];
          s._knots.push([path, total]);
        }
      });
      for (var i = 0; i < n; i++) {
        svg("circle", { cx: x(i), cy: 22, r: 11, "class": "face-b" }, s);
        text(s, x(i), 26, String(i + 1));
        placed(s, panel.lines[i].tag, x(i), 44, 18);
        svg("path", { d: "M" + (x(i) - 8) + " 198 h16", "class": "line-ink" }, s);
        text(s, x(i), 217, "h" + (i + 1));
      }
      box.appendChild(s);
      (s._knots || []).forEach(function (pair) {       // knots need the path in the page to measure it
        for (var f = 0.2; f < 0.9; f += 0.2) {
          var pt = pair[0].getPointAtLength(pair[0].getTotalLength() * f);
          svg("circle", { cx: pt.x, cy: pt.y, r: 5, "class": "rope-dot" }, s);
        }
      });
      parts(box, panel.lines.map(function (ln, i) {
        return "Post " + (i + 1) + ": " + ln.braid + " line, {" + ln.tag + "} tag, to hook " + (ln.hook + 1) + ".";
      }));
    },
    keys: function (box, panel) {
      var s = scene(320, 100, "Four stamped keys: " + panel.keys.map(name).join(", ") + "." + (panel.cracked ? " The " + name(panel.cracked) + " key is cracked." : ""));
      panel.keys.forEach(function (k, i) {
        var x = 44 + i * 77;
        svg("polygon", { points: (x - 33) + ",18 " + (x + 26) + ",14 " + (x + 33) + ",66 " + (x - 28) + ",70", "class": "face-b" }, s);
        svg("rect", { x: x - 31, y: 16, width: 62, height: 54, rx: 7, "class": "line-ink" }, s);
        placed(s, k, x, 42, 36);
        text(s, x, 88, name(k));
        if (panel.cracked === k) svg("path", { d: "M" + (x - 24) + " 16 l14 18 -6 8 18 14 -4 14", "class": "warn-ink" }, s);
      });
      box.appendChild(s);
      parts(box, panel.keys.map(function (k, i) { return "Key " + (i + 1) + ": {" + k + "}" + (panel.cracked === k ? ", cracked." : "."); }));
    },
    dials: function (box, panel) {
      var s = scene(320, 180, "A " + name(panel.plate) + " plate with " + panel.rivets + " rivets and three dials.");
      svg("rect", { x: 110, y: 10, width: 100, height: 46, rx: 6, "class": "face-b" }, s);
      placed(s, panel.plate, 138, 33, 32);
      for (var r = 0; r < panel.rivets; r++) svg("circle", { cx: 168 + (r % 2) * 20, cy: 23 + Math.floor(r / 2) * 20, r: 5, "class": "ink" }, s);
      panel.needles.forEach(function (needle, d) {
        var cx = 58 + d * 102, cy = 112;
        svg("polygon", { points: [0, 1, 2, 3, 4, 5, 6, 7].map(function (k) {
          var a = (k + 0.5) * Math.PI / 4;
          return (cx + 46 * Math.sin(a)).toFixed(1) + "," + (cy - 46 * Math.cos(a)).toFixed(1);
        }).join(" "), "class": "face-a" }, s);
        for (var m = 0; m < 8; m++) text(s, cx + 34 * Math.sin(m * Math.PI / 4), cy - 34 * Math.cos(m * Math.PI / 4) + 4, String(m));
        svg("path", { d: "M" + cx + " " + cy + " L" + (cx + 23 * Math.sin(needle * Math.PI / 4)).toFixed(1) + " " + (cy - 23 * Math.cos(needle * Math.PI / 4)).toFixed(1), "class": "warn-ink" }, s);
        svg("circle", { cx: cx, cy: cy, r: 4, "class": "ink" }, s);
        text(s, cx, 174, ["Left", "Middle", "Right"][d]);
      });
      box.appendChild(s);
      parts(box, ["Plate: {" + panel.plate + "}, " + panel.rivets + (panel.rivets === 1 ? " rivet." : " rivets."),
        "Needles: left " + panel.needles[0] + ", middle " + panel.needles[1] + ", right " + panel.needles[2] + "."]);
    },
    lamps: function (box, panel) {
      var said = panel.lamps.map(function (l) { return l.marks.split("").map(function (c) { return c === "L" ? "long" : "short"; }).join(", "); });
      var s = scene(320, 170, "Three signal lamps. The list below gives each hood and blink pattern.");
      var hoods = { round: "M-34 30 a34 30 0 0 1 68 0z", square: "M-32 30 v-28 h64 v28z", pointed: "M-36 30 L0 -6 L36 30z" };
      panel.lamps.forEach(function (lamp, i) {
        var x = 58 + i * 102;
        svg("path", { d: hoods[lamp.hood], transform: "translate(" + x + " 24)", "class": "face-b" }, s);
        svg("path", { d: hoods[lamp.hood], transform: "translate(" + x + " 24)", "class": "line-ink" }, s);
        svg("polygon", { points: (x - 16) + ",56 " + (x + 16) + ",56 " + (x + 22) + ",76 " + x + ",90 " + (x - 22) + ",76", "class": "lit" }, s);
        var at = x - 34;
        lamp.marks.split("").forEach(function (c) {
          if (c === "L") { svg("rect", { x: at, y: 104, width: 30, height: 10, rx: 3, "class": "ink" }, s); at += 36; }
          else { svg("circle", { cx: at + 5, cy: 109, r: 5, "class": "ink" }, s); at += 16; }
        });
        text(s, x, 136, lamp.hood + " hood");
        text(s, x, 156, ["left", "middle", "right"][i]);
      });
      box.appendChild(s);
      parts(box, panel.lamps.map(function (l, i) { return ["Left", "Middle", "Right"][i] + " lamp: " + l.hood + " hood, blinks " + said[i] + "."; }));
    },
    cross: function (box, panel) {
      var size = panel.size, cell = 72;
      var s = scene(size * cell + 16, size * cell + 16, "A floor of " + size + " by " + size + " marked plates. The table below gives each row.");
      panel.grid.forEach(function (mark, i) {
        var x = 8 + (i % size) * cell, y = 8 + Math.floor(i / size) * cell;
        svg("polygon", { points: (x + 4) + "," + (y + 3) + " " + (x + cell - 3) + "," + (y + 5) + " " + (x + cell - 5) + "," + (y + cell - 3) + " " + (x + 3) + "," + (y + cell - 5), "class": "face-b" }, s);
        if (mark) { placed(s, mark, x + cell / 2, y + cell / 2 - 8, 30); text(s, x + cell / 2, y + cell - 12, name(mark)); }
        else text(s, x + cell / 2, y + cell / 2 + 4, i === panel.start ? "YOU" : "HATCH");
      });
      box.appendChild(s);
      var rows = [];
      for (var r = 0; r < size; r++) {
        rows.push("Row " + (r + 1) + ": " + panel.grid.slice(r * size, r * size + size).map(function (mark, c) {
          return mark ? "{" + mark + "}" : (r * size + c === panel.start ? "you" : "hatch");
        }).join(", ") + ".");
      }
      parts(box, rows);
    }
  };
  A.draw = function (box, kind, panel) { DRAW[kind](box, panel); };
})();
