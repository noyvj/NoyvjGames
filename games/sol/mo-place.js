// Phone layout: reopening SOL puts you back on the same world, scroll position and open panel ("back where you
// were").
(function () {
  "use strict";
  const ui = window.SolUI;
  const { el, byId } = ui;
  const narrow = window.matchMedia("(max-width: 700px)");
  const PANELS = ["overview", "governor-report", "achievements", "stats", "build-plan", "chains", "charter", "observatory",
    "capsules", "scarcity", "splits", "prestige-tree", "changelog", "howto", "settings"];
  const PLACE = "sol-place";
  let recording = false;

  function remember() {
    if (!recording) return;
    if (!narrow.matches) return;
    const panel = PANELS.find((name) => { const node = byId(name + "-panel"); return node && !node.hidden; });
    ui.set(PLACE, { world: ui.data().worlds.find((w) => w.current).key, scroll: Math.round(window.scrollY), panel: panel || null });
  }

  function restore(place) {
    let moved = false;
    const world = ui.data().worlds.find((w) => w.key === place.world);
    if (world && world.unlocked && !world.current) moved = ui.call("ui_travel", world.key);
    if (place.panel && PANELS.includes(place.panel)) {
      const node = byId(place.panel + "-panel");
      if (node && node.hidden) { ui.openPanel(place.panel + "-toggle-button", place.panel + "-panel"); moved = true; }
    }
    if (place.scroll > 100) { window.scrollTo(0, place.scroll); moved = true; }
    if (!moved) return;
    const chip = el("div", { id: "sol-back-chip", role: "status" }, [el("span", { text: "Back where you were" })]);
    chip.append(el("button", { type: "button", "aria-label": "Dismiss", text: "✕", onclick: () => chip.remove() }));
    document.body.append(chip);
    setTimeout(() => chip.remove(), 6000);
  }

  // Waits for the opening screen's choice and the save it loads; a touch or key from the player cancels.
  async function resume() {
    const place = ui.get(PLACE, null);
    const screen = window.NoyvjOpeningScreen;
    const choice = screen && screen.choice ? await screen.choice : "continue";
    if (choice !== "new" && place && narrow.matches) {
      let touched = false;
      const stop = () => { touched = true; };
      ["touchstart", "pointerdown", "keydown"].forEach((n) => document.addEventListener(n, stop, { once: true, capture: true }));
      let stored = null;
      try { stored = localStorage.getItem("savecode:sol") || localStorage.getItem("hub_bearer_token"); } catch (e) { /* signed out */ }
      const until = Date.now() + (stored ? 15000 : 800);
      while (!touched && !ui.call("ui_load_count") && Date.now() < until) await new Promise((r) => setTimeout(r, 200));
      if (!touched) restore(place);
    }
    recording = true;
  }

  ui.ready.then(() => {
    resume();
    setInterval(remember, 3000);
    window.addEventListener("pagehide", remember);
    document.addEventListener("visibilitychange", () => { if (document.visibilityState === "hidden") remember(); });
  });
})();
