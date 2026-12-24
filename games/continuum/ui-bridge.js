/* Continuum -- the shared bridge for the pointer and touch views (pc-*.js and phone-*.js).
 *
 * It gives those scripts: a safe way to call the Python game (ContinuumUI.call / json), a "the game is ready" hook, a
 * redraw hook (the game calls window.continuumAfterRender after every render), tiny DOM helpers, a toast line, and one
 * small dialog frame that traps focus, closes on Escape and never lets a key leak to the game's shortcuts.
 * Nothing here looks up page elements while it loads.
 */
(function () {
  "use strict";
  const renderFns = [];
  const readyFns = [];
  const openDialogs = [];
  let ready = false;
  let queued = false;

  function call(name, ...args) {
    const py = window.pyodide;
    const fn = py && py.globals && py.globals.get(name);
    if (!fn) return undefined;
    try { return fn(...args); } finally { if (fn.destroy) fn.destroy(); }
  }
  function json(name, ...args) {
    const text = call(name, ...args);
    return typeof text === "string" ? JSON.parse(text) : null;
  }

  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
  }
  function button(text, onClick, cls) {
    const b = el("button", cls || "secondary", text);
    b.type = "button";
    if (onClick) b.addEventListener("click", onClick);
    return b;
  }

  // A polite live line at the bottom of the screen, for the result of an action.
  let toastEl = null;
  let toastTimer = 0;
  function toast(text) {
    if (!text) return;
    if (!toastEl) {
      toastEl = el("p", "cx-toast");
      toastEl.setAttribute("role", "status");
      document.body.appendChild(toastEl);
    }
    toastEl.textContent = text;
    toastEl.classList.add("cx-toast--show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove("cx-toast--show"), 4000);
  }

  // One more key hint on the Desktop page's bar under the scene (built by shared/pc-shell.js).
  function hint(key, label) {
    const bar = document.getElementById("pc-hintbar");
    if (!bar) return;
    const span = el("span");
    span.append(el("kbd", null, key), " " + label);
    const help = [...bar.children].find((c) => /All shortcuts/.test(c.textContent));
    bar.insertBefore(span, help || null);
  }

  function visible(node) { return !!node && !node.hidden && node.getClientRects().length > 0; }

  // dialog({id, title, className, onClose}) -> {body, open(), close(), isOpen(), setTitle()}
  function dialog(options) {
    let wrap = document.getElementById(options.id);
    if (wrap) return wrap._cx;
    wrap = el("div", "cx-overlay " + (options.className || ""));
    wrap.id = options.id;
    wrap.hidden = true;
    const box = el("div", "cx-dialog");
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-modal", "true");
    box.hidden = true;
    const head = el("div", "cx-dialog-head");
    const title = el("h2", null, options.title);
    title.id = options.id + "-title";
    box.setAttribute("aria-labelledby", title.id);
    const close = button("\u2715", () => api.close(), "cx-close");
    close.setAttribute("aria-label", "Close " + options.title);
    head.append(title, close);
    const body = el("div", "cx-dialog-body");
    box.append(head, body);
    wrap.appendChild(box);
    wrap.addEventListener("pointerdown", (e) => { if (e.target === wrap) api.close(); });
    wrap.addEventListener("keydown", (e) => {
      e.stopPropagation(); // the game's own shortcut keys stay out of an open window
      if (e.key !== "Tab") return;
      const items = [...box.querySelectorAll("button, input, select, textarea, a[href], [tabindex='0']")].filter(visible);
      if (!items.length) return;
      const first = items[0], last = items[items.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    });
    let opener = null;
    const api = {
      body,
      box,
      title,
      open() {
        if (wrap.hidden) {
          opener = document.activeElement;
          openDialogs.push(api);
        }
        wrap.hidden = false;
        box.hidden = false;
        close.focus({ preventScroll: true });
      },
      close() {
        if (wrap.hidden) return;
        wrap.hidden = true;
        box.hidden = true;
        openDialogs.splice(openDialogs.indexOf(api), 1);
        if (opener && document.contains(opener) && visible(opener)) opener.focus({ preventScroll: true });
        if (options.onClose) options.onClose();
      },
      isOpen() { return !wrap.hidden; },
    };
    wrap._cx = api;
    document.body.appendChild(wrap);
    return api;
  }

  // Registered first (this file runs before the Desktop shell starts), so Escape closes the top window here and the
  // shell does not also open its Menu.
  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape" || !openDialogs.length) return;
    e.__pcMenuOpened = true;
    e.preventDefault();
    e.stopImmediatePropagation();
    // A confirm question (shared/confirm-dialog.js) sits on top of our windows: Escape answers it with Cancel.
    const question = document.querySelector("#confirm-dialog-overlay:not([hidden]) #confirm-dialog-cancel");
    if (question) question.click(); else openDialogs[openDialogs.length - 1].close();
  }, true);

  function flush() {
    queued = false;
    renderFns.forEach((fn) => { try { fn(); } catch (err) { console.warn("Continuum UI: refresh failed.", err); } });
  }
  window.continuumAfterRender = () => {
    if (queued) return;
    queued = true;
    setTimeout(flush, 0); // Python is still inside render(): read it on the next tick
  };

  document.addEventListener("continuum-ready", () => {
    ready = true;
    readyFns.splice(0).forEach((fn) => { try { fn(); } catch (err) { console.warn("Continuum UI: start failed.", err); } });
    window.continuumAfterRender();
  });

  window.ContinuumUI = {
    call,
    json,
    el,
    button,
    toast,
    hint,
    dialog,
    visible,
    isPc: () => window.NOYVJ_LAYOUT === "pc",
    anyDialogOpen: () => openDialogs.length > 0,
    ready(fn) { if (ready) fn(); else readyFns.push(fn); },
    onRender(fn) { renderFns.push(fn); },
    refresh: () => window.continuumAfterRender(),
  };
})();
