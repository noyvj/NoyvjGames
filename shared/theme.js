/*
 * Shared light/dark theme switch (Y11). Sets <html data-theme="dark|light">
 * before first paint (include it in <head>, unmarked as async/defer), from a
 * per-device choice in localStorage["theme"] ("dark" | "light"), falling back
 * to the browser's prefers-color-scheme. Pages opt in to a visible toggle by
 * having an element with id "theme-toggle" (the hub nav gets one); games will
 * get theirs in their Settings panels as each game's stylesheet gains its
 * light palette. window.NoyvjTheme.set()/get()/toggle() are the API.
 *
 * A stylesheet supports the light theme by defining rules under
 * html[data-theme="light"]. A page with no such rules simply stays dark, so
 * including this script is always safe.
 */
(function () {
  // A second copy would double every toggle click handler (two toggles = no change).
  if (window.NoyvjTheme) return;
  const KEY = "theme";
  function stored() {
    try { const v = localStorage.getItem(KEY); return v === "light" || v === "dark" ? v : null; }
    catch (err) { return null; }
  }
  function preferred() {
    try {
      if (window.matchMedia && window.matchMedia("(prefers-color-scheme: light)").matches) return "light";
    } catch (err) { /* fall through */ }
    return "dark";
  }
  let current = stored() || preferred();

  function refreshToggles() {
    document.querySelectorAll("#theme-toggle, .theme-toggle").forEach((el) => {
      const label = current === "light" ? "🌙 Dark mode" : "☀️ Light mode";
      // Playtest audit 2026-10-06 (S8): the floating games pill covers game
      // text on phones, so below 600px it shows just the icon (full label kept
      // for screen readers and as a tooltip).
      const compact = el.id === "theme-toggle-floating" && window.matchMedia
        && window.matchMedia("(max-width: 600px)").matches;
      el.textContent = compact ? label.split(" ")[0] : label;
      el.setAttribute("aria-label", label.replace(/^\S+\s/, "Switch to "));
      el.title = label.replace(/^\S+\s/, "Switch to ");
      el.setAttribute("aria-pressed", String(current === "light"));
    });
  }
  function apply() {
    document.documentElement.setAttribute("data-theme", current);
    refreshToggles();
  }
  function set(theme) {
    if (theme !== "light" && theme !== "dark") return;
    current = theme;
    try { localStorage.setItem(KEY, theme); } catch (err) { /* convenience only */ }
    apply();
    document.dispatchEvent(new CustomEvent("noyvj-theme-change", { detail: { theme, fromSync: Boolean(set.fromSync) } }));
  }
  window.NoyvjTheme = {
    get: () => current,
    set,
    // Used by shared/site-settings.js: applies an account-synced theme
    // without echoing it straight back to the server.
    setFromSync(theme) { set.fromSync = true; try { set(theme); } finally { set.fromSync = false; } },
    toggle: () => set(current === "light" ? "dark" : "light"),
  };
  apply();

  // The floating theme and story pills covered phone bottom sheets and text. On a narrow or short
  // screen they sit in the game's own .game-toolbar, in the normal flow, so they cover nothing;
  // on a wide screen they float at the bottom-left as before. shared/story-toggle.js uses this too.
  const INLINE_QUERY = "(max-width: 820px), (max-height: 480px)";
  const pills = [];
  function place(pill) {
    const narrow = Boolean(window.matchMedia && window.matchMedia(INLINE_QUERY).matches);
    const toolbar = narrow ? document.querySelector(".game-toolbar") : null;
    const home = toolbar || document.body;
    if (pill.parentNode !== home) home.appendChild(pill);
  }
  window.NoyvjPills = {
    adopt(pill) {
      if (!pills.length) {
        const style = document.createElement("style");
        style.textContent = `.game-toolbar > #theme-toggle-floating, .game-toolbar > #story-toggle {
          position: static !important; flex: 0 0 auto; width: auto !important; min-width: 44px; min-height: 44px;
          margin: 0; align-self: center; }`;
        document.head.appendChild(style);
        if (window.matchMedia) {
          const list = window.matchMedia(INLINE_QUERY);
          const again = () => pills.forEach(place);
          if (list.addEventListener) list.addEventListener("change", again);
          else if (list.addListener) list.addListener(again);
        }
      }
      pills.push(pill);
      // A script at the top of <body> can run before the toolbar below it exists.
      if (document.readyState === "loading") {
        if (document.body) document.body.appendChild(pill);
        document.addEventListener("DOMContentLoaded", () => place(pill));
      } else {
        place(pill);
      }
    },
  };

  // Games have no shared nav, so a script tag with data-floating-toggle gets
  // a small fixed pill (bottom-left, above the story toggle).
  const script = document.currentScript;
  const wantsFloating = Boolean(script && script.hasAttribute("data-floating-toggle"));
  document.addEventListener("DOMContentLoaded", () => {
    if (wantsFloating) {
      const pill = document.createElement("button");
      pill.type = "button";
      pill.id = "theme-toggle-floating";
      pill.className = "theme-toggle";
      window.NoyvjPills.adopt(pill);
    }
    refreshToggles();
    document.querySelectorAll("#theme-toggle, .theme-toggle").forEach((el) => {
      el.addEventListener("click", () => window.NoyvjTheme.toggle());
    });
  });
})();
