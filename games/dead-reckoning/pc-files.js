/* Dead Reckoning, R4-DEPC-10 (Desktop page): plan files. Six slots listed like files, each with the chart's name, your best stars there and
   a thumbnail of the plotted track. A slot holds a chart id and the legs; opening it asks the engine for that chart and adds the legs one
   by one, so every value is checked there. Kept on this device (never part of the save). Watch-by-watch passages are not filed: their
   legs have already been sailed. Loaded after app.js. */
(function () {
  "use strict";
  var app = window.DeadReckoningApp;
  if (window.NOYVJ_LAYOUT !== "pc") return;
  var KEY = "dead-reckoning:plan-files";
  var SLOTS = 6;
  var $ = function (id) { return document.getElementById(id); };
  var panel = $("files-panel"), button = $("files-toggle-button");
  button.hidden = false;

  function el(tag, text, cls) {
    var n = document.createElement(tag);
    if (text !== undefined) n.textContent = text;
    if (cls) n.className = cls;
    return n;
  }
  function okLegs(legs) {
    return Array.isArray(legs) && legs.every(function (l) { return l && isFinite(l.heading) && isFinite(l.speed) && isFinite(l.hours); });
  }
  function load() {
    var list = [];
    try { list = JSON.parse(localStorage.getItem(KEY)) || []; } catch (e) { list = []; }
    var out = [];
    for (var i = 0; i < SLOTS; i++) {
      var s = Array.isArray(list) ? list[i] : null;
      out.push(s && typeof s.chart === "string" && okLegs(s.legs) && okLegs(s.legs2 || []) ? s : null);
    }
    return out;
  }
  function store(slots) {
    try { localStorage.setItem(KEY, JSON.stringify(slots)); } catch (e) { app.toast("This browser would not keep the file."); }
  }
  function stars(n) { return "★".repeat(n) + "☆".repeat(3 - n); }

  // The plotted tracks as drawn on the chart right now, and the viewBox they sit in.
  function thumbnail() {
    var svg = document.querySelector("#chart-holder svg.dr-chart");
    if (!svg) return { lines: [], box: "0 0 536 566" };
    return {
      box: svg.getAttribute("data-base") || svg.getAttribute("viewBox"),
      lines: Array.prototype.map.call(svg.querySelectorAll(".dr-est-track"), function (p) { return p.getAttribute("points"); })
    };
  }
  function drawThumb(slot) {
    var NS = "http://www.w3.org/2000/svg";
    var svg = document.createElementNS(NS, "svg");
    svg.setAttribute("viewBox", /^[\d. ]+$/.test(slot.box || "") ? slot.box : "0 0 536 566");
    svg.setAttribute("class", "file-thumb");
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", "Sketch of the planned track");
    var sea = document.createElementNS(NS, "rect");
    sea.setAttribute("x", 40); sea.setAttribute("y", 56); sea.setAttribute("width", 480); sea.setAttribute("height", 480);
    sea.setAttribute("class", "dr-sea");
    svg.appendChild(sea);
    (slot.lines || []).forEach(function (points, k) {
      if (!/^[\d.,\s-]*$/.test(points)) return;
      var line = document.createElementNS(NS, "polyline");
      line.setAttribute("points", points);
      line.setAttribute("class", "file-track" + (k ? " file-track-b" : ""));
      svg.appendChild(line);
    });
    return svg;
  }

  function saveInto(i) {
    var view = app.view();
    var run = app.state().run;
    if (!view || view.phase !== "plan" || view.chart.mode === "watch" || !run || !(run.legs.length || (run.legs2 || []).length)) return;
    var slots = load();
    var thumb = thumbnail();
    slots[i] = { chart: view.chart.id, name: view.chart.name, stars: view.stars, saved: new Date().toLocaleDateString(),
      legs: run.legs, legs2: run.legs2 || [], box: thumb.box, lines: thumb.lines };
    store(slots);
    render();
    app.toast("Plan saved to file " + (i + 1) + ".");
  }

  function close() {
    panel.hidden = true;
    button.setAttribute("aria-expanded", "false");
  }
  function openSlot(i) {
    var slot = load()[i];
    if (!slot) return;
    var go = function () {
      var request = { action: "start", chart_id: slot.chart };
      app.withPacks(app.needsOf(request), function () {
        if (!app.send(request)) return;
        if (app.view().chart.id !== slot.chart) return;
        if (app.view().chart.mode === "watch") app.send({ action: "set_mode", mode: "plan" });
        app.send({ action: "clear" });
        var add = function (legs) {
          legs.forEach(function (l) { app.send({ action: "add_leg", heading: l.heading, speed: l.speed, hours: l.hours }); });
        };
        add(slot.legs);
        if (app.view().fleet) {
          app.send({ action: "select_ship", ship: 1 });
          app.send({ action: "clear" });
          add(slot.legs2 || []);
          app.send({ action: "select_ship", ship: 0 });
        }
        close();
        app.toast("Opened " + slot.name + " from file " + (i + 1) + ".");
      });
    };
    if (app.hasPlan() && window.ConfirmDialog) {
      window.ConfirmDialog.ask({ id: "dead-reckoning-switch-chart", message: "Open this file? The plan you have on the table now will be replaced.", confirmLabel: "Open the file", onConfirm: go });
    } else go();
  }
  function remove(i) {
    var go = function () {
      var slots = load();
      slots[i] = null;
      store(slots);
      render();
    };
    if (window.ConfirmDialog) window.ConfirmDialog.ask({ id: "dead-reckoning-delete-file", message: "Delete file " + (i + 1) + "?", confirmLabel: "Delete", allowSkip: false, onConfirm: go });
    else go();
  }

  function render() {
    var view = app.view();
    if (!view || panel.hidden) return;
    var list = $("files-list");
    list.textContent = "";
    var run = app.state().run;
    var canSave = view.phase === "plan" && view.chart.mode !== "watch" && run && (run.legs.length || (run.legs2 || []).length);
    $("files-note").textContent = canSave ? "Save the plan on the table into any slot."
      : "To save, plan at least one leg in Full plan mode. Saved files can still be opened.";
    load().forEach(function (slot, i) {
      var li = el("li", undefined, "file-row");
      var label = "File " + (i + 1) + ": " + (slot ? slot.name : "empty");
      var open = el("button", undefined, "file-open");
      open.type = "button";
      if (slot) {
        // a campaign chart shows today's best stars; practice and daily files keep the stars they were saved with
        var best = slot.stars;
        view.picker.forEach(function (ch) { ch.charts.forEach(function (c) { if (c.id === slot.chart) best = c.stars; }); });
        best = Math.max(0, Math.min(3, Math.floor(best) || 0));
        open.appendChild(drawThumb(slot));
        var words = el("span", undefined, "file-words");
        words.appendChild(el("strong", label));
        words.appendChild(el("span", stars(best) + " · " + (slot.legs.length + (slot.legs2 || []).length) + " legs · " + slot.saved));
        open.appendChild(words);
        open.setAttribute("aria-label", "Open " + label + ", " + best + " of 3 stars");
        open.addEventListener("click", function () { openSlot(i); });
      } else {
        open.textContent = label;
        open.disabled = true;
      }
      var save = el("button", "Save here");
      save.type = "button";
      save.setAttribute("aria-label", "Save the plan into file " + (i + 1));
      save.disabled = !canSave;
      save.addEventListener("click", function () { saveInto(i); });
      li.appendChild(open);
      li.appendChild(save);
      if (slot) {
        var del = el("button", "Delete");
        del.type = "button";
        del.setAttribute("aria-label", "Delete file " + (i + 1));
        del.addEventListener("click", function () { remove(i); });
        li.appendChild(del);
      }
      list.appendChild(li);
    });
  }

  button.addEventListener("click", function () {
    panel.hidden = !panel.hidden;
    button.setAttribute("aria-expanded", String(!panel.hidden));
    render();
  });
  app.onRender(render);
})();
