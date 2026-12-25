// R4-PS-2: the Wonders catalogue. Each open sight has a small low-poly card drawn from its name, and a short fact
// read live from the NASA Image and Video Library when you ask for it (only the sight's name is sent).
(function () {
  "use strict";
  const ft = window.SolFt;
  const el = ft.el;
  const NS = "http://www.w3.org/2000/svg";
  const HUES = { Earth: 140, Mars: 14, Moon: 220, Venus: 38, AsteroidBelt: 28, Pluto: 195, JupiterMoons: 34, SaturnMoons: 48 };
  const facts = {}; // name -> text, for this visit
  let openWorld = "";

  function seeded(text) {
    let h = 2166136261;
    for (const c of text) h = Math.imul(h ^ c.charCodeAt(0), 16777619);
    return () => {
      h = Math.imul(h ^ (h >>> 13), 1540483477) + 0x6d2b79f5;
      return ((h >>> 0) % 1000) / 1000;
    };
  }

  function picture(name, world) {
    const rnd = seeded(name);
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("viewBox", "0 0 120 70");
    svg.setAttribute("class", "ft-poly");
    svg.setAttribute("aria-hidden", "true");
    const hue = HUES[world];
    const polygon = (points, light) => {
      const node = document.createElementNS(NS, "polygon");
      node.setAttribute("points", points.map((p) => p.join(",")).join(" "));
      node.setAttribute("fill", "hsl(" + hue + " 45% " + light + "%)");
      svg.append(node);
    };
    polygon([[0, 0], [120, 0], [120, 70], [0, 70]], 14);
    const ridge = [0, 20, 40, 60, 80, 100, 120].map((x) => [x, Math.round(22 + rnd() * 30)]);
    for (let i = 0; i < ridge.length - 1; i += 1) {
      const mid = [ridge[i][0] + 10, 70];
      polygon([ridge[i], ridge[i + 1], mid], Math.round(30 + rnd() * 30));
      polygon([[ridge[i][0], 70], ridge[i], mid], Math.round(24 + rnd() * 20));
      polygon([mid, ridge[i + 1], [ridge[i + 1][0], 70]], Math.round(20 + rnd() * 24));
    }
    const sun = [20 + Math.round(rnd() * 80), 8 + Math.round(rnd() * 8)];
    polygon([[sun[0], sun[1] - 7], [sun[0] + 7, sun[1]], [sun[0], sun[1] + 7], [sun[0] - 7, sun[1]]], 72);
    return svg;
  }

  function fetchFact(name) {
    facts[name] = "Reading from NASA…";
    ft.show("wonders");
    fetch("https://images-api.nasa.gov/search?media_type=image&page_size=1&q=" + encodeURIComponent(name))
      .then((response) => (response.ok ? response.json() : Promise.reject(new Error("bad answer"))))
      .then((data) => {
        const first = data.collection.items[0].data[0];
        const words = String(first.description || first.title).replace(/<[^>]*>/g, " ").replace(/\s+/g, " ").trim();
        const short = words.split(/(?<=[.!?]) /).slice(0, 2).join(" ");
        facts[name] = (short.length > 320 ? short.slice(0, 317) + "…" : short) + " (NASA Image and Video Library: " + first.title + ")";
      })
      .catch(() => { facts[name] = "NASA could not be reached just now. The link below still works."; })
      .finally(() => { if (document.getElementById("sol-more") && !document.getElementById("sol-more").hidden) ft.show("wonders"); });
  }

  ft.register({
    id: "wonders", title: "Wonders", group: "Collections", about: "Forty named sights to open",
    render(body, data) {
      body.append(ft.para(data.found + " of " + data.total + " sights (" + data.percent + "% complete)"), ft.meter(data.found, data.total, "Sights found"));
      data.worlds.forEach((world) => {
        const found = world.sights.filter((s) => s.open).length;
        body.append(ft.button(ft.short(world.key, world.name) + " " + found + "/5", () => { openWorld = openWorld === world.key ? "" : world.key; ft.show("wonders"); },
          { key: "world-" + world.key, pressed: openWorld === world.key }));
        if (openWorld !== world.key) return;
        world.sights.forEach((sight) => {
          if (!sight.open) {
            body.append(ft.card([ft.para("Unfound sight. " + sight.how + " on " + world.name + ".", "ft-note")]));
            return;
          }
          const link = el("a", { href: "https://images.nasa.gov/search?q=" + encodeURIComponent(sight.name), target: "_blank", rel: "noopener", text: "NASA pictures" });
          body.append(ft.card([picture(sight.name, world.key), ft.heading(sight.name),
            facts[sight.name] ? ft.para(facts[sight.name]) : ft.button("Fact", () => fetchFact(sight.name), { key: "fact-" + sight.name }),
            link], "ft-done"));
        });
      });
    },
  });
})();
