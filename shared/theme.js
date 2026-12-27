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
  // Colour-vision presets (R4-XG-6) and extra themes (R4-XG-12): one choice for the hub and every game. Both are
  // SVG colour filters on the root element, so they reach canvases and drawn scenes too and never change layout.
  const EXTRA = "noyvj-extras:";
  // Colour shifts that move the colours each kind of colour blindness confuses apart (Machado 2009 simulation,
  // with the lost difference added back to the channels that are still seen), as 3x3 matrices.
  const CVD = {
    protan: [1, 0, 0, 0.4789, 0.4762, 0.0449, 0.5973, -0.6933, 1.0960],
    deutan: [1, 0, 0, 0.1628, 0.7248, 0.1124, 0.4547, -0.6444, 1.1897],
    tritan: [0.7412, -0.4073, 0.6661, -0.0752, 0.5851, 0.4901, 0, 0, 1],
  };
  function matrix(m) {
    return `${m[0]} ${m[1]} ${m[2]} 0 0 ${m[3]} ${m[4]} ${m[5]} 0 0 ${m[6]} ${m[7]} ${m[8]} 0 0 0 0 0 1 0`;
  }
  function choice(key, allowed) {
    try { const v = JSON.parse(localStorage.getItem(EXTRA + key)); return allowed.indexOf(v) >= 0 ? v : "none"; }
    catch (err) { return "none"; }
  }
  const getTone = () => choice("tone", ["none", "sepia", "amber"]);
  const getColourVision = () => choice("cvd", ["none", "protan", "deutan", "tritan"]);
  function filterDefs() {
    if (document.getElementById("noyvj-filters")) return;
    const luma = "0.2126 0.7152 0.0722 0 0";
    const cvd = Object.keys(CVD).map((name) =>
      `<filter id="noyvj-cvd-${name}"><feColorMatrix type="matrix" values="${matrix(CVD[name])}"/></filter>`).join("");
    const holder = document.createElement("div");
    holder.innerHTML = `<svg xmlns="http://www.w3.org/2000/svg" id="noyvj-filters" width="0" height="0" aria-hidden="true"
      focusable="false" style="position:absolute;width:0;height:0">${cvd}
      <filter id="noyvj-tone-sepia" color-interpolation-filters="sRGB"><feColorMatrix type="matrix"
        values="0.62 0.31 0.07 0 0.03  0.17 0.74 0.06 0 0.015  0.12 0.24 0.55 0 0  0 0 0 1 0"/></filter>
      <filter id="noyvj-tone-amber" color-interpolation-filters="sRGB">
        <feColorMatrix type="matrix" values="${luma} ${luma} ${luma} 0 0 0 1 0"/>
        <feComponentTransfer><feFuncR type="linear" slope="1.45" intercept="-0.04"/>
          <feFuncG type="linear" slope="1.06" intercept="-0.03"/><feFuncB type="linear" slope="0.12"/></feComponentTransfer>
      </filter></svg>`;
    document.body.appendChild(holder.firstElementChild);
  }
  function paintFilters() {
    const root = document.documentElement;
    const tone = getTone();
    const cvd = getColourVision();
    root.setAttribute("data-tone", tone);
    root.setAttribute("data-cvd", cvd);
    const parts = [];
    if (tone !== "none") parts.push(`url(#noyvj-tone-${tone})`);
    if (cvd !== "none") parts.push(`url(#noyvj-cvd-${cvd})`);
    if (!parts.length) { if (root.style.filter) root.style.filter = ""; return; }
    if (!document.body) return;                                // painted again on DOMContentLoaded
    filterDefs();
    if (!document.getElementById("noyvj-filters-print")) {
      const style = document.createElement("style");
      style.id = "noyvj-filters-print";
      style.textContent = "@media print { html { filter: none !important; } }";
      document.head.appendChild(style);
    }
    root.style.filter = parts.join(" ");
  }
  function setExtra(key, value) {
    try { localStorage.setItem(EXTRA + key, JSON.stringify(value)); } catch (err) { /* convenience only */ }
    paintFilters();
  }
  window.NoyvjTheme = {
    get: () => current,
    set,
    // Used by shared/site-settings.js: applies an account-synced theme
    // without echoing it straight back to the server.
    setFromSync(theme) { set.fromSync = true; try { set(theme); } finally { set.fromSync = false; } },
    toggle: () => set(current === "light" ? "dark" : "light"),
    getTone,
    // The warm sepia theme sits on the light theme and the amber one on the dark theme; picking one sets that too.
    setTone(tone) {
      if (tone === "sepia") set("light");
      if (tone === "amber") set("dark");
      setExtra("tone", tone);
    },
    getColourVision,
    setColourVision: (kind) => setExtra("cvd", kind),
  };
  apply();

  paintFilters();
  document.addEventListener("DOMContentLoaded", paintFilters);
  window.addEventListener("storage", (event) => {
    if (event.key === EXTRA + "tone" || event.key === EXTRA + "cvd") paintFilters();
  });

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
