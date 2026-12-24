// Phone layout only. R4-GRMO-8: the weather log as a strip of cards, one per played round, to swipe through (a swipe
// only moves the view). The two arrow buttons do the same.
(function () {
  "use strict";
  const View = window.GridView;
  const panel = document.getElementById("weather-log-panel");
  if (!View || View.isPc || !panel) return;

  const wrap = View.el("div", "m-weather m-only");
  wrap.id = "m-weather";
  wrap.hidden = true;
  const controls = View.el("div", "m-weather-controls");
  const track = View.el("div", "m-weather-track");
  track.tabIndex = 0;
  track.setAttribute("role", "region");
  track.setAttribute("aria-label", "Weather log, one card per round, newest first");

  function arrow(id, text, label, direction) {
    const button = View.el("button", "secondary", text);
    button.type = "button";
    button.id = id;
    button.setAttribute("aria-label", label);
    button.addEventListener("click", () => track.scrollBy({ left: direction * track.clientWidth * 0.8, behavior: "smooth" }));
    return button;
  }
  controls.append(arrow("m-weather-newer", "◀ Newer", "Show newer rounds", -1), arrow("m-weather-older", "Older ▶", "Show older rounds", 1));
  wrap.append(track, controls);
  panel.parentNode.insertBefore(wrap, panel);

  function weatherLine(row) {
    if (row.weather_pct === null) return "Calm: no weather swing recorded.";
    const pct = Math.round(Math.abs(row.weather_pct));
    return `${row.weather_pct >= 0 ? "☀️" : "🌧️"} Renewables ${pct}% ${row.weather_pct >= 0 ? "above" : "below"} nameplate.`;
  }

  function cardFor(row) {
    const card = View.el("article", "m-weather-card");
    card.append(
      View.el("h3", null, `Round ${row.round}`),
      View.el("p", null, weatherLine(row)),
      View.el("p", null, `Demand ${View.number(row.demand)}, supply ${View.number(row.supply)}.`),
    );
    if (row.disruption) card.appendChild(View.el("p", null, row.disruption === "damage" ? "⚡ A disruption damaged a plant." : "⚡ Brownout."));
    if (row.aging) card.appendChild(View.el("p", null, `🛠️ An old ${row.aging} plant broke down.`));
    return card;
  }

  function sync() {
    const data = View.data;
    const rows = data ? data.rounds : [];
    wrap.hidden = panel.hidden || !rows.length;
    panel.classList.toggle("m-weather-replaced", rows.length > 0);
    if (wrap.hidden) return;
    const at = track.scrollLeft;
    track.replaceChildren(...rows.slice().reverse().map(cardFor));
    track.scrollLeft = at;
  }
  new MutationObserver(sync).observe(panel, { attributes: true, attributeFilter: ["hidden"] });
  View.on(sync);
})();
