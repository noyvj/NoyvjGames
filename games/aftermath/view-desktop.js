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

  // ---- R4-AFPC-4: Ctrl+F (Cmd+F) finds in the tree: other skills dim, Enter jumps to the next match -------
  const finds = []; // one find bar above the list, one in the skill map window
  let query = "";
  let found = -1;

  function matches() {
    const words = query.toLowerCase().split(/\s+/).filter(Boolean);
    const state = V.state();
    if (!words.length || !state) return null;
    return state.skills.filter(function (s) {
      const text = s.search.toLowerCase();
      return words.every(function (w) { return text.indexOf(w) !== -1; });
    }).map(function (s) { return s.id; });
  }

  function applyFind() {
    const ids = matches();
    document.querySelectorAll(".skill-row, .skill-map-node").forEach(function (node) {
      node.classList.toggle("view-dim", Boolean(ids) && ids.indexOf(node.getAttribute("data-skill")) === -1);
    });
    finds.forEach(function (bar) {
      if (bar.input.value !== query) bar.input.value = query;
      bar.count.textContent = !ids ? "" : ids.length === 0 ? "No match"
        : (found >= 0 ? (found % ids.length) + 1 + " of " : "") + ids.length + (ids.length === 1 ? " match" : " matches");
    });
  }

  function jump(step, bar) {
    const ids = matches();
    if (!ids || !ids.length) return;
    found = found < 0 ? (step > 0 ? 0 : ids.length - 1) : (found + step + ids.length) % ids.length;
    const id = ids[found];
    const prefix = bar.onMap ? "skill-map-node-" : "skill-";
    const node = V.byId(bar.onMap ? prefix + id : prefix + id + "-row");
    applyFind();
    if (!node) return;
    document.querySelectorAll(".view-found").forEach(function (n) { n.classList.remove("view-found"); });
    node.classList.add("view-found");
    if (!bar.onMap) node.scrollIntoView({ block: "nearest" });
    else { node.focus(); bar.input.focus({ preventScroll: true }); }
  }

  function findBar(id, onMap) {
    const box = V.el("div", "view-find");
    const label = V.el("label", "", "Find in the tree (Ctrl+F)");
    const input = V.el("input");
    input.type = "text";
    input.id = id;
    input.setAttribute("autocomplete", "off");
    input.placeholder = "A word, like flood";
    label.htmlFor = id;
    const count = V.el("span", "view-find-count");
    count.setAttribute("role", "status");
    const bar = { input: input, count: count, onMap: onMap, box: box };
    input.addEventListener("input", function () { query = input.value; found = -1; applyFind(); });
    input.addEventListener("keydown", function (event) {
      if (event.key === "Enter") { event.preventDefault(); jump(event.shiftKey ? -1 : 1, bar); }
    });
    box.appendChild(label);
    box.appendChild(input);
    box.appendChild(V.button("secondary view-find-next", "Next", function () { jump(1, bar); }));
    box.appendChild(count);
    finds.push(bar);
    return box;
  }

  parts.push({
    build: function () {
      const tree = V.byId("skill-tree");
      if (tree) tree.insertBefore(findBar("view-find-input", false), tree.firstChild);
      const help = V.byId("skill-map-help");
      if (help) help.parentNode.insertBefore(findBar("view-find-map-input", true), help);
      window.addEventListener("keydown", function (event) {
        const bar = finds.find(function (b) { return b.input === event.target; });
        if (event.key === "Escape" && bar && query) {
          query = "";
          found = -1;
          applyFind();
          event.__pcMenuOpened = true;
          event.stopPropagation();
          return;
        }
        if (!(event.ctrlKey || event.metaKey) || event.altKey || String(event.key).toLowerCase() !== "f" || V.blocked()) return;
        const map = V.byId("skill-map-panel");
        const onMap = Boolean(map && map.getClientRects().length);
        const target = finds.find(function (b) { return b.onMap === onMap; });
        // Another window over the game: leave the browser's own find alone.
        const backdrop = V.byId("pc-backdrop");
        if (!target || (backdrop && !backdrop.hidden && !onMap)) return;
        event.preventDefault();
        target.input.focus();
        target.input.select();
      }, true);
    },
    update: applyFind,
  });

  // The Disaster Codex drawn from the snapshot, for the floating window and the wide layout's third column.
  function fillCodex(box, state) {
    const coming = state.cards.find(function (c) { return c.state === "next"; });
    box.textContent = "";
    box.appendChild(V.el("p", "view-codex-summary", state.codex_summary));
    state.codex.forEach(function (row) {
      const isNext = Boolean(coming && coming.type === row.type);
      const item = V.el("section", "view-codex-row" + (isNext ? " view-codex-row--next" : ""));
      item.appendChild(V.el("h3", "", row.icon + " " + row.label + (isNext ? " (coming next)" : "")));
      item.appendChild(V.el("p", "", row.stats));
      if (row.title) {
        item.appendChild(V.el("p", "view-codex-note", "In the real world: " + row.title + ". " + row.text));
        const link = V.el("a", "", "Source: " + row.source);
        link.href = row.url;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        item.appendChild(link);
      }
      box.appendChild(item);
    });
  }

  // ---- R4-AFPC-5: the Codex as a floating window that can be moved, resized and kept open ----------------
  const FLOAT_KEY = "aftermath-codex-float";
  let floatBox = null;
  let floatBody = null;
  let floatOpener = null;
  let place = null;

  function savedPlace() {
    try { return JSON.parse(V.read(FLOAT_KEY)) || {}; } catch (e) { return {}; }
  }

  function applyPlace() {
    place.w = Math.max(240, Math.min(place.w || 340, window.innerWidth - 8));
    place.h = Math.max(160, Math.min(place.h || 420, window.innerHeight - 8));
    place.x = Math.max(0, Math.min(place.x === undefined ? 16 : place.x, window.innerWidth - place.w));
    place.y = Math.max(0, Math.min(place.y === undefined ? 120 : place.y, window.innerHeight - 48));
    floatBox.style.left = place.x + "px";
    floatBox.style.top = place.y + "px";
    floatBox.style.width = place.w + "px";
    floatBox.style.height = place.h + "px";
  }

  function savePlace() { V.write(FLOAT_KEY, JSON.stringify(place)); }

  function setFloat(open) {
    if (open && !floatBox) buildFloat();
    if (!floatBox) return;
    if (open) {
      floatOpener = document.activeElement;
      const modal = V.byId("codex-panel");
      if (modal && !modal.hidden) V.press("codex-toggle-button"); // the modal codex window closes
      floatBox.hidden = false;
      applyPlace();
      if (V.state()) fillCodex(floatBody, V.state());
      floatBox.querySelector(".view-float-title").focus({ preventScroll: true });
    } else {
      floatBox.hidden = true;
      if (floatOpener && document.contains(floatOpener) && floatOpener.getClientRects().length) floatOpener.focus({ preventScroll: true });
    }
    place.open = open;
    savePlace();
  }

  function buildFloat() {
    place = place || savedPlace();
    floatBox = V.el("div");
    floatBox.id = "view-codex-float";
    floatBox.hidden = true;
    floatBox.setAttribute("role", "dialog");
    floatBox.setAttribute("aria-label", "Floating Disaster Codex");
    const bar = V.el("div", "view-float-bar");
    const title = V.el("h2", "view-float-title", "Disaster Codex");
    title.tabIndex = 0;
    title.title = "Drag to move. Arrow keys move, Shift and arrows resize.";
    const close = V.button("view-float-close", "\u2715", function () { setFloat(false); });
    close.setAttribute("aria-label", "Close the floating codex");
    bar.appendChild(title);
    bar.appendChild(close);
    floatBody = V.el("div", "view-float-body");
    floatBody.tabIndex = 0;
    floatBox.appendChild(bar);
    floatBox.appendChild(floatBody);
    document.body.appendChild(floatBox);

    let drag = null;
    bar.addEventListener("pointerdown", function (event) {
      if (event.button !== 0 || event.target === close) return;
      drag = { dx: event.clientX - place.x, dy: event.clientY - place.y, id: event.pointerId };
      try { bar.setPointerCapture(event.pointerId); } catch (e) { /* synthetic events have no active pointer */ }
    });
    bar.addEventListener("pointermove", function (event) {
      if (!drag || event.pointerId !== drag.id) return;
      place.x = event.clientX - drag.dx;
      place.y = event.clientY - drag.dy;
      applyPlace();
    });
    const drop = function () { if (drag) { drag = null; savePlace(); } };
    bar.addEventListener("pointerup", drop);
    bar.addEventListener("pointercancel", drop);
    title.addEventListener("keydown", function (event) {
      const step = { ArrowLeft: [-24, 0], ArrowRight: [24, 0], ArrowUp: [0, -24], ArrowDown: [0, 24] }[event.key];
      if (!step) return;
      event.preventDefault();
      if (event.shiftKey) { place.w += step[0]; place.h += step[1]; } else { place.x += step[0]; place.y += step[1]; }
      applyPlace();
      savePlace();
    });
    if (window.ResizeObserver) {
      new ResizeObserver(function () {
        if (floatBox.hidden || !floatBox.offsetWidth) return;
        if (Math.abs(floatBox.offsetWidth - place.w) < 2 && Math.abs(floatBox.offsetHeight - place.h) < 2) return;
        place.w = floatBox.offsetWidth; // resized with the corner handle
        place.h = floatBox.offsetHeight;
        savePlace();
      }).observe(floatBox);
    }
  }

  parts.push({
    build: function () {
      const panel = V.byId("codex-panel");
      const bar = panel && panel.parentNode.querySelector(".pc-window-bar");
      const floatButton = function (text) { return V.button("secondary view-float-open", text, function () { setFloat(true); }); };
      if (bar) bar.insertBefore(floatButton("\u29C9 Float"), bar.querySelector(".pc-window-close"));
      const hotbar = V.byId("view-hotbar");
      if (hotbar) {
        const button = floatButton("\u29C9 Codex");
        button.className = "view-key view-key--extra view-float-open";
        button.setAttribute("aria-label", "Float the Disaster Codex");
        hotbar.appendChild(button);
      }
      window.addEventListener("keydown", function (event) {
        if (event.key !== "Escape" || !floatBox || floatBox.hidden || !floatBox.contains(event.target)) return;
        setFloat(false);
        event.__pcMenuOpened = true;
        event.stopPropagation();
      }, true);
      place = savedPlace();
      if (place.open) setFloat(true);
    },
    update: function (state) { if (floatBox && !floatBox.hidden) fillCodex(floatBody, state); },
  });

  // ---- R4-AFPC-10: above 1800px the run, the tree and the Codex are three columns that stay open ------
  let codexColumn = null;
  parts.push({
    build: function () {
      const body = V.byId("pc-body");
      if (!body) return;
      codexColumn = V.el("aside");
      codexColumn.id = "view-codex-column";
      codexColumn.setAttribute("aria-label", "Disaster Codex column");
      codexColumn.tabIndex = 0;
      codexColumn.appendChild(V.el("h2", "", "Disaster Codex"));
      codexColumn.appendChild(V.el("div", "view-codex-column-body"));
      body.appendChild(codexColumn);
      body.classList.add("view-has-codex");
    },
    update: function (state) { if (codexColumn) fillCodex(codexColumn.lastChild, state); },
  });

  // ---- R4-AFPC-6: Past Runs as a sortable table; a row opens that run's event ribbon --------------------
  const COLUMNS = [
    { key: "run", label: "Run" }, { key: "date", label: "Date" }, { key: "severity", label: "Severity" },
    { key: "prevented", label: "Damage prevented" }, { key: "resilience", label: "Resilience reached" },
    { key: "score", label: "Score" },
  ];
  let tableView = V.read("aftermath-runs-view") === "table";
  let sortKey = "run";
  let sortDown = true;
  let openRun = null;
  let tableBox = null;
  const viewButtons = {};

  function ribbon(row) {
    const list = V.el("ol", "view-ribbon");
    list.setAttribute("aria-label", "Events of run " + row.run);
    row.events.forEach(function (e) {
      const item = V.el("li", "view-ribbon-event view-ribbon--" + e.severity);
      item.appendChild(V.el("span", "view-ribbon-name", e.icon + " " + e.label));
      item.appendChild(V.el("span", "", e.damage + " damage, " + e.severity));
      item.appendChild(V.el("span", "", e.prevented + " prevented"));
      list.appendChild(item);
    });
    return list;
  }

  function drawTable() {
    const state = V.state();
    if (!tableBox || !state) return;
    const listing = V.byId("past-runs-list");
    const controls = V.byId("past-runs-controls");
    const compare = V.byId("past-runs-compare");
    tableBox.hidden = !tableView;
    if (listing) listing.classList.toggle("view-off", tableView);
    if (controls) controls.classList.toggle("view-off", tableView);
    if (compare) compare.classList.toggle("view-off", tableView);
    viewButtons.cards.setAttribute("aria-pressed", String(!tableView));
    viewButtons.table.setAttribute("aria-pressed", String(tableView));
    if (!tableView) return;
    // Redrawing must not drop the keyboard focus.
    const focused = tableBox.contains(document.activeElement) ? document.activeElement.getAttribute("data-focus") : null;
    tableBox.textContent = "";
    if (!state.past.length) {
      tableBox.appendChild(V.el("p", "", "No finished run yet. Complete a run and it is listed here."));
      return;
    }
    const rows = state.past.slice().sort(function (a, b) {
      const x = a[sortKey];
      const y = b[sortKey];
      const order = x < y ? -1 : x > y ? 1 : a.run - b.run;
      return sortDown ? -order : order;
    });
    const table = V.el("table", "view-runs");
    table.appendChild(V.el("caption", "sr-only", "Past runs. Column headings sort; a run number opens its events."));
    const head = V.el("tr");
    COLUMNS.forEach(function (column) {
      const th = V.el("th");
      th.scope = "col";
      const on = sortKey === column.key;
      th.setAttribute("aria-sort", on ? (sortDown ? "descending" : "ascending") : "none");
      const button = V.button("view-sort", column.label + (on ? (sortDown ? " \u25BC" : " \u25B2") : ""), function () {
        sortDown = sortKey === column.key ? !sortDown : true;
        sortKey = column.key;
        drawTable();
      });
      button.setAttribute("data-focus", "sort-" + column.key);
      th.appendChild(button);
      head.appendChild(th);
    });
    const thead = V.el("thead");
    thead.appendChild(head);
    table.appendChild(thead);
    const body = V.el("tbody");
    rows.forEach(function (row) {
      const line = V.el("tr", "view-run-row");
      const first = V.el("td");
      const open = openRun === row.run;
      const toggle = V.button("view-run-open", "#" + row.run + (row.archived ? " (archived)" : ""));
      toggle.setAttribute("aria-expanded", String(open));
      toggle.setAttribute("data-focus", "run-" + row.run);
      toggle.title = row.mode;
      first.appendChild(toggle);
      line.appendChild(first);
      [row.date || "not noted", row.severity.toFixed(2) + "\u00D7", row.prevented, row.resilience, row.score].forEach(function (value) {
        line.appendChild(V.el("td", "", String(value)));
      });
      line.addEventListener("click", function () { openRun = open ? null : row.run; drawTable(); });
      body.appendChild(line);
      if (open) {
        const detail = V.el("tr", "view-run-detail");
        const cell = V.el("td");
        cell.colSpan = COLUMNS.length;
        cell.appendChild(V.el("p", "", "Run #" + row.run + ": " + row.mode + ". " + row.knowledge + " knowledge earned."));
        cell.appendChild(ribbon(row));
        detail.appendChild(cell);
        body.appendChild(detail);
      }
    });
    table.appendChild(body);
    tableBox.appendChild(table);
    if (focused) {
      const again = tableBox.querySelector("[data-focus='" + focused + "']");
      if (again) again.focus({ preventScroll: true });
    }
  }

  parts.push({
    build: function () {
      const panel = V.byId("past-runs-panel");
      if (!panel) return;
      const bar = V.el("div", "view-runs-switch");
      bar.setAttribute("role", "group");
      bar.setAttribute("aria-label", "Past runs view");
      ["cards", "table"].forEach(function (name) {
        viewButtons[name] = V.button("secondary", name === "cards" ? "Cards" : "Table", function () {
          tableView = name === "table";
          V.write("aftermath-runs-view", name);
          drawTable();
        });
        bar.appendChild(viewButtons[name]);
      });
      tableBox = V.el("div");
      tableBox.id = "view-runs-table";
      panel.insertBefore(tableBox, panel.firstChild);
      panel.insertBefore(bar, panel.firstChild);
    },
    update: drawTable,
  });

  // ---- R4-AFPC-7: interface size, compact / normal / roomy, for every panel at once ----------------------
  const DENSITY_KEY = "aftermath-ui-density";
  const DENSITIES = [["compact", "Compact"], ["normal", "Normal"], ["roomy", "Roomy"]];
  let densitySelect = null;

  function setDensity(value, remember) {
    const known = DENSITIES.some(function (d) { return d[0] === value; }) ? value : "normal";
    if (known === "normal") document.documentElement.removeAttribute("data-density");
    else document.documentElement.setAttribute("data-density", known);
    if (densitySelect) densitySelect.value = known;
    if (remember) V.write(DENSITY_KEY, known);
  }

  setDensity(V.read(DENSITY_KEY), false); // applied at once, before the engine loads

  parts.push({
    build: function () {
      const panel = V.byId("settings-panel");
      const reset = V.byId("settings-reset-button");
      if (!panel || !reset) return;
      const row = V.el("div", "settings-row");
      const label = V.el("label", "settings-label", "Interface size (all panels)");
      densitySelect = V.el("select");
      densitySelect.id = "view-density-select";
      label.htmlFor = densitySelect.id;
      DENSITIES.forEach(function (d) {
        const option = V.el("option", "", d[1]);
        option.value = d[0];
        densitySelect.appendChild(option);
      });
      densitySelect.addEventListener("change", function () { setDensity(densitySelect.value, true); });
      row.appendChild(label);
      row.appendChild(densitySelect);
      panel.insertBefore(row, reset.parentNode);
      reset.addEventListener("click", function () { setDensity("normal", true); });
      setDensity(V.read(DENSITY_KEY), false);
    },
  });

  // ---- R4-AFPC-8: up to three pinned goals above the tree, each with a progress bar -----------------------
  let goals = null;
  parts.push({
    build: function () {
      const tree = V.byId("skill-tree");
      if (!tree) return;
      goals = V.el("div");
      goals.id = "view-goals";
      goals.setAttribute("role", "group");
      goals.setAttribute("aria-label", "Pinned goals");
      tree.insertBefore(goals, tree.firstChild);
    },
    update: function (state) {
      if (!goals) return;
      const pinned = state.pinned.map(skillById).filter(function (s) { return s && !s.owned; }).slice(0, 3);
      const focused = goals.contains(document.activeElement) ? document.activeElement.getAttribute("data-skill") : null;
      goals.textContent = "";
      if (!pinned.length) {
        goals.appendChild(V.el("p", "view-goals-empty", "Pin up to three skills (the Pin button, or right-click) to keep them here."));
        return;
      }
      pinned.forEach(function (skill) {
        const have = Math.min(state.knowledge, skill.route_cost);
        const words = skill.available ? "ready to unlock" : have + " of " + skill.route_cost + " knowledge"
          + (skill.missing.length ? ", with what it needs first" : "");
        const goal = V.button("view-goal" + (skill.available ? " view-goal--ready" : ""), undefined, function () { V.showSkill(skill.id); });
        goal.setAttribute("data-skill", skill.id);
        goal.appendChild(V.el("span", "view-goal-name", skill.label));
        goal.appendChild(V.el("span", "view-goal-words", words));
        const track = V.el("span", "view-goal-track");
        track.setAttribute("aria-hidden", "true");
        const fill = V.el("span", "view-goal-fill");
        fill.style.width = Math.round(skill.progress * 100) + "%";
        track.appendChild(fill);
        goal.appendChild(track);
        goals.appendChild(goal);
        if (focused === skill.id) goal.focus({ preventScroll: true });
      });
    },
  });

  // ---- R4-AFPC-9: hover or focus an event slot to see the damage it is known to bring ---------------------
  function slotLines(chip) {
    const state = V.state();
    const card = state && state.cards[Array.prototype.indexOf.call(chip.parentNode.children, chip)];
    if (!card) return null;
    if (card.fogged) return [["Event " + card.n + ": hidden", "view-card-title"], ["The fog of war hides this event until it arrives, or until your skills see it."]];
    const lines = [
      [card.icon + " Event " + card.n + ": " + card.label, "view-card-title"],
      ["Brings: " + card.brings],
      ["A " + card.category + " shock, " + card.severity + " severity"],
      [(card.state === "done" ? "It did " : "About ") + card.damage + " damage" + (card.state === "done" ? "" : " at your current build")],
    ];
    if (card.state !== "done") {
      card.reducers.forEach(function (r) {
        lines.push([(r.owned ? "\u2713 " : "\u2717 ") + r.label + (r.owned ? "" : " (not yet)"), "view-card-note"]);
      });
    }
    return lines;
  }

  parts.push({
    build: function () { hoverCards("schedule-strip", "li", slotLines); },
    update: function () {
      // The card replaces the browser's own tooltip; the chip's aria-label keeps the full sentence.
      document.querySelectorAll("#schedule-strip li[title]").forEach(function (chip) { chip.removeAttribute("title"); });
    },
  });

  V.onUpdate(start);
})();
