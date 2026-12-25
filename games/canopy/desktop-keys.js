/* R4-CAPC-7: every Canopy key can be changed, in a Controls tab of Settings. The rest of the page asks
   canonical(event) which key an action was originally on, so nothing else has to know about changes. */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT !== "pc") return;
  const KEY = "canopy-keys-v1";
  const ACTIONS = [
    ["ArrowUp", "Move up", "Move between plots"], ["ArrowDown", "Move down", "Move between plots"],
    ["ArrowLeft", "Move left", "Move between plots"], ["ArrowRight", "Move right", "Move between plots"],
    ["t", "Tend plot", "Tend plot"], ["g", "Golden seedling", "Golden seedling"], ["c", "Clear selected", "Clear selected"],
    ["r", "Replant selected", "Replant selected"], ["k", "Clear-cut selected", "Clear-cut selected"], ["u", "Undo clear", "Undo clear"],
    ["p", "Drive off poacher", "Drive off poacher"], ["n", "Go to the requested plot", "Requested plot"],
    ["a", "Adopt selected", "Adopt selected"], ["i", "Inspect", "Inspect"],
  ];
  /* Keys the site already uses, so they stay what they are. */
  const RESERVED = ["Escape", "Tab", "Enter", " ", "?", "[", "]", "+", "-", "=", "0", "1", "2", "3", "4", "5", "6", "7", "8", "9",
    "Shift", "Control", "Alt", "Meta", "CapsLock", "ContextMenu", "F10", "F11", "Dead", "Unidentified"];
  const ARROWS = { ArrowUp: "↑", ArrowDown: "↓", ArrowLeft: "←", ArrowRight: "→" };
  const norm = (key) => (key && key.length === 1 ? key.toLowerCase() : key);

  let custom = {};
  function load() {
    custom = {};
    let raw = null;
    try { raw = JSON.parse(localStorage.getItem(KEY) || "{}"); } catch (e) { raw = null; }
    ACTIONS.forEach(([id]) => {
      const value = raw && raw[id];
      if (typeof value === "string" && value && value !== id && RESERVED.indexOf(value) === -1) custom[id] = value;
    });
    const all = ACTIONS.map(([id]) => custom[id] || id);
    if (new Set(all).size !== all.length) custom = {}; // two actions on one key: start again from the defaults
  }
  const bound = (id) => custom[id] || id;
  const show = (key) => ARROWS[key] || (key.length === 1 ? key.toUpperCase() : key);
  load();

  const listeners = [];
  window.CanopyKeys = {
    /* The original key of whatever action this press is bound to; "" when the press is a key that moved away. */
    canonical(e) {
      const key = norm(e.key);
      const hit = ACTIONS.find(([id]) => bound(id) === key);
      if (hit) return hit[0];
      return ACTIONS.some(([id]) => id === key) ? "" : e.key;
    },
    label: (id) => show(bound(norm(id))),
    onChange(fn) { listeners.push(fn); },
  };

  function assign(id, key) {
    const other = ACTIONS.map((a) => a[0]).find((a) => a !== id && bound(a) === key);
    const old = bound(id);
    custom[id] = key;
    if (other) custom[other] = old; // a key already in use swaps places
    ACTIONS.forEach(([a]) => { if (custom[a] === a) delete custom[a]; });
    store();
  }
  function store() {
    try { localStorage.setItem(KEY, JSON.stringify(custom)); } catch (e) { /* this visit only */ }
    listeners.forEach((fn) => fn());
  }

  /* The hotkey bar, the "?" list and the two button labels that name a key. */
  function relabel() {
    document.querySelectorAll("#pc-hintbar > span").forEach((item) => {
      const kbd = item.querySelector("kbd");
      const text = item.textContent.slice(kbd.textContent.length).trim();
      const ids = ACTIONS.filter((a) => a[2] === text).map((a) => a[0]);
      if (ids.length === 1) kbd.textContent = window.CanopyKeys.label(ids[0]);
      else if (ids.length === 4) {
        const keys = ["ArrowLeft", "ArrowUp", "ArrowDown", "ArrowRight"].map((id) => window.CanopyKeys.label(id));
        kbd.textContent = keys.join(keys.every((k) => k.length === 1) ? "" : " ");
      }
    });
    const help = document.querySelector("#kb-shortcuts-panel ul");
    if (help) {
      let line = help.querySelector(".desk-changed-keys");
      const changed = ACTIONS.filter(([id]) => custom[id]).map(([id, name]) => name + " is " + show(bound(id)));
      if (!changed.length) { if (line) line.remove(); return; }
      if (!line) { line = document.createElement("li"); line.className = "desk-changed-keys"; help.prepend(line); }
      line.textContent = "Your own keys (Settings, Controls): " + changed.join(", ");
    }
  }
  listeners.push(relabel);

  function buildTab(desk) {
    const panel = document.getElementById("settings-panel");
    const display = desk.el("div", { id: "desk-tab-display", role: "tabpanel", "aria-labelledby": "desk-tabbtn-display" });
    display.append(...panel.childNodes);
    const controls = desk.el("div", { id: "desk-tab-controls", role: "tabpanel", "aria-labelledby": "desk-tabbtn-controls" });
    controls.hidden = true;
    const tabs = [["display", "Display", display], ["controls", "Controls", controls]].map(([id, name, body]) => {
      const tab = desk.el("button", { type: "button", role: "tab", class: "secondary", id: "desk-tabbtn-" + id, text: name,
        "aria-controls": "desk-tab-" + id, "aria-selected": String(id === "display") });
      tab.addEventListener("click", () => pick(tab, body));
      return tab;
    });
    function pick(tab, body) {
      tabs.forEach((t) => t.setAttribute("aria-selected", String(t === tab)));
      display.hidden = body !== display;
      controls.hidden = body !== controls;
      waiting = null;
      draw();
    }
    panel.append(desk.el("div", { id: "desk-tabs", role: "tablist", "aria-label": "Settings sections" }, ...tabs), display, controls);

    let waiting = null, message = "";
    function draw() {
      const rows = ACTIONS.map(([id, name]) => {
        const change = desk.el("button", { type: "button", class: "secondary", "data-key-action": id,
          text: waiting === id ? "Press a key… (Esc cancels)" : "Change", "aria-label": "Change the key for " + name });
        change.addEventListener("click", () => { waiting = id; message = ""; draw(); });
        return desk.el("div", { class: "desk-key-row" }, desk.el("span", { text: name }), desk.el("kbd", { text: show(bound(id)) }), change);
      });
      const reset = desk.el("button", { type: "button", class: "secondary", id: "desk-keys-reset", text: "Reset all keys" });
      reset.addEventListener("click", () => { custom = {}; waiting = null; message = "All keys are back to the defaults."; store(); draw(); });
      controls.replaceChildren(
        desk.el("p", { text: "Fixed keys: Space pauses, [ and ] change speed, 1 to 4 jump to cursor spots, + − 0 zoom, ? lists keys, Esc closes." }),
        ...rows, reset, desk.el("p", { role: "status", text: message }));
      const focus = waiting && controls.querySelector('[data-key-action="' + waiting + '"]');
      if (focus) focus.focus();
    }
    draw();

    /* While waiting for a key nothing else may react to it. */
    window.addEventListener("keydown", (e) => {
      if (!waiting || e.key === "Shift") return;
      if (panel.hidden || e.key === "Tab") { waiting = null; draw(); return; }
      e.preventDefault();
      e.stopImmediatePropagation();
      const id = waiting, key = norm(e.key);
      if (e.key === "Escape") message = "";
      else if (e.ctrlKey || e.metaKey || e.altKey || RESERVED.indexOf(key) !== -1) message = "That key is taken by the site. Try a letter or another key.";
      else { assign(id, key); message = ACTIONS.find((a) => a[0] === id)[1] + " is now " + show(key) + "."; }
      waiting = null;
      draw();
      const button = controls.querySelector('[data-key-action="' + id + '"]');
      if (button) button.focus();
    }, true);
  }

  /* Registered now, before the game's own listeners exist, so a key press being captured stops here. */
  let started = false;
  const poll = setInterval(() => {
    const desk = window.CanopyDesk;
    if (!desk || started) return;
    started = true;
    clearInterval(poll);
    desk.setup(() => {
      buildTab(desk);
      relabel();
      /* The game writes these itself and names the original keys, so they are rewritten after it does. */
      [["tend-button", "t", /\([^()\d]{1,12}\)$/, "(", ")"], ["clear-cut-button", "k", /\([^()\d]{1,12}\)$/, "(", ")"],
        ["tend-status", "t", /press [^\s,]{1,12}(?=, or)/, "press ", ""]].forEach(([elementId, id, pattern, before, after]) => {
        const button = document.getElementById(elementId);
        const fix = () => {
          const text = button.textContent.replace(pattern, before + window.CanopyKeys.label(id) + after);
          if (text !== button.textContent) button.textContent = text;
        };
        new MutationObserver(fix).observe(button, { childList: true, characterData: true, subtree: true });
        listeners.push(fix);
        fix();
      });
    });
  }, 100);
})();
