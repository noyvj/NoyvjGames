/*
 * Shared weekly challenge (planning/TODO.md Z-6): one game and one modifier per UTC week, the same for everybody,
 * read from shared/weekly-schedule.json by one loader. window.NoyvjWeekly.
 *
 * Nothing here is timed or punishing. A week's challenge is meant to take one to two hours, uses only things the game
 * already does, is taken on by the player (never forced) and can be stepped back from at any time. A missed week costs
 * nothing: there is no streak and nothing in the interface says "missed".
 *
 * PURE (no clock, no network; pass the date):
 *   isoWeek(date)              { id: "2026-W52", start: "2026-12-21", end: "2026-12-27" } for a UTC date ("YYYY-MM-DD" or Date)
 *   sanitizeSchedule(raw)      a clean { anchor, rotation: [...] } or null; a bad entry is dropped, never trusted
 *   pick(schedule, date)       the week's challenge { week, start, end, index, game, modifier, title, rules, done_when, minutes },
 *                              a pure function of the UTC date: the rotation advances one entry every Monday from the anchor
 *   next(schedule, date)       the same for the following week
 * LOADING:
 *   load(url?)                 Promise of the clean schedule (null when it cannot be read); fetched once. The default url sits
 *                              next to this script, so every page finds it
 *   current(date?)             the week's pick once loaded, else null;  forGame(game, date?) is current() only when it is that game's week
 * THIS DEVICE (localStorage["noyvj-weekly-v1"], never sent anywhere):
 *   read(), accept(week), leave(week), markDone(week, info), state(week)  -> { accepted, done }
 *   a "noyvj-weekly-change" event on document after every change
 * IN A GAME:
 *   mountBanner({ game })      the calm card in the corner of the page: the rule, how to tell it is done, a button to take it
 *                              on or step back, and the progress line the game reports with setProgress({ text, done, note })
 *
 * ?event-date=YYYY-MM-DD in the address overrides today (the same switch the hub's other date features use), for testing.
 */
(function () {
  "use strict";

  const KEY = "noyvj-weekly-v1";
  const MAX_WEEKS_KEPT = 30;
  const DATE_RE = /^\d{4}-\d{2}-\d{2}$/;
  const SLUG_RE = /^[a-z0-9-]{1,40}$/;
  const ID_RE = /^[a-z0-9_]{1,60}$/;
  const WEEK_RE = /^\d{4}-W\d{2}$/;
  const SCRIPT = document.currentScript;
  const SCRIPT_SRC = SCRIPT && SCRIPT.src ? SCRIPT.src : "";

  // ---- dates -------------------------------------------------------------------------------------

  function realDate(text) {
    if (typeof text !== "string" || !DATE_RE.test(text)) return false;
    const d = new Date(text + "T00:00:00Z");
    return !isNaN(d.getTime()) && d.toISOString().slice(0, 10) === text;
  }
  function toIso(date) {
    if (date instanceof Date) return isNaN(date.getTime()) ? "" : date.toISOString().slice(0, 10);
    return realDate(date) ? date : "";
  }
  function dayNumber(iso) { return Math.round(new Date(iso + "T00:00:00Z").getTime() / 86400000); }
  function addDays(iso, n) { return new Date((dayNumber(iso) + n) * 86400000).toISOString().slice(0, 10); }
  function mondayOf(iso) { return addDays(iso, -((new Date(iso + "T00:00:00Z").getUTCDay() + 6) % 7)); }
  function utcToday(now) {
    try {
      const forced = new URLSearchParams(location.search).get("event-date");
      if (forced && realDate(forced)) return forced;
    } catch (e) { /* no address */ }
    return (now instanceof Date ? now : new Date()).toISOString().slice(0, 10);
  }

  /** The ISO 8601 week of a UTC date: its Monday, its Sunday and a label such as "2026-W52". */
  function isoWeek(date) {
    const iso = toIso(date);
    if (!iso) return null;
    const monday = mondayOf(iso);
    const thursday = addDays(monday, 3);
    const year = Number(thursday.slice(0, 4));
    const week = Math.floor((dayNumber(thursday) - dayNumber(year + "-01-01")) / 7) + 1;
    return { id: year + "-W" + (week < 10 ? "0" : "") + week, start: monday, end: addDays(monday, 6) };
  }

  // ---- the schedule -------------------------------------------------------------------------------

  function text(value, max) { return typeof value === "string" ? value.trim().slice(0, max) : ""; }

  /** A clean { anchor, rotation } or null. The anchor must be a Monday; an entry needs a game slug, a modifier id, a title,
   *  its rule and how to tell it is done (anything else is dropped). At least one entry must survive. */
  function sanitizeSchedule(raw) {
    if (!raw || typeof raw !== "object" || raw.version !== 1 || !realDate(raw.anchor)) return null;
    if (new Date(raw.anchor + "T00:00:00Z").getUTCDay() !== 1 || !Array.isArray(raw.rotation)) return null;
    const rotation = [];
    raw.rotation.forEach((e) => {
      if (!e || typeof e !== "object" || !SLUG_RE.test(String(e.game || "")) || !ID_RE.test(String(e.modifier || ""))) return;
      const title = text(e.title, 90), rules = text(e.rules, 240), done = text(e.done_when, 240);
      if (!title || !rules || !done) return;
      const minutes = Number.isInteger(e.minutes) && e.minutes >= 10 && e.minutes <= 120 ? e.minutes : 90;
      rotation.push({ game: e.game, modifier: e.modifier, title, rules, done_when: done, minutes });
    });
    return rotation.length ? { anchor: raw.anchor, rotation } : null;
  }

  function pickIndex(schedule, iso) {
    const weeks = Math.floor((dayNumber(iso) - dayNumber(schedule.anchor)) / 7);
    const n = schedule.rotation.length;
    return ((weeks % n) + n) % n;
  }

  /** The week's challenge: a pure function of the schedule and the UTC date (the same for everybody). */
  function pick(schedule, date) {
    const iso = toIso(date);
    if (!iso || !schedule || !Array.isArray(schedule.rotation) || !schedule.rotation.length || !realDate(schedule.anchor)) return null;
    const index = pickIndex(schedule, iso);
    const week = isoWeek(iso);
    return Object.assign({ week: week.id, start: week.start, end: week.end, index }, schedule.rotation[index]);
  }

  function next(schedule, date) {
    const iso = toIso(date);
    return iso ? pick(schedule, addDays(mondayOf(iso), 7)) : null;
  }

  let loaded = null;     // the clean schedule once read
  let loading = null;    // the in-flight promise

  function defaultUrl() {
    if (SCRIPT_SRC) return SCRIPT_SRC.replace(/weekly\.js(\?.*)?$/, "weekly-schedule.json");
    return "shared/weekly-schedule.json";
  }
  function load(url) {
    if (loaded) return Promise.resolve(loaded);
    if (!loading) {
      loading = fetch(url || defaultUrl())
        .then((res) => (res.ok ? res.json() : null))
        .then((raw) => { loaded = sanitizeSchedule(raw); loading = null; return loaded; })
        .catch(() => { loading = null; return null; });
    }
    return loading;
  }
  function current(date) { return loaded ? pick(loaded, toIso(date) || utcToday()) : null; }
  function forGame(game, date) {
    const week = current(date);
    return week && week.game === game ? week : null;
  }
  function setSchedule(schedule) { loaded = sanitizeSchedule(Object.assign({ version: 1 }, schedule)); return loaded; }

  // ---- this device's record ----------------------------------------------------------------------

  function lsGet() { try { return localStorage.getItem(KEY); } catch (e) { return null; } }
  function lsSet(value) { try { localStorage.setItem(KEY, value); return true; } catch (e) { return false; } }

  /** The stored record, cleaned: { version: 1, weeks: { "2026-W52": { game, modifier, accepted, done, accepted_at, done_at } } }. */
  function read() {
    const out = { version: 1, weeks: {} };
    let raw = null;
    try { raw = JSON.parse(lsGet() || "null"); } catch (e) { raw = null; }
    if (!raw || raw.version !== 1 || !raw.weeks || typeof raw.weeks !== "object") return out;
    Object.keys(raw.weeks).forEach((id) => {
      const w = raw.weeks[id];
      if (!WEEK_RE.test(id) || !w || typeof w !== "object" || !SLUG_RE.test(String(w.game || "")) || !ID_RE.test(String(w.modifier || ""))) return;
      out.weeks[id] = {
        game: w.game, modifier: w.modifier, accepted: w.accepted === true, done: w.done === true,
        accepted_at: text(w.accepted_at, 30), done_at: text(w.done_at, 30),
      };
    });
    return out;
  }
  function write(record) {
    const ids = Object.keys(record.weeks).sort();
    ids.slice(0, Math.max(0, ids.length - MAX_WEEKS_KEPT)).forEach((id) => { delete record.weeks[id]; });
    const ok = lsSet(JSON.stringify(record));
    try { document.dispatchEvent(new CustomEvent("noyvj-weekly-change", { detail: { saved: ok } })); } catch (e) { /* no document */ }
    return ok;
  }
  function weekRecord(record, week) {
    const found = record.weeks[week.week];
    if (found && found.game === week.game && found.modifier === week.modifier) return found;
    return { game: week.game, modifier: week.modifier, accepted: false, done: false, accepted_at: "", done_at: "" };
  }
  /** { accepted, done } for a pick on this device (false and false when never touched). */
  function state(week) {
    if (!week) return { accepted: false, done: false };
    const found = weekRecord(read(), week);
    return { accepted: found.accepted, done: found.done };
  }
  function accept(week, now) {
    if (!week) return false;
    const record = read();
    const found = weekRecord(record, week);
    found.accepted = true;
    found.accepted_at = found.accepted_at || (now instanceof Date ? now : new Date()).toISOString();
    record.weeks[week.week] = found;
    return write(record);
  }
  function leave(week) {
    if (!week) return false;
    const record = read();
    const found = weekRecord(record, week);
    found.accepted = false;
    record.weeks[week.week] = found;
    return write(record);
  }
  /** Records a finished week once; later calls change nothing (returns false when it was already done). */
  function markDone(week, now) {
    if (!week) return false;
    const record = read();
    const found = weekRecord(record, week);
    if (found.done) return false;
    found.done = true;
    found.accepted = true;
    found.done_at = (now instanceof Date ? now : new Date()).toISOString();
    record.weeks[week.week] = found;
    write(record);
    return true;
  }

  // ---- the banner in a game ----------------------------------------------------------------------

  const CSS = `
    .noyvj-weekly { position: fixed; right: 12px; bottom: 12px; z-index: 590; max-width: min(24rem, calc(100vw - 24px)); box-sizing: border-box;
      max-height: 70vh; overflow-y: auto; font: 0.85rem/1.45 system-ui, -apple-system, sans-serif; color: #eef0ff; background: rgba(24, 30, 56, 0.96);
      border: 1px solid rgba(140, 160, 255, 0.4); border-radius: 12px; box-shadow: 0 4px 18px rgba(0, 0, 0, 0.35); text-align: left; }
    .noyvj-weekly[hidden] { display: none !important; }
    .noyvj-weekly-toggle { display: flex; align-items: center; gap: 0.5rem; width: 100%; min-height: 44px; padding: 0.4rem 0.8rem; box-sizing: border-box;
      border: 0; background: transparent; color: inherit; font: inherit; font-weight: 600; text-align: left; cursor: pointer; border-radius: 12px; }
    .noyvj-weekly-toggle:focus-visible, .noyvj-weekly-action:focus-visible { outline: 3px solid #ffd666; outline-offset: 2px; }
    .noyvj-weekly-label { flex: 1 1 auto; min-width: 0; overflow-wrap: anywhere; }
    .noyvj-weekly-mark { flex: 0 0 auto; font-weight: 700; }
    .noyvj-weekly-panel { padding: 0 0.8rem 0.7rem; }
    .noyvj-weekly-panel p { margin: 0 0 0.45rem; }
    .noyvj-weekly-meta { font-size: 0.78rem; opacity: 0.85; }
    .noyvj-weekly-progress { font-weight: 600; }
    .noyvj-weekly-action { min-height: 44px; min-width: 44px; padding: 0.4rem 0.9rem; border-radius: 8px; border: 1px solid rgba(140, 160, 255, 0.55);
      background: rgba(58, 78, 168, 0.55); color: #eef0ff; font: inherit; font-weight: 600; cursor: pointer; margin-right: 0.4rem; }
    .noyvj-weekly-action.noyvj-weekly-quiet { background: transparent; }
    html[data-theme="light"] .noyvj-weekly { background: #f4f7ff; color: #1b2340; border-color: rgba(70, 95, 170, 0.5); }
    html[data-theme="light"] .noyvj-weekly-action { background: #dfe7ff; color: #1b2340; border-color: rgba(70, 95, 170, 0.6); }
    html[data-theme="light"] .noyvj-weekly-toggle:focus-visible, html[data-theme="light"] .noyvj-weekly-action:focus-visible { outline-color: #8a4b00; }
  `;

  function el(tag, className, content) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (content !== undefined) node.textContent = content;
    return node;
  }

  /** Mounts the card for `game` once the schedule says it is that game's week. Returns the handle (or null when it is not).
   *  opts: { game, date?, openKey? }. The handle has setProgress({ text, done, note }), refresh(), destroy(). */
  const banners = {};   // game -> the mounted handle

  function mountBanner(opts) {
    const game = typeof opts === "string" ? opts : opts && opts.game;
    const week = forGame(game, opts && opts.date);
    const existing = document.getElementById("noyvj-weekly-banner");
    if (existing) existing.remove();
    delete banners[game];
    if (!week) return null;
    if (!document.getElementById("noyvj-weekly-styles")) {
      const style = el("style");
      style.id = "noyvj-weekly-styles";
      style.textContent = CSS;
      document.head.appendChild(style);
    }
    const openKey = "noyvj-weekly-open:" + week.week;
    let open;
    const desktop = window.NOYVJ_LAYOUT === "pc";   // the Desktop layout keeps its main buttons under this corner, so the card starts folded there
    try { const saved = localStorage.getItem(openKey); open = saved === null ? window.innerWidth >= 700 && !desktop : saved === "1"; } catch (e) { open = !desktop; }

    const root = el("aside", "noyvj-weekly");
    root.id = "noyvj-weekly-banner";
    root.setAttribute("aria-label", "Weekly challenge");
    root.dataset.testid = "weekly-banner";
    const toggle = el("button", "noyvj-weekly-toggle");
    toggle.type = "button";
    toggle.setAttribute("aria-controls", "noyvj-weekly-panel");
    const label = el("span", "noyvj-weekly-label", "Weekly challenge: " + week.title);
    const mark = el("span", "noyvj-weekly-mark");
    mark.setAttribute("aria-hidden", "true");
    toggle.append(label, mark);
    const panel = el("div", "noyvj-weekly-panel");
    panel.id = "noyvj-weekly-panel";
    const rules = el("p", "", week.rules);
    const doneWhen = el("p", "noyvj-weekly-meta", "Done when: " + week.done_when);
    const meta = el("p", "noyvj-weekly-meta", "About " + week.minutes + " minutes, this week only (week of " + week.start +
      "). Nothing is timed and nothing is lost if you leave it.");
    const progress = el("p", "noyvj-weekly-progress");
    progress.setAttribute("role", "status");
    const note = el("p", "noyvj-weekly-meta");
    const actions = el("div", "noyvj-weekly-actions");
    const take = el("button", "noyvj-weekly-action", "Take it on");
    take.type = "button";
    const stepBack = el("button", "noyvj-weekly-action noyvj-weekly-quiet", "Step back");
    stepBack.type = "button";
    actions.append(take, stepBack);
    panel.append(rules, doneWhen, meta, progress, note, actions);
    root.append(toggle, panel);
    document.body.appendChild(root);

    const status = { text: "", done: false, note: "" };
    function paint() {
      const s = state(week);
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
      panel.hidden = !open;
      mark.textContent = s.done ? "✓ Done" : s.accepted ? "● On" : open ? "▲" : "▼";
      take.hidden = s.accepted || s.done;
      stepBack.hidden = !s.accepted || s.done;
      progress.textContent = s.done ? "✓ Done this week. Well played; there is nothing more to do." : s.accepted ? (status.text || "Taken on. Play as usual; the card tells you when it is done.") : "Not taken on yet. Play as usual if you would rather not.";
      note.textContent = status.note || "";
      note.hidden = !status.note;
    }
    function setOpen(value) {
      open = value;
      try { localStorage.setItem(openKey, open ? "1" : "0"); } catch (e) { /* convenience only */ }
      paint();
    }
    toggle.addEventListener("click", () => setOpen(!open));
    root.addEventListener("keydown", (ev) => { if (ev.key === "Escape" && open) { setOpen(false); toggle.focus(); } });
    // The pressed button hides itself, so focus moves to the card's own heading button (never lost to the page body).
    take.addEventListener("click", () => { accept(week); paint(); toggle.focus(); });
    stepBack.addEventListener("click", () => { leave(week); paint(); toggle.focus(); });
    const onChange = () => paint();
    document.addEventListener("noyvj-weekly-change", onChange);
    paint();
    const handle = {
      week,
      root,
      setProgress(next) {
        status.text = text(next && next.text, 200);
        status.note = text(next && next.note, 200);
        status.done = !!(next && next.done);
        paint();
      },
      refresh: paint,
      destroy() { document.removeEventListener("noyvj-weekly-change", onChange); root.remove(); delete banners[game]; },
    };
    banners[game] = handle;
    return handle;
  }

  // ---- for Python games (every call takes and returns plain strings, numbers and booleans) -----------

  /** JSON text for the game's week on this device: { week, modifier, title, accepted, done }, or "" when it is not that game's week
   *  (or the schedule has not loaded). */
  function statusJson(game) {
    const week = forGame(game);
    if (!week) return "";
    const s = state(week);
    return JSON.stringify({ week: week.week, modifier: week.modifier, title: week.title, accepted: s.accepted, done: s.done });
  }
  /** Shows (mounting it the first time) the card with the game's progress line; true when the card is up. */
  function report(game, progressText, done, noteText) {
    const handle = banners[game] || mountBanner(game);
    if (!handle) return false;
    handle.setProgress({ text: progressText, done: !!done, note: noteText });
    return true;
  }
  /** Records the game's week as done on this device (once); true the first time. */
  function finish(game) { return markDone(forGame(game)); }

  window.NoyvjWeekly = {
    KEY, isoWeek, sanitizeSchedule, pick, next, load, current, forGame, setSchedule, utcToday,
    read, state, accept, leave, markDone, mountBanner, addDays, statusJson, report, finish,
    currentSchedule: () => loaded,
  };
})();
