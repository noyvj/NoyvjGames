/* R4-PT: Thaw's tabs in the More to do panel. The rules are in thaw_fieldrules.py and thaw_more.py. */
(function () {
  "use strict";
  const status = document.getElementById("status");
  if (!window.MorePanel || !status) return;
  const P = window.MorePanel.create({
    stateName: "more_state", label: "More to do", title: "More to do at the station",
    mount: function (launcher) {
      const stub = document.getElementById("more-stub"); // boot.js's stand-in button
      if (stub) stub.replaceWith(launcher); else status.insertBefore(launcher, status.firstChild);
    },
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

  // Field team missions: two people, two pieces of kit. No clock, and a short team simply comes back.
  let mission = null, people = [], items = [];
  function chooser(host, legend, options, chosen, picks, prefix) {
    host.appendChild(el("h3", "", legend + " (" + chosen.length + " of " + picks + ")"));
    const row = el("div", "more-row");
    options.forEach(function (option) {
      const on = chosen.indexOf(option.id) >= 0;
      const label = option.name + (option.skills ? ": " + option.skills.join(", ") : "");
      const node = P.button("secondary", (on ? "✓ " : "") + label, function () {
        if (on) chosen.splice(chosen.indexOf(option.id), 1);
        else { if (chosen.length >= picks) chosen.shift(); chosen.push(option.id); }
        P.say("");
        P.draw();
      });
      node.setAttribute("aria-pressed", String(on));
      node.setAttribute("data-key", prefix + option.id);
      row.appendChild(node);
    });
    host.appendChild(row);
  }
  P.addTab({
    id: "missions", label: "Field missions",
    badge: function (s) { return " " + s.missions.done + "/" + s.missions.of; },
    draw: function (host, s) {
      const m = s.missions;
      if (mission === null) {
        host.appendChild(el("p", "", "Send a small team to stations and villages that need help. " + m.done + " of " + m.of + " done. No clock; retry as often as you like."));
        const list = el("ul", "more-list");
        m.list.forEach(function (one) {
          const row = el("li", "");
          row.appendChild(el("strong", "", (one.done ? "✓ " : "") + one.name));
          row.appendChild(el("span", "", one.story));
          const go = P.button("secondary", one.done ? "Go again" : "Plan this one", function () { mission = one.index; people = []; items = []; P.say(""); P.draw(); });
          go.setAttribute("data-key", "mission-" + one.index);
          row.appendChild(go);
          list.appendChild(row);
        });
        host.appendChild(list);
        return;
      }
      const one = m.list[mission];
      host.appendChild(el("h3", "", one.name));
      host.appendChild(el("p", "", one.story));
      const jobs = el("ul", "");
      one.jobs.forEach(function (job) { jobs.appendChild(el("li", "", job)); });
      host.appendChild(jobs);
      chooser(host, "Team", m.team, people, m.picks, "person-");
      chooser(host, "Kit", m.kit, items, m.picks, "kit-");
      const row = el("div", "more-row");
      const send = P.button("", "Send the team", function () {
        const result = P.act("mission_send", mission, JSON.stringify(people), JSON.stringify(items));
        if (result && result.ok) { mission = null; P.draw(); }
      });
      send.disabled = people.length !== m.picks || items.length !== m.picks;
      send.setAttribute("data-key", "mission-send");
      const back = P.button("secondary", "Back to the list", function () { mission = null; P.say(""); P.draw(); });
      back.setAttribute("data-key", "mission-back");
      row.append(send, back);
      host.appendChild(row);
    },
  });

  // Orla's log: newest first, with one line about the run on screen.
  P.addTab({
    id: "orla", label: "Orla's log",
    badge: function (s) { return " " + s.orla.entries.length + "/" + s.orla.of; },
    draw: function (host, s) {
      host.appendChild(el("p", "more-orla", "Orla: “" + s.orla.comment + "”"));
      host.appendChild(el("p", "", "Entries open as your runs reach further rounds, and stay open."));
      const list = el("ul", "more-list");
      s.orla.entries.slice().reverse().forEach(function (entry) {
        const row = el("li", "");
        row.appendChild(el("strong", "", "Round " + entry.round));
        row.appendChild(el("span", "more-orla", entry.text));
        list.appendChild(row);
      });
      host.appendChild(list);
    },
  });

  // Ice Core Archive: the snapshot sentence always, and on request the study's own note read live from NOAA.
  const NOAA = "https://www.ncei.noaa.gov/access/paleo-search/study/search.json?NOAAStudyId=";
  const live = {}; // study id -> the words shown under the core
  function shorten(text) {
    const clean = String(text).replace(/\s+/g, " ").trim();
    return clean.length > 240 ? clean.slice(0, 237).replace(/ [^ ]*$/, "") + "…" : clean;
  }
  function readLive(core) {
    live[core.study] = "Reading from NOAA…";
    P.draw();
    fetch(NOAA + encodeURIComponent(core.study))
      .then(function (response) { if (!response.ok) throw new Error("no answer"); return response.json(); })
      .then(function (data) {
        const study = data.study && data.study[0];
        if (!study) throw new Error("no study");
        const note = study.studyNotes || (study.publication && study.publication[0] && study.publication[0].title) || study.studyName;
        live[core.study] = "Read live from NOAA just now: “" + shorten(note) + "”";
      })
      .catch(function () {
        live[core.study] = "NOAA could not be reached. From the saved list: " + (core.cite || "see the study page.");
      })
      .then(function () { P.draw(); });
  }
  P.addTab({
    id: "ice", label: "Ice cores",
    badge: function (s) { return " " + s.ice.open + "/" + s.ice.of; },
    draw: function (host, s) {
      const ice = s.ice;
      const percent = ice.of ? Math.round(100 * ice.open / ice.of) : 0;
      host.appendChild(el("p", "", "Cores found: " + ice.open + " of " + ice.of + " (" + percent + "%). Each further round a run reaches opens one."));
      const list = el("ul", "more-list");
      ice.cores.filter(function (c) { return c.open; }).forEach(function (core) {
        const row = el("li", "");
        row.appendChild(el("strong", "", core.number + ". " + core.name + " (" + core.place + ")"));
        row.appendChild(el("span", "", core.fact));
        if (live[core.study]) row.appendChild(el("span", "", live[core.study]));
        const actions = el("div", "more-row");
        const read = P.button("secondary", "Read from NOAA", function () { readLive(core); });
        read.setAttribute("data-key", "core-" + core.study);
        const link = el("a", "more-link", "Study page");
        link.href = core.url;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        actions.append(read, link);
        row.appendChild(actions);
        list.appendChild(row);
      });
      host.appendChild(list);
      const next = ice.cores.find(function (c) { return !c.open; });
      if (next) host.appendChild(el("p", "", "Next core: reach round " + next.round + " in any region."));
      host.appendChild(el("p", "more-source", ice.source));
    },
  });

  // Long winter watch: the line log scrolls by itself while this tab is open; Pause and Next line are always there.
  const EVERY = 5000;
  let running = false, paused = false, lines = [], ticking = 0;
  function oneLine() {
    const raw = P.call("winter_step");
    if (!raw) return;
    const step = JSON.parse(raw);
    lines.push(step.line);
    if (lines.length > 8) lines.shift();
    if (step.done) paused = true;
    const log = document.querySelector(".more-log");
    if (log) fill(log);
  }
  function fill(log) {
    log.textContent = "";
    lines.forEach(function (line) { log.appendChild(el("p", "", line)); });
  }
  function halt() { window.clearInterval(ticking); ticking = 0; }
  P.addTab({
    id: "winter", label: "Long winter",
    draw: function (host, s) {
      host.appendChild(el("p", "", "Leave the station running a copy of your plan, for a second screen. It changes nothing in your game. Rounds watched: " + s.winter.watched + "."));
      if (!running) {
        const start = P.button("", "Start watching", function () {
          const result = P.act("winter_start");
          if (result && result.ok) { running = true; paused = false; lines = [result.text]; P.say(""); P.draw(); }
        });
        start.setAttribute("data-key", "winter-start");
        host.appendChild(start);
        return;
      }
      const log = el("div", "more-log more-orla");
      log.setAttribute("role", "log");
      fill(log);
      const row = el("div", "more-row");
      const pause = P.button("secondary", paused ? "Carry on" : "Pause", function () { paused = !paused; P.draw(); });
      pause.setAttribute("data-key", "winter-pause");
      const next = P.button("secondary", "Next line", oneLine);
      next.setAttribute("data-key", "winter-next");
      const stop = P.button("", "End watch", function () { running = false; halt(); P.act("winter_stop"); P.draw(); });
      stop.setAttribute("data-key", "winter-stop");
      row.append(pause, next, stop);
      host.append(log, row);
      if (!ticking) {
        ticking = window.setInterval(function () {
          if (!running || !P.isOpen() || !document.querySelector(".more-log")) { halt(); return; }
          if (!paused && !document.hidden) oneLine();
        }, EVERY);
      }
    },
  });

  window.ThawMore = P;
})();
