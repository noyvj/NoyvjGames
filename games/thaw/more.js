/* R4-PT: Thaw's tabs in the More to do panel. The rules are in thaw_fieldrules.py and thaw_more.py. */
(function () {
  "use strict";
  const status = document.getElementById("status");
  if (!window.MorePanel || !status) return;
  const P = window.MorePanel.create({
    stateName: "more_state", label: "More to do", title: "More to do at the station",
    mount: function (launcher) { status.insertBefore(launcher, status.firstChild); },
    watch: ["temperature-display", "round-display", "funds-display"],
  });
  const el = P.el, svg = P.svg;

  // Drones: a low-poly body that gains a part with each level.
  function droneArt(level) {
    const picture = svg("svg", { viewBox: "0 0 48 48", "aria-hidden": "true", "class": "more-art" });
    const part = function (points, fill) { svg("polygon", { points: points, fill: fill }, picture); };
    part("16,22 24,17 32,22 28,32 20,32", "#8a98ac");
    part("2,16 16,18 16,22 2,19", "#c8d4e4");
    part("46,16 32,18 32,22 46,19", "#c8d4e4");
    if (level >= 1) part("21,23 27,23 27,28 21,28", "#ffd56a");
    if (level >= 2) { part("18,32 20,32 17,42 14,42", "#40b8c8"); part("30,32 28,32 31,42 34,42", "#40b8c8"); }
    if (level >= 3) part("23,8 25,8 27,17 21,17", "#e07a4a");
    return picture;
  }

  let open = null; // the drone being wired: {index, rotations, width, height}

  function pipeArt(sides, lit) {
    const picture = svg("svg", { viewBox: "0 0 40 40", "aria-hidden": "true" });
    const colour = lit ? "#ffd56a" : "#6a7488";
    const ends = [[20, 0], [40, 20], [20, 40], [0, 20]];
    sides.forEach(function (side) { svg("line", { x1: 20, y1: 20, x2: ends[side][0], y2: ends[side][1], stroke: colour, "stroke-width": 7 }, picture); });
    svg("circle", { cx: 20, cy: 20, r: 6, fill: colour }, picture);
    return picture;
  }
  const SIDE_WORDS = ["up", "right", "down", "left"];

  function drawPuzzle(host) {
    const view = JSON.parse(P.call("drone_tiles", open.index, JSON.stringify(open.rotations)) || "{}");
    if (!view.sides) { open = null; return; }
    host.appendChild(el("p", "", "Turn the tiles until power runs from the arrow at the top left to the socket at the bottom right."));
    const board = el("div", "more-wiring");
    board.style.gridTemplateColumns = "repeat(" + open.width + ", minmax(44px, 60px))";
    view.sides.forEach(function (sides, i) {
      const tile = P.button("secondary more-tile", "", function () {
        open.rotations[i] = (open.rotations[i] + 1) % 4;
        P.draw();
      });
      tile.setAttribute("data-key", "tile-" + i);
      const lit = view.lit.indexOf(i) >= 0;
      tile.setAttribute("aria-label", "Tile row " + (Math.floor(i / open.width) + 1) + " column " + (i % open.width + 1)
        + ": wires " + sides.map(function (s) { return SIDE_WORDS[s]; }).join(" and ") + (lit ? ", powered" : "") + ". Turn.");
      tile.appendChild(pipeArt(sides, lit));
      board.appendChild(tile);
    });
    const frame = el("div", "more-wiring-frame");
    frame.append(el("span", "more-wiring-in", "⚡▶"), board, el("span", "more-wiring-out", "▶▣"));
    host.appendChild(frame);
    const row = el("div", "more-row");
    const fit = P.button("", view.done ? "Fit the upgrade" : "Not connected yet", function () {
      const result = P.act("drone_upgrade", open.index, JSON.stringify(open.rotations));
      if (result && result.ok) { open = null; P.draw(); }
    });
    fit.disabled = !view.done;
    fit.setAttribute("data-key", "wire-fit");
    const stop = P.button("secondary", "Back to the hangar", function () { open = null; P.draw(); });
    stop.setAttribute("data-key", "wire-stop");
    row.append(fit, stop);
    host.appendChild(row);
  }

  P.addTab({
    id: "drones", label: "Drone fleet",
    badge: function (s) { return " " + s.fleet.percent + "%"; },
    draw: function (host, s) {
      const f = s.fleet;
      if (open) { drawPuzzle(host); if (open) return; }
      host.appendChild(el("p", "", "Drones: " + f.drones.length + " of " + f.max + ". Upgrades wired: " + f.puzzles + " of " + f.max * f.levels + " (" + f.percent + "%)."));
      const list = el("ul", "more-grid");
      f.drones.forEach(function (drone, i) {
        const item = el("li", "");
        item.appendChild(droneArt(drone.level));
        const label = el("label", "", "Name ");
        const input = el("input", "more-name");
        input.value = drone.name;
        input.maxLength = 16;
        input.setAttribute("data-key", "name-" + i);
        input.addEventListener("change", function () { P.act("drone_rename", i, input.value); });
        label.appendChild(input);
        item.appendChild(label);
        item.appendChild(el("span", "", "Level " + drone.level + " of " + f.levels));
        if (drone.level < f.levels) {
          const wire = P.button("secondary", "Wire upgrade", function () {
            const puzzle = JSON.parse(P.call("drone_puzzle", i) || "{}");
            if (puzzle.rotations) { open = puzzle; P.say(""); P.draw(); }
          });
          wire.setAttribute("data-key", "wire-" + i);
          item.appendChild(wire);
        } else item.appendChild(el("span", "", "✓ Fully wired"));
        list.appendChild(item);
      });
      host.appendChild(list);
      if (f.drones.length < f.max) {
        const build = P.button("", "Build a drone", function () { P.act("drone_build"); });
        build.setAttribute("data-key", "drone-build");
        host.appendChild(build);
      }
    },
  });

  window.ThawMore = P;
})();
