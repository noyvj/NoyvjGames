/* Logic Gates, Desktop page only (R4-LGPC-10): the Controls tab in Settings. It lists every key the Desktop page uses and lets
   you press a new one; the hint bar under the game follows. Loaded after the other desk files, so every key is listed. */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT !== "pc") return;
  var keys = window.LogicGatesKeys, waitingFor = null;
  var NAMES = { arrowleft: "Left arrow", arrowright: "Right arrow", arrowup: "Up arrow", arrowdown: "Down arrow", delete: "Delete", backspace: "Backspace", "-": "minus", "=": "equals", "+": "plus" };
  var HINTS = { "Undo": "undo", "Next level": "next-level" };

  function $(id) { return document.getElementById(id); }
  function pretty(name) {
    return name.split(/\+(?=.)/).map(function (part) { return NAMES[part] || (part.length === 1 ? part.toUpperCase() : part.charAt(0).toUpperCase() + part.slice(1)); }).join("+");
  }
  function shown(list) { return list.length ? list.map(pretty).join(" or ") : "none"; }

  function hintBar() {
    var bar = $("pc-hintbar");
    if (!bar) return;
    Array.prototype.forEach.call(bar.querySelectorAll("kbd"), function (kbd) {
      var id = HINTS[kbd.parentNode.textContent.replace(kbd.textContent, "").trim()];
      var action = id && keys.changeable().filter(function (a) { return a.id === id; })[0];
      if (action) kbd.textContent = shown(action.keys);
    });
  }
  function say(text) {
    $("lg-keys-status").textContent = text;
  }
  function paint(focusId) {
    var list = $("lg-keys-list");
    list.textContent = "";
    keys.changeable().forEach(function (a) {
      var li = document.createElement("li");
      var label = document.createElement("span");
      label.textContent = a.label;
      var kbd = document.createElement("kbd");
      kbd.textContent = waitingFor === a.id ? "press a key..." : shown(a.keys);
      var change = document.createElement("button");
      change.type = "button";
      change.id = "lg-key-" + a.id;
      change.textContent = "Change";
      change.setAttribute("aria-label", "Change the key for " + a.label + ", now " + shown(a.keys));
      change.addEventListener("click", function () { start(a); });
      li.append(label, kbd, change);
      list.appendChild(li);
    });
    hintBar();
    if (focusId) $(focusId).focus();
  }
  function start(action) {
    waitingFor = action.id;
    say("Press the new key for " + action.label + ". Escape keeps the old one.");
    paint("lg-key-" + action.id);
    keys.listen(function (key) {
      waitingFor = null;
      var taken = key === null ? null : keys.rebind(action.id, key);
      if (key === null) say("Kept as it was.");
      else if (taken === null) say(pretty(key) + " is used by the whole site, so it cannot be changed.");
      else say(action.label + " is now " + pretty(key) + (taken.length ? ". " + taken.join(", ") + " no longer uses it." : "."));
      paint("lg-key-" + action.id);
    });
  }

  function tab(name) {
    ["display", "controls"].forEach(function (t) {
      $("settings-tab-" + t).setAttribute("aria-selected", String(t === name));
      $("settings-tab-" + t).tabIndex = t === name ? 0 : -1;
      $("settings-" + t).hidden = t !== name;
    });
    if (name === "controls") paint();
  }
  function init() {
    $("settings-tabs").hidden = false;
    ["display", "controls"].forEach(function (t) {
      $("settings-tab-" + t).addEventListener("click", function () { tab(t); });
    });
    $("settings-tabs").addEventListener("keydown", function (e) {
      if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
      e.preventDefault();
      e.stopPropagation();
      var other = e.target.id === "settings-tab-display" ? "controls" : "display";
      tab(other);
      $("settings-tab-" + other).focus();
    });
    $("lg-keys-reset").addEventListener("click", function () {
      keys.reset();
      say("Every key is back to the usual one.");
      paint();
    });
    var hinted = false;
    document.addEventListener("lg:view", function () { if (!hinted) { hinted = true; hintBar(); } });
    tab("display");
  }
  init();
})();
