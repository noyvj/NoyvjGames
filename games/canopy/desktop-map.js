/* R4-CAPC-2: zoom the forest with the mouse wheel, drag to pan, and a corner minimap of plot health. Keyboard:
   + and - zoom, 0 fits, and moving the cursor to a plot off screen pans to it. */
(function () {
  "use strict";
  const desk = window.CanopyDesk;
  if (!desk) return;
  const MAX_SCALE = 3, STEP = 1.25, DRAG_START = 6;

  desk.setup(function () {
    const grid = desk.grid();
    const viewport = desk.el("div", { id: "desk-viewport" });
    grid.parentNode.insertBefore(viewport, grid);
    viewport.appendChild(grid);

    const controls = desk.el("div", { id: "desk-zoom", role: "group", "aria-label": "Map zoom" });
    const out = desk.el("button", { type: "button", "aria-label": "Zoom out", title: "Zoom out (-)", text: "−" });
    const into = desk.el("button", { type: "button", "aria-label": "Zoom in", title: "Zoom in (+)", text: "+" });
    const fit = desk.el("button", { type: "button", title: "Fit the whole forest (0)", text: "Fit" });
    controls.append(out, into, fit);
    const mini = desk.el("button", { type: "button", id: "desk-minimap", "aria-label": "Minimap: click to move the view there" });
    const cells = desk.el("span", { class: "desk-mini-cells" });
    const frame = desk.el("span", { class: "desk-mini-frame" });
    const board = desk.el("span", { class: "desk-mini-board" });
    board.append(cells, frame);
    mini.append(board);
    viewport.append(controls, mini);

    let scale = 1, x = 0, y = 0, cols = desk.cols();

    function clampAxis(t, size, room, start) {
      const scaled = size * scale;
      if (scale <= 1 || scaled <= room) return scale <= 1 ? 0 : (room - scaled) / 2 - start;
      return Math.min(-start, Math.max(room - scaled - start, t));
    }
    function apply() {
      x = clampAxis(x, grid.offsetWidth, viewport.clientWidth, grid.offsetLeft);
      y = clampAxis(y, grid.offsetHeight, viewport.clientHeight, grid.offsetTop);
      grid.style.transform = scale === 1 ? "" : "translate(" + x + "px, " + y + "px) scale(" + scale + ")";
      viewport.classList.toggle("desk-zoomed", scale > 1);
      out.disabled = scale <= 1;
      into.disabled = scale >= MAX_SCALE;
      placeFrame();
    }
    /* Zooms so the point under (clientX, clientY) stays where it is. */
    function zoom(next, clientX, clientY) {
      next = Math.min(MAX_SCALE, Math.max(1, next));
      if (next < 1.02) next = 1;
      const box = viewport.getBoundingClientRect();
      if (clientX === undefined) { clientX = box.left + box.width / 2; clientY = box.top + box.height / 2; }
      const at = grid.getBoundingClientRect();
      x += (clientX - at.left) / scale * (scale - next);
      y += (clientY - at.top) / scale * (scale - next);
      scale = next;
      apply();
      renderMini();
    }
    function reveal(node) {
      if (scale <= 1) return;
      const box = viewport.getBoundingClientRect(), r = node.getBoundingClientRect();
      if (r.left < box.left) x += box.left - r.left + 4; else if (r.right > box.right) x -= r.right - box.right + 4;
      if (r.top < box.top) y += box.top - r.top + 4; else if (r.bottom > box.bottom) y -= r.bottom - box.bottom + 4;
      apply();
    }

    function placeFrame() {
      const width = grid.offsetWidth * scale, height = grid.offsetHeight * scale;
      if (!width || !height) return;
      const left = Math.max(0, -grid.offsetLeft - x) / width, top = Math.max(0, -grid.offsetTop - y) / height;
      frame.style.left = left * 100 + "%";
      frame.style.top = top * 100 + "%";
      frame.style.width = Math.min(1 - left, viewport.clientWidth / width) * 100 + "%";
      frame.style.height = Math.min(1 - top, viewport.clientHeight / height) * 100 + "%";
    }
    const MARKS = { bare: "·", replanting: "~", standing: "", mature: "", burning: "F", open: "", mist: "?" };
    function renderMini() {
      const big = desk.cols() >= 8;
      mini.hidden = !(big || scale > 1);
      if (mini.hidden) return;
      const data = desk.json("desk_minimap_json");
      if (!data) return;
      cells.style.gridTemplateColumns = "repeat(" + data.cols + ", 1fr)";
      cells.replaceChildren(...data.cells.map((cell) => {
        const poor = cell.soil < 70 && cell.kind !== "open" && cell.kind !== "mist";
        return desk.el("i", { class: "desk-mini-" + cell.kind + (poor ? " desk-mini-poor" : ""), text: poor ? "!" : MARKS[cell.kind] });
      }));
      placeFrame();
    }

    viewport.addEventListener("wheel", (e) => {
      e.preventDefault();
      zoom(scale * Math.exp(-e.deltaY * 0.0016), e.clientX, e.clientY);
    }, { passive: false });
    out.addEventListener("click", () => zoom(scale / STEP));
    into.addEventListener("click", () => zoom(scale * STEP));
    fit.addEventListener("click", () => zoom(1));

    let drag = null, dragged = false;
    viewport.addEventListener("pointerdown", (e) => {
      dragged = false;
      if ((e.button !== 0 && e.button !== 1) || e.target.closest("#desk-zoom, #desk-minimap") || e.defaultPrevented) return;
      if (scale <= 1 || e.target.closest(".plot-replanting")) return; /* a replanting plot is picked up, not panned (seed tray) */
      if (e.button === 1) e.preventDefault();
      drag = { id: e.pointerId, sx: e.clientX, sy: e.clientY, x, y, moved: false };
    });
    window.addEventListener("pointermove", (e) => {
      if (!drag || e.pointerId !== drag.id) return;
      const dx = e.clientX - drag.sx, dy = e.clientY - drag.sy;
      if (!drag.moved && Math.hypot(dx, dy) < DRAG_START) return;
      drag.moved = true;
      viewport.classList.add("desk-panning");
      x = drag.x + dx;
      y = drag.y + dy;
      apply();
    });
    const endDrag = () => {
      if (!drag) return;
      dragged = drag.moved;
      drag = null;
      viewport.classList.remove("desk-panning");
    };
    window.addEventListener("pointerup", endDrag);
    window.addEventListener("pointercancel", endDrag);
    /* A drag must not also count as a click on the plot it ends on. */
    viewport.addEventListener("click", (e) => { if (dragged) { dragged = false; e.stopPropagation(); e.preventDefault(); } }, true);

    mini.addEventListener("click", (e) => {
      if (scale <= 1) zoom(2);
      const box = cells.getBoundingClientRect();
      /* A keyboard press has no position: it just goes back to the middle. */
      const fx = e.detail ? (e.clientX - box.left) / box.width : 0.5, fy = e.detail ? (e.clientY - box.top) / box.height : 0.5;
      x = viewport.clientWidth / 2 - grid.offsetLeft - fx * grid.offsetWidth * scale;
      y = viewport.clientHeight / 2 - grid.offsetTop - fy * grid.offsetHeight * scale;
      apply();
    });
    document.addEventListener("keydown", (e) => {
      if (e.ctrlKey || e.metaKey || e.altKey || desk.typing(e.target) || desk.modalOpen()) return;
      if (e.key === "+" || e.key === "=") zoom(scale * STEP);
      else if (e.key === "-") zoom(scale / STEP);
      else if (e.key === "0") zoom(1);
      else return;
      e.preventDefault();
    });
    grid.addEventListener("focusin", (e) => { if (desk.indexOf(e.target) !== null && !drag) reveal(e.target); });
    window.addEventListener("resize", () => { apply(); renderMini(); });
    desk.onRender(() => {
      if (desk.cols() !== cols) { cols = desk.cols(); scale = 1; x = y = 0; }
      apply();
      renderMini();
    });
    desk.map = { zoom, scale: () => scale };
  });
})();
