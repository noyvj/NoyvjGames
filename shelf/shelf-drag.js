/*
 * Movie shelf, moving things along a custom shelf by dragging. With a mouse a small drag picks a thing up.
 * With a finger it has to be held for a moment first, so an ordinary swipe still scrolls the page (iOS
 * Safari included: the page only stops scrolling once something has been picked up).
 */
(function () {
  "use strict";
  const Shelf = window.Shelf;
  const HOLD_MS = 280, SLOP = 9, MOUSE_SLOP = 6, EDGE_TOP = 80, EDGE_BOTTOM = 130;

  /* box: the shelf; its .piece children move. enabled(): whether dragging is on. dropped(): the order changed. */
  Shelf.sortable = function (box, { enabled, dropped }) {
    let press = null, drag = null, swallowClick = false;

    const pieces = () => [...box.querySelectorAll(".piece")];
    const order = () => pieces().map((n) => n.dataset.entry).join(",");

    function pickUp(node, x, y) {
      const rect = node.getBoundingClientRect();
      const ghost = node.cloneNode(true);
      ghost.removeAttribute("data-entry");
      ghost.classList.remove("piece", "picked");
      ghost.classList.add("drag-ghost");
      ghost.setAttribute("aria-hidden", "true");
      Object.assign(ghost.style, { width: rect.width + "px", height: rect.height + "px" });
      document.body.append(ghost);
      node.classList.add("lifted");
      drag = { node, ghost, x, y, dx: x - rect.left, dy: y - rect.top, before: order(), next: node.nextSibling, frame: 0, from: [x, y], scrolls: false };
      follow(x, y);
      drag.frame = requestAnimationFrame(autoScroll);
    }

    function follow(x, y) {
      drag.x = x; drag.y = y;
      // Picking up something near an edge must not set the page off: scrolling along starts once it is moving.
      drag.scrolls = drag.scrolls || Math.hypot(x - drag.from[0], y - drag.from[1]) > 24;
      drag.ghost.style.left = x - drag.dx + "px";
      drag.ghost.style.top = y - drag.dy + "px";
      place(x, y);
    }

    /* Move the lifted thing to where the finger is. */
    function place(x, y) {
      const under = document.elementFromPoint(x, y);
      let target = under && under.closest(".piece");
      let after = false;
      if (target && box.contains(target)) {
        if (target === drag.node) return;
        const rect = target.getBoundingClientRect();
        after = x > rect.left + rect.width / 2;
      } else {
        if (!under || !box.contains(under)) return;
        // an empty stretch of the shelf: the end of that line
        const line = pieces().filter((n) => { const r = n.getBoundingClientRect(); return y >= r.top - 14 && y <= r.bottom + 14; });
        target = line.length ? line[line.length - 1] : pieces().pop();
        after = true;
        if (!target || target === drag.node) return;
      }
      const spot = after ? target.nextSibling : target;
      if (spot !== drag.node && spot !== drag.node.nextSibling) box.insertBefore(drag.node, spot);
    }

    function autoScroll() {
      if (!drag) return;
      const step = !drag.scrolls ? 0 : drag.y < EDGE_TOP ? -10 : drag.y > window.innerHeight - EDGE_BOTTOM ? 10 : 0;
      if (step) { window.scrollBy(0, step); place(drag.x, drag.y); }
      drag.frame = requestAnimationFrame(autoScroll);
    }

    function finish(keep) {
      clearTimeout(press && press.timer);
      press = null;
      if (!drag) return;
      const { node, ghost, before, next, frame } = drag;
      drag = null;
      cancelAnimationFrame(frame);
      ghost.remove();
      node.classList.remove("lifted");
      if (!keep) box.insertBefore(node, next && next.parentNode === box ? next : null);
      // The click that follows a drag must not also open or select.
      swallowClick = true;
      setTimeout(() => { swallowClick = false; }, 350);
      if (keep && order() !== before) dropped();
    }

    const start = (e) => (enabled() && !drag ? e.target.closest(".piece") : null);
    const moved = (x, y) => Math.hypot(x - press.x, y - press.y);

    // ---- a finger
    box.addEventListener("touchstart", (e) => {
      const node = start(e);
      if (!node || e.touches.length !== 1) { finish(false); return; }
      const t = e.touches[0];
      press = { node, x: t.clientX, y: t.clientY, touch: true };
      press.timer = setTimeout(() => { if (press) pickUp(press.node, press.x, press.y); }, HOLD_MS);
    }, { passive: true });
    box.addEventListener("touchmove", (e) => {
      const t = e.touches[0];
      if (drag) { e.preventDefault(); follow(t.clientX, t.clientY); return; }
      if (press && moved(t.clientX, t.clientY) > SLOP) finish(false);      // a scroll, leave it alone
    }, { passive: false });
    box.addEventListener("touchend", (e) => { if (drag) e.preventDefault(); finish(true); }, { passive: false });
    box.addEventListener("touchcancel", () => finish(false));
    box.addEventListener("contextmenu", (e) => { if (enabled()) e.preventDefault(); });

    // ---- a mouse or a pen
    box.addEventListener("pointerdown", (e) => {
      const node = e.pointerType !== "touch" && e.button === 0 ? start(e) : null;
      if (!node) return;
      press = { node, x: e.clientX, y: e.clientY };
      e.preventDefault();          // no text selection while dragging
      node.focus({ preventScroll: true });
    });
    window.addEventListener("pointermove", (e) => {
      if (e.pointerType === "touch") return;
      if (!drag && press && !press.touch && moved(e.clientX, e.clientY) > MOUSE_SLOP) pickUp(press.node, press.x, press.y);
      if (drag) follow(e.clientX, e.clientY);
    });
    window.addEventListener("pointerup", (e) => { if (e.pointerType !== "touch") finish(true); });
    document.addEventListener("keydown", (e) => { if (e.key === "Escape" && drag) finish(false); });
    box.addEventListener("click", (e) => { if (swallowClick) { e.stopPropagation(); e.preventDefault(); } }, true);

    return { cancel: () => finish(false), busy: () => Boolean(drag) };
  };
})();
