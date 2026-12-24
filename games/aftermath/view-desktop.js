/* Aftermath, Desktop page only (does nothing on the Classic page). Built on view-common.js. Everything here is a
   second way to reach the game's own buttons or a second look at its own numbers. */
(function () {
  "use strict";
  const V = window.AftermathViews;
  if (!V || !V.desktop) return;
  const parts = []; // each: { build(state) once, update(state) every redraw }
  let built = false;

  function start(state) {
    if (!built) {
      built = true;
      parts.forEach(function (p) { if (p.build) p.build(state); });
    }
    parts.forEach(function (p) { if (p.update) p.update(state); });
  }

  // ---- R4-AFPC-2: the hotkey bar -------------------------------------------------------------------------
  const KEYS = [
    { key: "1", label: "Invest Resilience", id: "resilience-invest-button" },
    { key: "2", label: "Invest Growth", id: "growth-invest-button" },
    { key: "Enter", label: "Face event", id: "resolve-event-button" },
    { key: "U", label: "Undo", id: "undo-allocation-button" },
  ];
  const keyButtons = {};

  function light(id) {
    const button = keyButtons[id];
    if (!button) return;
    button.classList.add("view-lit");
    window.clearTimeout(button.litTimer);
    button.litTimer = window.setTimeout(function () { button.classList.remove("view-lit"); }, 260);
  }

  parts.push({
    build: function () {
      const stage = V.byId("pc-stage");
      if (!stage) return;
      const bar = V.el("div");
      bar.id = "view-hotbar";
      bar.setAttribute("role", "group");
      bar.setAttribute("aria-label", "Hotkeys");
      KEYS.forEach(function (spec) {
        const button = V.button("view-key", undefined, function () { V.press(spec.id); });
        button.setAttribute("aria-keyshortcuts", spec.key);
        button.appendChild(V.el("kbd", "", spec.key));
        button.appendChild(V.el("span", "", spec.label));
        keyButtons[spec.id] = button;
        bar.appendChild(button);
        const original = V.byId(spec.id);
        if (original) original.addEventListener("click", function () { light(spec.id); });
      });
      stage.insertBefore(bar, V.byId("pc-hintbar"));
      // Capture phase: the button is still enabled here even if this press is the last one it can take.
      document.addEventListener("keydown", function (event) {
        if (event.ctrlKey || event.metaKey || event.altKey || V.typing(event.target) || V.blocked()) return;
        const backdrop = V.byId("pc-backdrop");
        if (backdrop && !backdrop.hidden) return;
        const spec = KEYS.find(function (s) { return s.key.toLowerCase() === String(event.key).toLowerCase(); });
        if (!spec) return;
        const original = V.byId(spec.id);
        if (original && !original.disabled && !original.hidden) light(spec.id);
      }, true);
    },
    update: function () {
      KEYS.forEach(function (spec) {
        const original = V.byId(spec.id);
        if (original && keyButtons[spec.id]) keyButtons[spec.id].disabled = original.disabled || original.hidden;
      });
    },
  });

  // A floating card that follows what is hovered or focused; several helpers share this one.
  let card = null;
  function showCard(anchor, lines) {
    if (!card) {
      card = V.el("div");
      card.id = "view-card";
      card.setAttribute("role", "tooltip");
      document.body.appendChild(card);
    }
    card.textContent = "";
    lines.forEach(function (line) { card.appendChild(V.el("p", line[1] || "", line[0])); });
    card.hidden = false;
    const at = anchor.getBoundingClientRect();
    const width = card.offsetWidth;
    const height = card.offsetHeight;
    let left = at.right + 10;
    if (left + width > window.innerWidth - 8) left = at.left - width - 10;
    if (left < 8) left = Math.max(8, Math.min(at.left, window.innerWidth - width - 8));
    card.style.left = left + "px";
    card.style.top = Math.max(8, Math.min(at.top, window.innerHeight - height - 8)) + "px";
  }
  function hideCard() { if (card) card.hidden = true; }
  document.addEventListener("keydown", function (event) { if (event.key === "Escape") hideCard(); }, true);

  // Show a card while the pointer or the keyboard is on a matching element inside `rootId`.
  function hoverCards(rootId, selector, linesFor) {
    const root = V.byId(rootId);
    if (!root) return;
    function over(event) {
      const node = event.target.closest ? event.target.closest(selector) : null;
      if (!node) return;
      const lines = linesFor(node);
      if (lines) showCard(node, lines);
    }
    root.addEventListener("mouseover", over);
    root.addEventListener("focusin", over);
    root.addEventListener("mouseout", hideCard);
    root.addEventListener("focusout", hideCard);
    root.addEventListener("pointerdown", hideCard);
  }

  function skillById(id) {
    const state = V.state();
    return state && state.skills.find(function (s) { return s.id === id; });
  }

  // ---- R4-AFPC-1: the skill map as a Desktop map: wheel zoom and drag (ui.js), and a card on every node ----
  function skillCardLines(skill) {
    const lines = [[skill.label, "view-card-title"], ["Cost " + skill.cost + " knowledge"], [skill.effect]];
    if (skill.owned) lines.push(["Owned"]);
    else if (skill.missing.length) lines.push(["Locked: needs " + skill.missing.join(" and ")]);
    else if (skill.available) lines.push(["You can unlock it now"]);
    else lines.push(["Not affordable yet"]);
    lines.push([skill.used_runs.length
      ? "Used in run" + (skill.used_runs.length === 1 ? " " : "s ") + skill.used_runs.slice(-8).map(function (n) { return "#" + n; }).join(", ")
        + (skill.used_runs.length > 8 ? " and " + (skill.used_runs.length - 8) + " earlier" : "")
      : "No recorded run has used it yet", "view-card-note"]);
    return lines;
  }

  parts.push({
    build: function () {
      hoverCards("skill-map-viewport", ".skill-map-node", function (node) {
        const skill = skillById(node.getAttribute("data-skill"));
        return skill && skillCardLines(skill);
      });
      const help = V.byId("skill-map-help");
      if (help) help.textContent = help.textContent.replace("hold Ctrl and scroll to zoom", "scroll the wheel to zoom; point at a skill for its card");
    },
  });

  V.onUpdate(start);
})();
