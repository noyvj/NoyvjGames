/* R4-PH: Herd's tabs in the More to do panel. The rules are in herd_nature.py and herd_more.py. */
(function () {
  "use strict";
  const gauge = document.getElementById("gauge-section");
  if (!window.MorePanel || !gauge) return;
  const P = window.MorePanel.create({
    stateName: "more_state", label: "More to do", title: "More to do on the farm",
    mount: function (launcher) { gauge.insertBefore(launcher, gauge.firstChild); },
    watch: ["round-display", "herd-display", "funds-display", "coupling-display"],
  });
  const el = P.el, svg = P.svg;

  // Low-poly animals: a body colour and a few polygons each.
  const ANIMAL_ART = {
    hare: [["#b8956c", "14,36 20,24 32,22 38,32 34,40 18,40"], ["#d0b088", "30,24 40,18 42,28 34,30"], ["#b8956c", "34,20 33,6 37,8 39,18"], ["#d0b088", "38,19 41,7 44,10 42,20"]],
    bees: [["#f0c040", "14,24 22,16 32,20 30,32 18,34"], ["#2a2620", "20,18 24,17 22,33 18,32"], ["#d8e8f8", "24,16 36,8 38,18"], ["#2a2620", "30,20 38,24 30,30"]],
    frog: [["#5aa850", "10,34 18,24 30,24 38,34 32,42 16,42"], ["#7cc86a", "14,24 18,16 22,24"], ["#7cc86a", "26,24 30,16 34,24"], ["#2a2620", "17,20 19,20 19,22 17,22"], ["#2a2620", "29,20 31,20 31,22 29,22"]],
    sparrows: [["#8a6a4a", "8,28 20,18 32,22 34,32 20,38"], ["#c8a888", "20,28 32,26 26,36"], ["#e0a040", "32,20 40,22 32,26"], ["#5a4030", "8,28 2,20 16,24"]],
    hedgehog: [["#6a4a34", "8,38 12,24 18,28 20,18 26,26 32,18 34,28 40,26 38,38"], ["#c8a080", "34,30 46,36 36,40"]],
    badger: [["#3a3c42", "8,38 12,24 32,22 40,30 36,42 12,42"], ["#e8e8e4", "32,22 46,32 40,34"], ["#e8e8e4", "26,23 40,34 34,36"]],
    owl: [["#8a6a44", "14,14 24,18 34,14 36,34 24,44 12,34"], ["#f0d890", "16,20 22,20 23,26 17,27"], ["#f0d890", "26,20 32,20 31,27 25,26"], ["#e0a040", "22,27 26,27 24,32"]],
    swallows: [["#38507a", "4,18 24,22 44,14 28,30 30,40 24,32 16,38 18,28"], ["#d86a4a", "22,24 28,24 25,29"]],
    heron: [["#9aa8bc", "14,26 30,20 34,28 20,34"], ["#c8d4e4", "28,21 34,8 36,10 32,24"], ["#e0a040", "34,8 46,12 36,13"], ["#6a7488", "20,33 22,33 18,46 16,46"], ["#6a7488", "26,31 28,31 28,46 26,46"]],
    fox: [["#d8743a", "10,36 18,24 32,24 36,36"], ["#e89050", "28,26 32,10 36,20 42,12 42,28 34,32"], ["#f0e8e0", "34,28 42,28 38,34"], ["#d8743a", "10,36 2,22 14,28"], ["#5a3420", "14,36 18,36 16,44"], ["#5a3420", "30,36 34,36 32,44"]],
    bat: [["#6a5a88", "4,16 16,22 22,18 24,22 26,18 32,22 44,16 36,32 30,28 24,36 18,28 12,32"], ["#f0d890", "22,24 23,24 23,25 22,25"], ["#f0d890", "26,24 27,24 27,25 26,25"]],
    dragonfly: [["#40b8c8", "22,10 26,10 25,44 23,44"], ["#c8ecf4", "23,18 4,12 8,22"], ["#c8ecf4", "25,18 44,12 40,22"], ["#a8d8e8", "23,24 6,30 14,32"], ["#a8d8e8", "25,24 42,30 34,32"]],
  };
  function animalArt(id, seen) {
    const picture = svg("svg", { viewBox: "0 0 48 48", "aria-hidden": "true", "class": "more-art" });
    (ANIMAL_ART[id] || []).forEach(function (part) {
      svg("polygon", { points: part[1], fill: seen ? part[0] : "#343d4f" }, picture);
    });
    return picture;
  }

  P.addTab({
    id: "notebook", label: "Field notebook",
    badge: function (s) { return " " + s.notebook.percent + "%"; },
    draw: function (host, s) {
      const n = s.notebook;
      host.appendChild(el("p", "", n.seen + " of " + n.of + " animals have come back (" + n.percent + "%). A gentler farm brings more of them, and they stay ticked."));
      const grid = el("ul", "more-grid");
      n.animals.forEach(function (a) {
        const item = el("li", a.seen ? "" : "more-empty");
        item.appendChild(animalArt(a.id, a.seen));
        item.appendChild(el("strong", "", a.seen ? "✓ " + a.name : "Not seen yet"));
        item.appendChild(el("span", "", a.seen ? a.name + " is back." : a.need));
        grid.appendChild(item);
      });
      host.appendChild(grid);
    },
  });

  const arrival = el("p", "more-arrival");
  arrival.setAttribute("role", "status");
  P.strip.appendChild(arrival);
  P.onState(function (s) {
    const fresh = (window.herdMoreArrived || []).splice(0).concat(s.notebook.new); // boot.js noted the first ones
    if (!fresh.length) return;
    const names = s.notebook.animals.filter(function (a) { return fresh.indexOf(a.id) >= 0; })
      .map(function (a) { return a.name.toLowerCase(); });
    arrival.textContent = "New in your field notebook: " + names.join(", ") + ".";
  });
  // Extension officer: five points of effort across three computer-run farms.
  const LEVER_NAMES = { feed: "Feed advice", caps: "Herd size plan", capture: "Manure cover" };
  let plan = [{}, {}, {}], planVisit = null;
  P.addTab({
    id: "officer", label: "Farm visits",
    draw: function (host, s) {
      const o = s.officer;
      if (planVisit !== o.visit) { planVisit = o.visit; plan = [{}, {}, {}]; }
      const spent = plan.reduce(function (sum, p) { return sum + (p.feed || 0) + (p.caps || 0) + (p.capture || 0); }, 0);
      host.appendChild(el("p", "", "Visit " + o.visit + ". Farms helped: " + o.helped + (o.best_stars ? ", best " + "★".repeat(o.best_stars) : "") + "."));
      host.appendChild(el("p", "", "You advise; they farm. Share " + o.effort + " points of effort (" + (o.effort - spent) + " left). More effort on the same lever helps less each time."));
      const list = el("ul", "more-list");
      o.farms.forEach(function (farm, i) {
        const row = el("li", "");
        row.appendChild(el("strong", "", farm.name + " farm"));
        row.appendChild(el("span", "", farm.clue));
        Object.keys(LEVER_NAMES).forEach(function (lever) {
          const line = el("div", "more-row");
          const count = plan[i][lever] || 0;
          const less = P.button("secondary", "−", function () { plan[i][lever] = count - 1; P.draw(); });
          less.disabled = !count;
          less.setAttribute("aria-label", "Less " + LEVER_NAMES[lever] + " for " + farm.name);
          less.setAttribute("data-key", "less-" + i + lever);
          const more = P.button("secondary", "+", function () { plan[i][lever] = count + 1; P.draw(); });
          more.disabled = spent >= o.effort;
          more.setAttribute("aria-label", "More " + LEVER_NAMES[lever] + " for " + farm.name);
          more.setAttribute("data-key", "more-" + i + lever);
          line.append(less, el("span", "", LEVER_NAMES[lever] + ": " + count), more);
          row.appendChild(line);
        });
        list.appendChild(row);
      });
      host.appendChild(list);
      const send = P.button("", "Send advice", function () { P.act("officer_send", JSON.stringify(plan)); });
      send.disabled = spent !== o.effort;
      send.setAttribute("data-key", "officer-send");
      host.appendChild(send);
    },
  });

  // Night pasture: a dark field, the herd grazing and the methane as a faint green haze. Only gentle things to do.
  let spot = 0;
  function nightScene(night) {
    const picture = svg("svg", { viewBox: "0 0 320 180", role: "img", "class": "more-scene" });
    picture.setAttribute("aria-label", "Night over the pasture: " + night.herd + " cattle grazing, "
      + (night.haze < 0.1 ? "clear air." : night.haze < 0.5 ? "a faint green haze." : "a heavy green haze."));
    svg("rect", { width: 320, height: 180, fill: "#060a16" }, picture);
    for (let i = 0; i < 36; i += 1) {
      svg("circle", { cx: (i * 71 + 13) % 320, cy: (i * 37 + 7) % 82, r: i % 5 ? 0.8 : 1.4, fill: "#d8e4ff" }, picture);
    }
    svg("polygon", { points: "262,18 272,22 275,32 267,40 256,36 253,25", fill: "#e8ecf6" }, picture);
    svg("polygon", { points: "0,110 60,82 130,104 210,78 320,102 320,180 0,180", fill: "#0f1b24" }, picture);
    svg("polygon", { points: "0,132 90,114 200,128 320,116 320,180 0,180", fill: "#142a22" }, picture);
    for (let i = 0; i < Math.min(night.herd, 12); i += 1) {
      const x = 14 + ((i * 67 + spot * 29) % 270), y = 122 + (i % 4) * 13;
      const cow = svg("g", { "class": "more-cow more-cow--" + (i % 3), transform: "translate(" + x + " " + y + ")" }, picture);
      const part = svg("g", {}, cow);
      svg("polygon", { points: "0,4 4,0 22,0 25,6 22,12 3,12", fill: "#c9cfdc" }, part);
      svg("polygon", { points: "6,2 12,1 14,7 8,9", fill: "#2a3040" }, part);
      svg("polygon", { points: "22,3 30,8 30,14 24,13", fill: "#aab2c4" }, part);
      [5, 9, 17, 21].forEach(function (leg) { svg("rect", { x: leg, y: 11, width: 2, height: 6, fill: "#8a92a6" }, part); });
    }
    if (night.haze > 0.02) {
      [[0, 108, 150], [90, 96, 190], [180, 114, 150]].forEach(function (cloud) {
        svg("ellipse", { cx: cloud[0] + 60, cy: cloud[1] + 18, rx: cloud[2] / 2, ry: 18, fill: "#6fe08a",
          opacity: (0.06 + night.haze * 0.22).toFixed(2), "class": "more-haze" }, picture);
      });
    }
    return picture;
  }
  P.addTab({
    id: "night", label: "Night pasture",
    enter: function () { P.call("night_visit"); },
    draw: function (host, s) {
      const n = s.night;
      host.appendChild(nightScene(n));
      host.appendChild(el("p", "", "Quiet visits: " + n.visits + " · Cows counted: " + n.counted));
      const row = el("div", "more-row");
      const count = P.button("secondary", "Count the cows", function () { P.act("night_count"); });
      count.setAttribute("data-key", "night-count");
      const walk = P.button("secondary", "Walk along", function () { spot += 1; P.say("A few steps along the fence."); P.draw(); });
      walk.setAttribute("data-key", "night-walk");
      row.append(count, walk);
      host.appendChild(row);
    },
  });

  // Barn robots: low-poly helpers bought with parts, drawn at work. Each is one group so it can move as a whole.
  const ROBOT_ART = {
    milker: [["#8a98ac", "6,14 26,10 30,28 8,32"], ["#c8d4e4", "26,14 36,20 30,28"], ["#40b8c8", "12,17 20,16 21,22 13,23"], ["#3a4354", "10,32 16,32 15,40 9,40"], ["#3a4354", "24,30 30,29 31,40 25,40"]],
    pusher: [["#c89a40", "8,22 30,18 36,34 6,36"], ["#e0b860", "12,14 24,12 28,20 10,22"], ["#8a6a2a", "36,26 46,30 46,38 36,34"], ["#2a3040", "8,36 16,36 14,42 10,42"], ["#2a3040", "26,35 34,35 32,42 28,42"]],
    sniffer: [["#7cc86a", "18,18 30,18 34,28 24,34 14,28"], ["#c8d4e4", "4,12 18,16 16,20 4,16"], ["#c8d4e4", "44,12 30,16 32,20 44,16"], ["#ffd56a", "22,23 26,23 26,27 22,27"]],
    scraper: [["#6a7488", "10,20 34,20 32,32 12,32"], ["#aab4c8", "4,32 44,32 40,40 8,40"], ["#e07a4a", "18,12 26,12 28,20 16,20"]],
    lamp: [["#5a6478", "14,30 32,30 36,38 10,38"], ["#8a98ac", "22,14 26,14 26,30 22,30"], ["#ffe2a0", "18,6 30,6 34,14 14,14"], ["#2a3040", "10,38 18,38 16,44 12,44"], ["#2a3040", "28,38 36,38 34,44 30,44"]],
  };
  function robot(id, parent, x, y, owned) {
    const outer = svg("g", { transform: "translate(" + x + " " + y + ")" }, parent);
    const inner = svg("g", { "class": owned ? "more-robot more-robot--" + id : "" }, outer);
    ROBOT_ART[id].forEach(function (part) { svg("polygon", { points: part[1], fill: owned ? part[0] : "#343d4f" }, inner); });
  }
  function barnScene(barn) {
    const owned = barn.robots.filter(function (r) { return r.owned; });
    const picture = svg("svg", { viewBox: "0 0 320 110", role: "img", "class": "more-scene" });
    picture.setAttribute("aria-label", owned.length ? "In the barn: " + owned.map(function (r) { return r.name; }).join(", ") + " at work." : "An empty barn, waiting for its first robot.");
    svg("rect", { width: 320, height: 110, fill: "#1a1410" }, picture);
    svg("polygon", { points: "0,30 160,4 320,30 320,40 160,16 0,40", fill: "#5a3a24" }, picture);
    svg("polygon", { points: "0,84 320,84 320,110 0,110", fill: "#2c2a28" }, picture);
    owned.forEach(function (r, i) { robot(r.id, picture, 10 + i * 62, r.id === "sniffer" ? 30 : 46, true); });
    return picture;
  }
  P.addTab({
    id: "barn", label: "Barn robots",
    badge: function (s) { return " " + s.barn.owned + "/" + s.barn.of; },
    draw: function (host, s) {
      const b = s.barn;
      host.appendChild(barnScene(b));
      host.appendChild(el("p", "", "Parts: " + b.parts + ". One arrives with every round you play. Robots change no number on the farm; they are yours to collect."));
      const grid = el("ul", "more-grid");
      b.robots.forEach(function (r) {
        const item = el("li", r.owned ? "" : "more-empty");
        const art = svg("svg", { viewBox: "0 0 48 48", "aria-hidden": "true", "class": "more-art" });
        robot(r.id, art, 0, 0, r.owned);
        item.appendChild(art);
        item.appendChild(el("strong", "", r.name));
        item.appendChild(el("span", "", r.what));
        if (r.owned) item.appendChild(el("span", "", "✓ Rounds worked: " + r.rounds));
        else {
          const build = P.button("secondary", "Build (" + r.cost + " parts)", function () { P.act("build_robot", r.id); });
          build.disabled = !r.affordable;
          build.setAttribute("data-key", "build-" + r.id);
          item.appendChild(build);
        }
        grid.appendChild(item);
      });
      host.appendChild(grid);
    },
  });

  // The robots you own also trundle about on the pasture picture.
  const pasture = document.getElementById("pasture-visual");
  let shown = "";
  P.onState(function (s) {
    const owned = s.barn.robots.filter(function (r) { return r.owned; });
    const key = owned.map(function (r) { return r.id; }).join();
    if (!pasture || key === shown) return;
    shown = key;
    let layer = document.getElementById("more-pasture-robots");
    if (layer) layer.remove();
    if (!owned.length) return;
    layer = svg("svg", { viewBox: "0 0 320 50", "aria-hidden": "true", id: "more-pasture-robots", "class": "more-pasture-robots" }, pasture);
    owned.forEach(function (r, i) { robot(r.id, layer, 6 + i * 48, 2, true); });
  });

  window.HerdMore = P;
})();
