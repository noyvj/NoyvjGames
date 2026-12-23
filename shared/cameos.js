/* Cross-game cameos (Z-8): an achievement in one game puts one small drawing into another. Cosmetic only.
 *
 * shared/unlocks.json lists the pairs. The only thing stored is flags, on this device, under "noyvj-cameos-v1":
 *   { "found": ["tide-hermit-crab"], "hidden": [] }
 * In a source game the script looks at get_state().achievements_earned now and then until its flag is set. In a
 * receiving game it draws the flagged cameo in code, with a line saying where it came from and a Hide button.
 * Include with: <script src="../../shared/cameos.js" data-game-id="tide" defer></script>
 */
(function () {
  "use strict";
  const script = document.currentScript;
  const GAME = (script && script.getAttribute("data-game-id")) || "";
  const LIST_URL = script ? new URL("unlocks.json", script.src).href : "unlocks.json";
  const KEY = "noyvj-cameos-v1";
  const SVG = "http://www.w3.org/2000/svg";

  function flags() {
    let raw = null;
    try { raw = JSON.parse(localStorage.getItem(KEY) || "null"); } catch (e) { /* unreadable: start empty */ }
    const list = (v) => (Array.isArray(v) ? v.filter((x) => typeof x === "string").slice(0, 100) : []);
    return { found: list(raw && raw.found), hidden: list(raw && raw.hidden) };
  }
  function store(value) {
    try { localStorage.setItem(KEY, JSON.stringify(value)); } catch (e) { /* storage off: the cameo lasts this visit */ }
  }

  function shape(parent, tag, attrs) {
    const node = document.createElementNS(SVG, tag);
    Object.keys(attrs).forEach((k) => node.setAttribute(k, attrs[k]));
    parent.appendChild(node);
    return node;
  }

  // ---- the drawings, each in its receiving game's flat style --------------------------------------
  const ART = {
    "tide-hermit-crab": {
      host: "#rock-group",        // Lighthouse's scene (inside the SVG, so night and fog wash over it too)
      after: "#scene-wrap",
      draw(host) {
        const g = shape(host, "g", { transform: "translate(748 344) scale(1.15)" });
        const leg = { fill: "none", stroke: "#d9825b", "stroke-width": "2.6", "stroke-linecap": "round" };
        ["M2 14 l-7 6", "M7 16 l-4 7", "M26 16 l5 6", "M30 13 l8 5"].forEach((d) => shape(g, "path", Object.assign({ d }, leg)));
        shape(g, "path", { d: "M8 14 C8 -2 30 -4 32 14 Z", fill: "#cdb48d", stroke: "#6e5a41", "stroke-width": "1.5" });
        shape(g, "path", { d: "M14 12 C15 4 26 3 27 12 M19 12 C19 8 23 8 23 12", fill: "none", stroke: "#6e5a41", "stroke-width": "1.3" });
        shape(g, "ellipse", { cx: "7", cy: "13", rx: "6", ry: "4.5", fill: "#d9825b" });
        shape(g, "path", { d: "M5 10 L3 3 M10 10 L10 3", stroke: "#d9825b", "stroke-width": "1.6" });
        shape(g, "circle", { cx: "3", cy: "3", r: "1.8", fill: "#10151b" });
        shape(g, "circle", { cx: "10", cy: "3", r: "1.8", fill: "#10151b" });
        return g;
      },
    },
    "canopy-fox": {
      host: "#pasture-visual",    // Herd's pasture (a plain box of drawn shapes)
      after: "#pasture-visual",
      draw(host) {
        const svg = shape(host, "svg", { viewBox: "0 0 60 40", width: "54", height: "36", "aria-hidden": "true", focusable: "false" });
        svg.setAttribute("style", "position:absolute;right:10px;bottom:6px;z-index:3;pointer-events:none");
        shape(svg, "path", { d: "M36 30 C50 34 60 24 55 13 C54 24 47 24 38 22 Z", fill: "#d96f2b" });
        shape(svg, "path", { d: "M55 13 C58 17 57 22 54 24 C54 20 54 17 55 13 Z", fill: "#f6efe4" });
        shape(svg, "ellipse", { cx: "31", cy: "27", rx: "13", ry: "8", fill: "#d96f2b" });
        ["M23 31 v8", "M30 33 v6", "M37 32 v7"].forEach((d) => shape(svg, "path", { d, stroke: "#5a3620", "stroke-width": "3", "stroke-linecap": "round" }));
        shape(svg, "path", { d: "M8 17 L10 4 L17 12 L23 12 L28 3 L31 17 C29 26 22 29 20 29 C16 29 9 26 8 17 Z", fill: "#e07c33" });
        shape(svg, "path", { d: "M9 19 C13 20 17 22 20 27 C23 22 26 20 30 19 C28 26 23 29 20 29 C16 29 11 26 9 19 Z", fill: "#f6efe4" });
        shape(svg, "circle", { cx: "15", cy: "18", r: "1.6", fill: "#1c140e" });
        shape(svg, "circle", { cx: "24", cy: "18", r: "1.6", fill: "#1c140e" });
        shape(svg, "circle", { cx: "20", cy: "27", r: "2", fill: "#1c140e" });
        return svg;
      },
    },
  };

  // ---- receiving game ------------------------------------------------------------------------------
  function show(cameo) {
    const art = ART[cameo.id];
    const host = art && document.querySelector(art.host);
    const anchor = art && document.querySelector(art.after);
    if (!host || !anchor || document.getElementById("cameo-" + cameo.id)) return;

    const note = document.createElement("p");
    note.id = "cameo-" + cameo.id;
    note.className = "noyvj-cameo-note";
    note.setAttribute("style", "display:flex;flex-wrap:wrap;gap:.5rem;align-items:center;justify-content:center;margin:.35rem 0;font-size:.85rem");
    const words = document.createElement("span");
    const button = document.createElement("button");
    button.type = "button";
    button.setAttribute("style", "min-height:44px;min-width:44px;padding:0 .9rem;border-radius:8px;border:1px solid currentColor;background:transparent;color:inherit;font:inherit;cursor:pointer");
    note.append(words, button);
    anchor.insertAdjacentElement("afterend", note);

    let drawn = null;
    function paint() {
      const hidden = flags().hidden.indexOf(cameo.id) >= 0;
      if (hidden && drawn) { drawn.remove(); drawn = null; }
      if (!hidden && !drawn) drawn = art.draw(host);
      if (drawn) drawn.setAttribute("data-cameo", cameo.id);
      words.textContent = hidden ? "A visitor from another game is hidden." : cameo.note;
      button.textContent = hidden ? "Show" : "Hide";
      button.setAttribute("aria-label", (hidden ? "Show" : "Hide") + " the visitor from another game");
    }
    button.addEventListener("click", () => {
      const now = flags();
      const at = now.hidden.indexOf(cameo.id);
      if (at >= 0) now.hidden.splice(at, 1); else now.hidden.push(cameo.id);
      store(now);
      paint();
    });
    paint();
  }

  // ---- source game ---------------------------------------------------------------------------------
  function earned() {
    let proxy = null;
    try {
      const getState = window.pyodide && window.pyodide.globals.get("get_state");
      if (!getState) return null;
      proxy = getState();
      const state = proxy && proxy.toJs ? proxy.toJs({ dict_converter: Object.fromEntries }) : proxy;
      const list = state && state.achievements_earned;
      return Array.isArray(list) ? list : [];
    } catch (e) {
      return null;
    } finally {
      if (proxy && typeof proxy.destroy === "function") proxy.destroy();
    }
  }

  function watch(pairs) {
    let timer = null;
    function look() {
      const list = earned();
      if (!list) return;
      const now = flags();
      pairs = pairs.filter((c) => now.found.indexOf(c.id) < 0);
      const fresh = pairs.filter((c) => list.indexOf(c.from.achievement) >= 0);
      if (fresh.length) {
        fresh.forEach((c) => now.found.push(c.id));
        store(now);
        pairs = pairs.filter((c) => fresh.indexOf(c) < 0);
      }
      if (!pairs.length && timer) { clearInterval(timer); timer = null; }
    }
    timer = setInterval(() => { if (!document.hidden) look(); }, 8000);
    document.addEventListener("visibilitychange", () => { if (document.hidden && pairs.length) look(); });
  }

  function start(data) {
    const cameos = data && Array.isArray(data.cameos) ? data.cameos.filter((c) => c && c.from && ART[c.id]) : [];
    const have = flags().found;
    cameos.filter((c) => c.to === GAME && have.indexOf(c.id) >= 0).forEach(show);
    const pending = cameos.filter((c) => c.from.game === GAME && have.indexOf(c.id) < 0);
    if (pending.length) watch(pending);
  }

  function load() {
    fetch(LIST_URL).then((res) => (res.ok ? res.json() : null)).then(start).catch(() => { /* offline without a copy */ });
  }
  if (document.readyState === "complete") load();
  else window.addEventListener("load", load);
})();
