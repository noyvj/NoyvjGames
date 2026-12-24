/* Logic Gates, Desktop page only: the one place its keys are listed. Each desk-*.js file registers what its keys do with
   LogicGatesKeys.add(), so app.js, the zoom, the selection and the rest never fight over a key, and any of them can be changed in
   Settings, Controls (kept on this device). The Classic page skips this file. */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT !== "pc") return;
  var STORE = "logic-gates:keys";
  var actions = [], waiting = null;
  function stored() {
    try {
      var data = JSON.parse(localStorage.getItem(STORE));
      return data && typeof data === "object" ? data : {};
    } catch (e) { return {}; }
  }

  // "ctrl+c", "shift+n", "u", "arrowleft", "+". Shift is only named for letters and named keys: "+" already says it.
  function keyName(e) {
    var k = e.key.toLowerCase();
    var shift = e.shiftKey && (e.key.length > 1 || /^[a-z]$/.test(k));
    return (e.ctrlKey || e.metaKey ? "ctrl+" : "") + (e.altKey ? "alt+" : "") + (shift ? "shift+" : "") + (k === " " ? "space" : k);
  }
  function add(id, label, keys, run, first) {     // `first`: asked before the others that share a key (an open menu closes first)
    var mine = stored()[id];                                 // a changed key comes from this device, never from a save
    var use = Array.isArray(mine) && mine.every(function (k) { return typeof k === "string"; }) ? mine : keys;
    actions[first ? "unshift" : "push"]({ id: id, label: label, keys: use.slice(), defaults: keys.slice(), run: run });
  }

  // ---- changing a key (Settings, Controls) -----------------------------------------------------------
  // Escape (let go, close) stays where it is, as do Tab and ? for the shortcuts list.
  var FIXED = ["escape", "tab", "enter", "space", "?"];
  function changeable() { return actions.filter(function (a) { return a.defaults.indexOf("escape") === -1; }); }
  function save() {
    var data = {};
    changeable().forEach(function (a) { if (a.keys.join(" ") !== a.defaults.join(" ")) data[a.id] = a.keys; });
    try {
      if (Object.keys(data).length) localStorage.setItem(STORE, JSON.stringify(data));
      else localStorage.removeItem(STORE);
    } catch (e) { /* the change still holds for this visit */ }
  }
  // N is both "NOT under the mouse" and "next level" out of the box: only that pair may share a key.
  function mayShare(a, b) { return [a, b].sort().join(" ") === "gate-not next-level"; }
  function rebind(id, key) {
    var taken = [];
    if (FIXED.indexOf(key) !== -1) return null;
    changeable().forEach(function (a) {
      if (a.id === id) a.keys = [key];
      else if (a.keys.indexOf(key) !== -1 && !mayShare(a.id, id)) {
        a.keys = a.keys.filter(function (k) { return k !== key; });
        taken.push(a.label);
      }
    });
    save();
    return taken;
  }
  function reset() {
    actions.forEach(function (a) { a.keys = a.defaults.slice(); });
    save();
  }
  function onWaiting(e) {
    if (!waiting || /^(shift|control|alt|meta)$/i.test(e.key)) return;
    e.preventDefault();
    e.stopImmediatePropagation();
    var done = waiting;
    waiting = null;
    done(e.key === "Escape" ? null : keyName(e));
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

  window.LogicGatesKeys = {
    add: add, name: keyName, actions: actions, dialogOpen: dialogOpen, changeable: changeable, rebind: rebind, reset: reset,
    listen: function (done) { waiting = done; },            // the next key pressed goes to done() and nowhere else
  };
  window.addEventListener("keydown", onWaiting, true);
  window.addEventListener("keydown", onEscape, true);
  document.addEventListener("keydown", onKey);
})();
