/*
 * Site-wide extras for every game (planning/TODO-NEXT.md section XG). shared/info-footer.js, which every game page
 * (Classic and Desktop) already includes, loads this file, so no game page needs a tag of its own.
 *
 * It adds one "Tools" button to the game's .game-toolbar. The button opens one dialog holding everything optional:
 * each feature registers its own entry here. Every feature can be switched off, nothing is timed, and nothing is
 * part of a save.
 *
 *   NoyvjExtras.tool({id, label, order, run(), when()})                  a button in the dialog
 *   NoyvjExtras.toggle({id, label, order, key, fallback, onChange(on)})  an on/off setting, kept in localStorage
 *   NoyvjExtras.select({id, label, order, options: [[value, text]], get(), set(value)})
 *   NoyvjExtras.get(key, fallback) / set(key, value)                     localStorage "noyvj-extras:<key>"
 *   NoyvjExtras.ready(fn)          runs fn once the page's own HTML exists
 *   NoyvjExtras.load(file)         loads another shared file (resolves true when it ran)
 *   NoyvjExtras.dialog(title)      a fresh modal dialog for a feature: returns {root, body, close()}
 *
 * The features themselves are the files listed in MODULES below. This file also keeps Settings, Help and Tools at
 * the start of the toolbar, in that order, in every game (the main Menu button is already top-right everywhere,
 * shared/opening-screen.js); the Desktop layout arranges its own menus, so it is left alone there.
 */
(function () {
  "use strict";
  if (window.NoyvjExtras) return;

  const SCRIPT = document.currentScript;
  const BASE = SCRIPT && SCRIPT.src ? SCRIPT.src.replace(/site-extras\.js(\?.*)?$/, "") : "../../shared/";
  const SLUG = (SCRIPT && SCRIPT.dataset.gameId) || (location.pathname.match(/\/games\/([^/]+)\//) || [, ""])[1];
  const PREFIX = "noyvj-extras:";
  const MODULES = ["photo-mode.js", "tips-replay.js", "feature-dots.js", "terms.js", "plain-words.js", "help-search.js", "loading-tips.js", "text-view.js", "gamepad.js", "runs.js", "run-adapters.js", "text-adapters.js", "level-records.js", "run-compare.js", "run-report.js", "try-next.js",
    "pw-core.js", "pw-game.js", "pw-session.js", "pw-goals.js", "pw-care.js", "pw-note.js", "pw-room.js", "pw-robot.js", "pw-finds.js"];
  const entries = new Map();
  const memory = {};
  const loaded = {};

  function get(key, fallback) {
    let raw = null;
    try { raw = localStorage.getItem(PREFIX + key); } catch (e) { raw = key in memory ? memory[key] : null; }
    if (raw === null || raw === undefined) return fallback;
    try { return JSON.parse(raw); } catch (e) { return fallback; }
  }
  function set(key, value) {
    const raw = JSON.stringify(value);
    memory[key] = raw;
    try { localStorage.setItem(PREFIX + key, raw); } catch (e) { /* kept for this visit only */ }
  }
  function ready(fn) {
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", () => fn(), { once: true });
    else fn();
  }
  function load(file) {
    if (!loaded[file]) {
      loaded[file] = new Promise((resolve) => {
        const script = document.createElement("script");
        script.src = BASE + file;
        script.async = false;
        script.dataset.gameId = SLUG;
        script.onload = () => resolve(true);
        script.onerror = () => resolve(false);
        document.head.appendChild(script);
      });
    }
    return loaded[file];
  }

  function el(tag, attrs, text) {
    const node = document.createElement(tag);
    Object.keys(attrs || {}).forEach((key) => node.setAttribute(key, attrs[key]));
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
  }

  function injectStyle() {
    if (document.getElementById("noyvj-extras-style")) return;
    const style = el("style", { id: "noyvj-extras-style" });
    style.textContent = `
      dialog.noyvj-dialog { box-sizing: border-box; width: min(34rem, calc(100vw - 16px)); max-height: min(85vh, 44rem);
        overflow-y: auto; padding: 0.9rem 1rem; border-radius: 14px; border: 1px solid rgba(140, 160, 255, 0.45);
        background: #171a2b; color: #eaeaf0; text-align: left; font-size: 0.9rem; line-height: 1.45; }
      dialog.noyvj-dialog::backdrop { background: rgba(0, 0, 0, 0.6); }
      dialog.noyvj-dialog h2 { font-size: 1.05rem; margin: 0 0 0.6rem; color: inherit; background: none;
        -webkit-text-fill-color: currentColor; text-align: left; }
      dialog.noyvj-dialog h3 { font-size: 0.9rem; margin: 0.8rem 0 0.3rem; }
      dialog.noyvj-dialog button, dialog.noyvj-dialog select, dialog.noyvj-dialog input[type="text"],
      dialog.noyvj-dialog input[type="search"] { font: inherit; box-sizing: border-box; min-height: 44px; margin: 0;
        padding: 0.35rem 0.7rem; border-radius: 9px; border: 1px solid rgba(140, 160, 255, 0.45); background: #252a45;
        color: inherit; width: auto; max-width: 100%; box-shadow: none; }
      dialog.noyvj-dialog button { cursor: pointer; }
      dialog.noyvj-dialog button:disabled { opacity: 0.55; cursor: default; }
      .noyvj-row { display: flex; flex-wrap: wrap; gap: 0.5rem; align-items: center; margin: 0.45rem 0; }
      .noyvj-row > button.noyvj-wide { flex: 1 1 12rem; text-align: left; }
      .noyvj-row label { display: flex; gap: 0.55rem; align-items: center; min-height: 44px; cursor: pointer; }
      .noyvj-row input[type="checkbox"] { width: 1.3rem; height: 1.3rem; margin: 0; flex: 0 0 auto; }
      .noyvj-close-row { justify-content: flex-end; margin-top: 0.8rem; }
      .noyvj-tools-floating { position: fixed; left: 0.6rem; bottom: 1rem; z-index: 800; }
      html[data-theme="light"] dialog.noyvj-dialog { background: #ffffff; color: #1b2033; border-color: rgba(70, 95, 170, 0.45); }
      html[data-theme="light"] dialog.noyvj-dialog button, html[data-theme="light"] dialog.noyvj-dialog select,
      html[data-theme="light"] dialog.noyvj-dialog input { background: #e7ecfb; color: #1b2033; }
      @media print { #noyvj-tools-button, dialog.noyvj-dialog { display: none !important; } }`;
    document.head.appendChild(style);
  }

  // One dialog at a time; closing removes it and gives focus back to whatever opened it.
  let current = null;
  function dialog(title) {
    injectStyle();
    if (current) current.close();
    const opener = document.activeElement;
    const root = el("dialog", { class: "noyvj-dialog", "aria-label": title });
    root.appendChild(el("h2", {}, title));
    const body = el("div");
    root.appendChild(body);
    const row = el("div", { class: "noyvj-row noyvj-close-row" });
    const closer = el("button", { type: "button", class: "noyvj-close" }, "Close");
    row.appendChild(closer);
    root.appendChild(row);
    document.body.appendChild(root);
    const api = {
      root,
      body,
      close() {
        if (current !== api) return;
        current = null;
        if (root.open) root.close();
        root.remove();
        if (opener && opener.isConnected && opener.focus) opener.focus();
      },
    };
    closer.addEventListener("click", api.close);
    root.addEventListener("close", api.close);
    root.addEventListener("click", (event) => { if (event.target === root) api.close(); });
    // A game's own keyboard shortcuts must not act on keys typed into this dialog.
    root.addEventListener("keydown", (event) => event.stopPropagation());
    current = api;
    if (root.showModal) root.showModal();
    else root.setAttribute("open", "");
    return api;
  }

  function add(kind, def) { entries.set(def.id, Object.assign({ kind, order: 50 }, def)); }

  function open() {
    const panel = dialog("Tools and display");
    const list = Array.from(entries.values()).sort((a, b) => a.order - b.order);
    list.forEach((entry) => {
      if (entry.when && !entry.when()) return;
      const row = el("div", { class: "noyvj-row" });
      if (entry.kind === "tool") {
        const button = el("button", { type: "button", class: "noyvj-wide", id: "noyvj-tool-" + entry.id }, entry.label);
        button.addEventListener("click", () => { panel.close(); entry.run(); });
        row.appendChild(button);
      } else if (entry.kind === "toggle") {
        const label = el("label");
        const box = el("input", { type: "checkbox", id: "noyvj-toggle-" + entry.id });
        box.checked = Boolean(get(entry.key, entry.fallback));
        box.addEventListener("change", () => { set(entry.key, box.checked); if (entry.onChange) entry.onChange(box.checked); });
        label.append(box, el("span", {}, entry.label));
        row.appendChild(label);
      } else {
        const id = "noyvj-select-" + entry.id;
        const select = el("select", { id });
        entry.options.forEach(([value, text]) => select.appendChild(el("option", { value }, text)));
        select.value = entry.get();
        select.addEventListener("change", () => entry.set(select.value));
        row.append(el("label", { for: id }, entry.label), select);
      }
      panel.body.appendChild(row);
    });
    return panel;
  }

  // ---- the button, and the same order in every toolbar ---------------------------------------------------------

  const isDesktop = () => document.documentElement.getAttribute("data-layout") === "pc" || Boolean(document.getElementById("pc-topbar"));

  function arrange() {
    const bar = document.querySelector(".game-toolbar");
    const button = document.getElementById("noyvj-tools-button");
    if (!bar || !button || isDesktop() || !get("corner", true)) return;
    const wanted = [
      document.getElementById("settings-toggle-button"),
      document.getElementById("howto-toggle-button") || document.getElementById("tutorial-restart-button"),
      button,
    ].filter((node) => node && node.parentNode === bar);
    wanted.forEach((node, index) => { if (bar.children[index] !== node) bar.insertBefore(node, bar.children[index] || null); });
  }

  function mountButton() {
    if (document.getElementById("noyvj-tools-button")) return;
    injectStyle();
    const bar = document.querySelector(".game-toolbar");
    const button = el("button", { type: "button", id: "noyvj-tools-button", class: "secondary", "aria-haspopup": "dialog" });
    const icon = el("span", { "aria-hidden": "true" }, "\ud83e\uddf0 ");
    button.append(icon, document.createTextNode("Tools"));
    button.addEventListener("click", open);
    if (bar) bar.appendChild(button);
    else { button.classList.add("noyvj-tools-floating"); document.body.appendChild(button); }
    arrange();
  }

  window.NoyvjExtras = { slug: SLUG, base: BASE, get, set, ready, load, el, dialog, open, arrange,
    tool: (def) => add("tool", def), toggle: (def) => add("toggle", def), select: (def) => add("select", def) };

  add("toggle", { id: "corner", label: "Keep Settings, Help and Tools first in the toolbar", order: 95, key: "corner", fallback: true,
    onChange: (on) => { if (on) arrange(); else location.reload(); } });

  // Extra themes and colour-vision presets are applied by shared/theme.js, so they also reach the hub.
  if (window.NoyvjTheme && window.NoyvjTheme.setTone) {
    add("select", { id: "tone", label: "Extra theme", order: 80, get: window.NoyvjTheme.getTone, set: window.NoyvjTheme.setTone,
      options: [["none", "None"], ["sepia", "Warm sepia"], ["amber", "High-contrast amber"]] });
    add("select", { id: "cvd", label: "Colours for colour blindness", order: 81, get: window.NoyvjTheme.getColourVision,
      set: window.NoyvjTheme.setColourVision, options: [["none", "Standard"], ["protan", "Red-weak (protan)"],
        ["deutan", "Green-weak (deutan)"], ["tritan", "Blue-weak (tritan)"]] });
  }

  ready(() => { mountButton(); });
  MODULES.forEach(load);
})();
