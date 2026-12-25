/* R4-CA-1 and CA-2: the river and road maps, level sets of their own. Python holds the rules; this draws the list. */
(function () {
  "use strict";
  const grove = window.CanopyGrove;
  if (!grove) return;
  let asked = null; // the map whose Start button has been pressed once

  grove.register({
    id: "land", order: 15, icon: "🌊", title: "River and road maps",
    render(body) {
      const data = grove.json("land_maps_json");
      body.append(grove.el("p", { text: "Maps of their own, with their own rules. Your ordinary forest and the levels grow as before. Nothing is timed; a best is just the fewest seconds you have needed." }));
      data.sets.forEach((set) => {
        body.append(grove.el("h3", { text: set.title }),
          grove.el("p", { text: set.blurb }),
          grove.el("p", { class: "grove-count", text: set.done + " of " + set.maps.length + " complete" }));
        set.maps.forEach((map) => {
          const sure = asked === map.id;
          const note = map.goal + " · " + map.size + (map.best === null ? "" : " · ✓ best " + map.best + " ticks") + (map.active ? " · you are on this map" : "");
          body.append(grove.el("div", { class: "nursery-row" },
            grove.el("p", {}, grove.el("strong", { text: map.title }), grove.el("span", { text: " · " + note })),
            grove.button(sure ? "Yes, start " + map.title + " (replaces this forest)" : "Start " + map.title, () => {
              if (!sure) { asked = map.id; grove.refresh(); return; }
              asked = null;
              grove.call("start_land_map", map.id);
              grove.refresh();
            }, { id: "land-start-" + map.id })));
        });
      });
    },
  });
})();
