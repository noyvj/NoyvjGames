/* Lighthouse, Desktop boot only (loaded by pc.html). The guided tutorial for the Desktop layout: the Classic walkthrough
   points at the toolbar and panels the Desktop layout moves into icons, the Menu and windows. index.html uses these steps
   when they exist (window.LIGHTHOUSE_PC_TUTORIAL_STEPS) and its own otherwise. */
window.LIGHTHOUSE_PC_TUTORIAL_STEPS = [
  {
    title: "The keeper's life",
    text: "You keep one light on one rock. Each evening you plan the night, the night plays out, and each morning you read how the ships fared. Nothing you do can end the game, and everything can be paused. This walkthrough covers the Desktop layout. Skip it any time, and reopen it later from the Menu (or press Escape).",
  },
  {
    selector: "#pc-readouts",
    title: "The station at a glance",
    text: "Night, the clock, oil, your energy, the harbour's opinion of you (The Light) and salvage, which buys upgrades. They update live.",
  },
  {
    selector: "#goals-panel",
    title: "Three goals, no order",
    text: "Three goals are always on show: the next title the harbour could give you, the upgrade nearest your salvage, and something to try. Do them in any order; each is replaced when it is done.",
  },
  {
    selector: "#scene-panel",
    title: "The rock",
    text: "The beam sweeps the sea and ships pass by. A ship lit by your beam gets a ring and a mark. Fog, haze, squalls and storms shorten how far the beam reaches. The keeper's log sits just below.",
  },
  {
    selector: "#barometer-card",
    title: "The barometer",
    text: "Tonight's weather as a band of two steps. It is right about nine nights in ten, so it is a hint, not a promise.",
  },
  {
    selector: "#board-card",
    title: "The harbour board",
    text: "The ships expected tonight, roughly when, and how far the beam must reach for each to find you.",
  },
  {
    selector: "#plan-blocks",
    title: "The lamp plan",
    text: "Choose a lamp level for dusk, deep night and dawn. Brighter reaches further and burns more oil; the estimate under it says whether the oil will last.",
  },
  {
    selector: "#light-lamp-button",
    title: "Light the lamp",
    text: "When you are ready. In the night, Space pauses, [ and ] change speed, keys 1 to 4 change the lamp for the rest of this part of the night, W winds the clockwork and T sees to trouble.",
  },
  {
    selector: "#station-panel",
    title: "The station",
    text: "Storms wear the tower, the lantern glass, the rail, the dock and the cistern. In the day you mend them with supplies from the supply boat, whose twelve crates you order yourself.",
  },
  {
    selector: "#pc-menu-button",
    title: "Icons and the Menu",
    text: "The icons open the Letters, your Achievements and Settings. The Menu, or Escape when nothing else is open, holds the rest: this tutorial, the Eerie details switch (the odd things that happen in the night; off keeps the letters and kind moments), About the Light with its named sources, and What's New. Each opens as a window, and Escape closes the top one.",
  },
  {
    title: "You are ready",
    text: "Set the lamp, light it, and keep the sea company. Take your time.",
  },
];

/* Ship hover card (Desktop) --------------------------------------------------- */
(function () {
  "use strict";
  var card = null;
  var data = {};

  function init() {
    card = document.createElement("div");
    card.id = "ship-hover-card";
    card.innerHTML = "<h3 id='shc-name'></h3><p><span class='label'>Cargo:</span> <span id='shc-cargo'></span></p><p><span class='label'>Mood:</span> <span id='shc-mood'></span></p><p><span class='label'>Last letter:</span> <span id='shc-letter'></span></p>";
    document.body.appendChild(card);

    var scene = document.getElementById("scene-panel");
    if (!scene) return;

    scene.addEventListener("mouseover", onOver, true);
    scene.addEventListener("mouseout", onOut, true);
    scene.addEventListener("mousemove", onMove, true);
  }

  function onOver(e) {
    var el = e.target.closest("[data-ship-id]");
    if (!el) return;
    data.name = el.getAttribute("data-name") || "Unknown Ship";
    data.cargo = el.getAttribute("data-cargo") || "None";
    data.mood = el.getAttribute("data-mood") || "Neutral";
    data.letter = el.getAttribute("data-letter") || "No letters yet";
    card.querySelector("#shc-name").textContent = data.name;
    card.querySelector("#shc-cargo").textContent = data.cargo;
    card.querySelector("#shc-mood").textContent = data.mood;
    card.querySelector("#shc-letter").textContent = data.letter;
    card.classList.add("visible");
  }

  function onOut(e) {
    var el = e.target.closest("[data-ship-id]");
    if (!el || !card.contains(e.relatedTarget)) return;
    card.classList.remove("visible");
  }

  function onMove(e) {
    if (!card.classList.contains("visible")) return;
    var x = e.clientX + 12;
    var y = e.clientY + 12;
    var rect = card.getBoundingClientRect();
    if (x + rect.width > window.innerWidth) x = e.clientX - rect.width - 12;
    if (y + rect.height > window.innerHeight) y = e.clientY - rect.height - 12;
    card.style.left = x + "px";
    card.style.top = y + "px";
  }

  document.addEventListener("DOMContentLoaded", init);
})();

  /* Letters window: two-pane mail reader --------------------------------------------------- */
  (function () {
    "use strict";
    var panel = null;              // looked up in init: this script runs in the head, before the page exists
    var list = null;
    var wrapper = null;
    var reader = null;
    var activeIdx = -1;

    function init() {
      panel = document.getElementById("letters-panel");
      list = document.getElementById("letters-list");
      if (!panel || !list) return;
      
      wrapper = document.createElement("div");
      wrapper.id = "letters-pane-wrapper";
      list.parentNode.insertBefore(wrapper, list);
      wrapper.appendChild(list);
      
      reader = document.createElement("div");
      reader.id = "letters-reader";
      wrapper.appendChild(reader);

      list.addEventListener("click", onListClick);
      document.addEventListener("keydown", onKey);
    }

    function onListClick(e) {
      var item = e.target.closest("li");
      if (!item) return;
      var idx = Array.prototype.indexOf.call(list.children, item);
      showLetter(idx);
    }

    function showLetter(idx) {
      if (idx < 0 || idx >= list.children.length) return;
      activeIdx = idx;
      if (list.children[activeIdx]) list.children[activeIdx].classList.remove("active");
      list.children[activeIdx].classList.add("active");

      var letterEl = list.children[activeIdx].querySelector(".letter-content") || list.children[activeIdx];
      reader.innerHTML = "";
      reader.appendChild(letterEl.cloneNode(true));
    }

    function onKey(e) {
      if (panel.hidden) return;
      if (e.key === "j" || e.key === "J") {
        showLetter(activeIdx - 1);
      } else if (e.key === "k" || e.key === "K") {
        showLetter(activeIdx + 1);
      }
    }

    document.addEventListener("DOMContentLoaded", init);
  })();

  /* Window opacity sliders ------------------------------------------------ */
  (function () {
    "use strict";
    var STORAGE_KEY = "lighthouse-window-opacity";
    var PANELS = ["letters-panel", "achievements-panel", "changelog-panel", "settings-panel", "info-page-panel"];

    function init() {
      PANELS.forEach(function (id) {
        var panel = document.getElementById(id);
        if (!panel) return;
        
        var wrapper = document.createElement("div");
        wrapper.className = "window-opacity-control";
        wrapper.innerHTML = '<label for="opacity-' + id + '">Opacity</label>';
        
        var slider = document.createElement("input");
        slider.type = "range";
        slider.min = "0.3";
        slider.max = "1";
        slider.step = "0.05";
        slider.id = "opacity-" + id;
        slider.className = "window-opacity-slider";
        slider.setAttribute("aria-label", "Panel opacity");
        
        var saved = parseFloat(localStorage.getItem(STORAGE_KEY + "-" + id));
        if (!isNaN(saved)) slider.value = saved;

        function apply() {
          panel.style.opacity = slider.value;
          localStorage.setItem(STORAGE_KEY + "-" + id, slider.value);
        }
        apply();
        slider.addEventListener("input", apply);
        
        wrapper.appendChild(slider);
        
        var h2 = panel.querySelector("h2");
        if (h2) {
          h2.parentNode.insertBefore(wrapper, h2.nextSibling);
        } else {
          panel.appendChild(wrapper);
        }
      });
    }

    document.addEventListener("DOMContentLoaded", init);
  })();

  /* HUD scale, fade and idle hide ------------------------------------------------ */
  (function () {
    "use strict";
    var SCALE_KEY = "lighthouse-hud-scale";
    var FADE_KEY = "lighthouse-hud-fade";
    var AUTOHIDE_KEY = "lighthouse-hud-autohide";
    var MIN_SCALE = 0.5;
    var MAX_SCALE = 1.5;
    var STEP = 0.05;
    var IDLE_TIMEOUT = 3000;
    var hud = null;                // the Desktop readouts, built by the shell (looked up once the page exists)
    var root = document.documentElement;

    function get(key) { try { return window.localStorage.getItem(key); } catch (e) { return null; } }
    function set(key, value) { try { window.localStorage.setItem(key, String(value)); } catch (e) {} }

    function applyScale(v) {
      var clamped = Math.max(MIN_SCALE, Math.min(MAX_SCALE, v));
      root.style.setProperty("--hud-scale", clamped);
      set(SCALE_KEY, clamped);
      return clamped;
    }

    function applyFade(v) {
      var clamped = Math.max(0, Math.min(1, v));
      root.style.setProperty("--hud-fade", clamped);
      set(FADE_KEY, clamped);
      return clamped;
    }

    function applyAutohide(on) {
      root.setAttribute("data-hud-autohide", on ? "true" : "false");
      set(AUTOHIDE_KEY, on);
      if (on) startIdle(); else stopIdle();
    }

    var idleTimer = null;
    function resetIdle() {
      hud.classList.remove("idle");
      clearTimeout(idleTimer);
      if (root.getAttribute("data-hud-autohide") === "true") {
        idleTimer = setTimeout(function () { hud.classList.add("idle"); }, IDLE_TIMEOUT);
      }
    }

    function startIdle() { resetIdle(); }
    function stopIdle() { clearTimeout(idleTimer); hud.classList.remove("idle"); }

    window.addEventListener("load", function () {
      hud = document.getElementById("pc-readouts") || document.getElementById("hud");
      if (!hud) return;
      var panel = document.getElementById("settings-panel");
      if (!panel) return;

      var scaleRow = document.createElement("div");
      scaleRow.className = "settings-row";
      scaleRow.innerHTML = '<label for="hud-scale-slider">HUD scale</label><input type="range" id="hud-scale-slider" min="'+MIN_SCALE+'" max="'+MAX_SCALE+'" step="'+STEP+'" value="1">';
      panel.appendChild(scaleRow);

      var fadeRow = document.createElement("div");
      fadeRow.className = "settings-row";
      fadeRow.innerHTML = '<label for="hud-fade-slider">Fade when idle</label><input type="range" id="hud-fade-slider" min="0" max="1" step="0.05" value="1">';
      panel.appendChild(fadeRow);

      var autoRow = document.createElement("div");
      autoRow.className = "settings-row";
      autoRow.innerHTML = '<label><input type="checkbox" id="hud-autohide-checkbox"> Hide HUD when idle</label>';
      panel.appendChild(autoRow);

      var scaleSlider = document.getElementById("hud-scale-slider");
      var fadeSlider = document.getElementById("hud-fade-slider");
      var autoCheckbox = document.getElementById("hud-autohide-checkbox");

      var savedScale = parseFloat(get(SCALE_KEY));
      var savedFade = parseFloat(get(FADE_KEY));
      var savedAuto = get(AUTOHIDE_KEY) === "true";

      scaleSlider.value = !isNaN(savedScale) && savedScale >= MIN_SCALE ? savedScale : 1;
      fadeSlider.value = !isNaN(savedFade) && savedFade >= 0 ? savedFade : 1;
      autoCheckbox.checked = savedAuto;

      applyScale(parseFloat(scaleSlider.value));
      applyFade(parseFloat(fadeSlider.value));
      applyAutohide(savedAuto);

      scaleSlider.addEventListener("input", function () { applyScale(parseFloat(this.value)); });
      fadeSlider.addEventListener("input", function () { applyFade(parseFloat(this.value)); });
      autoCheckbox.addEventListener("change", function () { applyAutohide(this.checked); });

      ["mousemove", "keydown", "touchstart"].forEach(function (evt) {
        document.addEventListener(evt, resetIdle, true);
      });
    });
  })();

  /* Layout presets (F1/F2) ------------------------------------------------ */
  (function () {
    "use strict";
    var LAYOUT_KEY = "lighthouse-pc-layout";
    var PRESETS = ["keeper-desk", "quiet-night"];
    var current = localStorage.getItem(LAYOUT_KEY) || "keeper-desk";

    function apply(name) {
      document.documentElement.setAttribute("data-pc-layout", name);
      localStorage.setItem(LAYOUT_KEY, name);
      var announce = document.getElementById("announce");
      if (announce) announce.textContent = "Layout switched to " + name.replace(/-/g, " ");
    }

    function init() {
      apply(current);
      document.addEventListener("keydown", function (e) {
        if (e.key === "F1") {
          e.preventDefault();
          var idx = PRESETS.indexOf(current);
          apply(PRESETS[(idx + 1) % PRESETS.length]);
        } else if (e.key === "F2") {
          e.preventDefault();
          var idx = PRESETS.indexOf(current);
          apply(PRESETS[(idx - 1 + PRESETS.length) % PRESETS.length]);
        }
      });
    }

    document.addEventListener("DOMContentLoaded", init);
  })();

/* R4-LHPC-1: the picture itself is clickable. The lamp, the clockwork and any trouble light up with a label on hover or
   keyboard focus; clicking, Enter or Space acts. Each one does only what the panel's own buttons do. */
(function () {
  "use strict";
  var NS = "http://www.w3.org/2000/svg";
  var spots = {};
  var menu = null;
  var TROUBLE_AT = { smoke: [742, 112], shutter: [700, 236], sticks: [648, 352] };

  function api() { return window.lighthouseApi; }
  function node(tag, attrs, parent) {
    var n = document.createElementNS(NS, tag);
    Object.keys(attrs || {}).forEach(function (k) { n.setAttribute(k, attrs[k]); });
    if (parent) parent.appendChild(n);
    return n;
  }

  function makeSpot(svg, id, run) {
    var g = node("g", { id: "pc-hot-" + id, "class": "pc-hot", role: "button", tabindex: "0" }, svg);
    node("circle", { "class": "pc-hot-ring", r: id === "trouble" ? 17 : 19 }, g);
    if (id === "trouble") node("text", { "class": "pc-hot-mark", "text-anchor": "middle", "dominant-baseline": "central" }, g).textContent = "!";
    var label = node("g", { "class": "pc-hot-label", "aria-hidden": "true" }, g);
    node("rect", { height: 24, y: -12, rx: 6 }, label);
    node("text", { "dominant-baseline": "central" }, label);
    g.addEventListener("click", function (e) { e.stopPropagation(); run(g); });
    g.addEventListener("keydown", function (e) {
      if (e.key !== "Enter" && e.key !== " ") return;
      e.preventDefault();
      e.stopPropagation();                 // Space on a spot must not also pause the night
      run(g);
    });
    return g;
  }

  // the label sits to the left of its spot, so the wide ones never leave the picture
  function place(g, x, y, words) {
    g.setAttribute("transform", "translate(" + x + " " + y + ")");
    g.setAttribute("aria-label", words);
    var label = g.querySelector(".pc-hot-label");
    var text = label.querySelector("text");
    text.textContent = words;
    var w = text.getComputedTextLength ? text.getComputedTextLength() : words.length * 7;
    label.querySelector("rect").setAttribute("width", w + 16);
    label.querySelector("rect").setAttribute("x", -(w + 40));
    text.setAttribute("x", -(w + 32));
  }

  function go(selector) {
    var el = document.querySelector(selector);
    if (!el) return;
    if (el.disabled) el = el.closest("li") || el.parentNode;
    if (el.tabIndex < 0) el.tabIndex = -1;
    el.scrollIntoView({ block: "nearest" });
    el.focus();
  }
  function part(v, id) { return v.structure.filter(function (p) { return p.id === id; })[0]; }
  function worst(v) {
    return v.structure.filter(function (p) { return p.value < 100; }).sort(function (a, b) { return a.value - b.value; })[0];
  }
  function mendButton(id) { return '#repair-list li[data-part="' + id + '"] button'; }

  function closeMenu(back) {
    if (!menu || menu.hidden) return;
    menu.hidden = true;
    if (back) spots.lamp.focus();
  }
  function openMenu() {
    var v = api().view();
    var list = menu.querySelector(".pc-lamp-levels");
    list.textContent = "";
    v.level_options.forEach(function (opt, i) {
      var b = document.createElement("button");
      b.type = "button";
      b.textContent = (i + 1) + " " + opt.label + (v.beam.level === opt.id ? " (now)" : "");
      b.setAttribute("aria-pressed", String(v.beam.level === opt.id));
      b.disabled = v.oil <= 0;
      b.addEventListener("click", function () { closeMenu(true); api().send({ action: "level", level: opt.id }); });
      list.appendChild(b);
    });
    menu.hidden = false;
    var wrap = menu.parentNode.getBoundingClientRect();
    var at = spots.lamp.querySelector(".pc-hot-ring").getBoundingClientRect();
    menu.style.left = Math.max(4, Math.min(wrap.width - menu.offsetWidth - 4, at.left - wrap.left - menu.offsetWidth - 8)) + "px";
    menu.style.top = Math.max(4, Math.min(wrap.height - menu.offsetHeight - 4, at.top - wrap.top)) + "px";
    (list.querySelector('[aria-pressed="true"]:not(:disabled)') || list.querySelector("button:not(:disabled)") || menu).focus();
  }

  function onLamp() {
    var v = api().view();
    if (v.phase === "night") { if (menu.hidden) openMenu(); else closeMenu(true); }
    else if (v.phase === "evening") go("#plan-blocks button");
    else if (v.phase === "day") go(mendButton("lantern"));
    else api().announce("The lamp is out until dusk.");
  }
  function onClockwork() {
    var v = api().view();
    if (v.phase === "night") {
      if (v.clockwork.left < v.clockwork.max - 1) api().send({ action: "wind" });
      else api().toast("The clockwork is already wound.");
    } else if (v.phase === "evening") go("#task-wind");
    else if (v.phase === "day") go(mendButton("tower"));
    else api().announce("The clockwork rests until dusk.");
  }
  function onTrouble() {
    var v = api().view();
    if (v.phase === "night" && v.incident) api().send({ action: "tend" });
    else if (v.phase === "day" && worst(v)) go(mendButton(worst(v).id));
  }

  function update(v) {
    if (!spots.lamp || !v) return;
    var night = v.phase === "night";
    if (!night) closeMenu(false);
    var lamp = night ? "Lamp: " + v.beam.level_label + ". Change it" :
      v.phase === "evening" ? "Lamp: plan tonight" :
      v.phase === "day" ? "Lantern glass " + part(v, "lantern").value + " of 100: mend" : "Lamp: out until dusk";
    var clock = night ? "Clockwork " + Math.round(v.clockwork.left) + " of " + v.clockwork.max + ": wind it" :
      v.phase === "evening" ? "Clockwork: plan the winding" :
      v.phase === "day" ? "Tower " + part(v, "tower").value + " of 100: mend" : "Clockwork: at rest";
    place(spots.lamp, 700, 116, lamp);
    place(spots.clockwork, 700, 178, clock);
    var trouble = null, at = null;
    if (night && v.incident) { trouble = "Trouble: " + v.incident.text + " See to it"; at = TROUBLE_AT[v.incident.kind] || TROUBLE_AT.shutter; }
    else if (v.phase === "day" && worst(v)) { trouble = "Most worn: the " + worst(v).label.toLowerCase() + ". Mend it"; at = TROUBLE_AT.sticks; }
    if (trouble) {
      spots.trouble.removeAttribute("display");
      place(spots.trouble, at[0], at[1], trouble.length > 74 ? "Trouble here: see to it" : trouble);
      spots.trouble.setAttribute("aria-label", trouble);
    } else spots.trouble.setAttribute("display", "none");
  }

  window.addEventListener("load", function () {
    var svg = document.getElementById("scene");
    var wrap = document.getElementById("scene-wrap");
    if (!svg || !wrap) return;
    svg.setAttribute("role", "group");            // an image hides its children from screen readers
    spots.lamp = makeSpot(svg, "lamp", onLamp);
    spots.clockwork = makeSpot(svg, "clockwork", onClockwork);
    spots.trouble = makeSpot(svg, "trouble", onTrouble);
    spots.trouble.setAttribute("display", "none");
    menu = document.createElement("div");
    menu.id = "pc-lamp-menu";
    menu.className = "pc-lamp-menu";
    menu.setAttribute("role", "dialog");
    menu.setAttribute("aria-label", "Lamp level");
    menu.tabIndex = -1;
    menu.hidden = true;
    menu.innerHTML = '<div class="pc-lamp-levels"></div><button type="button" class="pc-lamp-close">Close</button>';
    wrap.appendChild(menu);
    menu.querySelector(".pc-lamp-close").addEventListener("click", function () { closeMenu(true); });
    document.addEventListener("click", function (e) { if (!menu.contains(e.target)) closeMenu(false); });
    window.addEventListener("keydown", function (e) {          // capture: Escape closes this before the shell's Menu
      if (e.key === "Escape" && !menu.hidden) { e.preventDefault(); e.stopPropagation(); closeMenu(true); }
    }, true);
    if (api() && api().view()) update(api().view());
  });
  document.addEventListener("lighthouse-view", function (e) { update(e.detail); });
})();
