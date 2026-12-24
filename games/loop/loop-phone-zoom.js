// Phone layout only: double-tap the diagram (beside the nodes) to fit it to the screen, pinch to zoom in on a node and
// drag to move about while zoomed. The buttons under it, and +, −, 0 and the arrow keys, do the same.
(function () {
  "use strict";
  const bus = window.LoopBus;
  const tools = window.LoopPhone;
  if (!bus || !tools) return;
  const el = bus.el;
  const MAX = 3;
  let ring = null;
  let box = null;
  let zoom = 1;
  let at = { x: 0, y: 0 };
  let fitted = false;
  let fingers = null; // the last touch: {x, y, apart}
  let lastTap = null;

  function place() {
    zoom = Math.max(1, Math.min(MAX, zoom));
    if (zoom < 1.02) zoom = 1;
    at.x = Math.max(box.clientWidth * (1 - zoom), Math.min(0, at.x));
    at.y = Math.max(box.clientHeight * (1 - zoom), Math.min(0, at.y));
    ring.parentNode.style.transform = zoom === 1 ? "" : "translate(" + at.x + "px, " + at.y + "px) scale(" + zoom + ")";
    box.classList.toggle("loop-zoom--in", zoom > 1);
    box.setAttribute("aria-label", "Loop diagram, zoom " + Math.round(zoom * 100) + "%. Plus, minus, 0 and arrow keys.");
  }

  // Zoom keeping the point (x, y) of the box where it is.
  function scaleAt(to, x, y) {
    const next = Math.max(1, Math.min(MAX, to));
    at = { x: x - ((x - at.x) * next) / zoom, y: y - ((y - at.y) * next) / zoom };
    zoom = next;
    place();
  }
  const scaleMiddle = (factor) => scaleAt(zoom * factor, box.clientWidth / 2, box.clientHeight / 2);

  function fit(on) {
    zoom = 1;
    at = { x: 0, y: 0 };
    fitted = on;
    tools.view.classList.toggle("loop-ring-view--fit", on);
    if (on) {
      const style = getComputedStyle(document.body);
      const room = window.innerHeight - parseFloat(style.paddingTop) - parseFloat(style.paddingBottom);
      const size = Math.max(160, Math.min(box.clientWidth - 30, room - 110, 420));
      tools.view.style.setProperty("--loop-fit", size + "px");
    }
    place();
    if (on) box.scrollIntoView({ block: "center" });
  }

  function toggleFit() {
    fit(zoom > 1 ? true : !fitted); // out of a zoom always lands on the fitted view
  }

  function swallow() {
    tools.taps.swallow = true;
    setTimeout(() => { tools.taps.swallow = false; }, 120);
  }

  function read(touches) {
    const rect = box.getBoundingClientRect();
    const a = touches[0];
    const b = touches[1] || a;
    return {
      x: (a.clientX + b.clientX) / 2 - rect.left, y: (a.clientY + b.clientY) / 2 - rect.top,
      apart: Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY), count: touches.length,
    };
  }

  function wire() {
    box.addEventListener("touchstart", (e) => { fingers = read(e.touches); }, { passive: true });
    box.addEventListener("touchmove", (e) => {
      if (!fingers || (e.touches.length < 2 && zoom === 1)) return; // one finger on the whole ring scrolls the page
      e.preventDefault();
      const now = read(e.touches);
      if (now.count === fingers.count) {
        at.x += now.x - fingers.x;
        at.y += now.y - fingers.y;
        if (now.count > 1 && fingers.apart > 0) scaleAt((zoom * now.apart) / fingers.apart, now.x, now.y);
        else place();
        if (now.count > 1 || Math.hypot(now.x - fingers.x, now.y - fingers.y) > 2) swallow();
      }
      fingers = now;
    }, { passive: false });
    box.addEventListener("touchend", (e) => { fingers = e.touches.length ? read(e.touches) : null; }, { passive: true });
    box.addEventListener("click", (e) => {
      if (e.target.closest(".loop-ring-node") || tools.taps.swallow) return;
      const again = lastTap && e.timeStamp - lastTap.time < 400 && Math.hypot(e.clientX - lastTap.x, e.clientY - lastTap.y) < 40;
      lastTap = again ? null : { time: e.timeStamp, x: e.clientX, y: e.clientY };
      if (again) toggleFit();
    });
    box.addEventListener("keydown", (e) => {
      const moves = { ArrowLeft: [40, 0], ArrowRight: [-40, 0], ArrowUp: [0, 40], ArrowDown: [0, -40] };
      if (e.key === "+" || e.key === "=") scaleMiddle(1.3);
      else if (e.key === "-") scaleMiddle(1 / 1.3);
      else if (e.key === "0") fit(true);
      else if (moves[e.key] && zoom > 1) { at.x += moves[e.key][0]; at.y += moves[e.key][1]; place(); }
      else return;
      e.preventDefault();
      e.stopPropagation();
    });
  }

  tools.zoomed = () => zoom > 1;
  tools.ready.push((view) => {
    ring = window.LoopRing.element();
    const inner = el("div", { class: "loop-zoom-inner" });
    box = el("div", { class: "loop-zoom", tabindex: "0", role: "group" }, inner);
    ring.before(box);
    inner.append(ring);
    const button = (text, label, run) => el("button", { type: "button", class: "secondary", text, "aria-label": label, onclick: run });
    view.append(el("div", { class: "loop-zoom-bar", role: "group", "aria-label": "Diagram size" },
      button("−", "Zoom out", () => scaleMiddle(1 / 1.5)), button("+", "Zoom in", () => scaleMiddle(1.5)),
      button("Fit", "Fit the diagram to the screen", toggleFit)));
    wire();
    place();
  });
})();
