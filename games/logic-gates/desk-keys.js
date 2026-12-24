/* Logic Gates, Desktop page only: the one place its keys are listed. Each desk-*.js file registers what its keys do with
   LogicGatesKeys.add(), so app.js, the zoom, the selection and the rest never fight over a key. The Classic page skips this file. */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT !== "pc") return;
  var actions = [];

  // "ctrl+c", "shift+n", "u", "arrowleft", "+". Shift is only named for letters and named keys: "+" already says it.
  function keyName(e) {
    var k = e.key.toLowerCase();
    var shift = e.shiftKey && (e.key.length > 1 || /^[a-z]$/.test(k));
    return (e.ctrlKey || e.metaKey ? "ctrl+" : "") + (e.altKey ? "alt+" : "") + (shift ? "shift+" : "") + (k === " " ? "space" : k);
  }
  function add(id, label, keys, run, first) {     // `first`: asked before the others that share a key (an open menu closes first)
    actions[first ? "unshift" : "push"]({ id: id, label: label, keys: keys.slice(), defaults: keys.slice(), run: run });
  }
  function dialogOpen() { return window.LogicGatesPage.openWindow(); }   // hidden Desktop window frames do not count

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

  // Escape is answered first, in the capture phase: the Desktop shell opens its Menu on an Escape nobody else wanted, so letting go
  // of a wire or of picked chips has to say so before the shell hears it. With a window open the shell closes the window instead.
  function onEscape(e) {
    if (e.key !== "Escape" || dialogOpen()) return;
    for (var i = 0; i < actions.length; i++) {
      if (actions[i].keys.indexOf("escape") !== -1 && actions[i].run(e) !== false) {
        e.preventDefault();
        e.__pcMenuOpened = true;
        return;
      }
    }
  }
  add("cancel", "Let go of a picked pin", ["escape"], function () {
    var v = window.LogicGatesPage && window.LogicGatesPage.view();
    if (!v || !(v.armed || v.target)) return false;
    window.LogicGatesPage.send({ action: "cancel" });
  });

  window.LogicGatesKeys = { add: add, name: keyName, actions: actions, dialogOpen: dialogOpen };
  window.addEventListener("keydown", onEscape, true);
  document.addEventListener("keydown", onKey);
})();
