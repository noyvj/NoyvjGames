// Desktop study desk: the exam planner, phrasebook and progress dashboard side by side in three columns. Drag a panel
// (or use its arrow buttons) into any column, drag the dividers or the desk's corner to size it; all of it is kept.
(function () {
  "use strict";
  const api = window.ChampUI;
  const KEY = "champ-desk";
  const PANELS = {
    planner: { title: "📅 Exam planner", panel: "planner-panel", toggle: "planner-toggle-button" },
    phrasebook: { title: "📒 Phrasebook", panel: "phrasebook-panel", toggle: "phrasebook-toggle-button" },
    dashboard: { title: "📊 Progress dashboard", panel: "dashboard-panel", toggle: "dashboard-toggle-button" },
  };
  let desk = null, grid = null, tray = null, opener = null;
  let layout = { cols: ["planner", "phrasebook", "dashboard"], widths: [1, 1, 1], w: 0, h: 0 };
  const homes = {}; // key -> the window frame the panel came from, while it sits on the desk

  function load() {
    try {
      const saved = JSON.parse(localStorage.getItem(KEY) || "null");
      if (!saved) return;
      const seen = new Set();
      if (Array.isArray(saved.cols)) layout.cols = [0, 1, 2].map((i) => {
        const k = saved.cols[i];
        if (!PANELS[k] || seen.has(k)) return null;
        seen.add(k);
        return k;
      });
      if (Array.isArray(saved.widths)) layout.widths = [0, 1, 2].map((i) => Math.min(3, Math.max(0.5, Number(saved.widths[i]) || 1)));
      layout.w = Number(saved.w) || 0;
      layout.h = Number(saved.h) || 0;
    } catch (e) { /* a layout is only a convenience */ }
  }
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(layout)); } catch (e) { /* convenience only */ } };

  const node = (key) => document.getElementById(PANELS[key].panel);
  const toggle = (key) => document.getElementById(PANELS[key].toggle);

  // Move a panel out of its window onto the desk (opening it first), or back again (closed).
  function take(key) {
    const panel = node(key);
    if (panel.hidden) toggle(key).click();
    if (!homes[key]) {
      homes[key] = panel.parentNode;
      homes[key].classList.add("champ-desked");
    }
    return panel;
  }
  function release(key) {
    const home = homes[key];
    if (!home) return;
    delete homes[key]; // first, so the redraw from the click below leaves it alone
    const panel = node(key);
    home.appendChild(panel);
    home.classList.remove("champ-desked");
    if (!panel.hidden) toggle(key).click();
  }

  function applyWidths() {
    grid.style.gridTemplateColumns = layout.widths.map((w) => "minmax(0, " + w + "fr)").join(" 0.6rem ");
  }

  function put(key, column) {
    const from = layout.cols.indexOf(key);
    const there = layout.cols[column];
    layout.cols[column] = key;
    if (from >= 0 && from !== column) layout.cols[from] = there; // the two swap places
    else if (from < 0 && there) release(there);
    save();
    draw();
  }

  function drag(element, key) {
    element.draggable = true;
    element.addEventListener("dragstart", (e) => { e.dataTransfer.setData("text/plain", key); e.dataTransfer.effectAllowed = "move"; });
  }

  function column(index) {
    const key = layout.cols[index];
    const box = api.el("section", "champ-desk-col");
    box.dataset.column = String(index);
    box.setAttribute("aria-label", "Desk column " + (index + 1));
    box.addEventListener("dragover", (e) => { e.preventDefault(); box.classList.add("is-over"); });
    box.addEventListener("dragleave", () => box.classList.remove("is-over"));
    box.addEventListener("drop", (e) => {
      e.preventDefault();
      box.classList.remove("is-over");
      const dragged = e.dataTransfer.getData("text/plain");
      if (PANELS[dragged]) put(dragged, index);
    });
    if (!key) {
      box.appendChild(api.el("p", "champ-desk-empty", "Drag a panel here."));
      return box;
    }
    const head = api.el("header", "champ-desk-head");
    drag(head, key);
    head.appendChild(api.el("h3", "", PANELS[key].title));
    const nudge = (step, label, sign) => {
      const button = api.button(sign, () => { put(key, index + step); focusHead(key, label); });
      button.setAttribute("aria-label", "Move " + PANELS[key].title.slice(3) + " " + label);
      button.dataset.move = label;
      button.disabled = index + step < 0 || index + step > 2;
      head.appendChild(button);
    };
    nudge(-1, "left", "◀");
    nudge(1, "right", "▶");
    const off = api.button("✕", () => { layout.cols[index] = null; release(key); save(); draw(); });
    off.setAttribute("aria-label", "Take " + PANELS[key].title.slice(3) + " off the desk");
    head.appendChild(off);
    box.appendChild(head);
    const body = api.el("div", "champ-desk-body");
    body.appendChild(take(key));
    box.appendChild(body);
    return box;
  }

  function focusHead(key, move) {
    const at = layout.cols.indexOf(key);
    const col = grid.querySelector('[data-column="' + at + '"]');
    const button = col && (col.querySelector("[data-move=" + move + "]:not([disabled])") || col.querySelector("button:not([disabled])"));
    if (button) button.focus();
  }

  function divider(index) {
    const bar = api.el("div", "champ-desk-divider");
    bar.tabIndex = 0;
    bar.setAttribute("role", "separator");
    bar.setAttribute("aria-orientation", "vertical");
    bar.setAttribute("aria-label", "Width between columns " + (index + 1) + " and " + (index + 2) + ": left and right arrows resize");
    const shift = (amount) => {
      const a = layout.widths[index], b = layout.widths[index + 1];
      const d = Math.max(0.5 - a, Math.min(amount, b - 0.5));
      layout.widths[index] = a + d;
      layout.widths[index + 1] = b - d;
      applyWidths();
      save();
    };
    bar.addEventListener("keydown", (e) => {
      if (e.key === "ArrowLeft" || e.key === "ArrowRight") { e.preventDefault(); shift(e.key === "ArrowLeft" ? -0.1 : 0.1); }
    });
    bar.addEventListener("pointerdown", (e) => {
      e.preventDefault();
      let x = e.clientX;
      const unit = grid.clientWidth / layout.widths.reduce((s, w) => s + w, 0);
      const move = (ev) => { shift((ev.clientX - x) / unit); x = ev.clientX; };
      const up = () => { window.removeEventListener("pointermove", move); window.removeEventListener("pointerup", up); };
      window.addEventListener("pointermove", move);
      window.addEventListener("pointerup", up);
    });
    return bar;
  }

  function draw() {
    // Panels about to leave their column go home to the desk's side first, so clearing the grid cannot drop them.
    Object.keys(homes).forEach((key) => { if (!layout.cols.includes(key)) release(key); else tray.after(node(key)); });
    grid.textContent = "";
    [0, 1, 2].forEach((i) => { if (i) grid.appendChild(divider(i - 1)); grid.appendChild(column(i)); });
    applyWidths();
    tray.textContent = "";
    Object.keys(PANELS).filter((key) => !layout.cols.includes(key)).forEach((key) => {
      const chip = api.button(PANELS[key].title, () => { const free = layout.cols.indexOf(null); if (free >= 0) put(key, free); }, "champ-desk-chip");
      drag(chip, key);
      tray.appendChild(chip);
    });
  }

  function open() {
    if (!desk.hidden) return;
    document.querySelectorAll(".pc-window-frame:not([hidden]) .pc-window-close").forEach((b) => b.click());
    opener = document.activeElement;
    desk.hidden = false;
    document.body.classList.add("champ-desk-open");
    if (layout.w) desk.style.width = layout.w + "px";
    if (layout.h) desk.style.height = layout.h + "px";
    draw();
    desk.querySelector("#pc-desk-close").focus();
  }
  function close() {
    if (desk.hidden) return;
    desk.hidden = true;
    document.body.classList.remove("champ-desk-open");
    Object.keys(homes).forEach(release);
    grid.textContent = "";
    if (opener && opener.isConnected) opener.focus();
  }
  api.openDesk = open;
  api.closeDesk = close;

  api.ready(() => {
    load();
    desk = api.el("div", "champ-desk champ-overlay");
    desk.id = "pc-desk";
    desk.hidden = true;
    desk.setAttribute("role", "dialog");
    desk.setAttribute("aria-label", "Study desk");
    const top = api.el("div", "champ-desk-top");
    top.appendChild(api.el("h2", "", "Study desk"));
    top.appendChild(api.el("span", "champ-desk-hint", "Drag headings to arrange; drag this box's corner to size it."));
    top.appendChild(api.button("Reset layout", () => {
      layout = { cols: ["planner", "phrasebook", "dashboard"], widths: [1, 1, 1], w: 0, h: 0 };
      desk.style.width = desk.style.height = "";
      save();
      draw();
    }));
    const done = api.button("Close desk", close);
    done.id = "pc-desk-close";
    top.appendChild(done);
    desk.appendChild(top);
    tray = api.el("div", "champ-desk-tray");
    desk.appendChild(tray);
    grid = api.el("div", "champ-desk-grid");
    desk.appendChild(grid);
    document.body.appendChild(desk);

    if (window.ResizeObserver) new ResizeObserver(() => {
      // Only a size the player dragged (an inline style) is remembered.
      if (desk.hidden || !desk.style.width) return;
      layout.w = Math.round(desk.offsetWidth);
      layout.h = Math.round(desk.offsetHeight);
      save();
    }).observe(desk);

    const button = api.button("🗄️ Study desk", open);
    button.id = "pc-desk-button";
    const side = document.getElementById("pc-side");
    if (side) side.insertBefore(button, side.querySelector("#review-section"));

    window.addEventListener("keydown", (e) => {
      if (e.key !== "Escape" || desk.hidden) return;
      if (document.querySelector(".pc-window-frame:not([hidden]):not(.champ-desked), #pc-menu-panel:not([hidden])")) return;
      e.preventDefault();
      e.stopPropagation();
      e.__pcMenuOpened = true;
      close();
    }, true);
    // A panel closed from its own toolbar button leaves the desk.
    api.onRender(() => {
      Object.keys(homes).forEach((key) => {
        if (node(key).hidden && node(key).closest(".champ-desk-body")) {
          layout.cols[layout.cols.indexOf(key)] = null;
          release(key);
          save();
          draw();
        }
      });
    });
  });
})();
