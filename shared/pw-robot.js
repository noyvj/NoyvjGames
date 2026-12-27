/*
 * R4-PW-6: your robot companion, drawn in code (inline SVG, no image files). You pick its parts; more parts open as
 * you collect achievements across the games. It is shown on your corner, in the hub's welcome-back greeting and on
 * the "note to yourself" card, and can be switched off.
 *
 *   NoyvjRobot.PARTS          {slot: [[id, label, achievementsNeeded]]}
 *   NoyvjRobot.config()       the saved choice, or null when no robot has been made
 *   NoyvjRobot.save(config) / remove()
 *   NoyvjRobot.draw(config, size)  an <svg> element
 */
(function () {
  "use strict";
  const pw = window.NoyvjPW;
  if (!pw || window.NoyvjRobot) return;

  const PARTS = {
    head: [["box", "Box head", 0], ["dome", "Dome", 10], ["bell", "Bell", 50], ["crown", "Crowned", 250]],
    eyes: [["dots", "Two dots", 0], ["visor", "Visor", 5], ["mono", "One big eye", 25], ["stars", "Star eyes", 100]],
    top: [["none", "Nothing", 0], ["aerial", "Aerial", 0], ["leaf", "Sprout", 15], ["lamp", "Lamp", 40], ["flag", "Flag", 150]],
    feet: [["wheels", "Wheels", 0], ["legs", "Legs", 8], ["hover", "Hover ring", 75]],
    colour: [["teal", "Teal", 0], ["amber", "Amber", 0], ["violet", "Violet", 20], ["rose", "Rose", 60], ["gold", "Gold", 200]],
  };
  const COLOURS = { teal: "#35a79c", amber: "#d9962b", violet: "#8a6fd1", rose: "#d4657f", gold: "#e0c24c" };
  const DARK = "#14162a";
  const NS = "http://www.w3.org/2000/svg";

  function config() {
    const saved = pw.get("robot", null);
    if (!saved || typeof saved !== "object") return null;
    const out = { show: saved.show !== false };
    Object.keys(PARTS).forEach((slot) => { out[slot] = PARTS[slot].some(([id]) => id === saved[slot]) ? saved[slot] : PARTS[slot][0][0]; });
    return out;
  }
  const save = (value) => pw.set("robot", value);
  const remove = () => pw.set("robot", null);

  function shape(svg, tag, attrs) {
    const node = document.createElementNS(NS, tag);
    Object.entries(attrs).forEach(([k, v]) => node.setAttribute(k, v));
    svg.appendChild(node);
    return node;
  }

  function draw(cfg, size) {
    const c = cfg || { head: "box", eyes: "dots", top: "aerial", feet: "wheels", colour: "teal" };
    const fill = COLOURS[c.colour] || COLOURS.teal;
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("viewBox", "0 0 64 72");
    svg.setAttribute("width", String(size || 64));
    svg.setAttribute("height", String(Math.round((size || 64) * 72 / 64)));
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", "Your robot companion");
    svg.setAttribute("class", "noyvj-robot");
    const body = { fill, stroke: DARK, "stroke-width": "2" };
    const dark = { fill: DARK };

    if (c.top === "aerial" || c.top === "lamp" || c.top === "flag") shape(svg, "line", { x1: 32, y1: 16, x2: 32, y2: 4, stroke: fill, "stroke-width": 3 });
    if (c.top === "aerial") shape(svg, "circle", { cx: 32, cy: 4, r: 3, fill });
    if (c.top === "lamp") shape(svg, "circle", { cx: 32, cy: 5, r: 5, fill: "#ffe58a", stroke: DARK });
    if (c.top === "flag") shape(svg, "path", { d: "M33 2 L46 6 L33 10 Z", fill: "#e05a47" });
    if (c.top === "leaf") shape(svg, "path", { d: "M32 16 C32 6 42 4 46 6 C44 13 38 16 32 16 Z", fill: "#3f9a4b" });

    if (c.head === "dome") shape(svg, "path", Object.assign({ d: "M14 40 V30 C14 9 50 9 50 30 V40 Z" }, body));
    else if (c.head === "bell") shape(svg, "path", Object.assign({ d: "M22 14 H42 L52 40 H12 Z" }, body));
    else shape(svg, "rect", Object.assign({ x: 14, y: 14, width: 36, height: 26, rx: 5 }, body));
    if (c.head === "crown") shape(svg, "path", { d: "M18 14 L20 7 L26 12 L32 5 L38 12 L44 7 L46 14 Z", fill: "#e0c24c", stroke: DARK });

    if (c.eyes === "visor") {
      shape(svg, "rect", { x: 19, y: 23, width: 26, height: 8, rx: 4, fill: DARK });
      shape(svg, "rect", { x: 23, y: 25, width: 8, height: 4, rx: 2, fill: "#9ff3ff" });
    } else if (c.eyes === "mono") {
      shape(svg, "circle", { cx: 32, cy: 27, r: 8, fill: "#ffffff", stroke: DARK, "stroke-width": 2 });
      shape(svg, "circle", Object.assign({ cx: 32, cy: 27, r: 3.5 }, dark));
    } else if (c.eyes === "stars") {
      [24, 40].forEach((x) => shape(svg, "path", { d: `M${x} 21 l1.8 4.2 4.4 .4 -3.4 2.9 1 4.4 -3.8 -2.4 -3.8 2.4 1 -4.4 -3.4 -2.9 4.4 -.4 Z`, fill: DARK }));
    } else {
      [24, 40].forEach((x) => shape(svg, "circle", Object.assign({ cx: x, cy: 27, r: 3.5 }, dark)));
    }

    shape(svg, "rect", Object.assign({ x: 20, y: 42, width: 24, height: 18, rx: 4 }, body));
    shape(svg, "circle", Object.assign({ cx: 32, cy: 50, r: 3 }, dark));
    if (c.feet === "legs") [24, 36].forEach((x) => shape(svg, "rect", Object.assign({ x, y: 60, width: 5, height: 10, rx: 2 }, body)));
    else if (c.feet === "hover") shape(svg, "ellipse", { cx: 32, cy: 66, rx: 18, ry: 4, fill: "none", stroke: fill, "stroke-width": 3 });
    else [24, 40].forEach((x) => shape(svg, "circle", { cx: x, cy: 65, r: 5, fill: DARK, stroke: fill, "stroke-width": 2 }));
    return svg;
  }

  window.NoyvjRobot = { PARTS, config, save, remove, draw };

  // On the "note to yourself" card in a game.
  document.addEventListener("noyvj-pw-notice", (event) => {
    const cfg = config();
    if (!cfg || !cfg.show || !event.detail || event.detail.id !== "tomorrow") return;
    event.detail.card.appendChild(draw(cfg, 40));
  });
})();
