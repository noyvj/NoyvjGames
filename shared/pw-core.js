/*
 * The base of the "made for you" features (planning/TODO-NEXT.md section PW), used by the hub pages and by every game
 * (shared/site-extras.js loads it). It holds four small things and nothing else:
 *
 *   NoyvjPW.get(key, fallback) / set(key, value)   localStorage "noyvj-extras:pw-<key>" (JSON)
 *   NoyvjPW.el(tag, attrs, text) / ready(fn)
 *   NoyvjPW.notice(id, {heading, text, node, actions, onClose}) / clear(id)
 *                                                  a quiet card in the bottom-left corner: never a dialog, never
 *                                                  takes focus, always has a close button
 *   NoyvjPW.ledger() / totals() / rankFor(n)       what this device has seen you do: earned achievement ids, levels
 *                                                  finished and actions taken per game (localStorage "noyvj-ledger")
 *
 * Nothing here is timed, nothing is part of a save and nothing is sent anywhere.
 */
(function () {
  "use strict";
  if (window.NoyvjPW) return;

  const PREFIX = "noyvj-extras:pw-";
  const LEDGER_KEY = "noyvj-ledger";
  const ID_RE = /^[A-Za-z0-9_.:-]{1,80}$/;
  const SLUG_RE = /^[a-z0-9][a-z0-9-]{0,63}$/;
  const memory = {};

  function read(key) {
    try { return localStorage.getItem(key); } catch (e) { return key in memory ? memory[key] : null; }
  }
  function write(key, value) {
    memory[key] = value;
    try { localStorage.setItem(key, value); } catch (e) { /* kept for this visit only */ }
  }
  function get(key, fallback) {
    const raw = read(PREFIX + key);
    if (raw === null || raw === undefined) return fallback;
    try { return JSON.parse(raw); } catch (e) { return fallback; }
  }
  const set = (key, value) => write(PREFIX + key, JSON.stringify(value));

  function el(tag, attrs, text) {
    const node = document.createElement(tag);
    Object.keys(attrs || {}).forEach((name) => node.setAttribute(name, attrs[name]));
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
  }
  function ready(fn) {
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", () => fn(), { once: true });
    else fn();
  }

  // ---- the card stack ------------------------------------------------------------------------------------------

  function style() {
    if (document.getElementById("noyvj-pw-style")) return;
    const node = el("style", { id: "noyvj-pw-style" });
    node.textContent = `
      .noyvj-pw-stack { position: fixed; left: 8px; bottom: calc(var(--mobile-dock-clearance, 0px) + 3.6rem); z-index: 850;
        display: flex; flex-direction: column; gap: 8px; width: min(20rem, calc(100vw - 16px)); max-height: 60vh;
        overflow-y: auto; pointer-events: none; }
      .noyvj-pw-card { pointer-events: auto; box-sizing: border-box; padding: 0.55rem 0.7rem; border-radius: 12px;
        border: 1px solid rgba(140, 160, 255, 0.5); background: #171a2b; color: #eaeaf0; font-size: 0.85rem;
        line-height: 1.4; text-align: left; box-shadow: 0 6px 22px rgba(0, 0, 0, 0.45); overflow-wrap: break-word; }
      .noyvj-pw-head { display: flex; gap: 0.5rem; align-items: center; justify-content: space-between; }
      .noyvj-pw-head strong { font-size: 0.9rem; }
      .noyvj-pw-card p { margin: 0.25rem 0; }
      .noyvj-pw-actions { display: flex; flex-wrap: wrap; gap: 0.4rem; margin-top: 0.35rem; }
      .noyvj-pw-card button, .noyvj-pw-card input, .noyvj-pw-card select { font: inherit; box-sizing: border-box;
        min-height: 44px; min-width: 44px; margin: 0; padding: 0.3rem 0.65rem; border-radius: 9px; width: auto;
        max-width: 100%; border: 1px solid rgba(140, 160, 255, 0.5); background: #252a45; color: inherit; box-shadow: none; }
      .noyvj-pw-card button { cursor: pointer; }
      html[data-theme="light"] .noyvj-pw-card { background: #ffffff; color: #1b2033; border-color: rgba(70, 95, 170, 0.45); }
      html[data-theme="light"] .noyvj-pw-card button, html[data-theme="light"] .noyvj-pw-card input,
      html[data-theme="light"] .noyvj-pw-card select { background: #e7ecfb; color: #1b2033; }
      dialog.noyvj-dialog .noyvj-row[hidden] { display: none; }
      .noyvj-pw-card[data-frame="dotted"] { border: 3px dotted #9fb4ff; }
      .noyvj-pw-card[data-frame="double"] { border: 6px double #9fb4ff; }
      .noyvj-pw-card[data-frame="gold"] { border: 3px solid #e0c24c; box-shadow: 0 0 0 1px #6b5a16, 0 6px 22px rgba(0, 0, 0, 0.45); }
      .noyvj-room { border: 1px solid currentColor; border-radius: 10px; margin: 0.4rem 0; padding: 0.4rem 0.6rem; min-width: 0; }
      .noyvj-room input { box-sizing: border-box; width: 100%; min-height: 44px; font: inherit; }
      .noyvj-room-words { display: flex; flex-wrap: wrap; gap: 0.3rem; margin: 0.3rem 0; }
      .noyvj-room-words button, .noyvj-room-leave { min-height: 44px; min-width: 44px; margin: 0; }
      .noyvj-pw-pin { display: inline-block; margin-right: 0.35rem; padding: 0 0.3rem; border-radius: 6px; border: 1px solid currentColor;
        font-size: 0.75rem; }
      .noyvj-pw-pin[data-gold] { background: #e0c24c; color: #241d02; border-color: #e0c24c; }
      @media print { .noyvj-pw-stack { display: none !important; } }`;
    document.head.appendChild(node);
  }

  function stack() {
    let node = document.querySelector(".noyvj-pw-stack");
    if (!node) {
      style();
      node = el("div", { class: "noyvj-pw-stack" });
      document.body.appendChild(node);
    }
    return node;
  }

  // R4-PW-13: the only things a kind note can say (app/kindness.py NOTES holds the same ids).
  const KIND_NOTES = { proud: "Nice work out there.", thinking: "Thinking of you.", well_done: "That was a good one.",
    have_fun: "Have fun today.", no_rush: "No rush. Play when you like.", good_luck: "Good luck on the tricky one." };

  // R4-PW-16: a frame for these cards, unlocked by finishing games (corner.js). Only the names listed here exist.
  const FRAMES = ["plain", "dotted", "double", "gold"];
  const frame = () => (FRAMES.indexOf(get("frame", "plain")) >= 0 ? get("frame", "plain") : "plain");

  const cards = new Map();
  function clear(id) {
    const card = cards.get(id);
    if (!card) return;
    cards.delete(id);
    card.remove();
  }
  function notice(id, options) {
    const o = options || {};
    clear(id);
    const card = el("section", { class: "noyvj-pw-card", role: "region", "aria-label": o.heading || "Note", "data-notice": id,
      "data-frame": frame() });
    const head = el("div", { class: "noyvj-pw-head" });
    const pin = get("pin", null);
    const title = el("strong", {}, o.heading || "Note");
    if (pin && typeof pin.text === "string") {
      const badge = el("span", { class: "noyvj-pw-pin", "aria-hidden": "true" }, pin.text.slice(0, 2));
      if (pin.gold) badge.setAttribute("data-gold", "");
      title.prepend(badge);
    }
    head.appendChild(title);
    const close = el("button", { type: "button", class: "noyvj-pw-close", "aria-label": `Close: ${o.heading || "note"}` }, "\u00d7");
    close.addEventListener("click", () => { clear(id); if (o.onClose) o.onClose(); });
    head.appendChild(close);
    card.appendChild(head);
    if (o.text) card.appendChild(el("p", { class: "noyvj-pw-text", role: "status" }, o.text));
    if (o.node) card.appendChild(o.node);
    if (o.actions && o.actions.length) {
      const row = el("div", { class: "noyvj-pw-actions" });
      o.actions.forEach((action) => {
        const button = el("button", { type: "button" }, action.label);
        button.addEventListener("click", () => { if (!action.keep) clear(id); if (action.run) action.run(); });
        row.appendChild(button);
      });
      card.appendChild(row);
    }
    cards.set(id, card);
    stack().appendChild(card);
    document.dispatchEvent(new CustomEvent("noyvj-pw-notice", { detail: { id, card } }));
    return card;
  }

  // ---- the progress ledger -------------------------------------------------------------------------------------

  function ledger() {
    let data = null;
    try { data = JSON.parse(read(LEDGER_KEY) || "null"); } catch (e) { data = null; }
    return data && typeof data === "object" && data.games && typeof data.games === "object" ? data : { games: {} };
  }
  const count = (value) => (Number.isFinite(value) && value > 0 ? Math.floor(value) : 0);
  function entry(data, slug) {
    const old = data.games[slug] && typeof data.games[slug] === "object" ? data.games[slug] : {};
    return {
      earned: Array.isArray(old.earned) ? old.earned.filter((id) => typeof id === "string") : [],
      total: count(old.total), actions: count(old.actions), levels: count(old.levels),
      care: old.care && typeof old.care === "object" ? Object.assign({}, old.care) : {},
    };
  }
  /** Add to one game's record. patch: {earned: [ids], total, actions, levels, care: {key: n}}; earned ids and care
   *  counts only ever go up. */
  function record(slug, patch) {
    if (!SLUG_RE.test(slug || "") || !get("count", true)) return null;
    const data = ledger();
    const mine = entry(data, slug);
    if (Array.isArray(patch.earned)) {
      const all = new Set(mine.earned);
      patch.earned.forEach((id) => { if (typeof id === "string" && ID_RE.test(id)) all.add(id); });
      mine.earned = Array.from(all).slice(0, 400);
    }
    if (patch.total !== undefined) mine.total = count(patch.total);
    // Care counts are a high-water mark, so loading an older save never counts help twice.
    Object.keys(patch.care || {}).forEach((key) => { if (ID_RE.test(key)) mine.care[key] = Math.max(count(mine.care[key]), count(patch.care[key])); });
    mine.actions += count(patch.actions);
    mine.levels += count(patch.levels);
    data.games[slug] = mine;
    write(LEDGER_KEY, JSON.stringify(data));
    return mine;
  }
  const game = (slug) => entry(ledger(), slug);
  function forget() {
    memory[LEDGER_KEY] = null;
    try { localStorage.removeItem(LEDGER_KEY); } catch (e) { /* nothing to forget */ }
  }
  function totals() {
    const data = ledger();
    const out = { earned: 0, actions: 0, levels: 0, games: 0 };
    Object.keys(data.games).forEach((slug) => {
      const mine = entry(data, slug);
      out.earned += mine.earned.length;
      out.actions += mine.actions;
      out.levels += mine.levels;
      if (mine.earned.length || mine.actions || mine.levels) out.games += 1;
    });
    return out;
  }

  // ---- account titles (R4-PW-9) ----------------------------------------------------------------------------------

  const RANKS = [[0, "Visitor"], [5, "Regular"], [20, "Tinkerer"], [50, "Pathfinder"], [100, "Keeper"],
    [200, "Warden"], [350, "Archivist"], [550, "Luminary"], [800, "Legend of the Ring"]];
  function rankFor(earned) {
    const n = count(earned);
    let index = 0;
    RANKS.forEach(([at], i) => { if (n >= at) index = i; });
    const next = RANKS[index + 1];
    return { title: RANKS[index][1], level: index + 1, at: RANKS[index][0],
      next: next ? { title: next[1], at: next[0], need: next[0] - n } : null };
  }

  if (window.NoyvjExtras) ready(style);

  // ---- the comfort ticks (R4-PW-20) ----------------------------------------------------------------------------

  const PLAIN_KEY = "noyvj-extras:plain";
  const COMFORT = [["bigText", "Larger text"], ["motion", "Less motion"], ["contrast", "Higher contrast"], ["words", "Simple words"]];
  function comfortOn(name) {
    if (name === "words") return read(PLAIN_KEY) === "true";
    return Boolean(window.NoyvjReadable && window.NoyvjReadable.on(name));
  }
  function setComfort(name, on) {
    if (name === "words") {
      write(PLAIN_KEY, on ? "true" : "false");
      if (window.NoyvjPlain) window.NoyvjPlain.apply();
    } else if (window.NoyvjReadable) window.NoyvjReadable.set(name, on);
  }
  /** The four ticks as one list; they apply straight away, on every page and in every game on this device. */
  function comfortList() {
    const box = el("div", { class: "noyvj-comfort", role: "group", "aria-label": "Comfort settings" });
    COMFORT.forEach(([name, label]) => {
      const row = el("label", { class: "noyvj-comfort-row" });
      row.style.display = "flex";
      row.style.gap = "0.55rem";
      row.style.alignItems = "center";
      row.style.minHeight = "44px";
      const tick = el("input", { type: "checkbox", "data-comfort": name });
      tick.style.width = "1.3rem";
      tick.style.height = "1.3rem";
      tick.style.flex = "0 0 auto";
      tick.checked = comfortOn(name);
      tick.addEventListener("change", () => setComfort(name, tick.checked));
      row.append(tick, el("span", {}, label));
      box.appendChild(row);
    });
    return box;
  }

  // ---- how I play (R4-PW-8) ------------------------------------------------------------------------------------

  // Each preset is a plain list of the same switches a player can flip one by one. null = remove the setting
  // (its ordinary default). "hints" is each game's own hint ladder.
  const PRESETS = {
    calm: { label: "Calm", about: "Less motion, no sound, no offers or goal boxes, warm colours late at night.",
      keys: { "sfx_enabled": null, "hub_reduced_motion": "true", "next-up-chip": "off", "noyvj-night:mode": "auto",
        "noyvj-extras:pw-goals3": "false", "noyvj-extras:pw-overlay": "false", "noyvj-extras:pw-stuck": "false",
        "noyvj-extras:pw-stopping": "true" }, hints: "on" },
    collector: { label: "Collector", about: "Goals, the next achievement and this visit's progress in view, with sound.",
      keys: { "sfx_enabled": "true", "hub_reduced_motion": null, "lite-mode": "false", "next-up-chip": "on",
        "noyvj-extras:pw-goals3": "true", "noyvj-extras:pw-overlay": "true", "noyvj-extras:pw-stuck": "true",
        "noyvj-extras:pw-stopping": "true" }, hints: "on" },
    speed: { label: "Speed", about: "No animation or sound, no hints and no interruptions.",
      keys: { "sfx_enabled": null, "hub_reduced_motion": "true", "lite-mode": "true", "next-up-chip": "on",
        "noyvj-extras:pw-goals3": "false", "noyvj-extras:pw-overlay": "false", "noyvj-extras:pw-stuck": "false",
        "noyvj-extras:pw-stopping": "false" }, hints: "off" },
  };

  function writeKey(key, value) {
    try {
      if (value === null) localStorage.removeItem(key);
      else localStorage.setItem(key, value);
    } catch (e) { memory[key] = value; }
  }
  // Settings other scripts can show straight away; the rest take effect the next time a page opens.
  function applyLive() {
    if (window.NoyvjReadable) window.NoyvjReadable.refresh();
    if (window.NoyvjLite && read("lite-mode") !== null) window.NoyvjLite.set(read("lite-mode") === "true");
    if (window.NoyvjSfx && window.NoyvjSfx.setEnabled) window.NoyvjSfx.setEnabled(read("sfx_enabled") === "true");
    document.dispatchEvent(new CustomEvent("noyvj-pw-preset"));
  }
  /** Flip every switch for one preset. slugs: the games whose hint ladder it covers. Returns false if unknown. */
  function applyPreset(name, slugs) {
    const preset = PRESETS[name];
    if (!preset) return false;
    const all = Object.assign({}, preset.keys);
    (slugs || []).forEach((slug) => { if (SLUG_RE.test(slug)) all["noyvj-hints-pref:" + slug] = preset.hints; });
    // What was there before the first preset, so one button puts it back.
    if (!get("preset-before", null)) {
      const old = {};
      Object.keys(all).forEach((key) => { old[key] = read(key); });
      set("preset-before", old);
    }
    Object.keys(all).forEach((key) => writeKey(key, all[key]));
    set("preset", name);
    applyLive();
    return true;
  }
  function undoPreset() {
    const old = get("preset-before", null);
    if (!old) return false;
    Object.keys(old).forEach((key) => writeKey(key, old[key]));
    set("preset-before", null);
    set("preset", null);
    applyLive();
    return true;
  }

  /** The preset buttons and the undo, for the hub and the Tools dialog. */
  function presetList(slugs) {
    const box = el("div", { class: "noyvj-presets" });
    const status = el("p", { role: "status" });
    const say = () => {
      const current = PRESETS[get("preset", "")];
      status.textContent = current ? `Set up for ${current.label}: ${current.about}` : "Nothing changed yet. Each choice only flips ordinary settings.";
    };
    const row = el("div", { class: "noyvj-pw-actions" });
    Object.keys(PRESETS).forEach((name) => {
      const button = el("button", { type: "button", "data-preset": name }, PRESETS[name].label);
      button.addEventListener("click", () => { applyPreset(name, slugs); say(); });
      row.appendChild(button);
    });
    const back = el("button", { type: "button", "data-preset": "undo" }, "Put my settings back");
    back.addEventListener("click", () => { status.textContent = undoPreset() ? "Your own settings are back." : "There is nothing to undo."; });
    row.appendChild(back);
    say();
    box.append(row, status);
    return box;
  }

  window.NoyvjPW = { KIND_NOTES, FRAMES, frame, PRESETS, applyPreset, undoPreset, presetList, comfortList, comfortOn, setComfort, get, set, el, ready, notice, clear, ledger, record, game, totals, forget, rankFor, RANKS };
})();
