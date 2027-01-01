/*
 * Movie shelf, everything that is a list: search, to watch, the shelf of DVD spines, not sure, hidden,
 * the Letterboxd import and the export.
 */
(function () {
  "use strict";
  const Shelf = window.Shelf;
  const { el, $, button } = Shelf;

  const byTitle = (a, b) => a.title.localeCompare(b.title, undefined, { sensitivity: "base", numeric: true }) || a.id - b.id;
  const SORTS = {
    title: byTitle,
    year: (a, b) => (b.year || 0) - (a.year || 0) || byTitle(a, b),
    added: (a, b) => String(b.status_at || "").localeCompare(String(a.status_at || "")) || byTitle(a, b),
    stars: (a, b) => (b.stars || 0) - (a.stars || 0) || byTitle(a, b),
  };
  const items = (name) => Shelf.api("/items", { params: { list: name } }).then((d) => d.items);
  const fail = (e) => Shelf.problem(e, () => Shelf.changed());

  // ------------------------------------------------------------------------------------ search

  let searchRun = 0;
  async function search() {
    const q = $("q").value.trim();
    if (!q) return;
    const run = ++searchRun;
    $("search-note").textContent = "Searching…";
    try {
      const { movies } = await Shelf.api("/search", { params: { q } });
      if (run !== searchRun) return;
      $("search-note").textContent = movies.length ? movies.length + " found" : "Nothing found for that title.";
      $("search-results").replaceChildren(...movies.map((m) => {
        const status = m.item && m.item.status;
        const press = (action) => async () => { await Shelf.act(action, m); };
        return tile(m, m.item, [
          status ? el("p", { class: "badge" }, Shelf.STATUS_WORDS[status]) : null,
          el("div", { class: "row" },
            status !== "seen" ? button("Seen it", press("seen"), { class: "primary" }) : null,
            status !== "want" ? button("Want", press("want")) : null,
            status !== "unsure" && status !== "seen" ? button("Not sure", press("unsure")) : null,
            status !== "hidden" && status !== "seen" ? button("Hide", press("hide")) : null,
            button("+ Shelf", () => Shelf.pickShelf(m.item || m), { "aria-label": "Put " + m.title + " on a shelf" })),
        ]);
      }));
    } catch (e) {
      if (run === searchRun) { $("search-note").textContent = e.message; $("search-results").replaceChildren(); }
    }
  }

  function tile(movie, item, extra) {
    return el("li", { class: "tile" },
      el("button", { type: "button", class: "tile-poster", "aria-label": "Details of " + movie.title, onclick: () => Shelf.openMovie(movie, item, true) },
        Shelf.poster(movie, "w185")),
      el("div", { class: "tile-text" }, el("h3", {}, movie.title), el("p", { class: "muted" }, Shelf.yearText(movie)), extra));
  }

  // ------------------------------------------------------------------------------------ to watch

  let want = [];
  function drawWant() {
    $("want-count").textContent = want.length;
    const list = [...want].sort(SORTS[$("want-sort").value]);
    $("want-list").replaceChildren(...(list.length ? list.map((m) => tile(m, m, el("div", { class: "row" },
      button("Seen it", () => Shelf.act("seen", m), { class: "primary" }),
      button("Remove", () => Shelf.act("remove", m))))) : [el("li", { class: "muted" }, "Nothing here yet. Swipe left on a movie, or add one from Search.")]));
  }
  async function loadWant() {
    try { want = await items("want"); drawWant(); } catch (e) { fail(e); }
  }

  // ------------------------------------------------------------------------------------ the shelf

  let seen = [], rowSize = 0, shelfKey = "";
  const coarse = () => window.matchMedia("(pointer: coarse)").matches;
  const spineWidth = () => (coarse() ? 44 : 38) + 3;

  function hsl(h, s, l) {
    const a = s * Math.min(l, 1 - l);
    const part = (n) => {
      const k = (n + h / 30) % 12;
      return Math.round(255 * (l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1)))).toString(16).padStart(2, "0");
    };
    return "#" + part(0) + part(8) + part(4);
  }
  function fallbackColour(title) {
    let h = 0;
    for (const c of title) h = (h * 31 + c.codePointAt(0)) % 360;
    return hsl(h, 0.35, 0.3);
  }
  function luminance(hex) {
    const [r, g, b] = [1, 3, 5].map((i) => {
      const c = parseInt(hex.slice(i, i + 2), 16) / 255;
      return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
    });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  }
  function paint(spine, colour) {
    if (spine.classList.contains("unseen")) return;     // a film not seen stays an outline on a hand-arranged shelf
    spine.style.backgroundColor = colour;
    // Above this brightness black reads better than white; either way the contrast is at least 4.5.
    spine.style.color = luminance(colour) > 0.179 ? "#000000" : "#ffffff";
  }

  /* The colour of a poster: its average, leaning towards the colourful pixels. */
  function posterColour(path) {
    return new Promise((resolve) => {
      const img = new Image();
      img.crossOrigin = "anonymous";
      img.onerror = () => resolve(null);
      img.onload = () => {
        try {
          const canvas = document.createElement("canvas");
          canvas.width = 12; canvas.height = 18;
          const ctx = canvas.getContext("2d", { willReadFrequently: true });
          ctx.drawImage(img, 0, 0, 12, 18);
          const data = ctx.getImageData(0, 0, 12, 18).data;
          let r = 0, g = 0, b = 0, total = 0;
          for (let i = 0; i < data.length; i += 4) {
            const max = Math.max(data[i], data[i + 1], data[i + 2]), min = Math.min(data[i], data[i + 1], data[i + 2]);
            const weight = 1 + (max - min) / 24;
            r += data[i] * weight; g += data[i + 1] * weight; b += data[i + 2] * weight; total += weight;
          }
          resolve("#" + [r, g, b].map((v) => Math.round(v / total).toString(16).padStart(2, "0")).join(""));
        } catch (e) { resolve(null); }   // a tainted canvas
      };
      img.src = Shelf.posterUrl(path, "w92");
    });
  }

  const waiting = [], fresh = {};
  let working = 0, saveTimer = 0;
  function colourLater(item, spine) {
    waiting.push([item, spine]);
    pump();
  }
  function pump() {
    while (working < 4 && waiting.length) {
      const [item, spine] = waiting.shift();
      working += 1;
      posterColour(item.poster_path).then((colour) => {
        working -= 1;
        if (colour) {
          item.spine_colour = colour;
          fresh[item.id] = colour;
          paint(spine, colour);
          clearTimeout(saveTimer);
          saveTimer = setTimeout(saveColours, 1500);
        }
        pump();
      });
    }
  }
  function saveColours() {
    const ids = Object.keys(fresh).slice(0, 300);
    if (!ids.length) return;
    const colours = {};
    for (const id of ids) { colours[id] = fresh[id]; delete fresh[id]; }
    Shelf.api("/colours", { method: "POST", json: { colours } }).catch(() => { /* worked out again next time */ })
      .then(() => { if (Object.keys(fresh).length) saveColours(); });
  }

  // Only the rows near the screen fetch posters for their colours.
  const nearby = "IntersectionObserver" in window ? new IntersectionObserver((entries) => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      nearby.unobserve(entry.target);
      for (const spine of entry.target.children) {
        const item = spine.shelfItem;
        if (item && !item.spine_colour && item.poster_path) colourLater(item, spine);
      }
    }
  }, { rootMargin: "300px 0px" }) : null;

  function spine(item) {
    const node = el("button", {
      type: "button", class: "spine", "data-id": item.id,
      "aria-label": item.title + ", " + Shelf.yearText(item) + (item.stars ? ", " + item.stars + " stars" : ""),
      title: item.title,
      onclick: () => Shelf.openMovie(item, item, false),
    },
    el("span", { class: "spine-title", "aria-hidden": "true" }, item.title),
    el("span", { class: "spine-year", "aria-hidden": "true" }, item.year || ""));
    node.shelfItem = item;
    paint(node, /^#[0-9a-f]{6}$/i.test(item.spine_colour || "") ? item.spine_colour : fallbackColour(item.title));
    return node;
  }

  /* The same spines on a hand-arranged shelf. */
  Shelf.spine = spine;
  Shelf.watchSpines = (box) => { if (nearby) { nearby.unobserve(box); nearby.observe(box); } };

  const perRow = () => Math.max(3, Math.floor((($("shelf").clientWidth || window.innerWidth) - 20) / spineWidth()));

  function drawShelf() {
    const box = $("shelf");
    const find = $("shelf-find").value.trim().toLocaleLowerCase();
    const list = seen.filter((m) => !find || m.title.toLocaleLowerCase().includes(find)).sort(SORTS[$("shelf-sort").value]);
    $("shelf-count").textContent = find ? list.length + " of " + seen.length : seen.length;
    rowSize = perRow();
    if (nearby) nearby.disconnect();
    waiting.length = 0;
    if (!list.length) {
      box.replaceChildren(el("p", { class: "muted" }, seen.length ? "No film on the shelf has that in its title." : "The shelf is empty. Swipe right on a movie, add one from Search, or import from Letterboxd."));
      return;
    }
    const rows = [];
    for (let i = 0; i < list.length; i += rowSize) rows.push(el("div", { class: "shelf-row" }, list.slice(i, i + rowSize).map(spine)));
    box.replaceChildren(...rows);
    if (nearby) rows.forEach((r) => nearby.observe(r));
  }
  async function loadShelf() {
    try {
      const list = await items("seen");
      const key = JSON.stringify(list.map((m) => [m.id, m.title, m.year, m.stars, m.status_at]));
      seen = list;
      if (key !== shelfKey || !$("shelf").firstChild || perRow() !== rowSize) { shelfKey = key; drawShelf(); }
    } catch (e) { fail(e); }
  }

  // ------------------------------------------------------------------------------------ not sure and hidden

  function rows(id, list, empty, describe, buttons) {
    $(id + "-count").textContent = list.length;
    $(id + "-list").replaceChildren(...(list.length ? list.sort(byTitle).map((m) => el("li", {},
      el("button", { type: "button", class: "link", onclick: () => Shelf.openMovie(m, m, true) }, m.title + " (" + Shelf.yearText(m) + ")"),
      el("span", { class: "muted" }, describe(m)),
      el("span", { class: "row" }, buttons(m)))) : [el("li", { class: "muted" }, empty)]));
  }
  function until(iso, past) {
    return iso && new Date(iso) > new Date() ? "out of the feed until " + Shelf.shortDate(iso) : past;
  }
  async function loadMore() {
    loadImport();
    try {
      const [unsure, hidden] = await Promise.all([items("unsure"), items("hidden")]);
      rows("unsure", unsure, "Nothing marked not sure.", (m) => until(m.unsure_until, "back in the feed now"), (m) => [
        button("Seen it", () => Shelf.act("seen", m)),
        button("Want", () => Shelf.act("want", m)),
        button("Remove", () => Shelf.act("remove", m))]);
      rows("hidden", hidden, "Nothing hidden.", (m) => until(m.hidden_until, "back in the feed now"), (m) => [
        button("Unhide", () => Shelf.act("unhide", m))]);
    } catch (e) { fail(e); }
  }

  // ------------------------------------------------------------------------------------ import and export

  let importing = false, total = 0;

  function progressText(p) {
    return p.done + " matched, " + p.pending + " still to match, " + p.unmatched + " not found" + (p.skipped ? ", " + p.skipped + " skipped" : "") + ".";
  }
  function showProgress(p) {
    const all = p.done + p.pending + p.unmatched + p.skipped;
    total = all;
    if (all) $("import-status").textContent = progressText(p);
    $("import-progress").hidden = !importing;
    $("import-progress").max = all || 1;
    $("import-progress").value = all - p.pending;
    $("import-run").hidden = !p.pending && !importing;
    $("import-run").textContent = importing ? "Pause" : "Match " + p.pending + " films";
    $("import-run").disabled = !Shelf.keySet;
  }

  function unmatchedRow(row) {
    const found = el("div", { class: "lookup-results" });
    const node = el("li", {},
      el("span", {}, row.name + (row.year ? " (" + row.year + ")" : "")),
      el("span", { class: "muted" }, (row.note || "") + " Goes to: " + row.list + "."),
      el("span", { class: "row" },
        button("Find", async () => {
          found.replaceChildren(el("p", { class: "muted" }, "Searching…"));
          try {
            const { movies } = await Shelf.api("/search", { params: { q: row.name } });
            found.replaceChildren(...(movies.length ? movies.slice(0, 8).map((m) =>
              button(m.title + " (" + Shelf.yearText(m) + ")", async () => {
                try {
                  showProgress(await Shelf.api("/import/rows/" + row.id + "/match", { method: "POST", json: { tmdb_id: m.tmdb_id } }));
                  Shelf.feedStale = true;
                  node.remove();
                } catch (e) { Shelf.toast(e.message); }
              })) : [el("p", { class: "muted" }, "Nothing found. Add it from Search under its TMDB title, then skip this one.")]));
          } catch (e) { found.replaceChildren(el("p", { class: "muted" }, e.message)); }
        }),
        button("Skip", async () => {
          try {
            showProgress(await Shelf.api("/import/rows/" + row.id + "/skip", { method: "POST" }));
            node.remove();
          } catch (e) { Shelf.toast(e.message); }
        })),
      found);
    return node;
  }

  async function loadImport() {
    try {
      const data = await Shelf.api("/import");
      showProgress(data);
      $("unmatched").replaceChildren(...data.rows.slice(0, 200).map(unmatchedRow),
        ...(data.rows.length > 200 ? [el("li", { class: "muted" }, "And " + (data.rows.length - 200) + " more: fix or skip some of these first.")] : []));
    } catch (e) { fail(e); }
  }

  async function runImport() {
    if (importing) return;
    importing = true;
    let message = "";
    try {
      while (importing) {
        const out = await Shelf.api("/import/step", { method: "POST", json: { limit: 10 } });
        showProgress(out);
        if (out.matched) Shelf.feedStale = true;
        if (out.retry_after) {
          $("import-status").textContent = "TMDB asked us to wait " + out.retry_after + " seconds. " + progressText(out);
          await Shelf.sleep(out.retry_after);
          continue;
        }
        if (out.error) { message = out.error + " Nothing is lost: press Match to carry on."; break; }
        if (!out.pending) break;
      }
    } catch (e) { message = e.message + " Nothing is lost: press Match to carry on."; }
    importing = false;
    await loadImport();
    if (message) $("import-status").textContent = message + " (" + total + " films in the import)";
  }

  async function upload(file) {
    if (!file) return;
    if (file.size > 5000000) { $("import-status").textContent = "That file is too big to be an export."; return; }
    $("import-status").textContent = "Reading the file…";
    try {
      const out = await Shelf.api("/import/letterboxd", { method: "POST", raw: file, params: { filename: file.name } });
      showProgress(out);
      $("import-status").textContent = out.added + " new films, " + out.updated + " changed. " + progressText(out);
      if (!Shelf.keySet) $("import-status").textContent += " Matching starts once the TMDB key is set.";
      else if (out.pending) await runImport();
    } catch (e) { $("import-status").textContent = e.message; }
    $("import-file").value = "";
  }

  async function download() {
    try {
      const data = await Shelf.api("/export");
      const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 1)], { type: "application/json" }));
      const a = el("a", { href: url, download: "movie-shelf.json" });
      document.body.append(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (e) { Shelf.toast(e.message); }
  }

  function wire() {
    $("search-form").addEventListener("submit", (e) => { e.preventDefault(); search(); });
    $("want-sort").addEventListener("change", drawWant);
    $("shelf-sort").value = SORTS[Shelf.lsGet("shelf-sort")] ? Shelf.lsGet("shelf-sort") : "title";
    $("shelf-sort").addEventListener("change", () => { Shelf.lsSet("shelf-sort", $("shelf-sort").value); drawShelf(); });
    let findTimer = 0;
    $("shelf-find").addEventListener("input", () => { clearTimeout(findTimer); findTimer = setTimeout(drawShelf, 120); });
    let sizeTimer = 0;
    window.addEventListener("resize", () => {
      clearTimeout(sizeTimer);
      sizeTimer = setTimeout(() => {
        if (Shelf.current === "shelf" && perRow() !== rowSize) drawShelf();
      }, 150);
    });
    $("import-file").addEventListener("change", () => upload($("import-file").files[0]));
    $("import-run").addEventListener("click", () => {
      if (importing) { importing = false; $("import-run").textContent = "Pausing…"; return; }
      runImport();
    });
    $("export-btn").addEventListener("click", download);
  }

  Shelf.views.search = { show: () => $("q").focus(), refresh: search };
  Shelf.views.want = { show: loadWant, refresh: loadWant };
  Shelf.views.shelf = { show: loadShelf, refresh: loadShelf };
  Shelf.views.more = { show: loadMore, refresh: loadMore };
  document.addEventListener("DOMContentLoaded", wire);
})();
