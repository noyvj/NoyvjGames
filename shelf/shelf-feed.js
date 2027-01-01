/*
 * Movie shelf, the Discover view: a feed of movies for the chosen filter, one card at a time.
 * Right = seen (stars offered afterwards, never required), left = want to watch, up = hide, plus "Not sure"
 * and Undo. Every swipe also has a button and a key. Nothing waits for the server: the card, the stars and
 * Undo respond at once, each save is sent straight away, and only saves of the same movie queue behind each other.
 */
(function () {
  "use strict";
  const Shelf = window.Shelf;
  const { el, $, button } = Shelf;
  const FILTER_KEY = "shelf-filter";
  const SWIPE_X = 80, SWIPE_UP = 90, KEEP_AHEAD = 10, PRELOAD = 3;

  let region = Shelf.lsGet("shelf-region") === "AU" ? "AU" : "US";
  let active = readActive();          // {id, name, filters}
  let presets = [], saved = [];
  let queue = [], nextPage = 1, run = 0, loading = null, note = "", failed = "";
  const handled = new Set();          // swiped in this sitting, so a later page cannot bring one back
  const undoStack = [];
  const chains = new Map();           // tmdb id -> the last request sent for that movie
  let swipes = 0;
  let started = false;
  const picked = { people: null, companies: null };

  function readActive() {
    try {
      const v = JSON.parse(Shelf.lsGet(FILTER_KEY) || "null");
      if (v && v.filters) return v;
    } catch (e) { /* fall through */ }
    return { id: "popular", name: "Popular", filters: {} };
  }

  // ------------------------------------------------------------------------------------ loading

  function params() {
    const f = active.filters;
    return {
      region, page: nextPage, genres: (f.genres || []).join(","), year_from: f.year_from, year_to: f.year_to,
      person: f.person && f.person.id, company: f.company && f.company.id, provider: f.provider, sort: f.sort,
    };
  }

  /* "For you" is a filter like the others: the cards come from the suggestions, each saying why. */
  const FOR_YOU = { id: "foryou", name: "For you", filters: {} };
  const PROVIDER_KEY = "shelf-fy-provider";
  const forYou = () => active.id === "foryou";
  let providersListed = "";

  async function fillOnly() {
    $("fy-only").hidden = !forYou();
    $("fy-only").parentElement.classList.toggle("tight", forYou());     // two dropdowns: drop their captions
    if (!forYou() || !Shelf.keySet || providersListed === region) return;
    const wanted = Shelf.lsGet(PROVIDER_KEY) || "";
    const show = (names) => {
      $("fy-provider").replaceChildren(el("option", { value: "" }, "any service"),
        ...(wanted && !names.includes(wanted) ? [wanted, ...names] : names).map((n) => el("option", { value: n }, n)));
      $("fy-provider").value = wanted;
    };
    show([]);
    try {
      const { results } = await Shelf.api("/lookup/providers", { params: { region } });
      providersListed = region;
      show(results.slice(0, 60).map((p) => p.name));
    } catch (e) { /* "anywhere" still works */ }
  }

  /* Suggestions are one list, worked out again when the cards run low: nothing new means the end. */
  async function fetchCards() {
    if (!forYou()) {
      const data = await Shelf.api("/feed", { params: params() });
      return { movies: data.movies, next: data.next_page, note: data.notice || "" };
    }
    const data = await Shelf.api("/suggestions", { params: { region, provider: Shelf.lsGet(PROVIDER_KEY) || "" } });
    return { movies: data.suggestions, next: 1, note: [data.note, data.notice].filter(Boolean).join(" ") };
  }

  function loadMore() {
    if (loading || !nextPage || !Shelf.keySet) return loading || Promise.resolve();
    const mine = run;
    loading = fetchCards().then((data) => {
      if (mine !== run) return;
      const have = new Set(queue.map((m) => m.tmdb_id));
      const fresh = data.movies.filter((m) => !have.has(m.tmdb_id) && !handled.has(m.tmdb_id));
      queue.push(...fresh);
      nextPage = forYou() && !fresh.length ? null : data.next;
      note = data.note;
      failed = "";
    }).catch((e) => {
      if (mine !== run) return;
      failed = e.message;
    }).finally(() => {
      if (mine !== run) return;
      loading = null;
      render();
      if (!failed && queue.length < 1 && nextPage) loadMore();
    });
    return loading;
  }

  function reload() {
    run += 1;
    queue = []; nextPage = 1; loading = null; note = ""; failed = "";
    handled.clear();
    render();
    fillOnly();
    loadMore();
    if (forYou()) addSeriesPicks();
  }

  /* Series lists still to be fetched add "next in the series" suggestions: take those in when they arrive. */
  async function addSeriesPicks() {
    const mine = run;
    await loading;
    const fetched = await Shelf.refreshSets();
    if (!fetched || mine !== run) return;
    await loading;
    queue = queue.slice(0, 1);
    forget();
    nextPage = 1;
    loadMore();
  }

  // ------------------------------------------------------------------------------------ the card

  function render() {
    const deck = $("deck");
    const movie = queue[0];
    for (const b of document.querySelectorAll("#swipe-buttons [data-action]")) b.disabled = !movie;
    $("undo-btn").disabled = !undoStack.length;
    $("feed-note").textContent = note;
    if (!movie) {
      let text = "No more movies for this filter. Try another one.";
      if (Shelf.keySet === false) text = "The feed needs the TMDB key.";
      else if (failed) text = failed;
      else if (loading || nextPage) text = "Finding movies…";
      else if (forYou()) text = "Nothing more to suggest right now. Mark more films seen, or try another filter.";
      deck.replaceChildren(el("div", { class: "card empty" }, el("p", {}, text),
        failed ? button("Try again", () => { failed = ""; loadMore(); render(); }) : null,
        !failed && !loading && nextPage && Shelf.keySet ? button("Look further", () => { loadMore(); render(); }) : null));
      return;
    }
    if (deck.dataset.id === String(movie.tmdb_id) && deck.querySelector(".card[data-id]")) return;
    deck.dataset.id = String(movie.tmdb_id);
    const card = el("article", { class: "card", "data-id": movie.tmdb_id },
      el("div", { class: "card-poster" }, Shelf.poster(movie, "w500", { loading: "eager" }),
        button("Details", () => details(movie), { class: "card-details" })),
      el("div", { class: "card-text" },
        el("h3", {}, movie.title),
        el("p", { class: "muted" }, [Shelf.yearText(movie), (movie.genres || []).join(", ")].filter(Boolean).join(" · ")),
        movie.why ? el("ul", { class: "why" }, movie.why.slice(0, 1).map((line) => el("li", {}, line)))
          : el("p", { class: "overview" }, movie.overview || "")),
      el("span", { class: "hint hint-seen", "aria-hidden": "true" }, "Seen"),
      el("span", { class: "hint hint-want", "aria-hidden": "true" }, "Want"),
      el("span", { class: "hint hint-hide", "aria-hidden": "true" }, "Hide"));
    drag(card);
    deck.replaceChildren(card);
    for (const next of queue.slice(1, 1 + PRELOAD)) {
      const src = Shelf.posterUrl(next.poster_path, "w500");
      if (src) new Image().src = src;
    }
  }

  const details = (movie) => Shelf.openMovie(movie, null, true, swipe);

  function drag(card) {
    let start = null, dx = 0, dy = 0;
    const which = () => (-dy > SWIPE_UP && -dy > Math.abs(dx) ? "hide" : dx > SWIPE_X ? "seen" : dx < -SWIPE_X ? "want" : "");
    const reset = () => {
      start = null; dx = dy = 0;
      card.style.transform = "";
      card.dataset.toward = "";
      card.classList.remove("dragging");
    };
    card.addEventListener("pointerdown", (e) => {
      if (e.button !== 0 || e.target.closest("button, a")) return;
      start = [e.clientX, e.clientY];
      card.classList.add("dragging");
      try { card.setPointerCapture(e.pointerId); } catch (err) { /* a synthetic pointer */ }
    });
    card.addEventListener("pointermove", (e) => {
      if (!start) return;
      dx = e.clientX - start[0]; dy = e.clientY - start[1];
      card.style.transform = "translate(" + dx + "px," + Math.min(dy, 30) + "px) rotate(" + dx / 30 + "deg)";
      card.dataset.toward = which();
    });
    card.addEventListener("pointerup", () => {
      if (!start) return;
      const action = which();
      reset();
      if (action) swipe(action);
    });
    card.addEventListener("pointercancel", reset);
  }

  // ------------------------------------------------------------------------------------ actions

  function forget() { delete $("deck").dataset.id; }

  /* Run a request after any earlier one for the same movie; other movies are never waited for. */
  function after(tmdbId, job) {
    const next = (chains.get(tmdbId) || Promise.resolve()).then(job);
    chains.set(tmdbId, next.catch(() => {}));
    return next;
  }

  function swipe(action) {
    const movie = queue.shift();
    if (!movie) return;
    handled.add(movie.tmdb_id);
    $("rate-bar").hidden = true;
    forget();
    const mine = run, number = ++swipes;
    const entry = { movie, id: null, failed: false, undone: false };
    entry.saved = after(movie.tmdb_id, () => Shelf.api("/actions",
      { method: "POST", json: { action, tmdb_id: movie.tmdb_id }, keepalive: true }))
      .then((out) => {
        entry.id = out.action_id;
        Shelf.tasteStale = true;
        if (action === "hide" && number === swipes && !entry.undone) Shelf.toast("Hidden for " + out.hidden_days + " days: " + movie.title);
        return out.item;
      })
      .catch((e) => {
        entry.failed = true;
        const at = undoStack.indexOf(entry);
        if (at >= 0) undoStack.splice(at, 1);
        Shelf.toast("Not saved: " + movie.title + ". " + e.message);
        if (mine === run && !entry.undone) {
          handled.delete(movie.tmdb_id);
          queue = [movie, ...queue.filter((m) => m.tmdb_id !== movie.tmdb_id)];
          $("rate-bar").hidden = true;
          forget();
          render();
        }
        return null;
      });
    undoStack.push(entry);
    render();
    if (queue.length < KEEP_AHEAD) loadMore();
    if (action === "seen") rate(entry);
    else if (action === "hide") Shelf.toast("Hidden: " + movie.title);
  }

  /* The star row appears with the swipe; a star pressed before the save has finished is sent after it. */
  function rate(entry) {
    const bar = $("rate-bar");
    bar.replaceChildren(
      el("p", {}, "Stars? (optional) " + entry.movie.title),
      el("div", { class: "rate-row" },
        Shelf.stars(null, (stars) => {
          after(entry.movie.tmdb_id, async () => {
            const item = await entry.saved;
            if (item && !entry.undone) await Shelf.saveStars(item.id, stars);
          });
        }),
        button("Done", () => { bar.hidden = true; })));
    bar.hidden = false;
  }

  function undo() {
    const last = undoStack.pop();
    if (!last) return;
    last.undone = true;
    const mine = run;
    $("rate-bar").hidden = true;
    handled.delete(last.movie.tmdb_id);
    queue = [last.movie, ...queue.filter((m) => m.tmdb_id !== last.movie.tmdb_id)];
    forget();
    render();
    after(last.movie.tmdb_id, async () => {
      await last.saved;
      if (last.failed || !last.id) return;
      try {
        await Shelf.api("/undo", { method: "POST", json: { action_id: last.id }, keepalive: true });
        Shelf.toast("Undone: " + last.movie.title);
        Shelf.tasteStale = true;
      } catch (e) {
        Shelf.toast(e.message);
        last.undone = false;
        if (e.status === 0) undoStack.push(last);
        if (mine === run) {
          handled.add(last.movie.tmdb_id);
          queue = queue.filter((m) => m.tmdb_id !== last.movie.tmdb_id);
          forget();
        }
        render();
      }
    });
  }

  // ------------------------------------------------------------------------------------ filters

  function choose(filter) {
    active = { id: filter.id, name: filter.name, filters: filter.filters };
    Shelf.lsSet(FILTER_KEY, JSON.stringify(active));
    drawChips();
    reload();
  }

  /* Presets with a group live behind "More filters", so the row of chips stays short. */
  function showMore(open) {
    $("more-presets").hidden = !open;
    const toggle = $("more-toggle");
    if (toggle) toggle.setAttribute("aria-expanded", String(open));
  }

  function drawMore(chip) {
    const groups = new Map();
    for (const p of presets.filter((x) => x.group)) {
      if (!groups.has(p.group)) groups.set(p.group, []);
      groups.get(p.group).push(chip(p, { "data-preset": p.id }));
    }
    $("more-presets").replaceChildren(...[...groups].map(([name, chips]) =>
      el("div", { role: "group", "aria-label": name }, el("h3", {}, name), el("div", { class: "more-chips" }, chips))));
  }

  function drawChips() {
    const chip = (f, extra) => button(f.name, () => { showMore(false); choose(f); }, { class: "chip", "aria-pressed": String(f.id === active.id), ...extra });
    const list = presets.filter((p) => !p.group && (!p.regions || p.regions.includes(region))).map((p) => chip(p, { "data-preset": p.id }));
    drawMore(chip);
    const hidden = presets.find((p) => p.group && p.id === active.id);
    const more = button("More filters ▾", () => showMore($("more-presets").hidden),
      { class: "chip", id: "more-toggle", "aria-expanded": String(!$("more-presets").hidden), "aria-controls": "more-presets" });
    const mine = saved.map((s) => {
      const f = { id: "saved-" + s.id, name: s.name, filters: s.filters };
      return el("span", { class: "chip-pair" }, chip(f, { "data-saved": s.id }),
        button("×", async () => {
          try {
            await Shelf.api("/filters/" + s.id, { method: "DELETE" });
            saved = saved.filter((x) => x.id !== s.id);
            drawChips();
          } catch (e) { Shelf.toast(e.message); }
        }, { class: "chip-del", "aria-label": "Delete the saved filter " + s.name }));
    });
    if (active.id === "custom") list.unshift(chip(active, {}));
    // (the chip for a filter from "More filters" shows in the row while it is the one in use)
    $("chips").replaceChildren(chip(FOR_YOU, { "data-preset": "foryou" }),
      ...(hidden ? [chip(hidden, { "data-current": hidden.id })] : []), more, ...mine, ...list);
  }

  let genresLoaded = false, providersFor = "";
  async function fillCustom() {
    if (!Shelf.keySet) return;
    try {
      if (!genresLoaded) {
        const { results } = await Shelf.api("/lookup/genres");
        $("f-genres").replaceChildren(...results.map((g) =>
          el("label", { class: "check" }, el("input", { type: "checkbox", value: g.id }), g.name)));
        genresLoaded = true;
      }
      if (providersFor !== region) {
        const wanted = $("f-provider").value;
        const { results } = await Shelf.api("/lookup/providers", { params: { region } });
        $("f-provider").replaceChildren(el("option", { value: "" }, "anywhere"),
          ...results.slice(0, 60).map((p) => el("option", { value: p.name }, p.name)));
        $("f-provider").value = wanted;
        providersFor = region;
      }
    } catch (e) { Shelf.toast(e.message); }
  }

  function formFilters() {
    const out = {};
    const genres = [...document.querySelectorAll("#f-genres input:checked")].map((i) => Number(i.value));
    if (genres.length) out.genres = genres;
    const year = (id) => { const n = Number($(id).value); return Number.isInteger(n) && n >= 1870 && n <= 2200 ? n : null; };
    if (year("f-from")) out.year_from = year("f-from");
    if (year("f-to")) out.year_to = year("f-to");
    if (picked.people) out.person = picked.people;
    if (picked.companies) out.company = picked.companies;
    if ($("f-provider").value) out.provider = $("f-provider").value;
    if ($("f-sort").value !== "popular") out.sort = $("f-sort").value;
    return out;
  }

  function wireLookup(box) {
    const kind = box.dataset.kind;
    const input = box.querySelector("input");
    const results = box.querySelector(".lookup-results");
    const find = async () => {
      if (!input.value.trim()) return;
      try {
        const data = await Shelf.api("/lookup/" + kind, { params: { q: input.value.trim() } });
        results.replaceChildren(...(data.results.length ? data.results.map((r) =>
          button(r.name + (r.detail ? " (" + r.detail + ")" : ""), () => {
            picked[kind] = { id: r.id, name: r.name };
            input.value = r.name;
            results.replaceChildren();
          })) : [el("p", { class: "muted" }, "Nobody by that name.")]));
      } catch (e) { Shelf.toast(e.message); }
    };
    box.querySelector(".lookup-btn").addEventListener("click", find);
    input.addEventListener("input", () => { picked[kind] = null; });
    input.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); find(); } });
  }

  function wire() {
    $("region").value = region;
    $("fy-provider").addEventListener("change", () => { Shelf.lsSet(PROVIDER_KEY, $("fy-provider").value); reload(); });
    $("region").addEventListener("change", () => Shelf.setRegion($("region").value));
    $("custom-toggle").addEventListener("click", () => {
      const open = $("custom").hidden;
      showMore(false);
      $("custom").hidden = !open;
      $("custom-toggle").setAttribute("aria-expanded", String(open));
      if (open) fillCustom();
    });
    for (const box of document.querySelectorAll(".lookup")) wireLookup(box);
    $("custom").addEventListener("submit", (e) => {
      e.preventDefault();
      $("custom").hidden = true;
      $("custom-toggle").setAttribute("aria-expanded", "false");
      choose({ id: "custom", name: $("f-name").value.trim() || "Custom", filters: formFilters() });
    });
    $("f-save").addEventListener("click", async () => {
      const name = $("f-name").value.trim();
      if (!name) { Shelf.toast("Give the filter a name first."); $("f-name").focus(); return; }
      try {
        const row = await Shelf.api("/filters", { method: "POST", json: { name, filters: formFilters() } });
        saved = [...saved.filter((s) => s.id !== row.id), row];
        choose({ id: "saved-" + row.id, name: row.name, filters: row.filters });
        Shelf.toast("Saved the filter " + row.name);
      } catch (e) { Shelf.toast(e.message); }
    });
    for (const b of document.querySelectorAll("#swipe-buttons [data-action]")) b.addEventListener("click", () => swipe(b.dataset.action));
    $("undo-btn").addEventListener("click", undo);

    const KEYS = { ArrowRight: "seen", ArrowLeft: "want", ArrowUp: "hide", ArrowDown: "unsure", n: "unsure", N: "unsure" };
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") showMore(false);
      if (Shelf.current !== "discover" || document.querySelector("dialog[open]") || e.ctrlKey || e.metaKey || e.altKey || e.repeat) return;
      if (e.target.closest("input, select, textarea, #custom, #more-presets")) return;
      if (KEYS[e.key]) { e.preventDefault(); if (queue.length) swipe(KEYS[e.key]); }
      else if (e.key === "u" || e.key === "U" || e.key === "Backspace") { e.preventDefault(); undo(); }
      else if ((e.key === "i" || e.key === "I") && queue.length) { e.preventDefault(); details(queue[0]); }
    });
  }

  Shelf.region = () => region;
  /* One country for the whole page: the feed and the suggestions share it. */
  Shelf.setRegion = (value) => {
    region = value === "AU" ? "AU" : "US";
    $("region").value = region;
    Shelf.lsSet("shelf-region", region);
    drawChips();
    if (!$("custom").hidden) fillCustom();
    if (started) reload();
  };

  /* A movie acted on elsewhere (search, a list): take it out of the cards waiting here. */
  Shelf.acted = (item) => {
    if (!item || !item.tmdb_id) return;
    if (!item.status) { handled.delete(item.tmdb_id); return; }
    handled.add(item.tmdb_id);
    queue = queue.filter((m) => m.tmdb_id !== item.tmdb_id);
    forget();
  };

  async function show() {
    if (started && (Shelf.feedStale || (forYou() && Shelf.tasteStale && queue.length < 2))) { Shelf.feedStale = Shelf.tasteStale = false; reload(); return; }
    if (started) { render(); if (queue.length < KEEP_AHEAD) loadMore(); return; }
    started = true;
    render();
    try {
      const data = await Shelf.api("/filters");
      presets = data.presets;
      saved = data.saved;
      drawChips();
    } catch (e) { Shelf.problem(e, () => { started = false; show(); }); return; }
    fillOnly();
    loadMore();
    if (forYou()) addSeriesPicks();
    render();
  }

  Shelf.views.discover = { show, refresh: render };
  document.addEventListener("DOMContentLoaded", wire);
})();
