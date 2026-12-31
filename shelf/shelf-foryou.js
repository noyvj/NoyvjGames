/*
 * Movie shelf, "For you": films suggested from what has been seen and the stars given (worked out on the
 * backend, app/shelf_suggest.py), each with its reason. The country is shared with the feed; "only
 * streaming on" starts as the feed filter's service, if it has one. A button takes its film off the list at
 * once; the save follows.
 */
(function () {
  "use strict";
  const Shelf = window.Shelf;
  const { el, $, button } = Shelf;
  const PROVIDER_KEY = "shelf-fy-provider";

  let data = null, shownFor = "", run = 0, providersFor = "";
  const sending = new Set();          // taken off the list, save still on its way

  function provider() {
    const chosen = Shelf.lsGet(PROVIDER_KEY);
    if (chosen !== null) return chosen;
    try {
      const filter = JSON.parse(Shelf.lsGet("shelf-filter") || "null");
      return (filter && filter.filters && filter.filters.provider) || "";
    } catch (e) { return ""; }
  }

  function setOptions(names) {
    const wanted = provider();
    if (wanted && !names.includes(wanted)) names = [wanted, ...names];
    $("fy-provider").replaceChildren(el("option", { value: "" }, "anywhere"), ...names.map((n) => el("option", { value: n }, n)));
    $("fy-provider").value = wanted;
  }

  async function fillProviders() {
    const region = Shelf.region();
    if (providersFor === region) { $("fy-provider").value = provider(); return; }
    setOptions([]);
    try {
      const { results } = await Shelf.api("/lookup/providers", { params: { region } });
      providersFor = region;
      setOptions(results.slice(0, 60).map((p) => p.name));
    } catch (e) { /* "anywhere" still works */ }
  }

  async function press(action, movie) {
    sending.add(movie.tmdb_id);
    draw();
    await Shelf.act(action, movie);          // says so itself if it fails, and the film comes back
    sending.delete(movie.tmdb_id);
    if (data) draw();
  }

  function tile(movie) {
    return el("li", { class: "tile", "data-tmdb": movie.tmdb_id },
      el("button", { type: "button", class: "tile-poster", "aria-label": "Details of " + movie.title, onclick: () => Shelf.openMovie(movie, null, true) },
        Shelf.poster(movie, "w185")),
      el("div", { class: "tile-text" },
        el("h3", {}, movie.title),
        el("p", { class: "muted" }, [Shelf.yearText(movie), (movie.genres || []).join(", ")].filter(Boolean).join(" · ")),
        el("ul", { class: "why" }, movie.why.map((line) => el("li", {}, line))),
        el("div", { class: "row" },
          button("Want", () => press("want", movie), { class: "primary" }),
          button("Seen it", () => press("seen", movie)),
          button("Hide", () => press("hide", movie)))));
  }

  function draw() {
    const list = data.suggestions.filter((m) => !sending.has(m.tmdb_id));
    $("fy-list").replaceChildren(...list.map(tile));
    const notes = [data.note, data.notice];
    if (!list.length && !data.note) notes.push("Nothing more to suggest right now. Press Refresh, try \"anywhere\", or mark more films seen.");
    $("fy-note").textContent = notes.filter(Boolean).join(" ");
  }

  const key = () => Shelf.region() + "|" + provider();

  async function load() {
    const mine = ++run;
    const asked = key();
    Shelf.tasteStale = false;
    $("fy-note").textContent = "Working out what you might like…";
    try {
      const out = await Shelf.api("/suggestions", { params: { region: Shelf.region(), provider: provider() } });
      if (mine !== run) return;
      data = out;
      shownFor = asked;
      draw();
    } catch (e) {
      if (mine !== run) return;
      data = null;
      $("fy-list").replaceChildren();
      $("fy-note").textContent = e.message;
      return;
    }
    // Series lists still to be fetched add "next in the series" picks: show those when they arrive.
    const fetched = await Shelf.refreshSets();
    if (fetched && mine === run && Shelf.current === "foryou") load();
  }

  async function show() {
    $("fy-region").value = Shelf.region();
    if (Shelf.keySet === false) { $("fy-note").textContent = "Suggestions need the TMDB key."; return; }
    await fillProviders();
    if (!data || Shelf.tasteStale || shownFor !== key()) load();
  }

  function wire() {
    $("fy-region").addEventListener("change", () => { Shelf.setRegion($("fy-region").value); data = null; show(); });
    $("fy-provider").addEventListener("change", () => { Shelf.lsSet(PROVIDER_KEY, $("fy-provider").value); load(); });
    $("fy-again").addEventListener("click", () => { if (Shelf.keySet !== false) load(); });
  }

  /* A film put on a list from anywhere (its card included) leaves the suggestions. */
  Shelf.listeners.push((item) => {
    Shelf.tasteStale = true;
    if (!data || !item || !item.status) return;
    data.suggestions = data.suggestions.filter((m) => m.tmdb_id !== item.tmdb_id);
    if (Shelf.current === "foryou") draw();
  });

  Shelf.views.foryou = { show };
  document.addEventListener("DOMContentLoaded", wire);
})();
