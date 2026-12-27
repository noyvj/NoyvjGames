/*
 * R4-XG-15: photo mode. One entry under the game's Tools button hides every menu, bar and floating button for a clean
 * screenshot. A tap anywhere, or Escape, brings everything back; that tap or key does nothing else. Nothing is saved.
 */
(function () {
  "use strict";
  const extras = window.NoyvjExtras;
  if (!extras || window.NoyvjPhoto) return;

  const HIDDEN = [".game-toolbar", ".hub-back-link", "#save-widget", ".ad-bar", "#theme-toggle-floating", "#story-toggle",
    "#noyvj-menu-button", "#noyvj-tools-button", ".noyvj-report-button", "#next-up-chip", "#noyvj-offline-pill",
    "#whats-new-banner", "#mobile-hud-bar", "#pc-topbar", "#pc-hintbar", "#achievement-toast", "#notice-toast", "#toast",
    ".noyvj-lite-note", ".info-page-toggle", ".noyvj-pw-stack"];
  let notice = null;
  let timer = 0;

  function style() {
    if (document.getElementById("noyvj-photo-style")) return;
    const node = extras.el("style", { id: "noyvj-photo-style" });
    node.textContent = HIDDEN.map((s) => `html.noyvj-photo ${s}`).join(",\n") + " { visibility: hidden !important; }\n" +
      "#noyvj-photo-note { position: fixed; left: 50%; top: 40%; transform: translateX(-50%); z-index: 100000;" +
      " width: max-content; max-width: calc(100vw - 2rem); margin: 0; padding: 0.6rem 0.9rem; border-radius: 10px;" +
      " background: rgba(10, 12, 24, 0.92); color: #fff; font-size: 0.9rem; text-align: center; pointer-events: none; }";
    document.head.appendChild(node);
  }

  const on = () => document.documentElement.classList.contains("noyvj-photo");

  // Everything that follows the tap that leaves photo mode is swallowed, so it cannot also press a game button.
  function swallow(event) {
    event.preventDefault();
    event.stopPropagation();
    if (event.type === "click" || event.type === "keydown") stop();
  }
  function onKey(event) { if (event.key === "Escape" || event.key === "Enter" || event.key === " ") swallow(event); }
  const EVENTS = ["pointerdown", "pointerup", "mousedown", "mouseup", "click"];

  function start() {
    if (on()) return;
    style();
    document.documentElement.classList.add("noyvj-photo");
    notice = extras.el("p", { id: "noyvj-photo-note", role: "status" }, "Photo mode. Tap anywhere or press Escape to leave.");
    document.body.appendChild(notice);
    timer = setTimeout(() => { if (notice) notice.remove(); notice = null; }, 3000);
    setTimeout(() => {                       // after the click that started it has finished
      if (!on()) return;
      EVENTS.forEach((type) => window.addEventListener(type, swallow, true));
      window.addEventListener("keydown", onKey, true);
    }, 0);
  }

  function stop() {
    if (!on()) return;
    document.documentElement.classList.remove("noyvj-photo");
    clearTimeout(timer);
    if (notice) notice.remove();
    notice = null;
    EVENTS.forEach((type) => window.removeEventListener(type, swallow, true));
    window.removeEventListener("keydown", onKey, true);
    const button = document.getElementById("noyvj-tools-button");
    if (button) button.focus();
  }

  window.NoyvjPhoto = { start, stop, on };
  extras.tool({ id: "photo", label: "Photo mode (hide all menus)", order: 40, run: start });
})();
