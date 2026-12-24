// R4-GRMO-6: the home card of the installed app (phone). While playing, a small note of where the grid stands is kept
// in this browser; the next time the installed app opens, it is shown at once, before the game has loaded.
(function () {
  "use strict";
  const View = window.GridView;
  if (!View || View.isPc) return;
  const KEY = "grid-home-card";

  function trend(values) {
    if (values.length < 2) return "no trend yet";
    const last = values[values.length - 1] - values[values.length - 2];
    const before = values.length > 2 ? values[values.length - 2] - values[values.length - 3] : null;
    const added = `+${View.number(Math.max(0, last))} last round`;
    if (last <= 0) return "flat: nothing added last round";
    if (before === null || Math.abs(last - before) < 1) return `rising steadily (${added})`;
    return last > before ? `rising faster (${added})` : `rising more slowly (${added})`;
  }

  function nextBuild(data) {
    const plant = data.plants.find((item) => item.type === data.suggestion.plant);
    if (plant) return `${plant.label}, ${View.number(plant.cost)} funds`;
    return data.capacity >= data.demand + data.growth ? "nothing needed, demand is covered" : "save up first";
  }

  View.on((data) => {
    // A fresh, untouched grid never overwrites the note of a real one.
    if (data.round === 1 && !data.plants.some((plant) => plant.count)) return;
    const note = { round: data.round, funds: data.funds, emissions: data.emissions, trend: trend(data.history.emissions), next: nextBuild(data) };
    try { localStorage.setItem(KEY, JSON.stringify(note)); } catch (error) { /* this visit only */ }
  });

  const installed = window.matchMedia("(display-mode: standalone)").matches || window.navigator.standalone === true
    || new URLSearchParams(location.search).has("homecard");
  if (!installed || !window.matchMedia("(max-width: 640px)").matches) return;
  let note = null;
  try {
    if (sessionStorage.getItem(KEY)) return; // once per visit
    note = JSON.parse(localStorage.getItem(KEY));
  } catch (error) { note = null; }
  if (!note || typeof note.round !== "number") return;

  const card = View.el("div", "m-home m-only");
  card.id = "m-home";
  card.setAttribute("role", "dialog");
  card.setAttribute("aria-modal", "true");
  card.setAttribute("aria-labelledby", "m-home-title");
  const inner = View.el("div", "m-home-card");
  const title = View.el("h2", null, "Your grid");
  title.id = "m-home-title";
  const open = View.el("button", "primary", "Open the game");
  open.type = "button";
  open.id = "m-home-open";
  inner.append(
    title,
    View.el("p", "m-home-round", `Round ${View.number(note.round)} · ${View.number(note.funds)} funds`),
    View.el("p", null, `Emissions ${View.number(note.emissions)}: ${note.trend}.`),
    View.el("p", null, `Next best build: ${note.next}.`),
    View.el("p", "m-home-small", "As you last left it."),
    open,
  );
  card.appendChild(inner);
  document.body.appendChild(card);

  function shut() {
    card.remove();
    try { sessionStorage.setItem(KEY, "seen"); } catch (error) { /* shown again next load */ }
  }
  open.addEventListener("click", shut);
  card.addEventListener("keydown", (event) => {
    if (event.key === "Escape") shut();
    if (event.key === "Tab") { event.preventDefault(); open.focus(); }
  });
  open.focus({ preventScroll: true });
})();
