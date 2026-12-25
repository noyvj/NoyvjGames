/* R4-PL: Loop's tabs in the More to do panel. The rules are in loop_crewrules.py and loop_more.py. */
(function () {
  "use strict";
  const status = document.getElementById("status");
  if (!window.MorePanel || !status) return;
  const P = window.MorePanel.create({
    stateName: "more_state", label: "More to do", title: "More to do in the workshop",
    mount: function (launcher) { status.insertBefore(launcher, status.firstChild); },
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
    const picture = svg("svg", { viewBox: "0 0 120 40", "aria-hidden": "true" }, banner);
    const part = function (points, fill) { svg("polygon", { points: points, fill: fill }, picture); };
    [[8, 8], [22, 30], [96, 6], [110, 26], [80, 34], [38, 5]].forEach(function (star) { svg("circle", { cx: star[0], cy: star[1], r: 1, fill: "#cfe0ff" }, picture); });
    part("48,20 54,11 66,11 72,20 66,29 54,29", "#5a6f94");
    part("54,11 66,11 60,20", "#86a0c8");
    part("20,16 46,19 46,21 20,24", "#3f5a86");
    part("74,19 100,16 100,24 74,21", "#3f5a86");
    part("57,18 63,18 63,23 57,23", "#ffd56a");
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

  window.LoopMore = P;
})();
