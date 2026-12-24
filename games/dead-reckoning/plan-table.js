/* Dead Reckoning, R4-DEPC-7 (Desktop page): the plan as a spreadsheet. Every leg is a row with heading, speed and time cells you tab
   through; the chart redraws as you type. It is only another way of editing the same plan: each cell sends the same set_leg request as the
   leg cards, and the engine forces the numbers onto the chart's legal grid (the cell shows the grid value once you leave it).
   Enter moves down a column; Enter on the last row adds a leg. Loaded after app.js. */
(function () {
  "use strict";
  var app = window.DeadReckoningApp;
  if (window.NOYVJ_LAYOUT !== "pc") return;
  var KEY = "dead-reckoning:plan-as-table";
  var FIELDS = [["heading", "Heading (°)", 0, 359, 1], ["speed", "Speed (kn)", 0, 30, 0.5], ["hours", "Time (h)", 0.5, 12, 0.5]];
  var $ = function (id) { return document.getElementById(id); };
  var toggle = $("plan-table-button");
  var box = $("plan-table-box");
  var cards = $("legs-list");
  var on = false;
  try { on = localStorage.getItem(KEY) === "1"; } catch (e) { /* cards it is */ }
  var timers = {};

  function el(tag, text, cls) {
    var n = document.createElement(tag);
    if (text !== undefined) n.textContent = text;
    if (cls) n.className = cls;
    return n;
  }
  function cellId(i, field) { return "cell-" + i + "-" + field; }

  function commit(i, field) {
    clearTimeout(timers[cellId(i, field)]);
    var view = app.view(), input = $(cellId(i, field));
    if (!input || !view || view.phase !== "plan" || !view.legs[i]) return;
    var v = parseFloat(input.value);
    if (!isFinite(v) || v === view.legs[i][field]) return;
    var request = { action: "set_leg", i: i };
    request[field] = v;
    app.send(request);
  }

  function build(view) {
    var sailed = view.sailed || 0;
    var table = el("table", undefined, "plan-table");
    var caption = el("caption", view.fleet ? "Ship " + view.fleet.ships[view.fleet.active].tag + "'s plan" : "Your plan", "sr-only");
    var head = el("tr");
    ["Leg"].concat(FIELDS.map(function (f) { return f[1]; }), [""]).forEach(function (t) {
      var th = el("th", t);
      th.scope = "col";
      head.appendChild(th);
    });
    var thead = el("thead"), body = el("tbody");
    thead.appendChild(head);
    view.legs.forEach(function (leg, i) {
      var tr = el("tr");
      var th = el("th", String(i + 1) + (i < sailed ? " (sailed)" : ""));
      th.scope = "row";
      tr.appendChild(th);
      FIELDS.forEach(function (f) {
        var td = el("td");
        if (i < sailed) {
          td.textContent = String(leg[f[0]]);
        } else {
          var input = el("input");
          input.type = "text";
          input.inputMode = "decimal";
          input.id = cellId(i, f[0]);
          input.autocomplete = "off";
          input.setAttribute("aria-label", f[1] + " of leg " + (i + 1));
          input.value = leg[f[0]];
          input.addEventListener("focus", function () { app.select(i); input.select(); });
          input.addEventListener("input", function () {
            clearTimeout(timers[input.id]);
            timers[input.id] = setTimeout(function () { commit(i, f[0]); }, 300);
          });
          input.addEventListener("change", function () { commit(i, f[0]); });
          input.addEventListener("blur", function () {
            commit(i, f[0]);
            var now = app.view();
            if (now && now.legs[i]) input.value = now.legs[i][f[0]];
          });
          input.addEventListener("keydown", function (e) {
            if (e.key === "ArrowUp" || e.key === "ArrowDown") {
              e.preventDefault();
              commit(i, f[0]);
              app.send({ action: "nudge", i: i, field: f[0], delta: e.key === "ArrowUp" ? f[4] : -f[4] });
              input.value = app.view().legs[i][f[0]];
              input.select();
            } else if (e.key === "Enter") {
              e.preventDefault();
              commit(i, f[0]);
              if (!$(cellId(i + 1, f[0]))) addRow();
              var next = $(cellId(i + 1, f[0]));
              if (next) next.focus();
            }
          });
          td.appendChild(input);
        }
        tr.appendChild(td);
      });
      var last = el("td");
      if (i >= sailed) {
        var rm = el("button", "✕");
        rm.type = "button";
        rm.setAttribute("aria-label", "Remove leg " + (i + 1));
        rm.addEventListener("click", function () { app.send({ action: "remove_leg", i: i }); });
        last.appendChild(rm);
      }
      tr.appendChild(last);
      body.appendChild(tr);
    });
    table.appendChild(caption);
    table.appendChild(thead);
    table.appendChild(body);
    box.textContent = "";
    box.appendChild(table);
    if (!view.legs.length) box.appendChild(el("p", "No legs yet: press the button below, or Add a leg.", "note"));
    var add = el("button", "New row");
    add.type = "button";
    add.id = "plan-table-add";
    add.addEventListener("click", function () {
      addRow();
      var cell = $(cellId(app.view().legs.length - 1, "heading"));
      if (cell) cell.focus();
    });
    box.appendChild(add);
  }

  function addRow() {
    var add = $("add-leg-button");
    if (add.disabled || add.getAttribute("aria-disabled") === "true") return;
    add.click();
  }

  var signature = "";
  function render(view) {
    toggle.textContent = on ? "Edit as leg cards" : "Edit as a table";
    toggle.setAttribute("aria-pressed", String(on));
    var show = on && view.phase === "plan";
    box.hidden = !show;
    cards.hidden = show;
    if (!show) { signature = ""; return; }
    var now = [view.chart.id, view.legs.length, view.sailed || 0, view.fleet ? view.fleet.active : ""].join(":");
    if (now !== signature) {
      signature = now;
      build(view);
    } else {
      view.legs.forEach(function (leg, i) {
        FIELDS.forEach(function (f) {
          var input = $(cellId(i, f[0]));
          if (input && input !== document.activeElement && input.value !== String(leg[f[0]])) input.value = leg[f[0]];
        });
      });
    }
    Array.prototype.forEach.call(box.querySelectorAll("tbody tr"), function (tr, i) { tr.classList.toggle("selected", i === app.selected()); });
  }

  toggle.hidden = false;
  toggle.addEventListener("click", function () {
    on = !on;
    try { localStorage.setItem(KEY, on ? "1" : "0"); } catch (e) { /* a display choice only */ }
    signature = "";
    render(app.view());
  });
  app.onRender(render);
})();
