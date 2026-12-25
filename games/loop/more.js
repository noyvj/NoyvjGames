/* R4-PL: Loop's tabs in the More to do panel. The rules are in loop_crewrules.py and loop_more.py. */
(function () {
  "use strict";
  const status = document.getElementById("status");
  if (!window.MorePanel || !status) return;
  const P = window.MorePanel.create({
    stateName: "more_state", label: "More to do", title: "More to do in the workshop",
    // Near the top, outside the phone dock's tabs; the Desktop page keeps it with the status block.
    mount: function (launcher) {
      const top = document.getElementById("next-up-chip");
      if (top && document.documentElement.getAttribute("data-layout") !== "pc") top.parentNode.insertBefore(launcher, top);
      else status.insertBefore(launcher, status.firstChild);
    },
    watch: ["cycle-display", "funds-display"],
  });
  const el = P.el, svg = P.svg;
  const SHADES = { repair: "#d99a4e", reuse: "#5bb3a0", recycle: "#8d9cf0" };

  // A low-poly robot: the lamp on its head lights up once it reaches the top level.
  function robotArt(station, level, max, found) {
    const picture = svg("svg", { viewBox: "0 0 48 48", "aria-hidden": "true", "class": "more-art" });
    const body = found ? SHADES[station] : "#4a5262";
    const part = function (points, fill) { svg("polygon", { points: points, fill: fill }, picture); };
    part("14,12 34,12 37,24 11,24", body);
    part("10,26 38,26 33,40 15,40", body);
    part("10,26 24,26 15,40", "rgba(255,255,255,0.18)");
    part("15,40 21,40 19,46 13,46", "#8a98ac");
    part("27,40 33,40 35,46 29,46", "#8a98ac");
    part("17,16 22,16 22,20 17,20", "#10151e");
    part("26,16 31,16 31,20 26,20", "#10151e");
    part("22,6 26,6 25,12 23,12", level >= max ? "#ffd56a" : "#8a98ac");
    return picture;
  }

  P.addTab({
    id: "crew", label: "Robot crew",
    badge: function (s) { return " " + s.crew.found + "/" + s.crew.of; },
    draw: function (host, s) {
      const c = s.crew;
      host.appendChild(el("p", "", "Robots found: " + c.found + " of " + c.of + ". Crew levels: " + c.percent + "%. The robot on duty gains experience each cycle; level " + c.max + " unlocks that station's payback readout. They change no numbers."));
      c.stations.forEach(function (station) {
        host.appendChild(el("h3", "", station.label));
        if (station.perk) host.appendChild(el("p", "more-perk", "✦ " + station.perk));
        const list = el("ul", "more-grid");
        station.robots.forEach(function (robot) {
          const item = el("li", robot.found ? "" : "more-empty");
          item.appendChild(robotArt(station.id, robot.level, c.max, robot.found));
          if (!robot.found) {
            item.appendChild(el("span", "", "? Turns up at " + robot.needs + " unit" + (robot.needs > 1 ? "s" : "") + " here"));
          } else {
            item.appendChild(el("strong", "", robot.name));
            item.appendChild(el("span", "", "Level " + robot.level + " of " + c.max + (robot.next ? " · next in " + robot.next : "")));
            item.appendChild(el("span", "", robot.quirk));
            if (robot.on) item.appendChild(el("span", "", "✓ On duty"));
            else {
              const put = P.button("secondary", "Put on duty", function () { P.act("crew_assign", robot.id); });
              put.setAttribute("data-key", "crew-" + robot.id);
              item.appendChild(put);
            }
          }
          list.appendChild(item);
        });
        host.appendChild(list);
      });
    },
  });

  // Scrap station: the same rules in orbit. The look is a flag on the chain, shown by CSS.
  const banner = el("div", "loop-station-banner");
  banner.setAttribute("role", "note");
  (function () {
    const picture = svg("svg", { viewBox: "0 0 240 80", "aria-hidden": "true" }, banner);
    const part = function (points, fill) { svg("polygon", { points: points, fill: fill }, picture); };
    svg("rect", { x: 0, y: 0, width: 240, height: 80, fill: "#070b16" }, picture);
    [[14, 12], [30, 58], [52, 24], [76, 66], [96, 10], [152, 8], [170, 64], [196, 20], [222, 44], [228, 10]].forEach(function (star, i) {
      svg("circle", { cx: star[0], cy: star[1], r: i % 3 ? 0.8 : 1.3, fill: "#cfe0ff" }, picture);
    });
    part("0,80 0,62 34,58 78,66 104,80", "#1d3358");
    part("0,80 0,70 40,68 70,80", "#2c4a7a");
    part("100,40 110,26 130,26 140,40 130,54 110,54", "#5a6f94");
    part("110,26 130,26 120,40", "#86a0c8");
    part("120,40 140,40 130,54", "#43567a");
    part("58,33 100,37 100,43 58,47", "#3f5a86");
    part("140,37 182,33 182,47 140,43", "#3f5a86");
    part("115,37 125,37 125,44 115,44", "#ffd56a");
    part("182,30 196,34 192,48 182,47", "#6b7486");
    part("58,33 44,38 50,50 58,47", "#8a6b5a");
    part("200,56 214,52 220,62 206,68", "#565f70");
    banner.appendChild(el("span", "", "Orbital scrap station: hulls dock in, parts ship out."));
  })();
  const flow = document.getElementById("chain-flow-section");
  if (flow) flow.insertBefore(banner, flow.firstChild);
  P.onState(function (s) { document.documentElement.setAttribute("data-loop-station", String(s.station.on)); });
  P.addTab({
    id: "station", label: "Scrap station",
    draw: function (host, s) {
      host.appendChild(el("p", "", "A scrap station on a dark orbit. The rules, prices and scores are the same as at home; only the look changes."));
      if (s.station.on) {
        const home = P.button("secondary", "Move back to the home yard", function () { P.act("station_set", false); });
        home.setAttribute("data-key", "station-home");
        host.appendChild(home);
      } else if (s.station.fresh) {
        const dock = P.button("", "Set up on the station", function () { P.act("station_set", true); });
        dock.setAttribute("data-key", "station-dock");
        host.appendChild(dock);
      } else {
        host.appendChild(P.confirmButton("station-new", "Start a new chain on the station",
          "Yes: file this chain in Past Chains and start there", function () { P.act("station_set", true); }));
      }
    },
  });

  P.addTab({
    id: "strategies", label: "Strategies",
    badge: function (s) { return " " + s.strategies.found + "/" + s.strategies.of; },
    draw: function (host, s) {
      const c = s.strategies;
      host.appendChild(el("p", "", "Strategies you have closed a chain with: " + c.found + " of " + c.of + " (" + c.percent + "%). A chain can count for more than one."));
      const list = el("ul", "more-grid");
      c.list.forEach(function (one) {
        const item = el("li", one.count ? "" : "more-empty");
        item.appendChild(el("strong", "", (one.count ? "✓ " : "") + one.name));
        item.appendChild(el("span", "", one.how));
        item.appendChild(el("span", "", one.count ? "Closed " + one.count + " chain" + (one.count > 1 ? "s" : "") : "Not yet"));
        list.appendChild(item);
      });
      host.appendChild(list);
    },
  });

  // Pick-up note: shown to a returning player until dismissed or until they advance a cycle.
  const note = el("div", "more-pickup");
  const words = el("span", "");
  words.setAttribute("role", "status");
  let gone = false, firstCycle = 0;
  const dismiss = P.button("secondary", "Got it", function () { gone = true; note.hidden = true; });
  dismiss.setAttribute("aria-label", "Dismiss the welcome back note");
  note.append(words, dismiss);
  note.hidden = true;
  P.strip.appendChild(note);
  P.onState(function () {
    if (gone) return;
    const raw = P.call("pickup_note");
    if (!raw) return;
    const pickup = JSON.parse(raw);
    if (pickup.cycle && !firstCycle) firstCycle = pickup.cycle;
    if (firstCycle && pickup.cycle > firstCycle) { gone = true; note.hidden = true; return; }
    if (words.textContent !== pickup.text) words.textContent = pickup.text;
    note.hidden = !pickup.text;
  });

  // Circular City: each finished 8-cycle mission builds a district on the map.
  const ROOFS = ["#d99a4e", "#5bb3a0", "#8d9cf0", "#e07a6a", "#c9b35a"];
  function cityMap(list) {
    const picture = svg("svg", { viewBox: "0 0 300 124", "class": "more-scene", role: "img",
      "aria-label": "City map: " + (list.filter(function (d) { return d.done; }).map(function (d) { return d.name; }).join(", ") || "no districts yet") });
    svg("rect", { x: 0, y: 0, width: 300, height: 124, fill: "#0d1420" }, picture);
    svg("polygon", { points: "0,60 300,58 300,66 0,68", fill: "#2a3446" }, picture);
    list.forEach(function (d, i) {
      const x = (i % 5) * 60 + 6, y = i < 5 ? 8 : 72;
      if (!d.done) {
        svg("rect", { x: x, y: y, width: 48, height: 44, fill: "none", stroke: "#4a5670", "stroke-dasharray": "3 3" }, picture);
        return;
      }
      const roof = ROOFS[i % ROOFS.length];
      const house = function (hx, hy, w, h) {
        svg("polygon", { points: [hx, hy, hx + w, hy, hx + w, hy + h, hx, hy + h].join(" "), fill: "#3a4762" }, picture);
        svg("polygon", { points: [hx - 2, hy, hx + w / 2, hy - 9, hx + w + 2, hy].join(" "), fill: roof }, picture);
        svg("rect", { x: hx + w / 2 - 2, y: hy + 4, width: 4, height: 5, fill: "#ffd56a" }, picture);
      };
      house(x + 3, y + 22 - (i % 3) * 3, 14, 20 + (i % 3) * 3);
      house(x + 19, y + 14 + (i % 2) * 6, 12, 28 - (i % 2) * 6);
      house(x + 33, y + 28, 13, 14);
    });
    return picture;
  }
  P.addTab({
    id: "city", label: "Circular City",
    badge: function (s) { return " " + s.city.built + "/" + s.city.of; },
    draw: function (host, s) {
      const c = s.city, run = c.run;
      if (!run) {
        host.appendChild(el("p", "", "Districts built: " + c.built + " of " + c.of + " (" + c.percent + "%). Each mission is 8 cycles on a chain of its own; your game is not touched."));
        host.appendChild(cityMap(c.list));
        const list = el("ul", "more-grid");
        c.list.forEach(function (one) {
          const item = el("li", one.done ? "" : "more-empty");
          item.appendChild(el("strong", "", (one.done ? "✓ " : "") + one.name));
          item.appendChild(el("span", "", one.story));
          const go = P.button("secondary", one.done ? "Play again" : "Build", function () { P.act("city_start", one.index); });
          go.setAttribute("data-key", "city-" + one.index);
          go.setAttribute("aria-label", (one.done ? "Play again: " : "Build ") + one.name);
          item.appendChild(go);
          list.appendChild(item);
        });
        host.appendChild(list);
        return;
      }
      host.appendChild(el("h3", "", run.name + " · cycle " + run.cycle + " of " + run.of + (run.over ? " · finished" : "")));
      host.appendChild(el("p", "", "Funds " + run.funds + " · circular " + run.share + "% · new material used " + run.extracted));
      const goals = el("ul", "");
      run.goals.forEach(function (goal) { goals.appendChild(el("li", "", (goal.met ? "✓ " : "○ ") + goal.words)); });
      host.appendChild(goals);
      const row = el("div", "more-row");
      run.buys.forEach(function (one) {
        const buy = P.button("secondary", "+1 " + one.name + " (" + one.cost + ") · own " + one.owned, function () { P.act("city_buy", one.kind); });
        buy.disabled = !one.can;
        buy.setAttribute("data-key", "city-buy-" + one.kind);
        row.appendChild(buy);
      });
      host.appendChild(row);
      const actions = el("div", "more-row");
      if (!run.over) {
        const next = P.button("", "Advance cycle", function () { P.act("city_advance"); });
        next.setAttribute("data-key", "city-advance");
        actions.appendChild(next);
      }
      const again = P.button("secondary", "Start again", function () { P.act("city_start", c.list.find(function (d) { return d.name === run.name; }).index); });
      again.setAttribute("data-key", "city-again");
      const back = P.button("secondary", "Back to the map", function () { P.act("city_leave"); });
      back.setAttribute("data-key", "city-back");
      actions.append(again, back);
      host.appendChild(actions);
    },
  });

  window.LoopMore = P;
})();
