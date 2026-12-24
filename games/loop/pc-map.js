// Desktop only: mouse-wheel zoom and drag pan on the visual trade network (the SVG map Python draws). Buttons and the
// keyboard (+, -, 0, arrows) do the same. The view is kept while the map is redrawn.
(function () {
  "use strict";
  const bus = window.LoopBus;
  if (!bus || !bus.pc) return;
  const body = document.getElementById("trade-visual-body");
  if (!body) return;
  const el = bus.el;
  const MAX = 5;
  const view = { k: 1, x: 0, y: 0 };
  let drag = null;

  const svg = () => body.querySelector("svg.rich-svg");

  // The drawing's own size, read once from the freshly written viewBox.
  function size(map) {
    if (!map.dataset.size) map.dataset.size = map.getAttribute("viewBox");
    const parts = map.dataset.size.split(/\s+/).map(Number);
    return { w: parts[2], h: parts[3] };
  }

  function apply() {
    const map = svg();
    if (!map) return;
    const { w, h } = size(map);
    view.x = Math.max(0, Math.min(w - w / view.k, view.x));
    view.y = Math.max(0, Math.min(h - h / view.k, view.y));
    map.setAttribute("viewBox", view.x + " " + view.y + " " + w / view.k + " " + h / view.k);
    body.classList.toggle("loop-map--zoomed", view.k > 1);
    bar.querySelector(".loop-map-level").textContent = Math.round(view.k * 100) + "%";
  }

  // Zoom by `factor` keeping the point (fx, fy), as fractions of the map's box, where it is.
  function zoom(factor, fx = 0.5, fy = 0.5) {
    const map = svg();
    if (!map) return;
    const { w, h } = size(map);
    const next = Math.max(1, Math.min(MAX, view.k * factor));
    view.x += fx * (w / view.k - w / next);
    view.y += fy * (h / view.k - h / next);
    view.k = next;
    apply();
  }

  function fit() { view.k = 1; view.x = 0; view.y = 0; apply(); }

  function pan(dx, dy) {
    const map = svg();
    if (!map) return;
    const { w, h } = size(map);
    view.x += (dx * w) / view.k;
    view.y += (dy * h) / view.k;
    apply();
  }

  const button = (text, label, run) => el("button", { type: "button", class: "secondary", text, "aria-label": label, onclick: run });
  const bar = el("div", { id: "loop-map-bar", class: "loop-map-bar", role: "group", "aria-label": "Map zoom" },
    button("−", "Zoom out", () => zoom(1 / 1.4)), el("span", { class: "loop-map-level", text: "100%" }),
    button("+", "Zoom in", () => zoom(1.4)), button("Fit", "Show the whole map", fit),
    el("span", { class: "loop-map-hint", text: "Wheel zooms, drag moves." }));
  body.before(bar);
  body.setAttribute("tabindex", "0");
  body.setAttribute("aria-label", "Trade network map: plus and minus zoom, arrows move, 0 shows it all");

  body.addEventListener("wheel", (e) => {
    const map = svg();
    if (!map || (view.k <= 1 && e.deltaY > 0)) return; // nothing left to zoom out of: let the column scroll
    e.preventDefault();
    const box = map.getBoundingClientRect();
    zoom(e.deltaY < 0 ? 1.2 : 1 / 1.2, (e.clientX - box.left) / box.width, (e.clientY - box.top) / box.height);
  }, { passive: false });
  body.addEventListener("pointerdown", (e) => {
    if (e.button !== 0 || view.k <= 1 || !svg()) return;
    drag = { x: e.clientX, y: e.clientY, id: e.pointerId };
    try { body.setPointerCapture(e.pointerId); } catch (err) { /* a synthetic event has no pointer */ }
    e.preventDefault();
  });
  body.addEventListener("pointermove", (e) => {
    if (!drag || e.pointerId !== drag.id) return;
    const box = svg().getBoundingClientRect();
    pan((drag.x - e.clientX) / box.width, (drag.y - e.clientY) / box.height);
    drag.x = e.clientX;
    drag.y = e.clientY;
  });
  ["pointerup", "pointercancel"].forEach((type) => body.addEventListener(type, () => { drag = null; }));
  body.addEventListener("keydown", (e) => {
    const moves = { ArrowLeft: [-0.1, 0], ArrowRight: [0.1, 0], ArrowUp: [0, -0.1], ArrowDown: [0, 0.1] };
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.key === "+" || e.key === "=") zoom(1.4);
    else if (e.key === "-") zoom(1 / 1.4);
    else if (e.key === "0") fit();
    else if (moves[e.key]) pan(...moves[e.key]);
    else return;
    e.preventDefault();
    e.stopPropagation();
  });
  new MutationObserver(() => { bar.hidden = !svg(); apply(); }).observe(body, { childList: true });
  bar.hidden = !svg();
})();
