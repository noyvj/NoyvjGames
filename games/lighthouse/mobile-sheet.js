/*
 * Lighthouse -- R4-LHMO-7: the tall phone view. On an upright phone the rock fills the top of the screen and the phase panels
 * (and the station and log) sit in a sheet along the bottom with three heights: low, half and full. Its handle takes a drag,
 * a tap (cycles the heights) and the up and down arrow keys. It is on unless Settings > On a phone turns it off; wide
 * screens, a phone on its side and the Desktop layout never get it. Nothing here reaches the engine or the save.
 *
 * R4-LHMO-5: in the same view the header keeps one night summary strip (where you are, oil and repair). Tapping it (or
 * Enter) raises the sheet to full with the status chips and goals on top of the phase panel: the full report. Tapping it
 * again puts the sheet back, so the main screen stays about the light.
 */
(function () {
  "use strict";
  var root = document.documentElement;
  var side = document.querySelector(".play-side");
  var scene = document.getElementById("scene");
  var panel = document.getElementById("scene-panel");
  if (!side || !scene || !panel || !window.matchMedia) return;

  var SIZES = ["peek", "half", "full"];
  var NAMES = { peek: "low", half: "half height", full: "full height" };
  var query = window.matchMedia("(max-width: 600px) and (orientation: portrait)");
  var size = "half", active = false, undocked = false, drag = null;

  var handle = document.createElement("button");
  handle.type = "button";
  handle.id = "sheet-handle";
  handle.className = "sheet-handle";

  var strip = document.createElement("button");
  strip.type = "button";
  strip.id = "night-strip";
  strip.className = "night-strip";
  strip.setAttribute("aria-expanded", "false");
  var stripText = document.createElement("span");
  stripText.className = "strip-text";
  var stripOil = chip("\uD83D\uDEE2", "Oil");
  var stripRepair = chip("\uD83D\uDD27", "Repair");
  var report = document.createElement("div");
  report.id = "strip-report";
  report.className = "strip-report";
  var marks = [], before = "half";

  function chip(icon, name) {
    var box = document.createElement("span");
    box.className = "strip-chip";
    box.dataset.name = name;
    var pic = document.createElement("span");
    pic.setAttribute("aria-hidden", "true");
    pic.textContent = icon;
    var value = document.createElement("span");
    value.className = "strip-value";
    box.appendChild(pic);
    box.appendChild(value);
    strip.appendChild(box);
    return box;
  }
  function setChip(box, value, low) {
    box.querySelector(".strip-value").textContent = box.dataset.name + " " + value + (low ? " low" : "");
    if (low) box.setAttribute("data-state", "low"); else box.removeAttribute("data-state");
  }
  function headline(v) {
    if (v.phase === "evening") return "Night " + v.night + ": plan the night";
    if (v.phase === "morning") return v.report ? v.report.summary : "Night " + v.night + ": morning";
    if (v.phase === "day") return "Day after night " + v.night;
    if (v.phase === "yearend") return "A year at the rock";
    var safe = v.ships.filter(function (s) { return s.state === "passed"; }).length;
    return "Night " + v.night + ", " + v.clock + ": " + safe + " of " + v.ships.length + " ships past" + (v.incident ? ". Trouble!" : "");
  }
  function summarise() {
    var v = window.lighthouseApi && window.lighthouseApi.view();
    if (!v) return;
    var worst = Math.round(Math.min.apply(null, v.structure.map(function (p) { return p.value; })));
    var oil = Math.round(v.oil);
    stripText.textContent = headline(v);
    setChip(stripOil, oil, v.oil / v.oil_cap < 0.2);
    setChip(stripRepair, worst, worst < 40);
  }
  strip.appendChild(stripText);
  strip.addEventListener("click", function () {
    if (size === "full") { setSize(before === "full" ? "half" : before); return; }
    before = size;
    setSize("full");
    side.scrollTop = 0;
  });
  strip.addEventListener("keydown", function (e) { if (e.key === " ") e.stopPropagation(); });

  function label() {
    handle.textContent = "Keeper's sheet: " + NAMES[size];
    handle.setAttribute("aria-label", "Keeper's sheet, " + NAMES[size] + ". Press to change its height, or use the up and down arrow keys.");
  }
  function setSize(next) {
    size = next;
    label();
    strip.setAttribute("aria-expanded", String(size === "full"));
    if (!active) return;
    root.setAttribute("data-sheet", size);
    frame();
  }
  function step(by) { setSize(SIZES[Math.max(0, Math.min(SIZES.length - 1, SIZES.indexOf(size) + by))]); }

  handle.addEventListener("click", function () {
    if (handle.dataset.dragged) { delete handle.dataset.dragged; return; }
    setSize(SIZES[(SIZES.indexOf(size) + 1) % SIZES.length]);
  });
  handle.addEventListener("keydown", function (e) {
    if (e.key === "ArrowUp") { e.preventDefault(); step(1); }
    else if (e.key === "ArrowDown") { e.preventDefault(); step(-1); }
    else if (e.key === " ") e.stopPropagation();                  // Space presses the handle, it does not pause the night
  });
  handle.addEventListener("pointerdown", function (e) {
    delete handle.dataset.dragged;
    drag = { id: e.pointerId, y: e.clientY };
    try { handle.setPointerCapture(e.pointerId); } catch (err) { /* only keeps the drag alive off the handle */ }
  });
  handle.addEventListener("pointerup", function (e) {
    if (!drag || e.pointerId !== drag.id) return;
    var dy = e.clientY - drag.y;
    drag = null;
    if (Math.abs(dy) < 30) return;                                // a tap: the click that follows cycles the height
    handle.dataset.dragged = "1";
    step((dy < 0 ? 1 : -1) * (Math.abs(dy) > window.innerHeight * 0.3 ? 2 : 1));
  });
  handle.addEventListener("pointercancel", function () { drag = null; });

  // The drawing is cropped to a tall frame around the tower: the same scene, with more sky above it.
  function sky(y, h) {
    ["sky-rect", "dark-wash"].forEach(function (id) {
      var r = document.getElementById(id);
      if (r) { r.setAttribute("y", String(y)); r.setAttribute("height", String(h)); }
    });
  }
  // The status chips and goals move into the sheet while this view is on, and go back where they were after it.
  function moveStats(into) {
    if (into) {
      side.insertBefore(report, handle.nextSibling);
      ["hud", "goals-panel"].forEach(function (id) {
        var node = document.getElementById(id);
        var mark = document.createComment("sheet:" + id);
        node.parentNode.insertBefore(mark, node);
        marks.push([mark, node]);
        report.appendChild(node);
      });
      panel.parentNode.insertBefore(strip, panel);
    } else {
      marks.forEach(function (pair) { pair[0].parentNode.replaceChild(pair[1], pair[0]); });
      marks = [];
      side.removeChild(report);
      strip.parentNode.removeChild(strip);
    }
  }
  function frame() {
    if (!active) return;
    root.style.setProperty("--top-h", Math.round(panel.getBoundingClientRect().top + window.scrollY) + "px");
    var box = scene.getBoundingClientRect();
    if (!box.width || !box.height) return;
    var aspect = box.width / box.height, w = 560, h = w / aspect;
    if (h < 420) { h = 420; w = Math.min(900, h * aspect); }
    var y = 420 - h;
    scene.setAttribute("viewBox", Math.round(900 - w) + " " + Math.round(y) + " " + Math.round(w) + " " + Math.round(h));
    scene.setAttribute("preserveAspectRatio", "xMaxYMax slice");
    sky(Math.round(y), Math.round(h));
  }

  // shared/mobile-dock.js pins the night controls to the bottom edge; in this view they live in the sheet instead.
  function syncDock() {
    var dock = document.getElementById("night-controls");
    var night = document.getElementById("night-panel");
    if (!dock || !night) return;
    if (active && dock.parentNode === document.body) {
      night.insertBefore(dock, night.querySelector("h2").nextSibling);
      dock.classList.remove("mobile-docked");
      undocked = true;
    } else if (!active && undocked && window.matchMedia("(max-width: 640px)").matches) {
      document.body.appendChild(dock);
      dock.classList.add("mobile-docked");
      undocked = false;
    }
  }

  function wanted() {
    var prefs = window.LighthousePhonePrefs;
    return query.matches && root.getAttribute("data-layout") !== "pc" && Boolean(prefs) && prefs.get("view") === "on";
  }
  function apply() {
    var next = wanted();
    if (next === active) { frame(); return; }
    active = next;
    if (active) {
      side.insertBefore(handle, side.firstChild);
      moveStats(true);
      root.setAttribute("data-sheet", size);
      strip.setAttribute("aria-expanded", String(size === "full"));
    } else {
      moveStats(false);
      side.removeChild(handle);
      root.removeAttribute("data-sheet");
      scene.setAttribute("viewBox", "0 0 900 420");
      scene.setAttribute("preserveAspectRatio", "xMidYMid slice");
      sky(0, 420);
    }
    syncDock();
    summarise();
    frame();
  }

  label();
  apply();
  if (query.addEventListener) query.addEventListener("change", apply);
  else if (query.addListener) query.addListener(apply);
  window.addEventListener("resize", function () { apply(); frame(); });
  document.addEventListener("lighthouse-phone-pref", function (e) { if (e.detail.name === "view") apply(); });
  document.addEventListener("lighthouse-view", function () { syncDock(); summarise(); frame(); });
  new MutationObserver(syncDock).observe(document.body, { childList: true });
  if (window.ResizeObserver) new ResizeObserver(frame).observe(scene);
  // Opening a panel from the toolbar lowers the sheet, so the panel is not hidden behind it.
  var toolbar = document.querySelector(".game-toolbar");
  if (toolbar) toolbar.addEventListener("click", function (e) {
    var button = e.target.closest("button[aria-controls]");
    var target = button && document.getElementById(button.getAttribute("aria-controls"));
    if (active && target && !target.hidden) setSize("peek");
  });

  window.LighthouseSheet = { size: function () { return size; }, set: setSize, active: function () { return active; } };
})();
