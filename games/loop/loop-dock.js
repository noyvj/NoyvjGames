// H-11: the phone layout. On narrow screens a bottom dock (shared/mobile-dock.js moves it to the page body) has three tabs,
// Chain / Invest / Stats, and Advance Cycle; only the chosen tab's sections show. Swiping left or right changes tab. The
// sticky numbers strip (shared/mobile-hud.js) stays on top. Wider screens and the Desktop page are unchanged. Nothing here
// touches the game: it only marks sections with data-loop-tab and clicks the page's own Advance button.
(function () {
  "use strict";
  const TABS = [["chain", "Chain"], ["invest", "Invest"], ["stats", "Stats"]];
  const SECTIONS = {
    chain: [".tagline", ".context-blurb", "#goods-category-picker", "#mode-status", "#shock-section", "#relabel-goods-panel",
      "#info-page-toggle-button", "#info-page-panel", "#chain-flow-section"],
    invest: ["#daily-slot", "#levels-open-button", "#puzzle-bar", "#landfill-panel", "#autopilot-panel", "#circularity",
      "#trade-network", "#pool-section", "#cycle-note-row", "#juggle-panel"],
    stats: ["#status", "#feedback-prompt"],
  };
  const KEY = "loop-dock-tab";
  const SWIPE_MIN = 70; // px sideways, and at least twice the up-and-down movement
  const SWIPE_MS = 700;
  let active = "chain";
  const buttons = {};

  function show(tab, keepScroll) {
    if (!buttons[tab]) return;
    const changed = tab !== active;
    active = tab;
    document.body.setAttribute("data-loop-active", tab);
    TABS.forEach(([id]) => buttons[id].setAttribute("aria-pressed", String(id === tab)));
    try { localStorage.setItem(KEY, tab); } catch (e) { /* the tab then starts on Chain next time */ }
    if (changed && !keepScroll && window.matchMedia("(max-width: 640px)").matches) window.scrollTo(0, 0);
  }

  function step(by) {
    const index = TABS.findIndex(([id]) => id === active) + by;
    if (index >= 0 && index < TABS.length) show(TABS[index][0]);
  }

  // A swipe that starts on a control or inside something that scrolls sideways belongs to that thing.
  function ownsGesture(node, root) {
    for (let n = node; n && n !== root; n = n.parentElement) {
      if (/^(INPUT|SELECT|TEXTAREA)$/.test(n.tagName) || n.hasAttribute("data-loop-gesture")) return true;
      if (n.scrollWidth > n.clientWidth + 2 && /(auto|scroll)/.test(getComputedStyle(n).overflowX)) return true;
    }
    return false;
  }

  function wireSwipe(root) {
    let start = null;
    root.addEventListener("touchstart", (e) => {
      start = e.touches.length === 1 && !ownsGesture(e.target, root)
        ? { x: e.touches[0].clientX, y: e.touches[0].clientY, at: Date.now() } : null;
    }, { passive: true });
    root.addEventListener("touchend", (e) => {
      if (!start || !window.matchMedia("(max-width: 640px)").matches) return;
      const dx = e.changedTouches[0].clientX - start.x;
      const dy = e.changedTouches[0].clientY - start.y;
      if (Math.abs(dx) >= SWIPE_MIN && Math.abs(dx) > 2 * Math.abs(dy) && Date.now() - start.at <= SWIPE_MS) step(dx < 0 ? 1 : -1);
      start = null;
    }, { passive: true });
  }

  function watch(selector, run) {
    const node = document.querySelector(selector);
    if (node) new MutationObserver(() => { if (!node.hidden) run(); }).observe(node, { attributes: true, attributeFilter: ["hidden"] });
  }

  function build() {
    const dock = document.createElement("nav");
    dock.id = "loop-dock";
    dock.setAttribute("aria-label", "Loop sections");
    TABS.forEach(([id, label]) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "loop-dock-tab";
      button.textContent = label;
      button.addEventListener("click", () => show(id));
      buttons[id] = button;
      dock.append(button);
    });
    const source = document.getElementById("advance-cycle-button");
    const advance = document.createElement("button");
    advance.type = "button";
    advance.id = "loop-dock-advance";
    advance.textContent = "Advance ▸";
    advance.setAttribute("aria-label", "Advance Cycle");
    advance.addEventListener("click", () => source.click());
    new MutationObserver(() => { advance.disabled = source.disabled; }).observe(source, { attributes: true, attributeFilter: ["disabled"] });
    dock.append(advance);
    return dock;
  }

  window.LoopDock = {
    show,
    init() {
      // The Desktop page has its own layout (pc.js defines its tutorial steps before this runs).
      if (window.LOOP_PC_TUTORIAL_STEPS || !window.MobileDock || document.getElementById("loop-dock")) return;
      const root = document.getElementById("game");
      Object.entries(SECTIONS).forEach(([tab, selectors]) => selectors.forEach((selector) => {
        const node = root.querySelector(selector);
        if (node) node.setAttribute("data-loop-tab", tab);
      }));
      root.append(build());
      document.body.classList.add("loop-tabs");
      let stored = null;
      try { stored = localStorage.getItem(KEY); } catch (e) { /* none */ }
      show(SECTIONS[stored] ? stored : "chain", true);
      window.MobileDock.init("#loop-dock");
      wireSwipe(root);
      watch("#load-note", () => show("stats")); // a repaired save is told on the Stats tab
      watch("#puzzle-bar", () => show("invest", true)); // a level or the daily starts where its bar is
    },
  };
})();
