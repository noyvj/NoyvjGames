/*
 * Run records, shared by the run report card (R4-XG-4), comparing two runs (R4-XG-3) and run notes (R4-XG-14).
 * A game takes part through an adapter (shared/run-adapters.js, or its own call):
 *
 *   NoyvjRuns.adapter("slug", (state) => ({current: run | null, past: [run, ...]}))
 *     state   the game's get_state() as a plain object, or null while the game is still loading
 *     run     {title, metrics: [{label, value, better: "higher" | "lower" | null}],
 *              series: {label, step, better: "higher" | "lower", kind: "change" | "level", values: [...]},
 *              actions: {stepNumber: "what you did"}}
 *
 * A run kept with NoyvjRuns.keep() is a copy in localStorage (12 per game), so it stays after the game starts over.
 * Notes are one line each, attached to a run or to a save code. Nothing here changes a save or is sent anywhere.
 */
(function () {
  "use strict";
  const extras = window.NoyvjExtras;
  if (!extras || window.NoyvjRuns) return;

  const slug = extras.slug;
  const NOTE_MAX = 120;
  const KEPT_MAX = 12;
  const NOTES_MAX = 100;
  const adapters = {};
  const finishing = new Set();                   // games whose adapter lists finished runs

  function state() {
    if (!window.pyodide) return null;
    let proxy;
    try {
      const get = window.pyodide.globals.get("get_state");
      if (!get) return null;
      proxy = get();
      return proxy && proxy.toJs ? proxy.toJs({ dict_converter: Object.fromEntries }) : proxy;
    } catch (e) {
      return null;
    } finally {
      if (proxy && typeof proxy.destroy === "function") proxy.destroy();
    }
  }

  function hash(text) {
    let value = 0;
    for (let i = 0; i < text.length; i += 1) value = (value * 31 + text.charCodeAt(i)) | 0;
    return (value >>> 0).toString(36);
  }
  const withId = (run, source, id) => Object.assign({ metrics: [], series: null, actions: {} }, run,
    { source, id: id || `${source}:${hash(JSON.stringify([run.title, run.metrics, run.series && run.series.values]))}` });

  const kept = () => { const list = extras.get("runs:" + slug, []); return Array.isArray(list) ? list.filter((r) => r && r.id && r.title) : []; };

  function read() {
    const fn = adapters[slug];
    if (!fn) return { current: null, past: [] };
    try {
      const out = fn(state()) || {};
      return {
        current: out.current ? withId(out.current, "now", "now") : null,
        past: (out.past || []).map((run) => withId(run, "finished")).reverse(),       // newest first
      };
    } catch (e) {
      console.warn("run records: could not read this game's runs", e);
      return { current: null, past: [] };
    }
  }

  function list() {
    const { current, past } = read();
    return (current ? [current] : []).concat(past, kept());
  }

  function keep(run) {
    const copy = Object.assign({}, run, { source: "kept", title: run.title.replace(/^This run/, "Kept run").replace(/^Your progress so far/, "Kept progress") });
    copy.id = withId({ title: copy.title, metrics: copy.metrics, series: copy.series }, "kept").id;
    extras.set("runs:" + slug, [copy].concat(kept().filter((r) => r.id !== copy.id)).slice(0, KEPT_MAX));
    return copy;
  }
  const forget = (id) => extras.set("runs:" + slug, kept().filter((r) => r.id !== id));

  const notes = () => { const all = extras.get("notes:" + slug, {}); return all && typeof all === "object" ? all : {}; };
  const note = (id) => String(notes()[id] || "");
  function setNote(id, text) {
    const all = notes();
    const value = String(text || "").replace(/\s+/g, " ").trim().slice(0, NOTE_MAX);
    delete all[id];
    if (value) all[id] = value;
    const keys = Object.keys(all);
    keys.slice(0, Math.max(0, keys.length - NOTES_MAX)).forEach((key) => delete all[key]);
    extras.set("notes:" + slug, all);
    return value;
  }
  const noteForCode = (code) => (code ? note("save:" + code) : "");

  // A labelled one-line field that saves as it is typed into.
  function noteField(id, label) {
    const row = extras.el("div", { class: "noyvj-row" });
    const inputId = "noyvj-note-" + hash(id);
    const input = extras.el("input", { type: "text", id: inputId, maxlength: String(NOTE_MAX), class: "noyvj-note" });
    input.style.flex = "1 1 14rem";
    input.value = note(id);
    const status = extras.el("span", { role: "status" });
    input.addEventListener("change", () => { setNote(id, input.value); status.textContent = input.value.trim() ? "Saved." : "Removed."; });
    row.append(extras.el("label", { for: inputId }, label), input, status);
    return row;
  }

  function saveCode() {
    try { return localStorage.getItem("savecode:" + slug) || ""; } catch (e) { return ""; }
  }

  function openSaveNote() {
    const panel = extras.dialog("Note on this save");
    const code = saveCode();
    if (!code) {
      panel.body.appendChild(extras.el("p", {}, "This game has no save on this device yet. Save from the panel at the top right, then add your note."));
      return;
    }
    panel.body.appendChild(extras.el("p", {}, `For save ${code}. The note stays on this device and also shows in the save panel.`));
    panel.body.appendChild(noteField("save:" + code, "Note"));
  }

  window.NoyvjRuns = {
    adapter: (name, fn, options) => { adapters[name] = fn; if (options && options.finishes) finishing.add(name); },
    supported: () => Boolean(adapters[slug]),
    finishes: () => finishing.has(slug),
    state, read, list, keep, forget, kept, note, setNote, noteForCode, noteField,
  };
  extras.tool({ id: "savenote", label: "Note on this save", order: 24, run: openSaveNote });
})();
