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

  window.LoopMore = P;
})();
