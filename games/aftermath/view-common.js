/* Aftermath view helpers, shared part. view-desktop.js (the Desktop page) and view-phone.js (the narrow Classic page)
   build on this. The game calls window.aftermathViewsUpdate after every redraw; the helpers then read one snapshot
   from Python (views_state in aftermath_views.py) and redraw their own additions. No game rule lives here.
   LZ-4: the two layouts are lazy packs (modules.json); only the one this screen uses is fetched. */
(function () {
  "use strict";
  const listeners = [];
  const redraws = [];
  let pending = false;
  let last = null;

  const V = {
    desktop: window.NOYVJ_LAYOUT === "pc",
    state: function () { return last; },
    onUpdate: function (fn) { listeners.push(fn); if (last) fn(last); },
    // Every redraw, whether or not a layout pack (and so a snapshot) is loaded.
    onRedraw: function (fn) { redraws.push(fn); },
    // Call a Python function of the game module by name; undefined before the engine has loaded.
    call: function (name) {
      const fn = window.pyodide && window.pyodide.globals.get(name);
      if (!fn) return undefined;
      try { return fn.apply(null, Array.prototype.slice.call(arguments, 1)); } finally { if (fn.destroy) fn.destroy(); }
    },
    el: function (tag, className, text) {
      const node = document.createElement(tag);
      if (className) node.className = className;
      if (text !== undefined) node.textContent = text;
      return node;
    },
    button: function (className, text, onClick) {
      const node = V.el("button", className, text);
      node.type = "button";
      if (onClick) node.addEventListener("click", onClick);
      return node;
    },
    byId: function (id) { return document.getElementById(id); },
    skill: function (id) { return last && last.skills.find(function (s) { return s.id === id; }); },
    // Press one of the game's own buttons, only when a player could press it.
    press: function (id) {
      const button = document.getElementById(id);
      if (!button || button.disabled || button.hidden) return false;
      button.click();
      return true;
    },
    read: function (key) { try { return window.localStorage.getItem(key); } catch (e) { return null; } },
    write: function (key, value) { try { window.localStorage.setItem(key, value); } catch (e) { /* not remembered */ } },
    typing: function (target) {
      return Boolean(target && (/^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName || "") || target.isContentEditable));
    },
    // The opening screen, the tutorial or a confirm box is in front of the game.
    blocked: function () {
      const nodes = document.querySelectorAll("#opening-screen, #tutorial-card, #confirm-dialog-overlay:not([hidden]), #kb-shortcuts-panel:not([hidden]), .af-more-overlay:not([hidden])");
      return Array.prototype.some.call(nodes, function (n) { return n.getBoundingClientRect().width > 0; });
    },
    // Scroll to a skill in the list, focus it and mark it for a moment.
    showSkill: function (id) {
      const row = document.getElementById("skill-" + id + "-row");
      if (!row) return false;
      const branch = row.closest("details");
      if (branch) branch.open = true;
      row.setAttribute("tabindex", "-1");
      row.scrollIntoView({ block: "center" });
      row.focus({ preventScroll: true });
      row.classList.add("view-found");
      window.setTimeout(function () { row.classList.remove("view-found"); }, 1600);
      return true;
    },
  };
  window.AftermathViews = V;

  function tell(list, value) {
    list.forEach(function (fn) {
      try { fn(value); } catch (error) { window.setTimeout(function () { throw error; }, 0); }
    });
  }

  function refresh() {
    pending = false;
    tell(redraws);
    const raw = V.call("views_state");
    if (!raw) return;
    last = JSON.parse(raw);
    tell(listeners, last);
  }

  // ---- LZ-4: which layout this screen needs --------------------------------------------------------------
  const narrow = window.matchMedia("(max-width: 640px)");
  const asked = {};

  function wantLayout() {
    const kind = V.desktop ? "desktop" : narrow.matches ? "phone" : null;
    const packs = window.aftermathPacks;
    if (!kind || asked[kind] || !packs) return;
    asked[kind] = true;
    const again = function () { asked[kind] = false; }; // "Not now": the next screen change may ask again
    packs.load(kind + "-css").then(function (style) {
      // Keep the cascade: before the site-wide theme and accessibility sheets, where the <link> used to be.
      const anchor = document.querySelector('link[href$="theme-light-games.css"]');
      if (anchor) anchor.parentNode.insertBefore(style, anchor);
    }).catch(again);
    packs.part("views-engine").then(function () { return packs.load(kind + "-view"); })
      .then(function () { window.aftermathViewsUpdate(); }, again); // looked up now: not yet defined on the first call
  }

  if (narrow.addEventListener) narrow.addEventListener("change", wantLayout);
  wantLayout();

  window.aftermathViewsUpdate = function () {
    if (pending) return;
    pending = true;
    window.setTimeout(refresh, 0);
  };
})();
