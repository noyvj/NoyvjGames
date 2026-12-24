// Desktop: every SOL hotkey can be rebound in Settings > Controls (click an action, press a key). Clashes are
// flagged; the first action in the list wins. Kept per device in localStorage "sol-keys". Escape and ? stay fixed.
(function () {
  "use strict";
  const ui = window.SolUI;
  const { el, byId } = ui;
  const STORE = "sol-keys";
  const actions = [];
  const custom = ui.get(STORE, {});
  let capturing = null;

  const binding = (action) => (action.id in custom ? custom[action.id] : action.def);
  const INTERACTIVE = 'button, a[href], summary, select, input, textarea, [role="button"], [tabindex]:not([tabindex="-1"])';

  function combo(e) {
    if (["Control", "Shift", "Alt", "Meta"].includes(e.key)) return "";
    let key = e.key === " " ? "Space" : e.key;
    const mods = [];
    if (e.ctrlKey || e.metaKey) mods.push("Ctrl");
    if (e.altKey) mods.push("Alt");
    if (e.shiftKey && (key.length > 1 || mods.length)) mods.push("Shift");
    if (key.length === 1 && mods.length) key = key.toUpperCase();
    return mods.concat(key).join("+");
  }

  function register(action) {
    actions.push(Object.assign({ def: "" }, action));
    render();
  }

  function save() {
    ui.set(STORE, custom);
    render();
  }

  function onKey(e) {
    if (capturing) {
      e.preventDefault();
      e.stopImmediatePropagation();
      const pressed = combo(e);
      if (!pressed) return;
      const id = capturing;
      capturing = null;
      if (pressed === "Backspace" || pressed === "Delete") custom[id] = "";
      else if (pressed !== "Escape") custom[id] = pressed;
      save();
      const button = document.querySelector('[data-key-for="' + id + '"]');
      if (button) button.focus();
      return;
    }
    const pressed = combo(e);
    if (!pressed || pressed === "Escape") return;
    const action = actions.find((a) => binding(a) === pressed);
    if (ui.typing(e.target) && !(action && action.whenTyping)) return;
    if (ui.modalOpen() && !(action && action.whenTyping)) return;
    if (action && action.guard && !action.guard(e)) return;
    if (action) {
      // shared/time-controls.js already handles its own default keys (with its own focused-button rules).
      if (action.shared && pressed === action.def) return;
      e.preventDefault();
      e.stopImmediatePropagation();
      action.run(e);
    } else if (["Space", "[", "]"].includes(pressed) && !(e.target.closest && e.target.closest(INTERACTIVE))) {
      e.stopImmediatePropagation(); // that key was moved to another action, so the shared handler must not act
    }
  }
  window.addEventListener("keydown", onKey, true);

  // ---- the Controls tab ---------------------------------------------------------------------------
  let list = null;
  function render() {
    const hints = document.querySelectorAll("#pc-hintbar kbd");
    ["pause", "slower"].forEach((id, i) => {
      const action = actions.find((a) => a.id === id);
      if (action && hints[i]) hints[i].textContent = id === "slower"
        ? binding(action) + " " + binding(actions.find((a) => a.id === "faster") || action) : binding(action) || "none";
    });
    if (!list) return;
    const focused = document.activeElement && document.activeElement.getAttribute("data-key-for");
    list.textContent = "";
    actions.forEach((action) => {
      const key = binding(action);
      const clash = key ? actions.filter((a) => a !== action && binding(a) === key).map((a) => a.label) : [];
      const button = el("button", {
        type: "button", class: "secondary sol-key-button", "data-key-for": action.id,
        "aria-label": action.label + ": " + (key || "no key") + ". Change",
        text: capturing === action.id ? "Press a key…" : key || "none",
        onclick: () => { capturing = action.id; render(); document.querySelector('[data-key-for="' + action.id + '"]').focus(); },
      });
      const row = el("div", { class: "sol-key-row" + (clash.length ? " sol-key-row--clash" : "") },
        [el("span", { text: action.label }), button]);
      if (clash.length) row.append(el("span", { class: "sol-key-clash", text: "⚠ Clashes with " + clash.join(", ") }));
      list.append(row);
    });
    if (focused) {
      const again = list.querySelector('[data-key-for="' + focused + '"]');
      if (again) again.focus();
    }
  }

  const controls = el("div", { id: "sol-controls-tab" });
  function buildTabs() {
    const panel = byId("settings-panel");
    const tabs = el("div", { class: "sol-tabs", role: "tablist" });
    const pick = (name) => {
      panel.classList.toggle("sol-show-controls", name === "Controls");
      tabs.querySelectorAll("button").forEach((b) => b.setAttribute("aria-selected", String(b.textContent === name)));
      capturing = null;
      render();
    };
    ["Display", "Controls"].forEach((name) => tabs.append(el("button", {
      type: "button", role: "tab", class: "secondary", text: name, "aria-selected": String(name === "Display"),
      onclick: () => pick(name),
    })));
    list = el("div", { class: "sol-key-list" });
    controls.prepend(
      el("p", { class: "sol-key-help", text: "Click a key, then press the new one. Backspace clears it, Escape keeps the old one." }),
      list,
      el("button", { type: "button", class: "secondary", id: "sol-keys-reset", text: "Reset all keys", onclick: () => {
        Object.keys(custom).forEach((key) => delete custom[key]);
        save();
      } }),
    );
    panel.querySelector("h2").after(tabs);
    panel.append(controls);
    render();
  }

  const time = () => window.NoyvjTime && window.NoyvjTime.get("sol");
  const step = (by) => {
    const clock = time();
    if (!clock) return;
    const at = clock.speeds.indexOf(clock.speed) + by;
    if (at >= 0 && at < clock.speeds.length) clock.setSpeed(clock.speeds[at]);
  };
  register({ id: "pause", label: "Pause or resume", def: "Space", shared: true, run: () => time() && time().toggle() });
  register({ id: "slower", label: "Slower", def: "[", shared: true, run: () => step(-1) });
  register({ id: "faster", label: "Faster", def: "]", shared: true, run: () => step(1) });

  // Worlds in unlock order. Tab only cycles when nothing has the focus, so keyboard users keep normal Tab
  // movement once they are on a control (F6 puts the focus on the first control).
  const travel = (world) => {
    if (!world.unlocked) ui.toast(world.name + " is still locked");
    else if (!world.current) ui.call("ui_travel", world.key);
  };
  const jump = (index) => {
    const world = ui.data().worlds[index];
    if (world) travel(world);
  };
  const cycle = (by) => {
    const open = ui.data().worlds.filter((w) => w.unlocked);
    const at = open.findIndex((w) => w.current);
    travel(open[(at + by + open.length) % open.length]);
  };
  const onMain = (e) => (e.target === document.body || e.target === document.documentElement) &&
    ui.data().worlds.filter((w) => w.unlocked).length > 1;

  ui.ready.then(() => {
    register({ id: "next-world", label: "Next world", def: "Tab", guard: onMain, run: () => cycle(1) });
    register({ id: "previous-world", label: "Previous world", def: "Shift+Tab", guard: onMain, run: () => cycle(-1) });
    register({ id: "focus-controls", label: "Move focus to the controls", def: "F6", run: () => {
      const first = document.querySelector("#pc-topbar button:not([hidden]):not([disabled])");
      if (first) first.focus();
    } });
    ui.data().worlds.forEach((world, index) => register({
      id: "world:" + world.key, label: "World " + (index + 1) + ": " + world.name, def: String(index + 1), run: () => jump(index),
    }));
    // One action per window (no key until you give it one).
    const windows = (window.NOYVJ_PC_WINDOWS || []).map((w) => ({ id: w.panel, title: w.title, toggle: w.toggle }))
      .concat((window.NOYVJ_PC_COMPOSITES || []).map((c) => ({ id: c.id, title: c.title, toggle: "pc-open-" + c.id, composite: true })));
    windows.forEach((w) => register({
      id: "window:" + w.id, label: "Window: " + w.title,
      run: () => {
        const panel = byId(w.id);
        const toggle = byId(w.toggle);
        if (w.composite) panel.hidden = !panel.hidden;
        else if (toggle && !toggle.hidden) toggle.click();
      },
    }));
    buildTabs();
  });

  ui.keys = { register, binding: (id) => binding(actions.find((a) => a.id === id) || { def: "", id: id }), actions, controls };
})();
