/*
 * Movie shelf, shared part: talking to the backend, building elements (textContent only, never HTML
 * strings, because titles come from TMDB and from imported files), stars, the flip card and the tabs.
 * shelf-feed.js and shelf-library.js hang their views on window.Shelf.
 */
(function () {
  "use strict";
  const API_BASE = "https://noyvjgames.fastapicloud.dev";
  const TOKEN_KEY = "hub_bearer_token";
  const VIEWS = ["discover", "search", "want", "shelf", "mine", "custom", "collections", "set", "more", "den"];
  const TAB_OF = { mine: "shelf", custom: "shelf", collections: "shelf", set: "shelf", den: "shelf" };

  const Shelf = (window.Shelf = { views: {}, keySet: null, detailsMissing: 0, current: "", listeners: [], listenViews: [] });
  const $ = (Shelf.$ = (id) => document.getElementById(id));

  const lsGet = (k) => { try { return localStorage.getItem(k); } catch (e) { return null; } };
  Shelf.lsGet = lsGet;
  Shelf.lsSet = (k, v) => { try { localStorage.setItem(k, v); } catch (e) { /* convenience only */ } };

  Shelf.api = async function (path, opts) {
    const o = opts || {};
    let url = API_BASE + "/shelf" + path;
    if (o.params) {
      const q = new URLSearchParams();
      for (const [k, v] of Object.entries(o.params)) if (v !== null && v !== undefined && v !== "") q.set(k, v);
      if ([...q].length) url += "?" + q;
    }
    const headers = { Authorization: "Bearer " + (lsGet(TOKEN_KEY) || "") };
    let body = o.raw;
    if (body !== undefined) headers["Content-Type"] = "application/octet-stream";
    else if (o.json !== undefined) { body = JSON.stringify(o.json); headers["Content-Type"] = "application/json"; }
    let res;
    try {
      // keepalive lets a swipe that was just made still reach the server if the page is closed.
      res = await fetch(url, { method: o.method || "GET", headers, body, cache: "no-store", keepalive: Boolean(o.keepalive) });
    } catch (e) {
      throw Object.assign(new Error("Couldn't reach the server."), { status: 0 });
    }
    let data = null;
    try { data = await res.json(); } catch (e) { data = null; }
    if (!res.ok) {
      let message = data && typeof data.detail === "string" ? data.detail : "That didn't work (" + res.status + ").";
      if (res.status === 401) message = "Your session has ended. Reload the page to sign in again.";
      throw Object.assign(new Error(message), {
        status: res.status, retryAfter: Number(res.headers.get("retry-after")) || 0,
      });
    }
    return data;
  };

  Shelf.el = function (tag, attrs, ...children) {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v === null || v === undefined || v === false) continue;
      if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
      else if (k === "class") node.className = v;
      else if (k === "text") node.textContent = v;
      else node.setAttribute(k, v === true ? "" : v);
    }
    for (const child of children.flat()) {
      if (child === null || child === undefined || child === false) continue;
      node.append(child instanceof Node ? child : document.createTextNode(String(child)));
    }
    return node;
  };
  const el = Shelf.el;

  Shelf.button = (label, onclick, attrs) => el("button", { type: "button", onclick, ...(attrs || {}) }, label);

  const POSTER_PATH = /^\/[A-Za-z0-9._-]+$/;
  Shelf.posterUrl = (path, size) => (path && POSTER_PATH.test(path) ? "https://image.tmdb.org/t/p/" + size + path : "");

  /* A poster, or the title on a plain card when there is none or it will not load. */
  Shelf.poster = function (movie, size, attrs) {
    const fallback = () => el("span", { class: "no-poster" }, movie.title);
    const src = Shelf.posterUrl(movie.poster_path, size);
    if (!src) return fallback();
    const img = el("img", { src, alt: "Poster of " + movie.title, loading: "lazy", draggable: "false", ...(attrs || {}) });
    img.addEventListener("error", () => img.replaceWith(fallback()), { once: true });
    return img;
  };

  let toastTimer = 0;
  Shelf.toast = function (message) {
    const box = $("toast");
    box.textContent = message;
    box.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { box.classList.remove("show"); box.textContent = ""; }, 4000);
  };

  Shelf.problem = function (error, retry) {
    $("problem-text").textContent = error.message;
    $("problem").hidden = false;
    $("retry-btn").onclick = () => { $("problem").hidden = true; retry(); };
  };

  Shelf.yearText = (m) => (m.year ? String(m.year) : "year unknown");
  Shelf.shortDate = (iso) => {
    const d = new Date(iso);
    return Number.isNaN(d.getTime()) ? "" : d.toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
  };

  /* Stars, optional, in halves: press a star for that many, press it again for half less, a third time to clear. */
  Shelf.stars = function (value, onChange) {
    let current = value || 0;
    const box = el("div", { class: "stars", role: "group", "aria-label": "Your stars" });
    const readout = el("span", { class: "muted stars-readout" });
    const buttons = [1, 2, 3, 4, 5].map((n) => Shelf.button("★", () => {
      current = current === n ? n - 0.5 : current === n - 0.5 ? 0 : n;
      paint();
      onChange(current || null);
    }, { "aria-label": n + (n === 1 ? " star" : " stars"), class: "star" }));
    function paint() {
      buttons.forEach((b, i) => {
        b.classList.toggle("full", current >= i + 1);
        b.classList.toggle("half", current === i + 0.5);
        b.setAttribute("aria-pressed", String(current >= i + 0.5));
      });
      readout.textContent = current ? current + " of 5" : "no stars";
    }
    box.append(...buttons, readout);
    paint();
    return box;
  };

  Shelf.saveStars = async function (itemId, stars) {
    try {
      const out = await Shelf.api("/items/" + itemId, { method: "PATCH", json: { stars } });
      Shelf.changed();
      return out.item;
    } catch (e) { Shelf.toast(e.message); return null; }
  };

  const ACTION_DONE = { seen: "Marked as seen", want: "Added to watch", unsure: "Saved as not sure",
    hide: "Hidden", unhide: "Back in the feed", remove: "Removed" };

  /* One button press on a movie from a list, search or the card (the feed has its own queue). */
  Shelf.act = async function (action, movie) {
    const json = { action };
    if (movie.id) json.item_id = movie.id; else json.tmdb_id = movie.tmdb_id;
    try {
      const out = await Shelf.api("/actions", { method: "POST", json });
      Shelf.toast(ACTION_DONE[action] + (action === "hide" && out.hidden_days ? " for " + out.hidden_days + " days" : "") + ": " + movie.title);
      if (Shelf.acted) Shelf.acted(out.item);
      for (const listen of Shelf.listeners) listen(out.item);
      Shelf.changed();
      return out.item;
    } catch (e) { Shelf.toast(e.message); return null; }
  };

  Shelf.changed = function () {
    const view = Shelf.views[Shelf.current];
    if (view && view.refresh) view.refresh();
  };

  // ------------------------------------------------------------------------------------ the flip card

  const STATUS_WORDS = { seen: "On your shelf", want: "On your to watch list", unsure: "Marked not sure", hidden: "Hidden" };
  Shelf.STATUS_WORDS = STATUS_WORDS;

  function availability(data) {
    const order = lsGet("shelf-region") === "AU" ? ["AU", "US"] : ["US", "AU"];
    const names = { US: "United States", AU: "Australia" };
    return el("div", { class: "avail" }, order.map((region) => {
      const a = data[region] || { stream: [], rent: [], buy: [] };
      const lines = [["Streaming", a.stream], ["Rent", a.rent], ["Buy", a.buy]].filter(([, list]) => list && list.length);
      return el("div", { "data-region": region },
        el("h4", {}, names[region]),
        lines.length ? lines.map(([label, list]) => el("p", {}, el("b", {}, label + ": "), list.join(", ")))
          : el("p", { class: "muted" }, "No services listed."),
        a.link ? el("a", { href: a.link, target: "_blank", rel: "noopener noreferrer" }, "All options on TMDB") : null);
    }), el("p", { class: "muted" }, "Where to watch: data from JustWatch."));
  }

  let dialogRun = 0;

  /* movie: {tmdb_id, title, year, poster_path, genres, overview?} plus item (the shelf row) when there is one.
     onAction, when given (the feed), takes a button press instead: the card closes and counts as a swipe. */
  Shelf.openMovie = function (movie, item, startOnBack, onAction) {
    const dialog = $("movie");
    const run = ++dialogRun;
    let row = item || null;
    let details = null;
    let problem = "";
    const inner = el("div", { class: "flip-inner" });
    const front = el("div", { class: "face front" });
    const back = el("div", { class: "face back" });
    inner.append(front, back);

    function turn(toBack) {
      inner.classList.toggle("flipped", toBack);
      front.inert = toBack;
      back.inert = !toBack;
    }
    async function press(action) {
      if (onAction) { dialog.close(); onAction(action); return; }
      const next = await Shelf.act(action, row && row.id ? row : movie);
      if (!next || run !== dialogRun) return;
      row = next;
      if (action === "remove") dialog.close(); else drawBack();
    }
    function drawBack() {
      const m = details || movie;
      const status = row && row.status;
      const actions = el("div", { class: "row" },
        status !== "seen" ? Shelf.button("Seen it", () => press("seen"), { class: "primary" }) : null,
        status !== "want" ? Shelf.button("Want to watch", () => press("want")) : null,
        status !== "unsure" && status !== "seen" ? Shelf.button("Not sure", () => press("unsure")) : null,
        status === "hidden" ? Shelf.button("Unhide", () => press("unhide")) : null,
        status !== "hidden" && status !== "seen" ? Shelf.button("Hide", () => press("hide")) : null,
        Shelf.button("Put on a shelf", () => Shelf.pickShelf(row && row.id ? row : movie)),
        status ? Shelf.button("Remove", () => press("remove"), { class: "danger" }) : null);
      back.replaceChildren(
        el("div", { class: "back-top" },
          Shelf.button("Turn over", () => turn(false)),
          Shelf.button("Close", () => dialog.close())),
        el("h3", {}, m.title + " (" + Shelf.yearText(m) + ")"),
        el("p", { class: "muted" }, [m.runtime ? m.runtime + " min" : "", (m.genres || []).join(", ")].filter(Boolean).join(" · ")),
        status ? el("p", { class: "badge" }, STATUS_WORDS[status]) : "",
        status === "seen" ? Shelf.stars(row.stars, async (stars) => { row = (await Shelf.saveStars(row.id, stars)) || row; }) : "",
        actions,
        m.overview ? el("p", {}, m.overview) : "",
        details && details.directors.length ? el("p", {}, el("b", {}, "Director: "), details.directors.join(", ")) : "",
        details && details.cast.length ? el("p", {}, el("b", {}, "Cast: "), details.cast.join(", ")) : "",
        details ? availability(details.availability) : el("p", { class: "muted", role: "status" }, problem || "Loading details…"));
    }

    front.append(
      el("button", { type: "button", class: "poster-turn", "aria-label": "Turn over: details of " + movie.title, onclick: () => turn(true) },
        Shelf.poster(movie, "w500", { loading: "eager" })),
      el("div", { class: "row center" },
        Shelf.button("Details", () => turn(true)),
        Shelf.button("Close", () => dialog.close())));
    drawBack();
    turn(Boolean(startOnBack));
    dialog.replaceChildren(el("div", { class: "flip" }, inner));
    if (!dialog.open) dialog.showModal();

    const tmdbId = movie.tmdb_id;
    if (!tmdbId) return;
    Shelf.api("/movie/" + tmdbId).then((data) => {
      if (run !== dialogRun) return;
      details = data.movie;
      row = data.item || row;
      drawBack();
    }).catch((e) => {
      if (run !== dialogRun) return;
      problem = e.message;
      drawBack();
    });
  };

  // ------------------------------------------------------------------------------------ tabs, start-up

  /* "#shelf", "#more" and so on; a set's own shelf is "#set/<key>", a hand-arranged one "#custom/<id>". */
  Shelf.show = function (address) {
    let [name, arg] = String(address || "").split("/");
    if (!VIEWS.includes(name) || ((name === "set" || name === "custom") && !arg)) { name = "discover"; arg = ""; }
    Shelf.current = name;
    for (const v of VIEWS) $("view-" + v).hidden = v !== name;
    for (const b of document.querySelectorAll("#tabs button")) {
      if (b.dataset.view === (TAB_OF[name] || name)) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current");
    }
    const hash = "#" + name + (arg ? "/" + arg : "");
    if (location.hash !== hash) history.replaceState(null, "", hash);
    if (Shelf.onShow) Shelf.onShow(name);
    for (const listen of Shelf.listenViews) listen(name);
    const view = Shelf.views[name];
    if (view && view.show) view.show(arg);
  };

  /* Films saved while TMDB was unreachable get their full details a few at a time. */
  let backfilling = false;
  Shelf.backfill = async function () {
    if (backfilling || !Shelf.keySet) return;
    backfilling = true;
    try {
      for (;;) {
        const out = await Shelf.api("/enrich", { method: "POST", json: { limit: 5 } });
        if (out.retry_after) { await Shelf.sleep(out.retry_after); continue; }
        if (!out.remaining || !out.filled) break;
      }
    } catch (e) { /* tried again on the next visit */ }
    backfilling = false;
  };
  Shelf.sleep = (seconds) => new Promise((r) => setTimeout(r, seconds * 1000));

  async function start() {
    let status;
    try {
      status = await Shelf.api("/status");
    } catch (e) {
      Shelf.problem(e, start);
      return;
    }
    Shelf.keySet = status.tmdb_key_set;
    $("key-notice").hidden = status.tmdb_key_set;
    Shelf.show(location.hash.slice(1) || "discover");
    if (status.details_missing) Shelf.backfill();
  }

  function boot() {
    for (const b of document.querySelectorAll("#tabs button")) b.addEventListener("click", () => Shelf.show(b.dataset.view));
    window.addEventListener("hashchange", () => Shelf.show(location.hash.slice(1)));
    $("movie").addEventListener("click", (e) => { if (e.target === $("movie")) $("movie").close(); });
    // Nothing is asked of the server until the owner gate has let the page open.
    const root = document.documentElement;
    if (!root.classList.contains("owner-locked")) { start(); return; }
    const watch = new MutationObserver(() => {
      if (!root.classList.contains("owner-locked")) { watch.disconnect(); start(); }
    });
    watch.observe(root, { attributes: true, attributeFilter: ["class"] });
  }
  // Deferred scripts run in order, so the others have registered their views by DOMContentLoaded.
  document.addEventListener("DOMContentLoaded", boot);
})();
