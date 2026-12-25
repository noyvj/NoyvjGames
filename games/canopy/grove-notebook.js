/* R4-PC-9: the ranger's field notebook, drawn in a rough hand. Pages fill in as things are discovered. */
(function () {
  "use strict";
  const grove = window.CanopyGrove;
  if (!grove) return;
  const tree = "M30 54 V34 M30 34 C8 36 10 14 24 16 C24 2 48 6 44 20 C56 24 48 40 30 34";
  const SKETCHES = {
    owl: "M18 20 L20 8 L27 15 Q30 14 33 15 L40 8 L42 20 Q48 40 30 52 Q12 40 18 20 M24 24 a4 4 0 1 0 .1 0 M36 24 a4 4 0 1 0 .1 0 M30 30 l-3 4 h6 z M24 52 v4 M36 52 v4",
    fox: "M12 14 L22 22 H38 L48 14 L46 32 L30 50 L14 32 Z M22 30 h3 M35 30 h3 M27 46 h6",
    deer: "M30 52 Q18 40 20 28 H40 Q42 40 30 52 M24 28 C20 16 12 18 10 6 M16 14 l-8 0 M36 28 C40 16 48 18 50 6 M44 14 l8 0 M25 35 h2 M33 35 h2",
    frog: "M10 42 Q30 16 50 42 Q30 54 10 42 M20 28 a5 5 0 1 1 8 -1 M32 27 a5 5 0 1 1 8 1 M20 42 Q30 48 40 42",
    butterfly: "M30 16 V48 M30 26 C8 4 2 30 28 32 C6 36 14 56 30 40 M30 26 C52 4 58 30 32 32 C54 36 46 56 30 40 M30 16 l-6 -8 M30 16 l6 -8",
    woodpecker: "M40 6 V56 M40 20 L30 18 Q18 20 18 34 Q20 46 34 46 L40 44 M30 18 Q34 8 24 10 M30 18 L42 14 M26 24 h2 M22 46 L14 56",
    standard: "M30 54 V30 M30 38 C20 40 14 30 18 24 C24 26 30 30 30 38 M30 30 C40 32 46 22 42 16 C36 18 30 22 30 30",
    pine: "M30 54 V46 M30 6 L44 24 H36 L48 38 H38 L50 48 H10 L22 38 H12 L24 24 H16 Z",
    oak: tree,
    orchard: tree + " M22 24 a3 3 0 1 0 .1 0 M38 28 a3 3 0 1 0 .1 0 M32 14 a3 3 0 1 0 .1 0",
    meadow: "M6 54 H54 M14 54 Q12 38 18 30 M28 54 V24 M42 54 Q46 40 40 32 M28 24 a5 5 0 1 0 .1 0 M18 30 l-4 -5 4 -2 4 2 z M40 32 l-4 -5 4 -2 4 2 z",
    mushroom: "M10 30 Q30 2 50 30 Z M24 30 Q22 46 20 52 H40 Q36 42 36 30 M22 20 h3 M36 16 h3",
    feather: "M12 54 L44 10 M44 10 C54 28 38 44 20 44 M44 10 C24 12 16 28 20 44 M28 32 l-6 -4 M32 27 l8 4",
    tool: "M14 50 L40 20 M34 12 Q52 8 50 28 L42 30 L32 20 Z",
    roots: "M6 22 H54 M30 22 V8 M30 22 Q28 36 14 46 M30 22 Q34 38 46 44 M30 22 V54 M22 38 l-8 -1 M38 36 l8 -2",
    stag: "M30 54 V34 M30 34 L22 20 M30 34 L38 20 M22 20 L12 18 M22 20 L20 6 M38 20 L48 18 M38 20 L40 6 M24 34 H36",
    cabin: "M8 28 L30 8 L52 28 M14 24 V52 H46 V24 M26 52 V38 H34 V52 M18 30 h8 v8 h-8 z",
    drone: "M22 26 h16 v12 h-16 z M22 26 L10 18 M38 26 L50 18 M4 18 h12 M44 18 h12 M26 44 l-4 8 M34 44 l4 8",
    camera: "M10 20 H50 V48 H10 Z M22 20 l4 -7 h8 l4 7 M30 34 m-9 0 a9 9 0 1 0 18 0 a9 9 0 1 0 -18 0",
    anomaly: "M6 30 Q30 4 54 30 Q30 56 6 30 M30 30 m-8 0 a8 8 0 1 0 16 0 a8 8 0 1 0 -16 0 M30 30 h.5",
    mystery: "M24 24 m-14 0 a14 14 0 1 0 28 0 a14 14 0 1 0 -28 0 M34 34 L52 52 M20 20 q4 -6 9 0 q0 4 -5 5 v4 m0 4 h.5",
    panel: "M10 8 H50 V52 H10 Z M16 46 V30 H30 V18 H44 M16 46 h.5 M44 18 h.5",
  };

  function sketch(page) {
    const el = grove.el;
    const svg = el("svg", { viewBox: "0 0 60 60", width: 72, height: 72, class: "note-sketch", "aria-hidden": "true" });
    const d = page.done ? SKETCHES[page.id] : "M22 22 q8 -12 16 0 q2 8 -8 12 v6 m0 6 h.5";
    /* Two slightly offset passes give the line a pencilled look. */
    svg.append(el("path", { d, class: "note-line" }), el("path", { d, class: "note-line note-echo", transform: "rotate(1.6 30 30) translate(.6 -.4)" }));
    return svg;
  }

  grove.register({
    id: "notebook", order: 140, icon: "\uD83D\uDCD3", title: "Field notebook",
    render(body) {
      const el = grove.el;
      const state = grove.json("notebook_json");
      body.append(el("p", { class: "grove-count", text: "Pages sketched: " + state.drawn + " of " + state.total }),
        el("ul", { class: "note-pages" }, ...state.pages.map((page) => el("li", { class: page.done ? "note-page" : "note-page note-blank" }, sketch(page),
          el("span", { text: page.done ? page.caption : "Not seen yet" })))));
    },
  });
})();
