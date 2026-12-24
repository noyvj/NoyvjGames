/* Robot Script, R4-RSPC-10 (Desktop page): a Controls tab in Settings that rebinds the keys for the six instructions and for Run.
   The choice is kept on this device; app-3-editor.js reads it when a key is pressed. */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT !== "pc") return;
  var KEY = "robot-script:keys";
  var ACTIONS = [["F", "Forward"], ["L", "Turn left"], ["R", "Turn right"], ["G", "Pick up"], ["P", "Place"], ["S", "Switch"], ["run", "Run"]];
  var DEFAULTS = { F: "f", L: "l", R: "r", G: "g", P: "p", S: "s", run: "enter" };
  // keys that already do something else
  var TAKEN = { z: "Undo", backspace: "Remove", "delete": "Remove", escape: "Menu", tab: "moving between controls", " ": "pressing buttons",
    "[": "playback speed", "]": "playback speed", "?": "the shortcut list" };
  var $ = function (id) { return document.getElementById(id); };
  var tabs = $("settings-tabs");
  if (!tabs) return;
  var waiting = null;          // the action whose new key is being listened for

  function read() {
    var out = {};
    var chosen = {};
    try { chosen = JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { /* defaults */ }
    Object.keys(DEFAULTS).forEach(function (a) { out[a] = typeof chosen[a] === "string" && chosen[a] ? chosen[a] : DEFAULTS[a]; });
    return out;
  }
  function write(keys) {
    try { localStorage.setItem(KEY, JSON.stringify(keys)); } catch (e) { say("This browser would not keep the keys."); }
  }
  function name(key) { return key === "enter" ? "Enter" : key.toUpperCase(); }
  function say(text) { $("keys-message").textContent = text; }

  // the strip of keys under the room says what is bound now
  function hints() {
    var keys = read();
    var texts = { "Move and turn": [keys.F, keys.L, keys.R], "Pick up, place, switch": [keys.G, keys.P, keys.S], "Run": [keys.run] };
    Array.prototype.forEach.call(document.querySelectorAll("#pc-hintbar span"), function (item) {
      var label = item.textContent.slice(item.querySelector("kbd").textContent.length).trim();
      if (texts[label]) item.querySelector("kbd").textContent = texts[label].map(name).join(" ");
    });
  }

  function render(focus) {
    var keys = read();
    var list = $("keys-list");
    list.textContent = "";
    ACTIONS.forEach(function (a) {
      var li = document.createElement("li");
      var label = document.createElement("span");
      label.textContent = a[1];
      var b = document.createElement("button");
      b.type = "button";
      b.dataset.action = a[0];
      b.textContent = waiting === a[0] ? "Press a key…" : name(keys[a[0]]);
      b.setAttribute("aria-label", a[1] + ": key " + name(keys[a[0]]) + ". Press to change it.");
      b.addEventListener("click", function () {
        waiting = a[0];
        say("Press the new key for " + a[1] + ". Escape cancels.");
        render(a[0]);
      });
      li.appendChild(label);
      li.appendChild(b);
      list.appendChild(li);
    });
    if (focus) list.querySelector('button[data-action="' + focus + '"]').focus();
    hints();
  }

  document.addEventListener("keydown", function (e) {
    if (!waiting) return;
    if (["Shift", "Control", "Alt", "Meta", "CapsLock"].indexOf(e.key) >= 0) return;
    var action = waiting;
    var key = e.key.toLowerCase();
    if (key === "tab") { waiting = null; say("Cancelled."); render(); return; }
    e.preventDefault();
    e.stopImmediatePropagation();
    e.__pcMenuOpened = true;                 // Escape here cancels only this
    if (key === "escape") { waiting = null; say("Cancelled."); render(action); return; }
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (TAKEN[key] || !(e.key.length === 1 || key === "enter")) {
      say(name(key) + (TAKEN[key] ? " is already used for " + TAKEN[key] + "." : " cannot be used.") + " Try another key, or Escape.");
      return;
    }
    var keys = read();
    var other = Object.keys(keys).filter(function (a) { return a !== action && keys[a] === key; })[0];
    if (other) keys[other] = keys[action];
    keys[action] = key;
    write(keys);
    waiting = null;
    var labels = {};
    ACTIONS.forEach(function (a) { labels[a[0]] = a[1]; });
    say(labels[action] + " is now " + name(key) + (other ? "; " + labels[other] + " is now " + name(keys[other]) : "") + ".");
    render(action);
  }, true);

  function choose(controls, focus) {
    waiting = null;
    [["settings-tab-display", "settings-display", !controls], ["settings-tab-controls", "settings-controls", controls]].forEach(function (t) {
      $(t[0]).setAttribute("aria-selected", String(t[2]));
      $(t[0]).tabIndex = t[2] ? 0 : -1;
      $(t[1]).hidden = !t[2];
      if (t[2] && focus) $(t[0]).focus();
    });
    say("");
    render();
  }
  $("settings-display").setAttribute("role", "tabpanel");
  $("settings-display").setAttribute("aria-labelledby", "settings-tab-display");
  $("settings-tab-display").addEventListener("click", function () { choose(false); });
  $("settings-tab-controls").addEventListener("click", function () { choose(true); });
  tabs.addEventListener("keydown", function (e) {
    if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
    e.preventDefault();
    e.stopPropagation();
    choose($("settings-controls").hidden, true);
  });
  $("keys-reset-button").addEventListener("click", function () {
    try { localStorage.removeItem(KEY); } catch (e) { /* nothing stored */ }
    waiting = null;
    render();
    say("The keys are back to F, L, R, G, P, S and Enter.");
  });
  tabs.hidden = false;
  render();
  document.addEventListener("robotScriptRendered", hints);
})();
