/* Logic Gates, Desktop page only: the one place its keys are listed. Each desk-*.js file registers what its keys do with
   LogicGatesKeys.add(), so app.js, the zoom, the selection and the rest never fight over a key. The Classic page skips this file. */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT !== "pc") return;
  var actions = [];

  // "ctrl+c", "shift+n", "u", "arrowleft", "+". Shift is only named for letters and named keys: "+" already says it.
  function keyName(e) {
    var k = e.key;
    if (k.length === 1) k = k.toLowerCase();
    var shift = e.shiftKey && (e.key.length > 1 || /^[a-z]$/.test(k));
    return (e.ctrlKey || e.metaKey ? "ctrl+" : "") + (e.altKey ? "alt+" : "") + (shift ? "shift+" : "") + (k === " " ? "space" : k);
  }
  function add(id, label, keys, run) { actions.push({ id: id, label: label, keys: keys.slice(), defaults: keys.slice(), run: run }); }
  function dialogOpen() { return document.querySelector("[role='dialog']:not([hidden])"); }

  function onKey(e) {
    if (e.defaultPrevented) return;
    var t = e.target, tag = t && t.tagName;
    if (/^(INPUT|TEXTAREA|SELECT)$/.test(tag) || (t && t.isContentEditable)) return;
    var name = keyName(e);
    if (/^(BUTTON|SUMMARY)$/.test(tag) && (name === "enter" || name === "space")) return;
    for (var i = 0; i < actions.length; i++) {
      if (actions[i].keys.indexOf(name) !== -1 && actions[i].run(e) !== false) { e.preventDefault(); return; }
    }
  }

  window.LogicGatesKeys = { add: add, name: keyName, actions: actions, dialogOpen: dialogOpen };
  document.addEventListener("keydown", onKey);
})();
