/*
 * R4-XG-2: replay the tips. One button (under Tools, and at the end of the game's own Settings panel) brings back the
 * one-time hints that were dismissed: the tutorial starts again at once, and first-visit notes show again the next
 * time the game opens. Only "seen" marks are cleared; no progress, save or setting is touched.
 * A game with its own one-time hint adds its storage key with NoyvjTips.register("key").
 */
(function () {
  "use strict";
  const extras = window.NoyvjExtras;
  if (!extras || window.NoyvjTips) return;

  const slug = extras.slug;
  const keys = new Set([`tutorial-seen:${slug}`, "lite-mode-note-seen"]);
  if (slug === "lexis") keys.add("lexis:brief-seen");
  const LABEL = "Show the tips again";

  function clear() {
    keys.forEach((key) => { try { localStorage.removeItem(key); } catch (e) { /* storage blocked: nothing was remembered */ } });
    document.dispatchEvent(new CustomEvent("noyvj-tips-replay"));
  }

  function replay() {
    clear();
    const tutorial = document.getElementById("tutorial-restart-button");
    const panel = extras.dialog("Tips are back");
    panel.body.appendChild(extras.el("p", {}, "The first-visit tips you closed will show again the next time you open this game."));
    if (tutorial) {
      const button = extras.el("button", { type: "button", id: "noyvj-tips-tutorial" }, "Start the tutorial now");
      button.addEventListener("click", () => { panel.close(); tutorial.click(); });
      panel.body.appendChild(button);
    }
  }

  // Some games rebuild their Settings panel from Python, so the button is put back when it disappears.
  function place(panel) {
    if (!panel.firstElementChild || panel.querySelector(":scope > .noyvj-tips-row")) return;
    const row = extras.el("p", { class: "noyvj-tips-row" });
    const button = extras.el("button", { type: "button", class: "noyvj-tips-button secondary" }, LABEL);
    button.addEventListener("click", replay);
    row.appendChild(button);
    panel.appendChild(row);
  }

  extras.ready(() => {
    const panel = document.getElementById("settings-panel");
    if (!panel) return;
    place(panel);
    new MutationObserver(() => place(panel)).observe(panel, { childList: true, attributes: true, attributeFilter: ["hidden"] });
  });

  window.NoyvjTips = { register: (key) => keys.add(key), clear, replay };
  extras.tool({ id: "tips", label: LABEL, order: 50, run: replay });
})();
