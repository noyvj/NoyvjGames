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

  // ---- R4-AFPC-3: right-click (or the menu key, or Shift+F10) on an investment --------------------------
  const INVEST_IDS = ["resilience-invest-button", "growth-invest-button"];
  let menu = null;
  let note = null;
  let menuOrigin = null;
  let linked = null; // the skill whose linked nodes are marked

  function closeMenu(restore) {
    if (!menu || menu.hidden) return;
    menu.hidden = true;
    if (restore && menuOrigin && document.contains(menuOrigin)) menuOrigin.focus({ preventScroll: true });
  }

  function showNote(title, lines) {
    if (!note) {
      note = V.el("div");
      note.id = "view-note";
      note.setAttribute("role", "status");
      document.body.appendChild(note);
    }
    note.textContent = "";
    note.appendChild(V.el("p", "view-card-title", title));
    lines.forEach(function (line) { note.appendChild(V.el("p", "", line)); });
    note.appendChild(V.button("secondary", "Close", function () { note.hidden = true; }));
    note.hidden = false;
  }

  function lastRun() {
    const past = V.state().past;
    return past.length ? past[past.length - 1] : null;
  }

  function compareBuild() {
    const state = V.state();
    const last = lastRun();
    if (!last) return showNote("Compare with last run", ["No finished run is recorded yet."]);
    showNote("Compared with run #" + last.run, [
      "Run #" + last.run + " ended with Resilience " + last.resilience + ", Growth " + last.growth + " and " + last.score + " resources.",
      "This run so far: Resilience " + state.run.resilience + ", Growth " + state.run.growth + " and " + state.run.resources
        + " resources, at event " + Math.min(state.run.event_index + 1, state.run.events) + " of " + state.run.events + ".",
    ]);
  }

  function compareSkill(skill) {
    const last = lastRun();
    if (!last) return showNote("Compare with last run", ["No finished run is recorded yet."]);
    const used = skill.used_runs.indexOf(last.run) !== -1;
    showNote(skill.label + " and run #" + last.run, [
      used ? "Run #" + last.run + " was played with this skill."
        : last.date ? "Run #" + last.run + " was played without this skill."
          : "Run #" + last.run + " was recorded before the game noted which skills a run used.",
      "That run ended with " + last.score + " resources and prevented " + last.prevented + " damage.",
      skill.owned ? "You own it now." : "You do not own it yet.",
    ]);
  }

  function markLinked() {
    const skill = linked && skillById(linked);
    const ids = skill ? skill.prereqs.concat(skill.leads, [skill.id]) : [];
    document.querySelectorAll(".skill-row, .skill-map-node").forEach(function (node) {
      node.classList.toggle("view-linked", ids.indexOf(node.getAttribute("data-skill")) !== -1);
    });
  }

  function showLinked(skill) {
    linked = skill.id;
    V.call("select_skill_on_map", skill.id); // lights the route on the map
    const opener = V.byId("pc-open-pc-skillmap-panel");
    if (opener) opener.click();
    markLinked();
    const names = function (ids) { return ids.map(function (id) { return skillById(id).label; }).join(" and "); };
    showNote("Linked to " + skill.label, [
      skill.prereqs.length ? "Needs " + names(skill.prereqs) + "." : "Needs nothing first.",
      skill.leads.length ? "Leads to " + names(skill.leads) + "." : "Leads nowhere further.",
    ]);
  }

  function openMenu(target, x, y) {
    if (!menu) {
      menu = V.el("div");
      menu.id = "view-menu";
      menu.setAttribute("role", "menu");
      document.body.appendChild(menu);
      menu.addEventListener("keydown", function (event) {
        const items = Array.prototype.filter.call(menu.children, function (b) { return !b.disabled; });
        const at = items.indexOf(document.activeElement);
        if (event.key === "ArrowDown" || event.key === "ArrowUp") {
          event.preventDefault();
          items[(at + (event.key === "ArrowDown" ? 1 : items.length - 1)) % items.length].focus();
        } else if (event.key === "Escape" || event.key === "Tab") {
          event.preventDefault();
          closeMenu(true);
        }
        event.stopPropagation();
      });
    }
    menu.textContent = "";
    menuOrigin = target;
    const skill = skillById(target.getAttribute("data-skill"));
    const add = function (text, run, disabled) {
      const item = V.button("", text, function () { closeMenu(false); run(); });
      item.setAttribute("role", "menuitem");
      item.disabled = Boolean(disabled);
      menu.appendChild(item);
    };
    if (skill) {
      add(skill.owned ? "Pin as a goal (already yours)" : skill.pinned ? "Unpin goal" : "Pin as a goal",
        function () { V.press("skill-" + skill.id + "-pin-button"); }, skill.owned);
      add("Show linked nodes", function () { showLinked(skill); });
      add("Compare with last run", function () { compareSkill(skill); });
    } else {
      add("Compare with last run", compareBuild);
    }
    menu.setAttribute("aria-label", skill ? skill.label : "Investment");
    menu.hidden = false;
    menu.style.left = Math.max(4, Math.min(x, window.innerWidth - menu.offsetWidth - 8)) + "px";
    menu.style.top = Math.max(4, Math.min(y, window.innerHeight - menu.offsetHeight - 8)) + "px";
    const first = menu.querySelector("button:not([disabled])");
    if (first) first.focus({ preventScroll: true });
  }

  function investmentAt(event) {
    const selector = ".skill-row, .skill-map-node, #" + INVEST_IDS.join(", #");
    let node = event.target && event.target.closest ? event.target.closest(selector) : null;
    if (node) return node;
    // A disabled button does not receive mouse events itself, so look at what is under the pointer.
    const under = document.elementFromPoint(event.clientX, event.clientY);
    return under && under.closest ? under.closest(selector) : null;
  }

  parts.push({
    build: function () {
      document.addEventListener("contextmenu", function (event) {
        if (V.typing(event.target) || V.blocked()) return;
        const target = investmentAt(event);
        if (!target) { closeMenu(false); return; }
        event.preventDefault();
        let x = event.clientX;
        let y = event.clientY;
        if (!x && !y) { const at = target.getBoundingClientRect(); x = at.left + 20; y = at.top + 20; }
        openMenu(target, x, y);
      });
      // A Mac browser sends no contextmenu event for Shift+F10, so the keys are read directly.
      document.addEventListener("keydown", function (event) {
        if (event.key !== "ContextMenu" && !(event.key === "F10" && event.shiftKey)) return;
        const focused = document.activeElement;
        const target = focused && focused.closest ? focused.closest(".skill-row, .skill-map-node, #" + INVEST_IDS.join(", #")) : null;
        if (!target || V.blocked()) return;
        event.preventDefault();
        const at = target.getBoundingClientRect();
        openMenu(target, at.left + 20, at.top + 20);
      });
      document.addEventListener("pointerdown", function (event) {
        if (menu && !menu.contains(event.target)) closeMenu(false);
      }, true);
      window.addEventListener("keydown", function (event) {
        if (event.key !== "Escape") return;
        const open = (menu && !menu.hidden) || (note && !note.hidden);
        if (!open) return;
        closeMenu(true);
        if (note) note.hidden = true;
        linked = null;
        markLinked();
        event.__pcMenuOpened = true; // used up: the Desktop shell must not also open its Menu
      }, true);
    },
    update: markLinked,
  });

  V.onUpdate(start);
})();
