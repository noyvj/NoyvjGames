/*
 * R4-PW-1: "three goals at all times" in every game. A game that already mounts shared/goals-panel.js keeps its own
 * goals; every other game gets the same panel fed by its own achievements (the three closest to done, each with what
 * to do and how far along it is), so nothing new is invented and every goal is something the game counts.
 *
 * It sits under the toolbar in a fold-away box (open on a wide screen, closed on a phone, and it stays how you leave
 * it). The Desktop layout has no spare room, so there it opens from Tools. Switched off under Tools for every game.
 */
(function () {
  "use strict";
  const extras = window.NoyvjExtras;
  const pw = window.NoyvjPW;
  const game = window.NoyvjPWGame;
  if (!extras || !pw || !game || window.NoyvjPWGoals) return;

  const slug = extras.slug;
  const isDesktop = () => document.documentElement.getAttribute("data-layout") === "pc" || Boolean(document.getElementById("pc-topbar"));
  const ownPanel = () => Boolean(document.querySelector('script[src*="goals-panel.js"]:not([data-noyvj-pw])'));
  let panel = null;
  let box = null;

  // The game's achievements as a goals queue: nearest first, finished ones kept so finishing is announced.
  function queue() {
    const list = game.achievements();
    const open = game.nearest(list, list.length);
    const finished = list.filter((a) => game.done(a) && !a.hidden);
    return open.concat(finished).map((a) => {
      const how = String(a.description || "").replace(/[.\s]+$/, "");
      return { id: a.id, label: how ? `${a.label} (${how})` : a.label, current: a.have || 0,
        target: a.need > 1 ? a.need : 0, done: game.done(a) };
    });
  }

  const loadPanel = () => {
    if (window.NoyvjGoals) return Promise.resolve(true);
    return new Promise((resolve) => {
      const script = extras.el("script", { src: extras.base + "goals-panel.js", "data-noyvj-pw": "" });
      script.onload = () => resolve(true);
      script.onerror = () => resolve(false);
      document.head.appendChild(script);
    });
  };

  const refresh = () => {
    if (!panel) return;
    panel.refresh();
    if (box) box.hidden = panel.element.hidden;
  };

  function mountInline() {
    const bar = document.querySelector(".game-toolbar");
    if (!bar || !bar.parentNode || box) return;
    const style = extras.el("style", { id: "noyvj-pw-goals-style" });
    style.textContent = `
      .noyvj-pw-goals { box-sizing: border-box; width: 100%; max-width: 34rem; margin: 0.4rem auto; text-align: left; }
      .noyvj-pw-goals[hidden] { display: none; }
      .noyvj-pw-goals > summary { cursor: pointer; min-height: 44px; display: flex; align-items: center; justify-content: center;
        gap: 0.4rem; font-weight: 600; font-size: 0.85rem; }
      .noyvj-pw-goals > summary::before { content: "\\25B8"; }
      .noyvj-pw-goals[open] > summary::before { content: "\\25BE"; }
      .noyvj-pw-goals .noyvj-goals-title { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
      html:has(.noyvj-pw-goals[open]:not([hidden])) #next-up-chip[data-noyvj-auto] { display: none; }`;
    document.head.appendChild(style);
    box = extras.el("details", { class: "noyvj-pw-goals" });
    box.open = Boolean(pw.get("goals-open", window.matchMedia("(min-width: 820px)").matches));
    box.appendChild(extras.el("summary", {}, "Three goals"));
    const host = extras.el("div");
    box.appendChild(host);
    const chip = document.getElementById("next-up-chip");
    const after = chip && chip.parentNode === bar.parentNode ? chip : bar;
    after.parentNode.insertBefore(box, after.nextSibling);
    box.addEventListener("toggle", () => pw.set("goals-open", box.open));
    panel = window.NoyvjGoals.mount(host, { game: slug, getGoals: queue, title: "Goals", enabled: true });
    refresh();
  }

  function unmount() {
    if (panel) panel.destroy();
    if (box) box.remove();
    panel = box = null;
  }

  function openDialog() {
    loadPanel().then((ok) => {
      const dialog = extras.dialog("Three goals");
      const host = extras.el("div");
      dialog.body.appendChild(host);
      const shown = ok && window.NoyvjGoals.mount(host, { game: slug, getGoals: queue, enabled: true });
      if (!shown || shown.element.hidden) dialog.body.appendChild(extras.el("p", {}, "No goals to show yet in this game."));
    });
  }

  function start() {
    if (ownPanel() || !pw.get("goals3", true)) return;
    if (isDesktop()) return;
    loadPanel().then((ok) => { if (ok) mountInline(); });
  }

  extras.toggle({ id: "goals3", label: "Three goals panel", order: 69, key: "pw-goals3", fallback: true,
    onChange: (on) => { if (on) start(); else unmount(); } });
  extras.tool({ id: "goals3open", label: "Three goals", order: 17, run: openDialog, when: () => isDesktop() && !ownPanel() });
  document.addEventListener("noyvj-achievements", refresh);
  let queued = null;
  document.addEventListener("click", () => { if (panel && !queued) queued = setTimeout(() => { queued = null; refresh(); }, 400); }, true);

  document.addEventListener("noyvj-pw-preset", () => { if (pw.get("goals3", true)) start(); else unmount(); });

  window.NoyvjPWGoals = { refresh, queue };
  extras.ready(start);
})();
