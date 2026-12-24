// Le Champ de Mots: shared helpers for the Desktop tools (pc-*.js, loaded by pc.js) and the phone tools (mo-*.js,
// loaded by mo.js). Python (champ_desk.py) supplies the facts; those files only draw them.
(function () {
  "use strict";
  const ready = [];
  const redraws = [];
  let loaded = false;
  const api = window.ChampUI = {
    // fn runs once, after the page and the Python game are both there.
    ready(fn) { if (loaded) fn(); else ready.push(fn); },
    // fn runs after every redraw of the game.
    onRender(fn) { redraws.push(fn); },
    py(name, ...args) {
      const fn = window.pyodide.globals.get(name);
      try { return fn(...args); } finally { if (fn && fn.destroy) fn.destroy(); }
    },
    json(name, ...args) { return JSON.parse(api.py(name, ...args)); },
    el(tag, cls, text) {
      const node = document.createElement(tag);
      if (cls) node.className = cls;
      if (text !== undefined) node.textContent = text;
      return node;
    },
    button(text, onClick, cls) {
      const node = api.el("button", cls || "secondary", text);
      node.type = "button";
      node.addEventListener("click", onClick);
      return node;
    },
    // The plot id of a farm cell (its element id is "plot-<id>"), or null.
    plotId(node) {
      const cell = node && node.closest && node.closest("#farm .plot");
      return cell ? cell.id.slice(5) : null;
    },
    // True while a window, the menu or an overlay of ours is in front of the farm.
    blocked() {
      return !!document.querySelector(".pc-window-frame:not([hidden]), #pc-menu-panel:not([hidden]), .champ-overlay:not([hidden])," +
        " #opening-screen, #kb-shortcuts-panel:not([hidden]), #visual-style-picker:not([hidden]), #tutorial-card");
    },
  };
  window.champAfterRender = function () { redraws.forEach((fn) => { try { fn(); } catch (e) { console.error(e); } }); };
  const started = () => !!(window.pyodide && window.pyodide.globals.get("desk_plot_card") && document.querySelector("#farm .plot"));
  (function wait() {
    if (!started()) { setTimeout(wait, 250); return; }
    loaded = true;
    ready.splice(0).forEach((fn) => { try { fn(); } catch (e) { console.error(e); } });
  })();
})();
