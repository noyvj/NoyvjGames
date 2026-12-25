/* R4-PC-1: wildlife rescue. The animals wait above the forest; this page shows the shelter badges. */
(function () {
  "use strict";
  const grove = window.CanopyGrove;
  if (!grove) return;
  grove.register({
    id: "rescue", order: 16, icon: "🦊", title: "Wildlife rescue",
    render(body) {
      const data = grove.json("rescue_json");
      const have = data.badges.filter((b) => b.have).length;
      body.append(
        grove.el("p", { text: "Clearing a plot with wildlife sends its animal looking for a home. Tap it above the forest, then tap any mature plot. It waits as long as you like." }),
        grove.el("p", { class: "grove-count", text: "Shelter badges: " + have + " of " + data.badges.length + " · animals rehomed: " + data.rescues + " · waiting now: " + data.waiting }),
        grove.el("ul", { class: "grove-list-plain" }, ...data.badges.map((b) => grove.el("li", { text: (b.have ? "✓ " : "○ ") + b.icon + " " + b.name + (b.have ? " shelter badge" : " not yet") }))));
    },
  });
})();
