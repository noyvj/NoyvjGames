// Phone layout: reopening SOL puts you back on the same world, scroll position and open panel ("back where you
// were"), and the installed app first shows a one-card summary while the game loads.
(function () {
  "use strict";
  const ui = window.SolUI;
  const { el, byId } = ui;
  const narrow = window.matchMedia("(max-width: 700px)");
  const PANELS = ["overview", "governor-report", "achievements", "stats", "build-plan", "chains", "charter", "observatory",
    "capsules", "scarcity", "splits", "prestige-tree", "changelog", "howto", "settings"];
  const PLACE = "sol-place";
  const SUMMARY = "sol-summary";
  let recording = false;

  // ---- the summary card (installed app only), shown at once from what was noted last time -----------
  function showSummary() {
    const installed = window.matchMedia("(display-mode: standalone)").matches || window.navigator.standalone === true;
    const last = ui.get(SUMMARY, null);
    if (!installed || !last) return;
    const open = el("button", { type: "button", id: "sol-summary-open", text: "Open SOL" });
    const card = el("div", { id: "sol-summary", class: "sol-modal", role: "dialog", "aria-modal": "true", "aria-label": "Your system at a glance" },
      [el("div", { class: "sol-summary-card" }, [
        el("h2", { text: "Your system" }),
        el("p", { text: last.finished + " of 8 worlds finished" }),
        el("p", { text: last.goal ? "Next goal: " + last.goal : "Every goal is done" }),
        el("p", { text: last.income ? "Income per second: " + last.income : "Nothing is producing yet" }),
        el("small", { text: "As of " + new Date(last.at).toLocaleString() }),
        open,
      ])]);
    open.addEventListener("click", () => card.remove());
    document.body.append(card);
    open.focus();
  }
  showSummary();

  function note() {
    const data = ui.data();
    const earning = data.worlds.filter((w) => w.unlocked && w.rate > 0).sort((a, b) => b.rate - a.rate);
    ui.set(SUMMARY, {
      at: Date.now(),
      finished: data.finished,
      goal: data.goal && data.goal.label + " (" + data.goal.current + " of " + data.goal.target + ")",
      income: earning.slice(0, 3).map((w) => "+" + Math.round(w.rate * 10) / 10 + " " + w.resource).join(", ") +
        (earning.length > 3 ? " and " + (earning.length - 3) + " more" : ""),
    });
  }

  function remember() {
    if (!recording) return;
    note();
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
