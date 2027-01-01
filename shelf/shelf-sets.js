/*
 * Movie shelf, collections: "Finish this collection", a set's own shelf with a picture running across
 * each run of 5 (or 10) spines, and the editor for a film's spine art. All pictures are TMDB's, linked, never stored.
 */
(function () {
  "use strict";
  const Shelf = window.Shelf;
  const { el, $, button } = Shelf;
  const WIDE = 56, GAP = 2, TALL = 240;              // one spine of a set shelf, in CSS pixels (see shelf.css)
  const DEFAULT_CROP = { x: 50, y: 25, zoom: 1.6 };

  const badge = (status) => (status ? el("span", { class: "badge" }, Shelf.STATUS_WORDS[status]) : null);
  const films = (n) => n + (n === 1 ? " film" : " films");
  const clamp = (v, low, high) => Math.min(high, Math.max(low, v));

  // ------------------------------------------------------------------------------------ fetching the series

  /* The film list of each series is fetched once a week, a few per call. One loop at a time. */
  let refreshing = null;
  const steps = new Set();
  Shelf.refreshSets = function (onStep) {
    if (onStep) steps.add(onStep);
    if (refreshing) return refreshing;
    refreshing = (async () => {
      let fetched = 0;
      try {
        for (;;) {
          const out = await Shelf.api("/sets/refresh", { method: "POST", json: { limit: 5 } });
          fetched += out.fetched;
          if (out.retry_after) { await Shelf.sleep(out.retry_after); continue; }
          for (const step of steps) step(out);
          if (!out.pending || !out.fetched) break;
        }
      } catch (e) { /* what is stored still shows; tried again on the next visit */ }
      refreshing = null;
      steps.clear();
      return fetched;
    })();
    return refreshing;
  };

  // ------------------------------------------------------------------------------------ adding many at once

  let bulkIds = [];
  function showBulk(text, ids) {
    bulkIds = ids;
    $("bulk-text").textContent = text;
    $("bulk-undo").hidden = !ids.length;
    $("bulk-bar").hidden = false;
  }

  function stale() {
    Shelf.feedStale = true;
    Shelf.tasteStale = true;
    Shelf.changed();
  }

  async function addAll(key, name, action) {
    try {
      const out = await Shelf.api("/sets/" + key + "/add", { method: "POST", json: { action } });
      showBulk((action === "seen" ? "Marked seen: " : "Added to watch: ") + films(out.changed) + " of " + name + ".", out.action_ids);
      stale();
      Shelf.backfill();
    } catch (e) { Shelf.toast(e.message); }
  }

  async function undoBulk() {
    const ids = bulkIds;
    bulkIds = [];
    try {
      const out = await Shelf.api("/undo-many", { method: "POST", json: { action_ids: ids } });
      showBulk("Undone: " + films(out.undone) + ".", []);
      stale();
    } catch (e) { bulkIds = ids; Shelf.toast(e.message); }
  }

  function bulkButtons(set, missing) {
    const wanted = missing.filter((m) => m.status !== "want").length;
    return [
      wanted ? button("Want all " + wanted + " missing", () => addAll(set.key, set.name, "want"), { class: "primary" }) : null,
      missing.length ? button("Mark all " + missing.length + " seen", () => addAll(set.key, set.name, "seen")) : null,
    ];
  }

  // ------------------------------------------------------------------------------------ finish this collection

  let listRun = 0;

  /* One place on a set's shelf: the film's poster once seen, a greyed gap until then. */
  function slot(film, index) {
    const seen = film.status === "seen";
    let art = null;
    if (film.poster_path) {
      art = picture(film.poster_path, "w92");
      art.addEventListener("error", () => art.remove(), { once: true });
    }
    return el("button", {
      type: "button", class: "slot" + (seen ? "" : " unseen"), "data-tmdb": film.tmdb_id, title: film.title,
      "aria-label": (index + 1) + ". " + film.title + ", " + Shelf.yearText(film) + (seen ? ", seen" : film.status === "want" ? ", to watch" : ", not seen"),
      onclick: () => Shelf.openMovie(film, null, !seen),
    },
    art,
    seen ? null : el("span", { class: "slot-title", "aria-hidden": "true" }, film.title),
    film.status === "want" ? el("span", { class: "slot-want", "aria-hidden": "true" }, "Want") : null);
  }

  function entry(set) {
    return el("li", { class: "set", "data-set": set.key },
      el("a", { class: "set-head", href: "#set/" + set.key, "aria-label": "See the shelf of " + set.name },
        el("h3", {}, set.name),
        set.tag ? el("span", { class: "badge" }, set.tag) : null,
        el("span", { class: "muted set-count" }, set.seen + " of " + set.total + " seen" + (set.upcoming ? " · " + set.upcoming + " not out yet" : "")),
        el("span", { "aria-hidden": "true", class: "set-go" }, "›")),
      el("div", { class: "lane" }, set.films.map(slot)));
  }

  function drawSets(data) {
    $("sets-count").textContent = data.sets.length || "";
    $("sets-list").replaceChildren(...data.sets.map(entry));
    $("sets-done").hidden = !data.complete.length;
    $("sets-done-count").textContent = data.complete.length;
    $("sets-done-list").replaceChildren(...data.complete.map(entry));
    const notes = [];
    if (data.empty.length) notes.push("TMDB returned no films for " + data.empty.join(", ") + ".");
    if (data.pending) notes.push(Shelf.keySet === false ? "Series lists need the TMDB key." : "Looking up " + data.pending + " more…");
    if (data.details_missing) notes.push(films(data.details_missing) + " still need their details, so some series may be missing.");
    if (!notes.length && !data.sets.length) {
      notes.push(data.complete.length ? "Every series you have started is finished." : "Nothing yet. Mark films seen, or import your history, and their series show up here.");
    }
    $("sets-note").textContent = notes.join(" ");
  }

  async function readSets(run) {
    const data = await Shelf.api("/sets");
    if (run !== listRun || Shelf.current !== "collections") return null;
    drawSets(data);
    return data;
  }

  async function loadSets() {
    const run = ++listRun;
    if (!$("sets-list").firstChild) $("sets-note").textContent = "Loading…";
    try {
      let data = await readSets(run);
      if (!data) return;
      const redraw = () => readSets(listRun).catch(() => { /* the next step tries again */ });
      if (data.details_missing && Shelf.keySet) { await Shelf.backfill(); data = await readSets(run); }
      if (data && data.pending && Shelf.keySet) {
        const fetched = await Shelf.refreshSets(redraw);
        if (fetched) await readSets(run);
      }
    } catch (e) { if (run === listRun) Shelf.problem(e, loadSets); }
  }

  // ------------------------------------------------------------------------------------ one set's shelf

  let set = null, setKey = "", setRun = 0, editing = false, block = 0, muralRun = 0;

  const stillUrl = (path, width) => Shelf.posterUrl(path, width <= 780 ? "w780" : width <= 1400 ? "w1280" : "original");

  /* Each run of films shows one wide picture, cut across its spines: each spine its own slice, as if the
     picture ran on behind the gaps. */
  function paintMural() {
    const size = set.mural.block_size;
    const row = $("set-shelves").querySelector(".set-row");
    if (!row) return;
    const slices = [...row.querySelectorAll(".sp-mural")];
    set.mural.blocks.forEach((b, i) => paintBlock(slices.slice(i * size, (i + 1) * size), b));
  }

  function paintBlock(slices, b) {
    const total = slices.length * (WIDE + GAP) - GAP;
    const width = Math.max(total, Math.round((TALL * 16) / 9));
    const height = (width * 9) / 16;
    const url = stillUrl(b.path, width);
    slices.forEach((slice, i) => {
      slice.style.backgroundImage = url ? 'url("' + url + '")' : "none";
      slice.style.backgroundSize = width + "px " + height + "px";
      slice.style.backgroundPosition = -((width - total) / 2 + i * (WIDE + GAP)) + "px " + (-(height - TALL) * b.y) / 100 + "px";
    });
  }

  function crop(img, x, y, zoom) {
    img.style.objectPosition = x + "% " + y + "%";
    img.style.transformOrigin = x + "% " + y + "%";
    img.style.transform = "scale(" + zoom + ")";
  }

  /* TMDB serves a vector logo only at its original size. */
  const logoSize = (path) => (path.endsWith(".svg") ? "original" : "w300");

  function picture(path, size, attrs) {
    return el("img", { src: Shelf.posterUrl(path, size), alt: "", draggable: "false", loading: "lazy", ...(attrs || {}) });
  }

  /* The title at the foot of the spine, clear of the picture: TMDB's logo, else plain letters. */
  function spineTitle(film) {
    const text = () => el("span", { class: "sp-text" }, film.title);
    const box = el("span", { class: "sp-title", "aria-hidden": "true" });
    if (film.seen && film.art.logo_path) {
      const logo = picture(film.art.logo_path, logoSize(film.art.logo_path), { class: "sp-logo" });
      logo.addEventListener("error", () => logo.replaceWith(text()), { once: true });
      box.append(logo);
    } else box.append(text());
    return box;
  }

  function spine(film, index) {
    let top = null;
    if (film.seen && film.art.top_path) {
      const img = picture(film.art.top_path, "w500");
      img.addEventListener("error", () => img.remove(), { once: true });
      crop(img, film.art.top_x, film.art.top_y, film.art.top_zoom);
      top = img;
    }
    const size = set.mural.block_size;
    return el("button", {
      type: "button", class: "sp" + (film.seen ? "" : " unseen") + (index && index % size === 0 ? " block-start" : ""),
      "data-tmdb": film.tmdb_id, "data-block": Math.floor(index / size), title: film.title,
      "aria-label": (index + 1) + ". " + film.title + ", " + Shelf.yearText(film) + (film.seen ? ", seen" : ", not seen"),
      onclick: () => {
        if (!editing) { Shelf.openMovie(film, film.item, false); return; }
        if (film.seen) openArt(film); else Shelf.toast("Spine art is for films you have seen.");
      },
    },
    el("span", { class: "sp-mural", "aria-hidden": "true" }),
    el("span", { class: "sp-top", "aria-hidden": "true" }, top),
    spineTitle(film));
  }

  function drawSet() {
    $("h-set").textContent = set.name;
    $("set-count").textContent = set.seen + " of " + set.total + " seen" + (set.upcoming ? " · " + set.upcoming + " not out yet" : "");
    const missing = set.shelves.flatMap((s) => s.films).filter((f) => !f.seen);
    const [wantAll, seenAll] = bulkButtons(set, missing);
    for (const [id, made] of [["set-want", wantAll], ["set-seen", seenAll]]) {
      const node = made || el("button", { type: "button", hidden: true });
      node.id = id;
      $(id).replaceWith(node);
    }
    $("set-shelf").hidden = false;
    const before = [...$("set-shelves").querySelectorAll(".set-row")].map((r) => r.scrollLeft);
    $("set-shelves").replaceChildren(
      ...set.shelves.map((shelf) => el("section", { "data-media": shelf.media_type },
        el("h3", { class: "sr-only" }, shelf.label),
        el("div", { class: "set-row" }, shelf.films.map(spine)))),
      set.kind === "universe" ? el("p", { class: "muted" }, "Shows will get their own shelf under this one in a later step.") : "");
    $("set-shelves").querySelectorAll(".set-row").forEach((r, i) => { r.scrollLeft = before[i] || 0; });
    paintMural();
    drawEditor();
  }

  const span = (i) => {
    const first = i * set.mural.block_size + 1, last = Math.min((i + 1) * set.mural.block_size, set.total);
    return first === last ? String(first) : first + "–" + last;
  };

  function markBlock() {
    const many = editing && set && set.mural.blocks.length > 1;
    for (const node of $("set-shelves").querySelectorAll(".sp")) {
      node.classList.toggle("in-block", Boolean(many) && Number(node.dataset.block) === block);
    }
  }

  function drawEditor() {
    $("set-edit").setAttribute("aria-pressed", String(editing));
    $("set-edit").textContent = editing ? "Done editing" : "Edit spine art";
    $("mural-editor").hidden = !editing || !set;
    markBlock();
    if (!editing || !set) return;
    const mural = set.mural;
    block = clamp(block, 0, Math.max(0, mural.blocks.length - 1));
    const current = mural.blocks[block];
    $("set-note").textContent = "Tap a spine to change its top picture and title.";
    for (const b of $("mural-size").querySelectorAll("[data-size]")) {
      b.setAttribute("aria-pressed", String(Number(b.dataset.size) === mural.block_size));
    }
    $("mural-blocks").hidden = mural.blocks.length < 2;
    $("mural-blocks").replaceChildren(...mural.blocks.map((_, i) => button(span(i), () => pickBlock(i), {
      class: "chip", "data-block": i, "aria-pressed": String(i === block), "aria-label": "Picture for films " + span(i),
    })));
    markBlock();
    if (!current) return;
    $("mural-y").value = current.y;
    // The block's own films first, then the rest of the set's pictures.
    const choices = [...new Set([...current.own, ...mural.choices])];
    $("mural-choices").replaceChildren(...(choices.length ? choices.map((path, i) =>
      el("button", {
        type: "button", class: "thumb wide", "aria-label": "Picture " + (i + 1), "aria-pressed": String(path === current.path),
        "data-path": path, onclick: () => saveMural(path, current.y),
      }, picture(path, "w300"))) : [el("p", { class: "muted" }, "TMDB has no wide pictures for this set.")]));
  }

  function pickBlock(i) {
    block = i;
    drawEditor();
    const chip = $("mural-blocks").querySelector('[data-block="' + i + '"]');
    if (chip) chip.focus({ preventScroll: true });
    const row = $("set-shelves").querySelector(".set-row");
    const first = row && row.querySelector('.sp[data-block="' + i + '"]');
    if (first) row.scrollLeft += first.getBoundingClientRect().left - row.getBoundingClientRect().left - 10;
  }

  /* Send one change to the pictures. With reread, the set is read again: the server picks the defaults. */
  async function changeMural(path, json, reread) {
    const mine = ++muralRun;
    try {
      await Shelf.api("/sets/" + set.key + path, { method: "PUT", json });
      if (reread && mine === muralRun) await readSet(setKey, setRun);
    } catch (e) { Shelf.toast(e.message); }
  }

  /* path: a picture, or undefined to keep the choice and only move it. */
  function saveMural(path, y) {
    const current = set.mural.blocks[block];
    if (!current) return;
    if (path !== undefined) { current.chosen = path; current.path = path; }
    current.y = y;
    paintMural();
    drawEditor();
    changeMural("/mural", { mural_path: current.chosen, mural_y: y, block }, path !== undefined);
  }

  async function readSet(key, run) {
    const data = await Shelf.api("/sets/" + encodeURIComponent(key));
    if (run !== setRun || Shelf.current !== "set") return null;
    set = data;
    drawSet();
    return data;
  }

  async function loadSet(key) {
    const run = ++setRun;
    if (key !== setKey) {
      setKey = key;
      set = null;
      editing = false;
      block = 0;
      $("h-set").textContent = "Collection";
      $("set-count").textContent = "";
      $("set-shelves").replaceChildren();
      for (const id of ["set-want", "set-seen", "set-shelf"]) $(id).hidden = true;
      drawEditor();
    }
    $("set-note").textContent = set ? "" : "Loading…";
    try {
      const data = await readSet(key, run);
      if (!data) return;
      if (!editing) $("set-note").textContent = "";
      if (data.art_pending && Shelf.keySet) await fetchArt(key, run);
    } catch (e) {
      if (run !== setRun) return;
      $("set-note").textContent = e.message;
    }
  }

  async function fetchArt(key, run) {
    $("set-note").textContent = "Fetching title art…";
    let got = 0;
    for (;;) {
      const out = await Shelf.api("/sets/" + encodeURIComponent(key) + "/images", { method: "POST", json: { limit: 5 } });
      if (run !== setRun) return;
      got += out.fetched;
      if (out.retry_after) { await Shelf.sleep(out.retry_after); continue; }
      if (!out.pending || !out.fetched) break;
    }
    $("set-note").textContent = "";
    if (got) await readSet(key, run);
  }

  // ------------------------------------------------------------------------------------ the art editor

  async function openArt(film) {
    const dialog = $("art");
    const close = () => button("Close", () => dialog.close());
    dialog.replaceChildren(el("p", { role: "status" }, "Loading pictures…"), close());
    dialog.showModal();
    let data;
    try { data = await Shelf.api("/art/" + film.tmdb_id); }
    catch (e) { dialog.replaceChildren(el("p", { role: "alert" }, e.message), close()); return; }
    if (!dialog.open) return;

    const poster = data.poster_path;
    const state = { top: data.art.top_path, x: data.art.top_x, y: data.art.top_y, zoom: data.art.top_zoom, logo: data.art.chosen_logo };
    const preview = picture(state.top, "w500", { loading: "eager" });
    const frame = el("div", { class: "art-top", role: "img", "aria-label": "Top of the spine. Drag to move the picture." }, preview);
    const tops = [...new Set([poster, ...data.images.posters, ...data.images.stills].filter(Boolean))];
    const topButtons = tops.map((path, i) => el("button", {
      type: "button", class: "thumb", "aria-label": path === poster ? "The poster" : "Picture " + (i + 1), "data-path": path,
      onclick: () => { state.top = path; draw(); },
    }, picture(path, "w185")));
    const logoButtons = data.images.logos.map((path, i) => el("button", {
      type: "button", class: "thumb logo", "aria-label": "Title logo " + (i + 1), "data-path": path,
      onclick: () => { state.logo = path; draw(); },
    }, picture(path, logoSize(path))));
    const plain = button("Plain letters", () => { state.logo = "none"; draw(); }, { class: "chip" });
    const sliders = [["x", "Left or right", 0, 100, 1], ["y", "Up or down", 0, 100, 1], ["zoom", "Zoom", 1, 4, 0.05]]
      .map(([name, label, min, max, step]) => {
        const input = el("input", { type: "range", min, max, step, "data-crop": name });
        input.addEventListener("input", () => { state[name] = Number(input.value); draw(); });
        return { name, input, label: el("label", { class: "range" }, label, input) };
      });

    function draw() {
      const url = Shelf.posterUrl(state.top, "w500");
      if (url && preview.getAttribute("src") !== url) preview.src = url;
      crop(preview, state.x, state.y, state.zoom);
      for (const s of sliders) s.input.value = state[s.name];
      for (const b of topButtons) b.setAttribute("aria-pressed", String(b.dataset.path === state.top));
      const shown = state.logo === null ? data.images.logos[0] : state.logo;
      for (const b of logoButtons) b.setAttribute("aria-pressed", String(b.dataset.path === shown));
      plain.setAttribute("aria-pressed", String(state.logo === "none" || !shown));
    }

    let from = null;
    frame.addEventListener("pointerdown", (e) => {
      from = [e.clientX, e.clientY, state.x, state.y];
      try { frame.setPointerCapture(e.pointerId); } catch (err) { /* a synthetic pointer */ }
    });
    frame.addEventListener("pointermove", (e) => {
      if (!from) return;
      state.x = Math.round(clamp(from[2] - (e.clientX - from[0]) / state.zoom, 0, 100));
      state.y = Math.round(clamp(from[3] - (e.clientY - from[1]) / state.zoom, 0, 100));
      draw();
    });
    for (const end of ["pointerup", "pointercancel"]) frame.addEventListener(end, () => { from = null; });

    async function save() {
      const same = state.x === DEFAULT_CROP.x && state.y === DEFAULT_CROP.y && state.zoom === DEFAULT_CROP.zoom;
      const json = {
        top_path: state.top === poster ? null : state.top, logo: state.logo,
        top_x: same ? null : state.x, top_y: same ? null : state.y, top_zoom: same ? null : state.zoom,
      };
      try {
        await Shelf.api("/art/" + film.tmdb_id, { method: "PUT", json });
        dialog.close();
        loadSet(setKey);
      } catch (e) { Shelf.toast(e.message); }
    }

    dialog.replaceChildren(
      el("h3", {}, "Spine art: " + film.title),
      frame,
      ...sliders.map((s) => s.label),
      el("fieldset", {}, el("legend", {}, "Top picture"), el("div", { class: "thumbs" }, topButtons)),
      el("fieldset", {}, el("legend", {}, "Title"), el("div", { class: "thumbs" }, logoButtons, plain)),
      el("div", { class: "row art-actions" },
        button("Save", save, { class: "primary" }),
        button("Reset", () => { Object.assign(state, { top: poster, logo: null }, DEFAULT_CROP); draw(); }),
        button("Cancel", () => dialog.close())));
    draw();
  }

  // ------------------------------------------------------------------------------------ wiring

  /* The Undo bar belongs to the collection views; elsewhere it would cover buttons. */
  Shelf.onShow = (name) => { if (name !== "collections" && name !== "set") $("bulk-bar").hidden = true; };

  function wire() {
    $("bulk-undo").addEventListener("click", undoBulk);
    $("bulk-close").addEventListener("click", () => { $("bulk-bar").hidden = true; });
    $("set-edit").addEventListener("click", () => {
      if (!set) return;
      editing = !editing;
      $("set-note").textContent = "";
      drawEditor();
    });
    $("mural-y").addEventListener("input", () => {
      if (set && set.mural.blocks[block]) { set.mural.blocks[block].y = Number($("mural-y").value); paintMural(); }
    });
    $("mural-y").addEventListener("change", () => { if (set) saveMural(undefined, Number($("mural-y").value)); });
    $("mural-reset").addEventListener("click", () => { if (set) changeMural("/mural", { mural_path: null, mural_y: null, block }, true); });
    for (const b of $("mural-size").querySelectorAll("[data-size]")) {
      b.addEventListener("click", () => {
        const size = Number(b.dataset.size);
        if (!set || size === set.mural.block_size) return;
        block = 0;
        changeMural("/mural-size", { block_size: size }, true);
      });
    }
    $("set-shelf").addEventListener("click", () => { if (set) Shelf.bulkFromSet({ key: set.key, name: set.name }); });
    $("art").addEventListener("click", (e) => { if (e.target === $("art")) $("art").close(); });
  }

  Shelf.views.collections = { show: loadSets, refresh: loadSets };
  Shelf.views.set = { show: loadSet, refresh: () => loadSet(setKey) };
  document.addEventListener("DOMContentLoaded", wire);
})();
