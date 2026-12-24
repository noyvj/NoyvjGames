// Desktop: any window can dock to the left or right edge (button in its title bar, or drag it to the edge) and stays
// open while you play. Docked panels on one side share the height; the edge handle resizes them (arrow keys too).
(function () {
  "use strict";
  const ui = window.SolUI;
  const { el, byId } = ui;
  const STORE = "sol-docks";
  const MIN_WIDTH = 260;
  const MIN_STAGE = 560;
  let state = ui.get(STORE, {});
  state.side = state.side || {};
  state.width = state.width || {};
  const listeners = [];
  const root = document.documentElement;

  const frames = () => [...document.querySelectorAll(".pc-window-frame:not(.pc-menu-frame)")];
  const panelOf = (frame) => frame.children[1].id;
  const sideOf = (frame) => state.side[panelOf(frame)];
  const save = () => ui.set(STORE, state);

  function layout() {
    const bySide = { left: [], right: [] };
    frames().forEach((frame) => {
      const side = sideOf(frame);
      const docked = !!bySide[side];
      if (!docked && frame.classList.contains("sol-docked")) {
        frame.classList.remove("sol-docked");
        ["left", "right", "top", "width", "height"].forEach((p) => { frame.style[p] = ""; });
        frame.classList.remove("pc-window-moved");
      }
      if (docked) frame.classList.add("sol-docked");
      frame.querySelectorAll("[data-dock]").forEach((b) => {
        b.setAttribute("aria-pressed", String((side || "float") === b.getAttribute("data-dock")));
      });
      if (docked && !frame.hidden) bySide[side].push(frame);
    });
    const used = ["left", "right"].filter((s) => bySide[s].length);
    const max = Math.max(MIN_WIDTH, (window.innerWidth - MIN_STAGE - (ui.docks.reserved || 0)) / (used.length || 1));
    const bottom = 50; // the ad strip
    const pad = {};
    ["left", "right"].forEach((side) => {
      const list = bySide[side];
      const handle = byId("sol-dock-handle-" + side);
      handle.hidden = !list.length;
      pad[side] = 0;
      if (!list.length) return;
      const width = Math.round(Math.min(max, Math.max(MIN_WIDTH, state.width[side] || 360)));
      const offset = side === "right" ? ui.docks.reserved || 0 : 0;
      const pill = byId("save-widget"); // the save pill sits in the top right corner
      const top = side === "right" && !offset && pill ? pill.getBoundingClientRect().height + 12 : 0;
      const height = (window.innerHeight - bottom - top) / list.length;
      pad[side] = width;
      list.forEach((frame, i) => {
        frame.classList.remove("pc-window-moved");
        Object.assign(frame.style, {
          left: side === "left" ? "0px" : "auto", right: side === "right" ? offset + "px" : "auto",
          top: Math.round(top + i * height) + "px", width: width + "px", height: Math.floor(height) + "px",
        });
      });
      handle.style[side] = width + offset - 4 + "px";
      handle.setAttribute("aria-valuenow", String(width));
    });
    const game = byId("game");
    game.style.paddingLeft = pad.left ? pad.left + 8 + "px" : "";
    const right = pad.right + (ui.docks.reserved || 0);
    game.style.paddingRight = right ? right + 8 + "px" : "";
    root.classList.toggle("sol-has-docks", used.length > 0);
    root.classList.toggle("sol-only-docked", used.length > 0 && !frames().some((f) => !f.hidden && !sideOf(f)) &&
      !document.querySelector(".pc-menu-frame:not([hidden])"));
    root.classList.toggle("sol-stage-narrow", window.innerWidth - pad.left - right < 920);
  }

  function dock(panelId, side) {
    if (side === "left" || side === "right") state.side[panelId] = side;
    else delete state.side[panelId];
    save();
    layout();
    listeners.forEach((fn) => fn());
  }

  function addControls(frame) {
    const bar = frame.querySelector(".pc-window-bar");
    const close = bar.querySelector(".pc-window-close");
    const title = bar.querySelector("h2").textContent;
    const group = el("span", { class: "sol-dock-buttons" });
    [["left", "⇤", "Dock " + title + " left"], ["float", "❐", "Float " + title], ["right", "⇥", "Dock " + title + " right"]]
      .forEach(([side, glyph, label]) => group.append(el("button", {
        type: "button", class: "sol-dock-button", "data-dock": side, "aria-label": label, title: label, text: glyph,
        onclick: () => dock(panelOf(frame), side),
      })));
    bar.insertBefore(group, close);
    // Dragging a title bar to a screen edge snaps it there; dragging a docked one away floats it.
    let from = null;
    bar.addEventListener("pointerdown", (e) => { from = e.target.closest("button") ? null : [e.clientX, e.clientY]; });
    bar.addEventListener("pointerup", (e) => {
      if (!from) return;
      const moved = Math.hypot(e.clientX - from[0], e.clientY - from[1]) > 30;
      from = null;
      if (!moved) { if (sideOf(frame)) layout(); return; }
      if (e.clientX < 24) dock(panelOf(frame), "left");
      else if (e.clientX > window.innerWidth - 24) dock(panelOf(frame), "right");
      else if (sideOf(frame)) {
        const { left, top } = frame.style;
        dock(panelOf(frame), "float");
        frame.classList.add("pc-window-moved");
        frame.style.left = left;
        frame.style.top = top;
      }
    });
    new MutationObserver(layout).observe(frame, { attributes: true, attributeFilter: ["hidden"] });
  }

  function makeHandle(side) {
    const handle = el("div", {
      id: "sol-dock-handle-" + side, class: "sol-dock-handle", role: "separator", tabindex: "0",
      "aria-orientation": "vertical", "aria-label": "Resize the " + side + " panels", "aria-valuemin": String(MIN_WIDTH),
    });
    handle.hidden = true;
    const resize = (width) => {
      state.width[side] = Math.max(MIN_WIDTH, Math.round(width));
      save();
      layout();
    };
    let dragging = false;
    handle.addEventListener("pointerdown", (e) => { dragging = true; handle.setPointerCapture(e.pointerId); e.preventDefault(); });
    handle.addEventListener("pointermove", (e) => {
      if (dragging) resize(side === "left" ? e.clientX : window.innerWidth - e.clientX - (ui.docks.reserved || 0));
    });
    handle.addEventListener("pointerup", () => { dragging = false; });
    handle.addEventListener("keydown", (e) => {
      if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
      e.preventDefault();
      const wider = (e.key === "ArrowRight") === (side === "left");
      resize((Number(handle.getAttribute("aria-valuenow")) || 360) + (wider ? 24 : -24));
    });
    document.body.appendChild(handle);
  }

  // With panels docked, Escape closes floating windows first and then opens the Menu; docked ones stay open.
  window.addEventListener("keydown", (e) => {
    if (e.key !== "Escape" || !root.classList.contains("sol-has-docks") || ui.modalOpen() || ui.typing(e.target)) return;
    e.preventDefault();
    e.stopImmediatePropagation();
    const floating = [...document.querySelectorAll(".pc-window-frame:not([hidden]):not(.sol-docked)")]
      .sort((a, b) => Number(a.style.zIndex) - Number(b.style.zIndex));
    if (floating.length) floating[floating.length - 1].querySelector(".pc-window-close").click();
    else byId("pc-menu-panel").hidden = false;
  }, true);

  ui.docks = {
    reserved: 0, // width another side strip keeps free on the right
    layout,
    dock,
    state: () => JSON.parse(JSON.stringify(state)),
    restore: (next) => { state = { side: Object.assign({}, next.side), width: Object.assign({}, next.width) }; save(); layout(); },
    onChange: (fn) => listeners.push(fn),
  };

  ui.ready.then(() => {
    makeHandle("left");
    makeHandle("right");
    frames().forEach(addControls);
    const menu = document.querySelector(".pc-menu-frame");
    if (menu) new MutationObserver(layout).observe(menu, { attributes: true, attributeFilter: ["hidden"] });
    window.addEventListener("resize", layout);
    layout();
  });
})();
