/*
 * Movie shelf, the drawings of the decorations: original, simple shapes, built as SVG elements. The names
 * and what unlocks each come from the backend (app/shelf_decor.py), under the same keys.
 * Every drawing is 60 units wide and 120 tall and stands on the bottom edge.
 */
(function () {
  "use strict";
  const Shelf = window.Shelf;
  const INK = "#241a2e";

  const r = (x, y, width, height, fill, rx) => ["rect", { x, y, width, height, fill, rx: rx || 0 }];
  const c = (cx, cy, radius, fill) => ["circle", { cx, cy, r: radius, fill }];
  const o = (cx, cy, rx, ry, fill, turn) => ["ellipse", { cx, cy, rx, ry, fill, transform: turn ? "rotate(" + turn + " " + cx + " " + cy + ")" : null }];
  const p = (d, fill) => ["path", { d, fill }];
  const line = (d, stroke, width) => ["path", { d, fill: "none", stroke, "stroke-width": width, "stroke-linecap": "round", "stroke-linejoin": "round" }];

  const bookend = [
    r(42, 36, 12, 84, "#7d8ca8", 3), p("M42 108 L14 108 L42 66 Z", "#63718c"), r(8, 108, 46, 12, "#7d8ca8", 3),
    c(48, 46, 3, "#dfe6f5"),
  ];
  const mirrored = (shapes) => shapes.map(([tag, attrs]) => [tag, { ...attrs, transform: "matrix(-1 0 0 1 60 0)" }]);

  const ART = {
    "bookend-left": [
      ...bookend,
    ],
    "bookend-right": [
      ...mirrored(bookend),
    ],
    plant: [
      o(30, 60, 8, 22, "#3f9d5a"), o(18, 68, 7, 19, "#57b36c", -38), o(42, 68, 7, 19, "#2f8a4c", 38),
      o(14, 82, 6, 14, "#3f9d5a", -70), o(46, 82, 6, 14, "#57b36c", 70),
      p("M14 88 H46 L41 120 H19 Z", "#c0673f"), r(11, 84, 38, 9, "#d97d52", 2),
    ],
    lamp: [
      p("M10 66 L22 38 H42 L50 66 Z", "#e8b443"), o(30, 67, 20, 4, "#fff0b8"),
      line("M31 66 V110", "#8b8fa3", 4), o(31, 114, 17, 6, "#6d7187"), c(31, 90, 3, "#b9bdd0"),
    ],
    popcorn: [
      c(17, 62, 9, "#fff3cf"), c(29, 56, 11, "#ffe9a8"), c(42, 61, 9, "#fff3cf"), c(23, 70, 9, "#ffe9a8"),
      c(37, 70, 10, "#fff3cf"), p("M9 72 H51 L45 120 H15 Z", "#f4f1ea"),
      p("M14 72 H21 L24 120 H19 Z", "#d2443f"), p("M27 72 H34 L33 120 H28 Z", "#d2443f"),
      p("M40 72 H47 L41 120 H36 Z", "#d2443f"), r(7, 70, 46, 6, "#d2443f", 2),
    ],
    clapperboard: [
      r(6, 76, 48, 44, "#2b2d38", 3), r(6, 64, 48, 12, "#f4f1ea"),
      p("M12 64 H21 L15 76 H6 Z M30 64 H39 L33 76 H24 Z M48 64 H54 V70 L51 76 H42 Z", "#2b2d38"),
      p("M6 62 L50 44 L54 55 L10 62 Z", "#f4f1ea"), p("M14 59 L22 55 L27 60 L19 61 Z M32 51 L40 48 L45 57 L37 58 Z", "#2b2d38"),
      line("M13 90 H47 M13 102 H47", "#8b8fa3", 2),
    ],
    ticket: [
      p("M16 52 H44 V74 A6 6 0 0 0 44 86 V120 H16 V86 A6 6 0 0 0 16 74 Z", "#e8a33d"),
      line("M22 96 H38 M22 104 H38 M22 112 H32", "#5a3a12", 2),
      p("M30 57 L33 65 L42 65 L35 70 L37 79 L30 74 L23 79 L25 70 L18 65 L27 65 Z", "#fff0c4"),
    ],
    reel: [
      c(30, 92, 28, "#9aa3b8"), c(30, 92, 23, "#5d667c"), c(30, 76, 7, "#cfd5e3"), c(30, 108, 7, "#cfd5e3"),
      c(16, 84, 7, "#cfd5e3"), c(44, 84, 7, "#cfd5e3"), c(16, 101, 6, "#cfd5e3"), c(44, 101, 6, "#cfd5e3"),
      c(30, 92, 5, INK),
    ],
    globe: [
      line("M46 46 A30 30 0 0 1 30 100", "#c9973c", 4), c(30, 70, 24, "#3f7fd0"),
      p("M16 58 Q26 46 34 52 Q34 62 24 64 Q22 72 14 68 Z M34 72 Q46 66 50 76 Q46 90 38 88 Q32 80 34 72 Z", "#57b36c"),
      line("M30 100 V112", "#c9973c", 4), o(30, 115, 19, 5, "#a8782a"),
    ],
    pumpkin: [
      r(27, 68, 7, 14, "#4f7d3a", 3), o(16, 100, 14, 19, "#e07a24"), o(44, 100, 14, 19, "#e07a24"),
      o(30, 100, 15, 20, "#f2902f"), line("M30 82 Q24 100 30 119 M30 82 Q36 100 30 119", "#b85a12", 1.5),
    ],
    rocket: [
      p("M22 92 L10 120 L24 112 Z M38 92 L50 120 L36 112 Z", "#d2443f"),
      p("M30 32 Q46 56 40 108 H20 Q14 56 30 32 Z", "#e6e9f2"), p("M30 32 Q37 43 39 53 H21 Q23 43 30 32 Z", "#d2443f"),
      c(30, 70, 8, "#4aa3d8"), c(30, 70, 4, "#cfeeff"), r(24, 108, 12, 6, "#6d7187"), p("M25 114 H35 L30 120 Z", "#f2a53a"),
    ],
    trophy: [
      line("M16 62 H8 Q8 80 20 82 M44 62 H52 Q52 80 40 82", "#d9a520", 4),
      p("M14 56 H46 Q46 86 30 90 Q14 86 14 56 Z", "#f0bf35"), r(27, 89, 6, 14, "#d9a520"),
      r(19, 102, 22, 6, "#f0bf35", 2), r(14, 108, 32, 12, "#6b4428", 2), r(22, 111, 16, 5, "#f0bf35"),
      line("M21 62 Q21 76 27 82", "#fff0b0", 3),
    ],
    star: [
      p("M30 44 L37 66 L59 66 L41 79 L48 101 L30 88 L12 101 L19 79 L1 66 L23 66 Z", "#ffce3d"),
      line("M30 52 L34 68", "#fff3c0", 3), r(27, 90, 6, 16, "#a8782a"), r(15, 104, 30, 16, "#46344f", 2),
      r(21, 109, 18, 5, "#ffce3d"),
    ],
    camera: [
      c(19, 62, 12, "#434759"), c(19, 62, 4, "#b9bdd0"), c(42, 66, 9, "#434759"), c(42, 66, 3, "#b9bdd0"),
      r(6, 74, 40, 30, "#5b6076", 4), p("M46 80 L58 72 V106 L46 98 Z", "#2b2d38"), c(22, 89, 9, "#2b2d38"),
      c(22, 89, 5, "#4aa3d8"), r(36, 79, 6, 4, "#d2443f"), line("M20 104 L12 119 M30 104 L40 119", "#8b8fa3", 3),
    ],
    projector: [
      c(17, 54, 14, "#9aa3b8"), c(17, 54, 4, INK), c(43, 60, 11, "#9aa3b8"), c(43, 60, 3, INK),
      r(8, 68, 40, 34, "#7a4550", 4), r(48, 76, 11, 14, "#2b2d38", 2), o(58, 83, 2, 6, "#fff0b8"),
      line("M15 78 H30 M15 86 H30 M15 94 H30", "#d9a3ad", 2), r(12, 102, 6, 18, "#4b4f61"), r(38, 102, 6, 18, "#4b4f61"),
    ],
    crystal: [
      p("M30 34 L44 62 L36 104 H24 L16 62 Z", "#8d7bf0"), p("M30 34 L36 66 L30 104 L24 66 Z", "#c3b8ff"),
      p("M14 68 L22 80 L22 106 H12 L8 82 Z", "#6fb8e8"), p("M48 72 L54 84 L50 106 H40 L40 84 Z", "#b06fd8"),
      p("M6 106 H54 L48 120 H12 Z", "#554a63"),
    ],
    neon: [
      r(3, 50, 54, 52, "#1d1630", 6), line("M30 92 C6 78 10 58 21 60 C27 61 30 68 30 70 C30 68 33 61 39 60 C50 58 54 78 30 92 Z", "#ff5fa8", 3.5),
      line("M10 56 H18 M42 96 H50", "#5fe1ff", 3), line("M14 102 V118 M46 102 V118", "#6d7187", 3), r(8, 116, 44, 4, "#6d7187"),
    ],
  };

  const NS = "http://www.w3.org/2000/svg";
  /* The drawing for one decoration, or an empty one for a key this page does not know. */
  Shelf.decor = function (key) {
    const svg = document.createElementNS(NS, "svg");
    for (const [k, v] of Object.entries({ viewBox: "0 0 60 120", "aria-hidden": "true", focusable: "false", class: "decor-art" })) svg.setAttribute(k, v);
    for (const [tag, attrs] of Object.prototype.hasOwnProperty.call(ART, key) ? ART[key] : []) {
      const node = document.createElementNS(NS, tag);
      for (const [k, v] of Object.entries(attrs)) if (v !== null && v !== undefined) node.setAttribute(k, v);
      svg.append(node);
    }
    return svg;
  };
})();
