/* The page side of ship orders, shared by the Desktop and phone layouts: the bridge to trade_bridge.py, the
   per-browser choices (assigned routes, kept lines), the pop-up sheet, and routes drawn on the chart or picked from
   the colony buttons. A gesture only ever opens a sheet; a ship moves or a choice is stored from a button on it.
   Python calls TradeUI.rendered() after every redraw. */
window.TradeUI = (function () {
  "use strict";

  var chart = window.TradeChart;
  var ui = { snap: null, actions: {}, forms: {}, listeners: [], routeStart: null };
  var functions = {};
  var queued = false;

  /* ---- Python ---- */
  function py(name) {
    if (!functions[name] && window.pyodide) functions[name] = window.pyodide.globals.get(name);
    return functions[name];
  }
  ui.call = function (action, args) {
    var fn = py("te_do");
    if (chart && action !== "estimate" && action !== "next" && action !== "redraw") chart.force = true; // show the change at once
    return fn ? JSON.parse(fn(action, JSON.stringify(args || {}))) : null;
  };
  ui.redraw = function () { ui.call("redraw"); };
  ui.refresh = function () {
    var fn = py("te_snapshot");
    if (!fn) return;
    ui.snap = JSON.parse(fn(JSON.stringify({ assigned: ui.get("assigned", {}), priority: ui.get("priority", {}) })));
    ui.listeners.forEach(function (listener) { listener(ui.snap); });
  };
  ui.rendered = function () {
    if (queued) return;
    queued = true;
    window.setTimeout(function () { queued = false; ui.refresh(); }, 0);
  };
  ui.onSnapshot = function (listener) {
    ui.listeners.push(listener);
    if (ui.snap) listener(ui.snap);
  };

  /* ---- per-browser choices (never part of the save) ---- */
  ui.get = function (key, fallback) {
    try {
      var raw = window.localStorage.getItem("te-" + key);
      var value = raw === null ? fallback : JSON.parse(raw);
      return value === null || typeof value !== typeof fallback ? fallback : value;
    } catch (e) { return fallback; }
  };
  ui.set = function (key, value) {
    try { window.localStorage.setItem("te-" + key, JSON.stringify(value)); } catch (e) { /* kept for this visit only */ }
  };

  /* ---- small DOM helpers ---- */
  ui.esc = function (text) {
    return String(text).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; });
  };
  ui.el = function (tag, id, className, html) {
    var node = document.createElement(tag);
    if (id) node.id = id;
    if (className) node.className = className;
    if (html !== undefined) node.innerHTML = html;
    return node;
  };
  ui.button = function (label, act, data, extra) {
    var attrs = Object.keys(data || {}).map(function (k) { return " data-" + k + '="' + ui.esc(data[k]) + '"'; }).join("");
    var key = act + " " + Object.keys(data || {}).map(function (k) { return data[k]; }).join(" ");
    return '<button type="button" class="secondary te-btn" data-te-act="' + act + '" data-key="' + ui.esc(key) + '"' +
      attrs + (extra || "") + ">" + ui.esc(label) + "</button>";
  };
  ui.say = function (message) {
    var live = document.getElementById("te-live");
    if (live) live.textContent = message;
  };
  ui.colony = function (id) {
    return ui.snap && ui.snap.colonies.filter(function (c) { return c.id === id; })[0];
  };
  ui.ship = function (id) {
    return ui.snap && ui.snap.ships.filter(function (s) { return s.id === id; })[0];
  };
  ui.colonyName = function (id) { var c = ui.colony(id); return c ? c.name : id; };
  ui.money = function (credits) { return credits === null || credits === undefined ? "price hidden" : "about " + credits + " credits"; };

  /* ---- the sheet: one pop-up panel used for routes, orders, history and summaries ---- */
  var sheet = null, sheetBuild = null, sheetHtml = "", opener = null;
  ui.openSheet = function (build) {
    if (!sheet) return;
    if (sheet.hidden) opener = document.activeElement;
    sheetBuild = build;
    sheetHtml = "";
    sheet.hidden = false;
    drawSheet();
    var first = sheet.querySelector(".te-sheet-body button:not([disabled]), .te-sheet-body input, .te-sheet-body select") ||
      sheet.querySelector(".te-sheet-close");
    if (first) first.focus({ preventScroll: true });
  };
  ui.closeSheet = function () {
    if (!sheet || sheet.hidden) return false;
    sheet.hidden = true;
    sheetBuild = null;
    if (opener && opener.focus && document.contains(opener)) opener.focus({ preventScroll: true });
    if (chart) chart.redraw();
    return true;
  };
  ui.sheetOpen = function () { return !!sheet && !sheet.hidden; };
  function drawSheet() {
    if (!sheetBuild || !ui.snap) return;
    var active = document.activeElement;
    // Do not rebuild under a text box or an open select: the once-a-second refresh would eat the typing.
    if (sheetHtml && sheet.contains(active) && /^(INPUT|SELECT)$/.test(active.tagName)) return;
    var content = sheetBuild(ui.snap);
    if (!content) { ui.closeSheet(); return; }
    var html = "<h2>" + ui.esc(content.title) + "</h2>" + content.html;
    if (html === sheetHtml) return;
    sheetHtml = html;
    var key = sheet.contains(active) && active.getAttribute("data-key");
    sheet.querySelector(".te-sheet-body").innerHTML = html;
    sheet.setAttribute("aria-label", content.title);
    if (key) {
      var again = Array.prototype.filter.call(sheet.querySelectorAll("[data-key]"), function (n) { return n.getAttribute("data-key") === key; })[0];
      (again || sheet.querySelector(".te-sheet-close")).focus({ preventScroll: true });
    }
  }
  ui.redrawSheet = function () { sheetHtml = ""; drawSheet(); };

  /* ---- routes (R4-TEPC-1): draw one on the chart, or pick two colony buttons ---- */
  ui.lanes = function () {
    return ui.get("lanes", []).filter(function (l) { return Array.isArray(l) && l.length === 2; });
  };
  function laneIndex(from, to) {
    return ui.lanes().map(function (l) { return l.join(">"); }).indexOf(from + ">" + to);
  }
  ui.setStart = function (id) {
    ui.routeStart = id;
    ui.stops = [];
    var hint = document.getElementById("te-route-hint");
    if (hint) {
      hint.hidden = !id;
      hint.textContent = id ? "Route from " + ui.colonyName(id) + ": now pick where it goes (the same colony or Escape cancels)." : "";
    }
    if (chart) chart.redraw();
    drawColonyBar();
  };
  ui.pickColony = function (id) {
    ui.lastColony = id;
    if (!ui.routeStart) { ui.setStart(id); ui.say("Route starts at " + ui.colonyName(id)); return; }
    var from = ui.routeStart;
    ui.setStart(null);
    if (from !== id) ui.openRoute([from, id]);
  };
  function shipLines(snap, from, to) {
    var lines = snap.ships.map(function (ship) {
      var who = "<strong>" + ui.esc(ship.name) + "</strong>";
      if (ship.automated) return "<li>" + who + " is automated and runs its own route.</li>";
      if (ship.expedition) return "<li>" + who + " is away on an expedition.</li>";
      if (!ship.location) return "<li>" + who + " is flying to " + ui.esc(ui.colonyName(ship.destination)) + ".</li>";
      if (ship.location === from) {
        var est = ui.call("estimate", { ship: ship.id, from: from, to: to });
        return "<li>" + ui.button("Send " + ship.name + " now (" + ui.money(est && est.credits) + ", " + (est && est.ticks) + " ticks)",
          "send", { ship: ship.id, to: to }) + "</li>";
      }
      return "<li>" + who + " is at " + ui.esc(ui.colonyName(ship.location)) + ". " +
        ui.button("Send it to " + ui.colonyName(from) + " first", "send", { ship: ship.id, to: from }) + "</li>";
    });
    return "<ul class='te-list'>" + lines.join("") + "</ul>";
  }
  /* A route is assigned per browser: "Send" and "Send all idle ships" then fly it there and back. */
  ui.assigned = function (id) { return ui.get("assigned", {})[id] || null; };
  ui.assign = function (id, route) {
    var all = ui.get("assigned", {});
    if (route) all[id] = route; else delete all[id];
    ui.set("assigned", all);
    ui.say(route ? "Route assigned" : "Route removed");
    ui.refresh();
  };
  ui.routeText = function (route) { return route ? ui.colonyName(route[0]) + " ⇄ " + ui.colonyName(route[1]) : "no route assigned"; };
  function assignForm(snap, from, to, preferred) {
    var options = snap.ships.filter(function (s) { return !s.automated; }).map(function (s) {
      return "<option value='" + ui.esc(s.id) + "'" + (s.id === preferred ? " selected" : "") + ">" + ui.esc(s.name) + " (" +
        ui.esc(ui.routeText(ui.assigned(s.id))) + ")</option>";
    }).join("");
    if (!options) return "";
    return "<h3>Assign a ship to this route</h3><form class='te-form' data-te-form='assign' data-from='" + from + "' data-to='" + to + "'>" +
      "<label>Ship <select name='ship' data-key='assign-ship'>" + options + "</select></label> " +
      "<button type='submit' class='secondary te-btn' data-key='assign-go'>Assign</button></form>";
  }
  ui.forms.assign = function (form) {
    var id = form.elements.ship.value;
    ui.assign(id, [form.getAttribute("data-from"), form.getAttribute("data-to")]);
    ui.redrawSheet();
  };
  ui.openRoute = function (stops, preferred) {
    var waiting = ui.snap && ui.snap.ships.filter(function (s) { return s.canOrder && s.location === stops[0]; })[0];
    ui.openSheet(function (snap) {
      if (snap.chainActive) return { title: "Route", html: "<p>Your corporation is set aside while you play the Chain Builder.</p>" };
      var html = "", from = stops[0], to = stops[1];
      for (var i = 0; i + 1 < stops.length; i++) {
        var a = ui.colony(stops[i]), b = ui.colony(stops[i + 1]);
        if (!a || !b) return null;
        var wanted = b.needs.some(function (n) { return n.good === a.produces; });
        html += "<p>" + ui.esc(a.name) + " → " + ui.esc(b.name) + ": carries " + ui.esc(a.produces) + ". " +
          ui.esc(b.name) + (wanted ? " needs it." : " does not need it; it still sells at the market price.") + "</p>";
      }
      if (preferred && ui.ship(preferred)) {
        var ship = ui.ship(preferred);
        var est = ui.call("estimate", { ship: preferred, from: from, to: to });
        html += "<p class='te-preview'>" + ui.esc(ship.name) + " on this route: " + ui.money(est && est.credits) + " a trip, " +
          (est && est.qty) + " " + ui.esc(est && est.good) + " in " + (est && est.ticks) + " ticks.</p>";
      }
      html += "<h3>Fly it</h3>" + shipLines(snap, from, to) + assignForm(snap, from, to, preferred || (waiting && waiting.id));
      var kept = laneIndex(from, to) !== -1;
      html += "<p>" + ui.button(kept ? "Remove this line from the chart" : "Keep this route on the chart", "lane",
        { stops: stops.join(","), on: kept ? "0" : "1" }) + "</p>";
      return { title: "Route: " + ui.colonyName(from) + " to " + ui.colonyName(stops[stops.length - 1]), html: html };
    });
  };
  ui.actions.send = function (data) {
    var order = ui.call("send", { ship: data.ship, to: data.to });
    ui.say(order ? order.name + " sent to " + ui.colonyName(order.to) : "That ship cannot leave just now.");
    ui.refresh();
    ui.redrawSheet();
  };
  ui.actions.lane = function (data) {
    var stops = data.stops.split(","), lanes = ui.lanes();
    for (var i = 0; i + 1 < stops.length; i++) {
      var at = lanes.map(function (l) { return l.join(">"); }).indexOf(stops[i] + ">" + stops[i + 1]);
      if (data.on === "1" && at === -1) lanes.push([stops[i], stops[i + 1]]);
      if (data.on === "0" && at !== -1) lanes.splice(at, 1);
    }
    ui.set("lanes", lanes);
    ui.say(data.on === "1" ? "Route kept on the chart" : "Line removed");
    ui.redrawSheet();
    if (chart) chart.redraw();
  };

  /* ---- one ship: priority, rename and history (R4-TEPC-3, R4-TEMO-3) ---- */
  ui.priority = function (id) { return ui.get("priority", {})[id] || "normal"; };
  ui.setPriority = function (id, level) {
    var all = ui.get("priority", {});
    if (level === "normal") delete all[id]; else all[id] = level;
    ui.set("priority", all);
    var ship = ui.ship(id);
    ui.say((ship ? ship.name : "Ship " + id) + ": " + level + " priority");
    ui.refresh();
    if (chart) chart.redraw();
  };
  ui.openRename = function (id) {
    ui.openSheet(function () {
      var ship = ui.ship(id);
      if (!ship) return null;
      return { title: "Rename " + ship.name, html:
        "<form class='te-form' data-te-form='rename' data-ship='" + ui.esc(id) + "'><label>New name <input name='name' data-key='rename-input' " +
        "maxlength='24' value='" + ui.esc(ship.name).replace(/'/g, "&#39;") + "'></label> " +
        "<button type='submit' class='secondary te-btn'>Save name</button></form>" +
        "<p>" + ui.button("Restore the default name", "resetName", { ship: id }) + "</p>" };
    });
  };
  ui.forms.rename = function (form) {
    if (!ui.call("rename", { ship: form.getAttribute("data-ship"), name: form.elements.name.value })) return;
    ui.closeSheet();
    ui.refresh();
    ui.say("Ship renamed");
  };
  ui.actions.resetName = function (data) {
    ui.call("reset_name", { ship: data.ship });
    ui.closeSheet();
    ui.refresh();
  };
  ui.openHistory = function (id) {
    ui.openSheet(function () {
      var ship = ui.ship(id);
      if (!ship) return null;
      var goods = Object.keys(ship.unitsByGood).map(function (g) { return g + " " + ship.unitsByGood[g]; }).join(", ");
      var trips = ship.trips.slice().reverse().map(function (t) {
        return "<li>" + ui.esc(ui.colonyName(t.from)) + " → " + ui.esc(ui.colonyName(t.to)) + ": " +
          (t.qty ? t.qty + " " + ui.esc(t.good) + " for " + t.credits + " credits" : "cargo lost on the route, " + t.credits + " paid") + "</li>";
      }).join("");
      return { title: "History of " + ship.name, html:
        "<p>Earned " + ship.earned + " credits from " + ship.units + " units delivered in " + ship.owned + " ticks of service.</p>" +
        "<p>Goods: " + ui.esc(goods || "nothing delivered yet") + ". Round trips on the current route: " + ship.roundTrips + "." +
        (ship.captain ? " Captain: " + ui.esc(ship.captain) + "." : "") + "</p>" +
        (ship.lastRoute ? "<p>Last route: " + ship.lastRoute.map(function (c) { return ui.esc(ui.colonyName(c)); }).join(" ⇄ ") + "</p>" : "") +
        "<h3>Trips since you opened the game</h3>" + (trips ? "<ul class='te-list'>" + trips + "</ul>" : "<p>None yet.</p>") };
    });
  };

  /* The keyboard and tap way to assign: pick a start and a destination from two lists. */
  ui.openAssign = function (id) {
    ui.openSheet(function (snap) {
      var ship = ui.ship(id);
      if (!ship) return null;
      function select(name, chosen) {
        return "<select name='" + name + "' data-key='pick-" + name + "'>" + snap.colonies.map(function (c) {
          return "<option value='" + c.id + "'" + (c.id === chosen ? " selected" : "") + ">" + ui.esc(c.name) + "</option>";
        }).join("") + "</select>";
      }
      var route = ui.assigned(id) || [ship.location || ship.destination, snap.colonies[2].id];
      return { title: "Route for " + ship.name, html:
        "<p>Now: " + ui.esc(ui.routeText(ui.assigned(id))) + ".</p><form class='te-form' data-te-form='pick' data-ship='" + id + "'>" +
        "<label>From " + select("from", route[0]) + "</label> <label>To " + select("to", route[1]) + "</label> " +
        "<button type='submit' class='secondary te-btn' data-key='pick-go'>Preview route</button></form>" +
        (ui.assigned(id) ? "<p>" + ui.button("Remove its route", "unassign", { ship: id }) + "</p>" : "") };
    });
  };
  ui.forms.pick = function (form) {
    var from = form.elements.from.value, to = form.elements.to.value;
    if (from === to) { ui.say("Pick two different colonies"); return; }
    ui.openRoute([from, to], form.getAttribute("data-ship"));
    ui.redrawSheet();
  };
  ui.actions.unassign = function (data) { ui.assign(data.ship, null); ui.redrawSheet(); };

  /* ---- one ship's orders as a sheet (R4-TEMO-2): the tap and keyboard way to everything a ship can do ---- */
  ui.shipState = function (ship) {
    if (ship.expedition) return "on an expedition";
    if (ship.automated) return "automated";
    if (!ship.location) return "to " + ui.colonyName(ship.destination) + ", " + ship.ticks + " ticks";
    return "at " + ui.colonyName(ship.location) + (ship.loaded ? ", loaded" : ", idle");
  };
  ui.openShip = function (id) {
    ui.openSheet(function (snap) {
      var ship = ui.ship(id);
      if (!ship) return null;
      var html = "<p>" + ui.esc(ui.shipState(ship)) + ". Route: " + ui.esc(ui.routeText(ui.assigned(id))) + ".</p>";
      if (ship.canOrder) {
        html += "<h3>Send to</h3><ul class='te-list'>" + snap.colonies.filter(function (c) { return c.id !== ship.location; }).map(function (c) {
          var est = ui.call("estimate", { ship: id, from: ship.location, to: c.id });
          return "<li>" + ui.button(c.name + " (" + ui.money(est && est.credits) + ")", "send", { ship: id, to: c.id }) + "</li>";
        }).join("") + "</ul>";
      }
      var level = ui.priority(id);
      html += "<p>" + (ship.automated ? "" : ui.button("Assign route…", "shipAssign", { ship: id })) +
        ui.button("Rename…", "shipRename", { ship: id }) + ui.button("History", "shipHistory", { ship: id }) +
        ui.button(level === "high" ? "Priority: high (make normal)" : "Priority: " + level + " (make high)", "shipPriority",
          { ship: id, level: level === "high" ? "normal" : "high" }) + "</p>";
      return { title: ship.name, html: html };
    });
  };
  ui.actions.shipRename = function (data) { ui.openRename(data.ship); };
  ui.actions.shipHistory = function (data) { ui.openHistory(data.ship); };
  ui.actions.shipPriority = function (data) { ui.setPriority(data.ship, data.level); ui.redrawSheet(); };
  ui.actions.shipAssign = function (data) { ui.openAssign(data.ship); };

  /* ---- chart drawing: kept lines, the line being dragged, the chosen starting colony ---- */
  function line(ctx, a, b, color, width, dash) {
    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.setLineDash(dash || []);
    ctx.beginPath();
    ctx.moveTo(a[0], a[1]);
    ctx.lineTo(b[0], b[1]);
    ctx.stroke();
    ctx.setLineDash([]);
  }
  ui.drawLine = line;
  function decorate(ctx, view) {
    var nodes = view.layout.nodes;
    ui.lanes().forEach(function (lane) {
      var a = nodes[lane[0]], b = nodes[lane[1]];
      if (!a || !b) return;
      // Trimmed to the colonies' rims, with an arrow head half way showing the direction.
      var angle = Math.atan2(b[1] - a[1], b[0] - a[0]), c = Math.cos(angle), s = Math.sin(angle);
      line(ctx, [a[0] + c * 25, a[1] + s * 25], [b[0] - c * 25, b[1] - s * 25], "#9fe0ff", 2.5, [7, 5]);
      var mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2;
      ctx.fillStyle = "#9fe0ff";
      ctx.beginPath();
      ctx.moveTo(mx + c * 8, my + s * 8);
      ctx.lineTo(mx - c * 5 - s * 6, my - s * 5 + c * 6);
      ctx.lineTo(mx - c * 5 + s * 6, my - s * 5 - c * 6);
      ctx.closePath();
      ctx.fill();
    });
    if (chart.draft && nodes[chart.draft.from]) line(ctx, nodes[chart.draft.from], chart.draft.to, "#ffffff", 3, [4, 4]);
    Object.keys(view.layout.ships).forEach(function (id) {
      var level = ui.priority(id), at = view.layout.ships[id];
      if (level === "normal") return;
      ctx.fillStyle = "#ffffff";
      ctx.font = "bold 12px sans-serif";
      ctx.textAlign = "center";
      ctx.fillText(level === "high" ? "▲" : "▼", at[0], at[1] - 10);
    });
    (ui.selected || []).forEach(function (id) {
      var at = view.layout.ships[id];
      if (!at) return;
      ctx.strokeStyle = "#ffffff";
      ctx.lineWidth = 2;
      ctx.strokeRect(at[0] - 9, at[1] - 9, 18, 18);
    });
    if (chart.dropLane && nodes[chart.dropLane.from] && nodes[chart.dropLane.to]) {
      line(ctx, nodes[chart.dropLane.from], nodes[chart.dropLane.to], "#ffffff", 5);
    }
    var start = ui.routeStart && nodes[ui.routeStart];
    if (start) {
      ctx.strokeStyle = "#ffffff";
      ctx.lineWidth = 3;
      ctx.setLineDash([5, 4]);
      ctx.beginPath();
      ctx.arc(start[0], start[1], 31, 0, 2 * Math.PI);
      ctx.stroke();
      ctx.setLineDash([]);
    }
  }

  /* ---- the hover card (R4-TEPC-2): a colony at a glance, on mouse hover or keyboard focus ---- */
  var card = null, cardFor = null;
  ui.shipsServing = function (snap, id) {
    var assigned = ui.get("assigned", {});
    return snap.ships.map(function (s) {
      var how = s.location === id ? "docked here" : s.destination === id ? "on its way here" : s.origin === id ? "carrying from here"
        : (assigned[s.id] || []).indexOf(id) !== -1 ? "assigned to a route here"
        : (s.automated && (s.lastRoute || []).indexOf(id) !== -1) ? "runs a route here" : null;
      return how ? s.name + " (" + how + ")" : null;
    }).filter(Boolean);
  };
  function cardHtml(snap, id) {
    var c = ui.colony(id);
    if (!c) return "";
    var needs = c.needs.map(function (n) { return n.good + " " + n.pct + "%"; }).join(", ");
    var held = c.stockpile.map(function (s) {
      return s.good + " " + s.units + " held" + (s.price === null ? "" : " at " + s.price);
    }).join("; ");
    var serving = ui.shipsServing(snap, id);
    return "<h3>" + ui.esc(c.name) + "</h3><p>Makes " + ui.esc(c.produces) + " (output x" + c.output.toFixed(2) + ")</p>" +
      "<p>Needs: " + ui.esc(needs) + (c.demanding ? " · asking for a concession" : "") + "</p>" +
      "<p>Stockpile: " + ui.esc(held) + "</p>" +
      "<p>Ships: " + ui.esc(serving.length ? serving.join(", ") : "none serving it") + "</p>";
  }
  ui.showCard = function (id, x, y) {
    if (!card || !ui.snap) return;
    cardFor = id && ui.colony(id) ? { id: id, x: x, y: y } : null;
    if (cardFor) ui.lastColony = id;
    card.hidden = !cardFor;
    if (!cardFor) return;
    var html = cardHtml(ui.snap, id);
    if (card.innerHTML !== html) card.innerHTML = html;
    var w = card.offsetWidth, h = card.offsetHeight;
    card.style.left = Math.max(6, Math.min(x + 16, window.innerWidth - w - 6)) + "px";
    card.style.top = Math.max(6, y + 16 + h > window.innerHeight - 6 ? y - h - 12 : y + 16) + "px";
  };

  /* ---- the controls under the chart ---- */
  function drawColonyBar() {
    var bar = document.getElementById("te-colonies");
    if (!bar || !ui.snap) return;
    var ids = ui.snap.colonies.map(function (c) { return c.id; }).join();
    if (bar.getAttribute("data-ids") !== ids) {
      bar.setAttribute("data-ids", ids);
      bar.innerHTML = ui.snap.colonies.map(function (c) {
        return ui.button(c.label, "colony", { colony: c.id }, ' aria-label="' + ui.esc(c.name) + ': start or finish a route" aria-pressed="false"');
      }).join("");
    }
    Array.prototype.forEach.call(bar.children, function (b) {
      b.setAttribute("aria-pressed", String(b.getAttribute("data-colony") === ui.routeStart));
    });
  }
  ui.actions.colony = function (data, event) {
    if (chart.emit("colonyButton", data.colony, event)) return;
    ui.pickColony(data.colony);
  };
  ui.actions.zoom = function (data) {
    if (data.by === "0") chart.reset(); else chart.zoomBy(Number(data.by));
  };
  ui.actions.close = function () { ui.closeSheet(); };

  function mount() {
    var panel = document.getElementById("map-panel");
    var canvas = document.getElementById("map-canvas");
    if (!panel || !canvas || !chart) return;
    var controls = ui.el("div", "te-chart-controls", "te-chart-controls",
      '<div class="te-zoom" role="group" aria-label="Chart zoom">' +
      ui.button("−", "zoom", { by: "0.8" }, ' aria-label="Zoom out"') +
      ui.button("+", "zoom", { by: "1.25" }, ' aria-label="Zoom in"') +
      ui.button("Reset view", "zoom", { by: "0" }) + "</div>" +
      '<div id="te-colonies" class="te-colonies" role="group" aria-label="Colonies: pick two to set up a route"></div>');
    var hint = ui.el("p", "te-route-hint", "map-caption te-route-hint");
    hint.hidden = true;
    canvas.after(hint, controls);
    var live = ui.el("p", "te-live", "te-sr");
    live.setAttribute("role", "status");
    sheet = ui.el("div", "te-sheet", "section te-sheet",
      '<button type="button" class="secondary te-sheet-close" data-te-act="close" aria-label="Close">✕</button><div class="te-sheet-body"></div>');
    sheet.setAttribute("role", "dialog");
    sheet.hidden = true;
    card = ui.el("div", "te-card", "te-card");
    card.setAttribute("role", "tooltip");
    card.hidden = true;
    document.body.append(sheet, card, live);
    var colonies = controls.querySelector("#te-colonies");
    function focusCard(e) {
      var id = e.target.getAttribute && e.target.getAttribute("data-colony");
      if (id) ui.lastColony = id;
      if (!id || !e.target.matches(":focus-visible")) return;
      var box = e.target.getBoundingClientRect();
      e.target.setAttribute("aria-describedby", "te-card");
      ui.showCard(id, box.left, box.bottom - 10);
    }
    colonies.addEventListener("focusin", focusCard);
    colonies.addEventListener("focusout", function () { ui.showCard(null); });
    window.addEventListener("scroll", function () { ui.showCard(null); }, true);

    document.addEventListener("click", function (e) {
      var target = e.target.closest && e.target.closest("[data-te-act]");
      var action = target && ui.actions[target.getAttribute("data-te-act")];
      if (action) action(target.dataset, e, target);
    });
    document.addEventListener("submit", function (e) {
      var name = e.target.getAttribute && e.target.getAttribute("data-te-form");
      if (!name || !ui.forms[name]) return;
      e.preventDefault();
      ui.forms[name](e.target);
    });
    // Capture, so an Escape that closes something of ours does not also open the Desktop menu (pc-shell.js).
    document.addEventListener("keydown", function (e) {
      if (e.key !== "Escape") return;
      var closed = ui.escape.some(function (fn) { return fn(); });
      if (!closed && card && !card.hidden) { ui.showCard(null); closed = true; }
      if (!closed && ui.closeSheet()) closed = true;
      if (!closed && ui.routeStart) { ui.setStart(null); closed = true; }
      if (closed) { e.__pcMenuOpened = true; e.preventDefault(); }
    }, true);

    chart.decorators.push(decorate);
    chart.on.hover = function (hit, e) {
      ui.showCard(e && e.pointerType === "mouse" && !hit.ship ? hit.node : null, e && e.clientX, e && e.clientY);
    };
    chart.on.node = function (id) { ui.showCard(null); ui.pickColony(id); };
    chart.on.route = function (from, to) { ui.setStart(null); ui.openRoute([from, to]); };
    chart.on.empty = function () { if (ui.routeStart) ui.setStart(null); };
    // R4-TEMO-6: double-tap (or double-click) a colony to centre it; + and - zoom too. Classic only, at any width.
    if (window.NOYVJ_LAYOUT !== "pc") chart.on.doubleNode = function (id) {
      ui.setStart(null);
      ui.closeSheet();
      chart.centreOn([id], 2);
      ui.say("Centred on " + ui.colonyName(id));
    };
    ui.onSnapshot(function () {
      drawColonyBar();
      if (ui.sheetOpen()) drawSheet();
      if (cardFor) ui.showCard(cardFor.id, cardFor.x, cardFor.y);
    });
  }
  ui.escape = []; // extra "close me on Escape" functions, tried before the sheet

  mount();
  return ui;
})();
