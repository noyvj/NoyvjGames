/* Continuum, Desktop page only -- R4-COPC-7: the log as a docked, scrollable side panel on a wide screen, with
 * filter chips for events, research and citizens. Off until the player opens it (the 📜 button); the choice and
 * the chips are remembered. Under 1100px the dock is not offered (the Log window in the Menu stays).
 */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT !== "pc" || !window.ContinuumUI) return;
  const UI = window.ContinuumUI;
  const KEY = "continuum-pc-logdock";
  const TYPES = [["all", "All"], ["events", "Events"], ["research", "Research"], ["citizens", "Citizens"]];
  const wide = window.matchMedia("(min-width: 1100px)");
  let dock = null, list = null, toggle = null, state = { open: false, filter: "all" };

  try {
    const saved = JSON.parse(localStorage.getItem(KEY) || "null");
    if (saved) state = { open: saved.open === true, filter: TYPES.some((t) => t[0] === saved.filter) ? saved.filter : "all" };
  } catch (err) { /* defaults */ }
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (err) { /* not kept */ } };

  function build() {
    dock = UI.el("aside", "cx-logdock");
    dock.id = "cx-logdock";
    dock.setAttribute("aria-label", "Settlement log");
    dock.hidden = true;
    const head = UI.el("div", "cx-logdock-head");
    const close = UI.button("\u2715", () => set(false), "cx-close");
    close.setAttribute("aria-label", "Close the log panel");
    head.append(UI.el("h2", null, "Log"), close);
    const chips = UI.el("div", "cx-chips");
    chips.setAttribute("role", "group");
    chips.setAttribute("aria-label", "Show");
    TYPES.forEach(([id, label]) => {
      const chip = UI.button(label, () => { state.filter = id; save(); draw(); }, "cx-chip");
      chip.dataset.filter = id;
      chips.appendChild(chip);
    });
    list = UI.el("ol", "cx-loglist");
    list.tabIndex = 0;
    list.setAttribute("aria-label", "Log entries, newest first");
    dock.append(head, chips, list);
    document.body.appendChild(dock);
  }

  function draw() {
    if (!dock || dock.hidden) return;
    dock.querySelectorAll(".cx-chip").forEach((c) => c.setAttribute("aria-pressed", c.dataset.filter === state.filter ? "true" : "false"));
    const rows = (UI.json("log_entries_json") || []).filter((r) => state.filter === "all" || r.type === state.filter);
    list.textContent = "";
    rows.forEach((row) => {
      const li = UI.el("li", "cx-logrow cx-logrow--" + row.type);
      const label = row.type === "events" ? "Event" : row.type === "research" ? "Research" : "Citizen";
      li.append(UI.el("span", "cx-dim", "Season " + row.season + " \u00b7 " + label), UI.el("p", null, row.text));
      list.appendChild(li);
    });
    if (!rows.length) list.appendChild(UI.el("li", "cx-dim", "Nothing here yet."));
  }

  function apply() {
    const open = state.open && wide.matches;
    dock.hidden = !open;
    document.body.classList.toggle("cx-logdock-open", open);
    if (toggle) toggle.setAttribute("aria-pressed", open ? "true" : "false");
    draw();
    if (window.ContinuumScene) setTimeout(() => window.ContinuumScene.resize(), 30);
  }

  function set(open) {
    state.open = open;
    save();
    apply();
    if (!open && toggle) toggle.focus();
  }

  UI.ready(() => {
    build();
    const bar = document.querySelector(".game-toolbar");
    if (bar) {
      toggle = UI.button("\ud83d\udcdc", () => set(!(state.open && wide.matches)), "secondary cx-logdock-button");
      toggle.id = "pc-logdock-button";
      toggle.title = "Log panel beside the scene";
      toggle.setAttribute("aria-label", "Show or hide the log panel beside the scene");
      bar.appendChild(toggle);
    }
    wide.addEventListener("change", apply);
    UI.onRender(draw);
    apply();
  });
})();
