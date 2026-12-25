/* R4-PC-20: a side view of the keeper's cabin, furnished with what you find, make and solve. */
(function () {
  "use strict";
  const grove = window.CanopyGrove;
  if (!grove) return;
  let place = "mantel";
  const SPOTS = { "loft left": [110, 88], "loft right": [250, 88], "window sill": [96, 158], mantel: [276, 150], hearth: [276, 214], "wall hook": [160, 146], shelf: [200, 128], table: [170, 200], rug: [120, 232], porch: [378, 222] };
  const ICONS = [[/tea/i, "\uD83C\uDF75"], [/ink/i, "\uD83D\uDD8B\uFE0F"], [/oil|lantern/i, "\uD83C\uDFEE"], [/candle/i, "\uD83D\uDD6F\uFE0F"], [/feather|quill|mobile|wren|heron/i, "\uD83E\uDEB6"], [/bead|acorn/i, "\uD83C\uDF30"], [/charm/i, "\uD83E\uDDFF"], [/stone|whetstone|slate/i, "\uD83E\uDEA8"], [/horseshoe/i, "\uD83E\uDDF2"], [/axe|adze|billhook|saw|wedge|nail|mallet|hinge/i, "\uD83E\uDE93"], [/bench|cushion|rug/i, "\uD83E\uDE91"], [/jar|basket/i, "\uD83E\uDDFA"], [/clock/i, "\uD83D\uDD70\uFE0F"], [/map|frame|window|stamp/i, "\uD83D\uDDBC\uFE0F"], [/puffball|chanterelle|agaric|cap|fungus|morel|horn|earthstar|tail/i, "\uD83C\uDF44"]];
  const icon = (name) => (ICONS.find(([pattern]) => pattern.test(name)) || [null, "\uD83C\uDF43"])[1];

  function draw(state) {
    const el = grove.el;
    const svg = el("svg", { viewBox: "0 0 420 260", class: "grove-section cabin", role: "img",
      "aria-label": "Cabin cutaway. " + (state.places.filter((p) => p.item).map((p) => p.item + " on the " + p.name).join(", ") || "Nothing put up yet.") });
    svg.append(el("rect", { width: 420, height: 260, fill: "#1d2b2a" }), el("rect", { y: 244, width: 420, height: 16, fill: "#3a2c1c" }),
      el("polygon", { points: "30,104 200,14 370,104", fill: "#6b3f2a" }), el("rect", { x: 52, y: 100, width: 296, height: 144, fill: "#8a6842" }),
      el("rect", { x: 66, y: 110, width: 268, height: 134, fill: "#caa878" }), el("polygon", { points: "66,104 200,34 334,104", fill: "#b08d60" }),
      el("rect", { x: 66, y: 102, width: 268, height: 8, fill: "#6b4a2c" }), el("rect", { x: 74, y: 126, width: 46, height: 34, fill: "#9fd0e6", stroke: "#6b4a2c", "stroke-width": 4 }),
      el("rect", { x: 254, y: 156, width: 62, height: 88, fill: "#6d6a66" }), el("rect", { x: 264, y: 196, width: 42, height: 42, fill: "#1b1410" }),
      el("polygon", { points: "274,236 285,212 296,236", fill: "#ff9f43" }), el("rect", { x: 248, y: 154, width: 74, height: 7, fill: "#4a3524" }),
      el("rect", { x: 132, y: 208, width: 80, height: 7, fill: "#5a3d24" }), el("rect", { x: 138, y: 215, width: 5, height: 29, fill: "#5a3d24" }), el("rect", { x: 201, y: 215, width: 5, height: 29, fill: "#5a3d24" }),
      el("rect", { x: 180, y: 140, width: 52, height: 5, fill: "#5a3d24" }), el("ellipse", { cx: 120, cy: 240, rx: 42, ry: 5, fill: "#a5453a" }),
      el("rect", { x: 348, y: 234, width: 60, height: 10, fill: "#6b4a2c" }));
    state.places.forEach((spot) => {
      const [x, y] = SPOTS[spot.name];
      const mark = el("g", { class: "cabin-spot" + (spot.name === place ? " cabin-chosen" : ""), "data-place": spot.name });
      mark.append(el("circle", { cx: x, cy: y - 7, r: 17, class: "cabin-ring" }), el("text", { x, y, "text-anchor": "middle", "font-size": 22, text: spot.item ? icon(spot.item) : "+" }));
      mark.addEventListener("click", () => { place = spot.name; grove.refresh(); });
      svg.append(mark);
    });
    return svg;
  }

  grove.register({
    id: "cabin", order: 120, icon: "\uD83C\uDFE1", title: "Cabin in the woods",
    render(body) {
      const el = grove.el;
      const state = grove.json("cabin_json");
      const here = state.places.find((p) => p.name === place);
      body.append(el("p", { text: "Pick a place, then something to put there." }), draw(state),
        el("div", { class: "grove-row" }, ...state.places.map((spot) => grove.button(spot.name + (spot.item ? " \u2713" : ""),
          () => { place = spot.name; grove.refresh(); }, { id: "spot-" + spot.name.replace(" ", "-"), "aria-pressed": String(spot.name === place) }))),
        el("p", { role: "status", text: "The " + place + (here.item ? " holds: " + here.item + "." : " is empty.") }));
      if (here.item) body.append(grove.button("Take it down", () => { grove.call("cabin_place", place, ""); grove.refresh(); }, { id: "cabin-clear" }));
      body.append(state.items.length
        ? el("div", { class: "grove-row" }, ...state.items.map((item, i) => grove.button(icon(item.name) + " " + item.name,
          () => { grove.call("cabin_place", place, item.name); grove.refresh(); }, { id: "item-" + i, "aria-pressed": String(here.item === item.name) })))
        : el("p", { text: "Nothing to put up yet. Tend grown plots for finds, solve grove panels, or make something from the forager's book." }));
      body.append(el("p", { class: "grove-count", text: "Places furnished: " + state.places.filter((p) => p.item).length + " of " + state.places.length + " \u00b7 things owned: " + state.items.length }));
    },
  });
})();
