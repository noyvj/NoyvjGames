/*
 * Account-synced site-wide settings (Y31), plus the per-device high-contrast and easy-read switches (D-16, below). For a signed-in player, their theme
 * and lite mode (Z-31, shared/lite-mode.js; all pages) and, in the games that have a
 * settings panel (SOL, Continuum, Lexis), text scale and reduced motion follow them between devices via
 * GET/PUT /users/me/settings. Signed-out players are untouched: everything
 * stays per-device in localStorage exactly as before. Include AFTER
 * shared/theme.js on every page:
 *   <script src="../../shared/site-settings.js" data-game-id="<slug>"></script>
 * (data-game-id omitted on hub pages).
 *
 * Merge rule, deliberately simple: the account wins on page load (a value
 * saved on another device is applied here), and a local change made on this
 * device is pushed up straight away (theme) or when the page is hidden
 * (text scale / reduced motion, which the games' own settings.js writes to
 * localStorage without an event). Failures are silent: sync is a convenience.
 */
(function () {
  const API_BASE = "https://noyvjgames.fastapicloud.dev";
  const TOKEN_KEY = "hub_bearer_token";
  const SCRIPT = document.currentScript;
  const GAME_ID = SCRIPT && SCRIPT.dataset.gameId;

  // ---- D-16: high contrast, easy-read text (and R4-PW-20's larger text and less motion), on every page, signed in or not ----------------
  // Both are off unless the player turns them on; the choice is this device's (localStorage "high-contrast" and
  // "easy-read" = "true"; the account settings endpoint does not carry them yet). They set
  // <html data-contrast="high"> / <html data-easy-read="true"> before first paint, and only then is
  // shared/readability.css loaded. Any element with data-contrast-toggle or data-easyread-toggle (a checkbox) becomes
  // the switch, on the hub's Settings page or in a game's own settings panel. API: window.NoyvjReadable.
  (function readability() {
    if (window.NoyvjReadable) return;
    const root = document.documentElement;
    const OPTIONS = {
      contrast: { key: "high-contrast", attr: "data-contrast", value: "high", toggle: "data-contrast-toggle" },
      easyRead: { key: "easy-read", attr: "data-easy-read", value: "true", toggle: "data-easyread-toggle" },
      // R4-PW-20: the comfort card's other two ticks. "motion" is the hub's own reduce-motion switch, so it now
      // reaches every game page too (shared/a11y.css).
      bigText: { key: "big-text", attr: "data-big-text", value: "true", toggle: "data-bigtext-toggle" },
      motion: { key: "hub_reduced_motion", attr: "data-hub-reduced-motion", value: "true", toggle: "data-comfortmotion-toggle" },
    };
    const href = SCRIPT && SCRIPT.src ? SCRIPT.src.replace(/site-settings\.js(\?.*)?$/, "readability.css") : "";
    function chosen(name) {
      try { return localStorage.getItem(OPTIONS[name].key) === "true"; } catch (e) { return false; }
    }
    function apply() {
      let any = false;
      Object.keys(OPTIONS).forEach((name) => {
        const o = OPTIONS[name];
        const on = chosen(name);
        any = any || on;
        if (on) root.setAttribute(o.attr, o.value); else root.removeAttribute(o.attr);
        document.querySelectorAll(`[${o.toggle}]`).forEach((el) => { el.checked = on; });
      });
      if (any && href && !document.querySelector("link[data-noyvj-readability]")) {
        const link = document.createElement("link");
        link.rel = "stylesheet";
        link.href = href;
        link.setAttribute("data-noyvj-readability", "");
        (document.head || root).appendChild(link);
      }
    }
    function set(name, on) {
      if (!OPTIONS[name]) return;
      try {
        if (on) localStorage.setItem(OPTIONS[name].key, "true"); else localStorage.removeItem(OPTIONS[name].key);
      } catch (e) { /* convenience only */ }
      apply();
      document.dispatchEvent(new CustomEvent("noyvj-readability-change", { detail: { name, on: Boolean(on) } }));
    }
    window.NoyvjReadable = { on: chosen, set, refresh: apply };
    document.addEventListener("change", (event) => {
      const el = event.target;
      if (!el || !el.hasAttribute) return;
      Object.keys(OPTIONS).forEach((name) => { if (el.hasAttribute(OPTIONS[name].toggle)) set(name, el.checked); });
    });
    window.addEventListener("storage", (e) => {
      if (e.key === null || Object.keys(OPTIONS).some((name) => OPTIONS[name].key === e.key)) apply();
    });
    document.addEventListener("DOMContentLoaded", apply);
    apply();
  })();

  // Games whose settings.js persists these two prefs, and the keys it uses.
  const GAME_KEYS = {
    sol: { scale: "sol-text-scale", motion: "sol-reduced-motion" },
    continuum: { scale: "continuum-text-scale", motion: "continuum-reduced-motion" },
    lexis: { scale: "lexis-text-scale", motion: "lexis-reduced-motion" },
    "evidence-hunt": { scale: "evidence-hunt-text-scale", motion: "evidence-hunt-reduced-motion" },
    "reaction-bench": { scale: "reaction-bench-text-scale", motion: "reaction-bench-reduced-motion" },
    "rule-finder": { scale: "rule-finder-text-scale", motion: "rule-finder-reduced-motion" },
    "constellations": { scale: "constellations-text-scale", motion: "constellations-reduced-motion" },
    "mirror-lab": { scale: "mirror-lab-text-scale", motion: "mirror-lab-reduced-motion" },
    "picture-grid": { scale: "picture-grid-text-scale", motion: "picture-grid-reduced-motion" },
    "teach-the-machine": { scale: "teach-the-machine-text-scale", motion: "teach-the-machine-reduced-motion" },
    "zero-g-shift": { scale: "zero-g-shift-text-scale", motion: "zero-g-shift-reduced-motion" },
    "slingshot": { scale: "slingshot-text-scale", motion: "slingshot-reduced-motion" },
    "radio-decode": { scale: "radio-decode-text-scale", motion: "radio-decode-reduced-motion" },
    "robot-repair-shop": { scale: "robot-repair-shop-text-scale", motion: "robot-repair-shop-reduced-motion" },
    "ai-mistakes": { scale: "ai-mistakes-text-scale", motion: "ai-mistakes-reduced-motion" },
    "binary-bakery": { scale: "binary-bakery-text-scale", motion: "binary-bakery-reduced-motion" },
    "circuit-playground": { scale: "circuit-playground-text-scale", motion: "circuit-playground-reduced-motion" },
    "last-line": { scale: "last-line-text-scale", motion: "last-line-reduced-motion" },
    "material-match": { scale: "material-match-text-scale", motion: "material-match-reduced-motion" },
    "orbit-maths": { scale: "orbit-maths-text-scale", motion: "orbit-maths-reduced-motion" },
    "overclock": { scale: "overclock-text-scale", motion: "overclock-reduced-motion" },
    "pattern-match": { scale: "pattern-match-text-scale", motion: "pattern-match-reduced-motion" },
    "query-the-archive": { scale: "query-the-archive-text-scale", motion: "query-the-archive-reduced-motion" },
    "repair-the-ships-code": { scale: "repair-the-ships-code-text-scale", motion: "repair-the-ships-code-reduced-motion" },
    "fog-rescue": { scale: "fog-rescue-text-scale", motion: "fog-rescue-reduced-motion" },
    "water-works": { scale: "water-works-text-scale", motion: "water-works-reduced-motion" },
    "derelict-garden": { scale: "derelict-garden-text-scale", motion: "derelict-garden-reduced-motion" },
    "memory-archivist": { scale: "memory-archivist-text-scale", motion: "memory-archivist-reduced-motion" },
    "anomaly-catalogue": { scale: "anomaly-catalogue-text-scale", motion: "anomaly-catalogue-reduced-motion" },
    "food-bank": { scale: "food-bank-text-scale", motion: "food-bank-reduced-motion" },
    "housing-board": { scale: "housing-board-text-scale", motion: "housing-board-reduced-motion" },
    "shared-station": { scale: "shared-station-text-scale", motion: "shared-station-reduced-motion" },
    "saboteur-puzzle": { scale: "saboteur-puzzle-text-scale", motion: "saboteur-puzzle-reduced-motion" },
    "keep-talking": { scale: "keep-talking-text-scale", motion: "keep-talking-reduced-motion" },
    "undersleep": { scale: "undersleep-text-scale", motion: "undersleep-reduced-motion" },
    "terminal-logs": { scale: "terminal-logs-text-scale", motion: "terminal-logs-reduced-motion" },
    "loadout-lab": { scale: "loadout-lab-text-scale", motion: "loadout-lab-reduced-motion" },
    "glitch-hunter": { scale: "glitch-hunter-text-scale", motion: "glitch-hunter-reduced-motion" },
    "space-museum": { scale: "space-museum-text-scale", motion: "space-museum-reduced-motion" },
    "the-quiet-program": { scale: "the-quiet-program-text-scale", motion: "the-quiet-program-reduced-motion" },
    "night-cameras": { scale: "night-cameras-text-scale", motion: "night-cameras-reduced-motion" },
    "three-sides-of-the-story": { scale: "three-sides-of-the-story-text-scale", motion: "three-sides-of-the-story-reduced-motion" },
    "airlock-sorter": { scale: "airlock-sorter-text-scale", motion: "airlock-sorter-reduced-motion" },
    "salvage-yard": { scale: "salvage-yard-text-scale", motion: "salvage-yard-reduced-motion" },
    "sonar-archive": { scale: "sonar-archive-text-scale", motion: "sonar-archive-reduced-motion" },
    "fogwalk": { scale: "fogwalk-text-scale", motion: "fogwalk-reduced-motion" },
    "assembly-line": { scale: "assembly-line-text-scale", motion: "assembly-line-reduced-motion" },
    "orbital-postmaster": { scale: "orbital-postmaster-text-scale", motion: "orbital-postmaster-reduced-motion" },
    "stranded": { scale: "stranded-text-scale", motion: "stranded-reduced-motion" },
    "station-medic": { scale: "station-medic-text-scale", motion: "station-medic-reduced-motion" },
    "hull-repair": { scale: "hull-repair-text-scale", motion: "hull-repair-reduced-motion" },
    "robot-script": { scale: "robot-script-text-scale", motion: "robot-script-reduced-motion" },
    "logic-gates": { scale: "logic-gates-text-scale", motion: "logic-gates-reduced-motion" },
    "dead-reckoning": { scale: "dead-reckoning-text-scale", motion: "dead-reckoning-reduced-motion" },
    "pocket-bazaar": { scale: "pocket-bazaar-text-scale", motion: "pocket-bazaar-reduced-motion" },
    "lighthouse": { scale: "lighthouse-text-scale", motion: "lighthouse-reduced-motion" },
    "heist-committee": { scale: "heist-text-scale", motion: "heist-reduced-motion" },
  };
  const keys = GAME_ID ? GAME_KEYS[GAME_ID] : null;

  function lsGet(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function lsSet(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* convenience */ } }
  const token = () => lsGet(TOKEN_KEY);
  if (!token()) return;

  const headers = () => ({ "Content-Type": "application/json", Authorization: `Bearer ${token()}` });

  function localScale() {
    const v = parseFloat(lsGet(keys.scale));
    return Number.isFinite(v) ? v : null;
  }
  function localMotion() {
    const v = lsGet(keys.motion);
    return v === "true" ? true : v === "false" ? false : v === "1" ? true : v === "0" ? false : null;
  }

  // Apply a remote text scale / reduced-motion to the live page and to the
  // game's own localStorage, mirroring what settings.js itself does.
  function applyScale(scale) {
    document.documentElement.style.setProperty("--text-scale", String(scale));
    document.documentElement.setAttribute("data-text-scale", String(scale));
    lsSet(keys.scale, String(scale));
  }
  function applyMotion(on) {
    document.documentElement.classList.toggle("reduce-motion", on);
    if (on) document.documentElement.setAttribute("data-reduced-motion", "true");
    else document.documentElement.removeAttribute("data-reduced-motion");
    lsSet(keys.motion, on ? "true" : "false");
  }

  let last = {};
  function snapshot() {
    const s = { theme: window.NoyvjTheme ? window.NoyvjTheme.get() : undefined };
    // Only a choice the player made is synced, never the automatic slow-device default.
    if (window.NoyvjLite && window.NoyvjLite.chosen() !== null) s.lite_mode = window.NoyvjLite.chosen();
    if (keys) {
      const scale = localScale();
      const motion = localMotion();
      if (scale !== null) s.text_scale = scale;
      if (motion !== null) s.reduced_motion = motion;
    }
    return s;
  }
  function changed(current) {
    const out = {};
    for (const k of Object.keys(current)) {
      if (current[k] !== undefined && current[k] !== last[k]) out[k] = current[k];
    }
    return out;
  }
  function push(useKeepalive) {
    const diff = changed(snapshot());
    if (!Object.keys(diff).length || !token()) return;
    fetch(`${API_BASE}/users/me/settings`, {
      method: "PUT", headers: headers(), body: JSON.stringify(diff), keepalive: Boolean(useKeepalive),
    }).then((res) => { if (res.ok) last = Object.assign({}, last, diff); }).catch(() => {});
  }

  fetch(`${API_BASE}/users/me/settings`, { headers: headers(), cache: "no-store" })
    .then((res) => (res.ok ? res.json() : null))
    .then((body) => {
      const remote = (body && body.settings) || {};
      last = Object.assign({}, remote);
      if (remote.theme && window.NoyvjTheme && remote.theme !== window.NoyvjTheme.get()) {
        window.NoyvjTheme.setFromSync(remote.theme);
      }
      if (typeof remote.lite_mode === "boolean" && window.NoyvjLite && remote.lite_mode !== window.NoyvjLite.chosen()) {
        window.NoyvjLite.setFromSync(remote.lite_mode);
      }
      if (keys) {
        if (typeof remote.text_scale === "number") applyScale(remote.text_scale);
        if (typeof remote.reduced_motion === "boolean") applyMotion(remote.reduced_motion);
      }
      // Anything this device has that the account doesn't yet: upload it.
      push(false);
    })
    .catch(() => {});

  document.addEventListener("noyvj-theme-change", (event) => {
    if (event.detail && event.detail.fromSync) return;
    push(false);
  });
  document.addEventListener("noyvj-lite-change", (event) => {
    if (event.detail && event.detail.fromSync) return;
    push(false);
  });
  document.addEventListener("visibilitychange", () => { if (document.visibilityState === "hidden") push(true); });
  window.addEventListener("pagehide", () => push(true));
})();
