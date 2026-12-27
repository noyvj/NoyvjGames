/*
 * R4-XG-10: playing with a game controller. Nothing happens until a controller is connected and a button is pressed.
 *
 *   D-pad or left stick   move the highlight to the nearest control in that direction (boards included)
 *   A                     press it
 *   B                     back / close (the same as Escape)
 *   LB / RB               previous / next control, in reading order
 *   Start                 open Tools
 *   Left / right on a slider or list changes its value
 *
 * It only moves keyboard focus and clicks what is focused, so it can do nothing a keyboard cannot. Off switch under
 * the Tools button. Nothing is timed: holding a direction only repeats the step.
 */
(function () {
  "use strict";
  const extras = window.NoyvjExtras;
  if (!extras || window.NoyvjPad || !navigator.getGamepads) return;

  const FOCUSABLE = "button, a[href], input, select, textarea, summary, [tabindex]:not([tabindex=\"-1\"])";
  const REPEAT_DELAY = 400;
  const REPEAT_EVERY = 140;
  const BUTTONS = { 0: "press", 1: "back", 4: "previous", 5: "next", 9: "menu", 12: "up", 13: "down", 14: "left", 15: "right" };
  const DIRECTIONS = ["up", "down", "left", "right"];
  const enabled = () => Boolean(extras.get("gamepad", true));
  const held = new Map();                  // action -> time it next repeats
  let running = false;

  // The open dialog, if any, keeps the highlight inside it.
  function scope() {
    const open = Array.from(document.querySelectorAll("dialog[open], [role=\"dialog\"]:not([hidden]), [aria-modal=\"true\"]:not([hidden])"))
      .filter((node) => node.getClientRects().length && getComputedStyle(node).visibility !== "hidden");
    return open[open.length - 1] || document;
  }

  function controls() {
    return Array.from(scope().querySelectorAll(FOCUSABLE)).filter((node) => {
      if (node.disabled || node.closest("[hidden], [inert]")) return false;
      const box = node.getBoundingClientRect();
      return box.width > 1 && box.height > 1 && getComputedStyle(node).visibility !== "hidden";
    });
  }

  function focus(node) {
    if (!node) return;
    document.documentElement.classList.add("noyvj-pad");
    node.focus({ preventScroll: true });
    node.scrollIntoView({ block: "nearest", inline: "nearest" });
  }

  // The nearest control whose centre lies in that direction; sideways distance counts double.
  function nearest(from, direction, list) {
    const a = from.getBoundingClientRect();
    const ax = a.left + a.width / 2;
    const ay = a.top + a.height / 2;
    let best = null;
    let score = Infinity;
    list.forEach((node) => {
      if (node === from) return;
      const b = node.getBoundingClientRect();
      const dx = b.left + b.width / 2 - ax;
      const dy = b.top + b.height / 2 - ay;
      const along = direction === "left" ? -dx : direction === "right" ? dx : direction === "up" ? -dy : dy;
      // It must start beyond the edge being left, so "right" never jumps to the row above.
      const gap = direction === "left" ? a.left - b.right : direction === "right" ? b.left - a.right
        : direction === "up" ? a.top - b.bottom : b.top - a.bottom;
      if (along <= 2 || gap < -4) return;
      const across = direction === "left" || direction === "right" ? Math.abs(dy) : Math.abs(dx);
      const value = along + across * 2;
      if (value < score) { score = value; best = node; }
    });
    return best;
  }

  function nudge(node, step) {
    if (node.tagName === "INPUT" && node.type === "range") { node[step > 0 ? "stepUp" : "stepDown"](); }
    else if (node.tagName === "SELECT") {
      const at = Math.max(0, Math.min(node.options.length - 1, node.selectedIndex + step));
      if (at === node.selectedIndex) return true;
      node.selectedIndex = at;
    } else return false;
    node.dispatchEvent(new Event("input", { bubbles: true }));
    node.dispatchEvent(new Event("change", { bubbles: true }));
    return true;
  }

  function act(action) {
    const list = controls();
    const active = document.activeElement;
    const here = active && list.indexOf(active) >= 0 ? active : null;
    if (action === "menu") { extras.open(); focus(controls()[0]); return; }
    if (action === "back") {
      const target = active || document.body;
      target.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true, cancelable: true }));
      const dialog = scope();
      if (dialog.tagName === "DIALOG" && dialog.open) dialog.close();
      return;
    }
    if (!here) { focus(list[0]); return; }
    if (action === "press") { here.click(); return; }
    if (action === "next" || action === "previous") {
      focus(list[(list.indexOf(here) + (action === "next" ? 1 : list.length - 1)) % list.length]);
      return;
    }
    if ((action === "left" || action === "right") && nudge(here, action === "right" ? 1 : -1)) return;
    const found = nearest(here, action, list);
    if (found) focus(found);
    else if (action === "up" || action === "down") window.scrollBy(0, action === "up" ? -120 : 120);
  }

  // What is held on the controller right now, as action names.
  function pressed() {
    const now = new Set();
    Array.from(navigator.getGamepads() || []).forEach((pad) => {
      if (!pad) return;
      pad.buttons.forEach((button, i) => { if (button.pressed && BUTTONS[i]) now.add(BUTTONS[i]); });
      const [x, y] = pad.axes;
      if (x < -0.6) now.add("left"); else if (x > 0.6) now.add("right");
      if (y < -0.6) now.add("up"); else if (y > 0.6) now.add("down");
    });
    return now;
  }

  function poll(time) {
    const connected = Array.from(navigator.getGamepads() || []).some(Boolean);
    if (!connected || !enabled()) { running = false; held.clear(); return; }
    const now = pressed();
    held.forEach((_, action) => { if (!now.has(action)) held.delete(action); });
    now.forEach((action) => {
      if (!held.has(action)) { held.set(action, time + REPEAT_DELAY); act(action); }
      else if (DIRECTIONS.indexOf(action) >= 0 && time >= held.get(action)) { held.set(action, time + REPEAT_EVERY); act(action); }
    });
    requestAnimationFrame(poll);
  }

  function start() {
    if (running || !enabled()) return;
    running = true;
    requestAnimationFrame(poll);
  }

  extras.ready(() => {
    const style = extras.el("style", { id: "noyvj-pad-style" });
    style.textContent = "html.noyvj-pad :focus { outline: 3px solid #ffd166 !important; outline-offset: 2px; }";
    document.head.appendChild(style);
    window.addEventListener("gamepadconnected", start);
    window.addEventListener("pointerdown", () => document.documentElement.classList.remove("noyvj-pad"), true);
    if (Array.from(navigator.getGamepads() || []).some(Boolean)) start();
  });

  window.NoyvjPad = { act, start };
  extras.toggle({ id: "gamepad", label: "Controller support", order: 94, key: "gamepad", fallback: true, onChange: start });
})();
