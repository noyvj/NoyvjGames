/*
 * R4-XG-13: while a game is still loading, a short tip and the last thing you did there (the note
 * shared/last-played.js keeps) appear under the opening screen's buttons (or at the bottom of the screen without
 * one), and go as soon as the game is ready. The card
 * never takes a tap (pointer-events: none), so it cannot be in the way. Tips: shared/loading-tips.json. A game is
 * ready once it has set window.CHANGELOG_JSON, which every game's start-up does. Off switch under Tools.
 */
(function () {
  "use strict";
  const extras = window.NoyvjExtras;
  if (!extras || window.NoyvjLoading) return;

  const enabled = () => Boolean(extras.get("loading", true));
  const ready = () => Boolean(window.CHANGELOG_JSON);
  const GIVE_UP_MS = 60000;
  let card = null;

  function lastNote() {
    try {
      const note = JSON.parse(localStorage.getItem("resume-note:" + extras.slug));
      return note && typeof note.text === "string" ? note.text.slice(0, 80) : "";
    } catch (e) { return ""; }
  }

  function hide() {
    if (card) card.remove();
    card = null;
  }

  function show(data) {
    if (ready() || !enabled()) return;
    const tips = data[extras.slug] || data["*"] || [];
    if (!tips.length) return;
    const style = extras.el("style", { id: "noyvj-loading-style" });
    style.textContent = "#noyvj-loading-tip { position: fixed; left: 50%; bottom: 58px; transform: translateX(-50%); z-index: 9500;" +
      " box-sizing: border-box; width: min(26rem, calc(100vw - 16px)); margin: 0; padding: 0.6rem 0.8rem; border-radius: 12px;" +
      " background: rgba(18, 21, 38, 0.95); color: #eaeaf0; border: 1px solid rgba(140, 160, 255, 0.45);" +
      " font-size: 0.85rem; line-height: 1.45; text-align: left; pointer-events: none; }\n" +
      "#noyvj-loading-tip p { margin: 0.1rem 0; }\n" +
      // On the opening screen it takes its own place under the buttons, so it covers none of them.
      "#opening-screen #noyvj-loading-tip { position: static; transform: none; width: auto; }\n" +
      "html[data-theme=\"light\"] #noyvj-loading-tip { background: #fff; color: #1b2033; }";
    document.head.appendChild(style);
    card = extras.el("div", { id: "noyvj-loading-tip", role: "note" });
    // The next tip in turn each time, so they all come round without repeats.
    const turn = Number(extras.get("tip:" + extras.slug, 0)) || 0;
    extras.set("tip:" + extras.slug, turn + 1);
    card.appendChild(extras.el("p", {}, "Loading. Tip: " + tips[turn % tips.length]));
    const note = lastNote();
    if (note) card.appendChild(extras.el("p", {}, "Last time: " + note));
    const place = () => {
      const host = document.querySelector("#opening-screen .opening-card") || document.body;
      if (card.parentNode !== host) host.appendChild(card);
    };
    place();
    const started = Date.now();
    const timer = setInterval(() => {
      if (!ready() && Date.now() - started < GIVE_UP_MS && card) { place(); return; }
      clearInterval(timer);
      hide();
    }, 300);
  }

  window.NoyvjLoading = { hide };
  extras.toggle({ id: "loading", label: "Tips while a game loads", order: 92, key: "loading", fallback: true, onChange: (on) => { if (!on) hide(); } });
  extras.ready(() => {
    if (ready() || !enabled()) return;
    fetch(extras.base + "loading-tips.json").then((res) => (res.ok ? res.json() : {})).then(show).catch(() => {});
  });
})();
