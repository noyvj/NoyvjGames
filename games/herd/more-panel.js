/* The "More to do" panel shell: a launcher button where the game asks for it, and one dialog with tabs. The game's own
   feature file (loaded after this one) adds the tabs; the rules all live in Python. */
(function () {
  "use strict";

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function button(className, text, onClick) {
    const node = el("button", className, text);
    node.type = "button";
    if (onClick) node.addEventListener("click", onClick);
    return node;
  }

  function svg(tag, attributes, parent) {
    const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
    Object.keys(attributes || {}).forEach(function (key) { node.setAttribute(key, attributes[key]); });
    if (parent) parent.appendChild(node);
    return node;
  }

  // Call a Python function of the game module by name; undefined before the engine has loaded.
  function call(name) {
    const fn = window.pyodide && window.pyodide.globals.get(name);
    if (!fn) return undefined;
    try { return fn.apply(null, Array.prototype.slice.call(arguments, 1)); } finally { if (fn.destroy) fn.destroy(); }
  }

  // config = {stateName, label, title, mount(launcher), watch: [element ids that change when the game does]}
  function create(config) {
    const link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = "more-panel.css";
    document.head.appendChild(link);

    let state = null, current = null, opener = null, pending = false;
    const tabs = [];
    const listeners = [];

    const launcher = el("div", "more-strip");
    const openButton = button("secondary more-open", config.label, function () { open(); });
    launcher.appendChild(openButton);
    const extra = el("div", "more-strip-extra");
    launcher.appendChild(extra);
    config.mount(launcher);

    const overlay = el("div", "more-overlay");
    overlay.hidden = true;
    const dialog = el("div", "more-dialog");
    dialog.setAttribute("role", "dialog");
    dialog.setAttribute("aria-modal", "true");
    dialog.setAttribute("aria-label", config.title);
    const head = el("div", "more-head");
    head.appendChild(el("h2", "", config.title));
    head.appendChild(button("secondary more-close", "Close", close));
    const tabBar = el("div", "more-tabs");
    tabBar.setAttribute("role", "tablist");
    const say = el("p", "more-say");
    say.setAttribute("role", "status");
    say.setAttribute("aria-live", "polite");
    const body = el("div", "more-body");
    body.setAttribute("role", "tabpanel");
    dialog.append(head, tabBar, say, body);
    overlay.appendChild(dialog);
    document.body.appendChild(overlay);

    const api = {
      el: el, button: button, svg: svg, call: call, strip: extra,
      addTab: function (tab) { tabs.push(tab); draw(); },
      onState: function (fn) { listeners.push(fn); if (state) fn(state); },
      open: open, close: close, draw: draw, refresh: refresh,
      isOpen: function () { return !overlay.hidden; },
      say: function (text) { say.textContent = text || ""; },
      state: function () { return state; },
      // Run one Python action (it returns a JSON {ok, text}), show its words and redraw.
      act: function (name) {
        const raw = call.apply(null, arguments);
        if (!raw) return null;
        const result = JSON.parse(raw);
        api.say(result.text);
        refresh();
        return result;
      },
      // A button that asks once more before doing something that cannot be taken back.
      confirmButton: function (key, label, question, run) {
        const node = button("secondary", asked === key ? question : label, function () {
          if (asked !== key) { asked = key; draw(); return; }
          asked = null;
          run();
        });
        node.setAttribute("data-key", key);
        return node;
      },
    };
    let asked = null;

    function open(tabId) {
      if (overlay.hidden) opener = document.activeElement;
      current = tabId || current || (tabs[0] && tabs[0].id);
      overlay.hidden = false;
      asked = null;
      api.say("");
      if (tabs.length) enter(current);
      refresh();
      const selected = tabBar.querySelector('[aria-selected="true"]');
      if (selected) selected.focus();
    }

    function enter(id) {
      const tab = tabs.find(function (t) { return t.id === id; });
      if (tab && tab.enter) tab.enter();
    }

    function close() {
      overlay.hidden = true;
      if (opener && opener.focus) opener.focus();
    }

    function draw() {
      if (overlay.hidden || !state) return;
      const focusKey = document.activeElement && dialog.contains(document.activeElement)
        ? document.activeElement.getAttribute("data-key") : null;
      tabBar.textContent = "";
      tabs.forEach(function (tab) {
        const node = button("secondary more-tab", tab.label + (tab.badge ? tab.badge(state) : ""), function () {
          current = tab.id;
          asked = null;
          api.say("");
          enter(current);
          refresh();
        });
        node.setAttribute("role", "tab");
        node.setAttribute("aria-selected", String(tab.id === current));
        node.setAttribute("data-key", "tab-" + tab.id);
        tabBar.appendChild(node);
      });
      body.textContent = "";
      const active = tabs.find(function (t) { return t.id === current; });
      if (active) active.draw(body, state);
      if (focusKey) {
        const node = dialog.querySelector('[data-key="' + focusKey + '"]');
        if (node && !node.disabled) node.focus();
      }
    }

    function refresh() {
      pending = false;
      const raw = call(config.stateName);
      if (!raw) return;
      state = JSON.parse(raw);
      listeners.forEach(function (fn) { fn(state); });
      draw();
    }

    overlay.addEventListener("click", function (event) { if (event.target === overlay) close(); });
    overlay.addEventListener("keydown", function (event) {
      event.stopPropagation(); // the game's own hotkeys wait while this panel is open
      if (event.key === "Escape") { close(); return; }
      if (event.key !== "Tab") return;
      const nodes = Array.prototype.filter.call(
        dialog.querySelectorAll("button, [href], input, select, summary, [tabindex]:not([tabindex='-1'])"),
        function (n) { return !n.disabled && n.getClientRects().length > 0; });
      if (!nodes.length) return;
      const first = nodes[0], last = nodes[nodes.length - 1];
      if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
      else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
    });
    // A redraw can remove the focused button: Escape must still close the panel.
    // On the window, so it runs before the Desktop page's "Escape opens the Menu" handler, which is told to stand down.
    window.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && !overlay.hidden) { event.__pcMenuOpened = true; event.stopPropagation(); close(); }
    }, true);

    const observer = new MutationObserver(function () {
      if (pending) return;
      pending = true;
      window.setTimeout(refresh, 0);
    });
    (config.watch || []).forEach(function (id) {
      const node = document.getElementById(id);
      if (node) observer.observe(node, { childList: true, characterData: true, subtree: true });
    });
    window.setTimeout(refresh, 0);
    return api;
  }

  window.MorePanel = { create: create };
})();
