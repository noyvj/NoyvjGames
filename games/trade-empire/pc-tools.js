/* Trade Empire, Desktop layout only (pc.html): the chart tools a mouse and keyboard add. Does nothing on the
   Classic page. */
(function () {
  "use strict";
  var ui = window.TradeUI, chart = window.TradeChart;
  if (window.NOYVJ_LAYOUT !== "pc" || !ui || !chart) return;

  function typing(target) {
    return target && (/^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName) || target.isContentEditable);
  }
  var keys = {}; // key letter -> function, for the single-key shortcuts below
  document.addEventListener("keydown", function (e) {
    if (e.ctrlKey || e.metaKey || e.altKey || typing(e.target)) return;
    var run = keys[e.key.toLowerCase()];
    if (run) { e.preventDefault(); run(); }
  });

  /* ---- R4-TEPC-3: the right-click menu on a ship (dot on the chart, its panel, or its Orders button) ---- */
  var menu = ui.el("div", "te-menu", "te-menu");
  menu.setAttribute("role", "menu");
  menu.hidden = true;
  document.body.appendChild(menu);
  var menuShip = null, menuOpener = null;
  function item(label, act, data, disabled) {
    return ui.button(label, act, data, ' role="menuitem"' + (disabled ? " disabled" : ""));
  }
  function placeMenu(x, y) {
    menu.style.left = Math.max(6, Math.min(x, window.innerWidth - menu.offsetWidth - 6)) + "px";
    menu.style.top = Math.max(6, Math.min(y, window.innerHeight - menu.offsetHeight - 6)) + "px";
  }
  function focusFirst() {
    var first = menu.querySelector("button:not([disabled])");
    if (first) first.focus({ preventScroll: true });
  }
  function fillMenu() {
    var ship = ui.ship(menuShip);
    var level = ui.priority(menuShip);
    menu.setAttribute("aria-label", "Orders for " + ship.name);
    menu.innerHTML = "<p class='te-menu-title'>" + ui.esc(ship.name) + "</p>" +
      item("Send to colony ▸", "menuSend", {}, !ship.canOrder) +
      item("Priority: " + level + " ▸", "menuPriority", {}) +
      item("Rename…", "menuRename", {}) +
      item("Show its history", "menuHistory", {});
  }
  ui.openShipMenu = function (id, x, y) {
    if (!ui.ship(id)) return false;
    menuShip = id;
    menuOpener = document.activeElement;
    menu.hidden = false;
    fillMenu();
    placeMenu(x, y);
    focusFirst();
    return true;
  };
  ui.closeShipMenu = function () {
    if (menu.hidden) return false;
    menu.hidden = true;
    if (menuOpener && document.contains(menuOpener) && menuOpener.focus) menuOpener.focus({ preventScroll: true });
    return true;
  };
  ui.escape.push(ui.closeShipMenu);
  function subMenu(html) {
    menu.innerHTML = html + item("◂ Back", "menuBack", {});
    var box = menu.getBoundingClientRect();
    placeMenu(box.left, box.top);
    focusFirst();
  }
  ui.actions.menuBack = function () { fillMenu(); focusFirst(); };
  ui.actions.menuSend = function () {
    var ship = ui.ship(menuShip);
    subMenu(ui.snap.colonies.filter(function (c) { return c.id !== ship.location; }).map(function (c) {
      var est = ui.call("estimate", { ship: ship.id, from: ship.location, to: c.id });
      return item(c.name + " (" + ui.money(est && est.credits) + ")", "menuSendTo", { to: c.id });
    }).join(""));
  };
  ui.actions.menuSendTo = function (data) {
    ui.closeShipMenu();
    ui.actions.send({ ship: menuShip, to: data.to });
  };
  ui.actions.menuPriority = function () {
    subMenu(["high", "normal", "low"].map(function (level) {
      return item((ui.priority(menuShip) === level ? "✓ " : "") + level + " priority", "menuSetPriority", { level: level });
    }).join(""));
  };
  ui.actions.menuSetPriority = function (data) { ui.closeShipMenu(); ui.setPriority(menuShip, data.level); };
  ui.actions.menuRename = function () { ui.closeShipMenu(); ui.openRename(menuShip); };
  ui.actions.menuHistory = function () { ui.closeShipMenu(); ui.openHistory(menuShip); };
  menu.addEventListener("keydown", function (e) {
    if (e.key !== "ArrowDown" && e.key !== "ArrowUp") return;
    var items = Array.prototype.slice.call(menu.querySelectorAll("button:not([disabled])"));
    var at = items.indexOf(document.activeElement);
    e.preventDefault();
    items[(at + (e.key === "ArrowDown" ? 1 : items.length - 1)) % items.length].focus();
  });
  document.addEventListener("pointerdown", function (e) {
    if (!menu.hidden && !menu.contains(e.target)) menu.hidden = true;
  }, true);
  document.addEventListener("contextmenu", function (e) {
    var canvas = document.getElementById("map-canvas");
    var id = null;
    if (e.target === canvas) {
      id = chart.hit(e.clientX, e.clientY).ship;
    } else if (!typing(e.target)) {
      var holder = e.target.closest && e.target.closest("[id^='ship-'][id$='-panel'], [data-ship-menu]");
      if (holder) id = holder.getAttribute("data-ship-menu") || holder.id.split("-")[1];
    }
    if (!id) return;
    var x = e.clientX, y = e.clientY;
    if (!x && !y) { var box = e.target.getBoundingClientRect(); x = box.left; y = box.bottom; }
    if (ui.openShipMenu(id, x, y)) e.preventDefault();
  });
  ["1", "2", "3", "4", "5", "6"].forEach(function (id) {
    var header = document.querySelector("#ship-" + id + "-panel .ship-header");
    if (!header) return;
    var orders = ui.el("button", null, "secondary te-btn te-orders-button");
    orders.type = "button";
    orders.textContent = "Orders ▾";
    orders.setAttribute("data-te-act", "openMenu");
    orders.setAttribute("data-ship", id);
    orders.setAttribute("aria-haspopup", "menu");
    orders.setAttribute("aria-label", "Orders for ship " + id);
    header.appendChild(orders);
  });
  ui.actions.openMenu = function (data, event, target) {
    var box = target.getBoundingClientRect();
    ui.openShipMenu(data.ship, box.left, box.bottom + 2);
  };
  ui.onSnapshot(function (snap) {
    snap.ships.forEach(function (ship) {
      var orders = document.querySelector("#ship-" + ship.id + "-panel .te-orders-button");
      if (orders) orders.setAttribute("aria-label", "Orders for " + ship.name);
    });
  });
  chart.on.ship = function (id) {
    var at = chart.toClient(chart.view.layout.ships[id]);
    ui.openShipMenu(id, at[0], at[1]);
  };

  /* ---- R4-TEPC-1: the chart over the whole window ---- */
  var panel = document.getElementById("map-panel");
  var zoomGroup = panel && panel.querySelector(".te-zoom");
  if (!zoomGroup) return;
  var tools = ui.el("div", "te-tools", "te-tools");
  tools.setAttribute("role", "group");
  tools.setAttribute("aria-label", "Chart tools");
  zoomGroup.after(tools);
  function toolButton(id, label, act, pressed) {
    var holder = ui.el("span");
    holder.innerHTML = ui.button(label, act, {}, pressed === undefined ? "" : ' aria-pressed="' + pressed + '"');
    var button = holder.firstChild;
    button.id = id;
    tools.appendChild(button);
    return button;
  }

  var full = toolButton("te-full-button", "Full window (F)", "full", false);
  function setFull(on) {
    panel.classList.toggle("te-full", on);
    full.setAttribute("aria-pressed", String(on));
    chart.reset();
  }
  ui.actions.full = function () { setFull(!panel.classList.contains("te-full")); };
  keys.f = ui.actions.full;
  ui.escape.push(function () {
    if (!panel.classList.contains("te-full") || ui.sheetOpen() || ui.routeStart) return false;
    setFull(false);
    return true;
  });

  /* ---- R4-TEPC-4: the fleet list; drag a ship onto a route (or a colony) to assign it, with a profit preview ---- */
  var mapPanel = document.getElementById("map-panel");
  var roster = ui.el("div", "te-roster", "te-roster");
  roster.setAttribute("role", "group");
  roster.setAttribute("aria-label", "Fleet list: drag a ship onto a route, or press it to pick a route");
  var mapCanvas = document.getElementById("map-canvas");
  if (mapPanel && mapCanvas) mapCanvas.before(roster);
  var ghost = ui.el("div", "te-ghost", "te-ghost");
  ghost.hidden = true;
  document.body.appendChild(ghost);
  var chipDrag = null, rosterHtml = "";
  ui.selected = [];
  function chipLabel(ship) {
    return ship.name + (ship.captain ? " · " + ship.captain : "") + (ui.priority(ship.id) === "high" ? " ▲" : "");
  }
  function drawRoster() {
    if (!ui.snap || chipDrag) return;
    var html = ui.snap.ships.map(function (s) {
      var title = s.automated ? "automated" : ui.routeText(ui.assigned(s.id));
      return "<span class='te-chip-wrap' data-ship-menu='" + s.id + "'>" + ui.button(chipLabel(s), "chip", { ship: s.id },
        ' title="' + ui.esc(title) + '" aria-pressed="' + (ui.selected.indexOf(s.id) !== -1) + '"') + "</span>";
    }).join("");
    html = "<span class='te-roster-title'>Fleet list</span>" + html;
    if (html === rosterHtml) return;
    var key = roster.contains(document.activeElement) && document.activeElement.getAttribute("data-key");
    rosterHtml = html;
    roster.innerHTML = html;
    if (key) {
      var again = Array.prototype.filter.call(roster.querySelectorAll("[data-key]"), function (n) { return n.getAttribute("data-key") === key; })[0];
      if (again) again.focus({ preventScroll: true });
    }
  }
  ui.drawRoster = drawRoster;
  ui.onSnapshot(drawRoster);
  ui.actions.chip = function (data, event) {
    if (ui.chipClick && ui.chipClick(data.ship, event)) return;
    ui.openAssign(data.ship);
  };
  /* The keyboard way to assign: pick a start and a destination from two lists. */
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

  function dropTarget(shipId, x, y) {
    if (document.elementFromPoint(x, y) !== mapCanvas) return null;
    var ship = ui.ship(shipId);
    var hit = chart.hit(x, y);
    if (hit.node) {
      var from = ship.location || ship.destination;
      return from && from !== hit.node ? { from: from, to: hit.node } : null;
    }
    return chart.hitLane(x, y, ui.snap.lanes.concat(ui.lanes().map(function (l) { return { from: l[0], to: l[1] }; })));
  }
  roster.addEventListener("pointerdown", function (e) {
    var button = e.target.closest("[data-te-act='chip']");
    if (!button || e.button !== 0) return;
    chipDrag = { ship: button.getAttribute("data-ship"), x: e.clientX, y: e.clientY, moved: false, target: null, key: "" };
  });
  document.addEventListener("pointermove", function (e) {
    if (!chipDrag) return;
    if (!chipDrag.moved && Math.hypot(e.clientX - chipDrag.x, e.clientY - chipDrag.y) < 6) return;
    chipDrag.moved = true;
    e.preventDefault();
    var ship = ui.ship(chipDrag.ship);
    var target = dropTarget(chipDrag.ship, e.clientX, e.clientY);
    var key = target ? target.from + ">" + target.to : "";
    if (key !== chipDrag.key || ghost.hidden) {
      chipDrag.key = key;
      chipDrag.target = target;
      var est = target && ui.call("estimate", { ship: ship.id, from: target.from, to: target.to });
      ghost.textContent = target ? ship.name + ": " + ui.colonyName(target.from) + " → " + ui.colonyName(target.to) + ", " +
        ui.money(est && est.credits) + " a trip" : ship.name + ": drop on a route or a colony";
      chart.dropLane = target;
      chart.redraw();
    }
    ghost.hidden = false;
    ghost.style.left = Math.min(e.clientX + 14, window.innerWidth - ghost.offsetWidth - 6) + "px";
    ghost.style.top = (e.clientY + 14) + "px";
  });
  function endChipDrag(e, cancelled) {
    if (!chipDrag) return;
    var done = chipDrag;
    chipDrag = null;
    ghost.hidden = true;
    chart.dropLane = null;
    chart.redraw();
    if (!done.moved) return;
    // Swallow the click a drag ends with; nothing is assigned until a button on the sheet is pressed.
    var swallow = function (ev) { ev.stopPropagation(); ev.preventDefault(); };
    document.addEventListener("click", swallow, true);
    window.setTimeout(function () { document.removeEventListener("click", swallow, true); }, 0);
    if (!cancelled && done.target) ui.openRoute([done.target.from, done.target.to], done.ship);
    drawRoster();
  }
  document.addEventListener("pointerup", function (e) { endChipDrag(e, false); });
  document.addEventListener("pointercancel", function (e) { endChipDrag(e, true); });
  ui.escape.push(function () {
    if (!chipDrag || !chipDrag.moved) return false;
    endChipDrag(null, true);
    return true;
  });

  /* ---- R4-TEPC-5: box-select ships (Shift+drag, or the Select ships button) and give them one order ---- */
  var selection = ui.el("div", "te-selection", "te-selection");
  selection.hidden = true;
  if (mapCanvas) mapCanvas.after(selection);
  var selectionHtml = "";
  function drawSelection() {
    if (!ui.snap) return;
    ui.selected = ui.selected.filter(function (id) { return ui.ship(id); });
    selection.hidden = !ui.selected.length;
    if (selection.hidden) { selectionHtml = ""; return; }
    var ships = ui.selected.map(ui.ship);
    var free = ships.filter(function (s) { return s.canOrder; }).length;
    var options = ui.snap.colonies.map(function (c) { return "<option value='" + c.id + "'>" + ui.esc(c.name) + "</option>"; }).join("");
    var html = "<span class='te-selected-names'>" + ships.length + " selected: " + ui.esc(ships.map(function (s) { return s.name; }).join(", ")) +
      " (" + free + " can leave)</span><form class='te-form' data-te-form='group-send'><label>Send all to <select name='to' data-key='group-to'>" + options +
      "</select></label><button type='submit' class='secondary te-btn' data-key='group-go'" + (free ? "" : " disabled") + ">Send</button></form>" +
      ui.button("Priority: high", "groupPriority", { level: "high" }) + ui.button("Priority: normal", "groupPriority", { level: "normal" }) +
      ui.button("Clear selection", "groupClear", {}) + "<form class='te-form' data-te-form='group-save'><label>Group <select name='n' data-key='group-n'>" +
      "123456789".split("").map(function (n) { return "<option>" + n + "</option>"; }).join("") +
      "</select></label><button type='submit' class='secondary te-btn' data-key='group-save'>Save group (Ctrl+number)</button></form>";
    if (html === selectionHtml || (selection.contains(document.activeElement) && document.activeElement.tagName === "SELECT")) return;
    selectionHtml = html;
    var chosen = selection.querySelector("select") && selection.querySelector("select").value;
    selection.innerHTML = html;
    if (chosen) selection.querySelector("select").value = chosen;
  }
  ui.select = function (ids) {
    ui.selected = ids.slice();
    ui.say(ids.length ? ids.length + " ships selected" : "Selection cleared");
    drawSelection();
    drawRoster();
    chart.redraw();
  };
  function toggle(id) {
    var at = ui.selected.indexOf(id);
    ui.select(at === -1 ? ui.selected.concat(id) : ui.selected.filter(function (s) { return s !== id; }));
  }
  chart.on.box = function (ids) { ui.select(ids); };
  ui.chipClick = function (id, event) {
    if (!(event && (event.shiftKey || event.ctrlKey || event.metaKey)) && !chart.selectMode) return false;
    toggle(id);
    return true;
  };
  var openShipFromChart = chart.on.ship;
  chart.on.ship = function (id, e) {
    if (e && (e.shiftKey || chart.selectMode)) toggle(id); else openShipFromChart(id, e);
  };
  var selectButton = toolButton("te-select-button", "Select ships", "selectMode", false);
  ui.actions.selectMode = function () {
    chart.selectMode = !chart.selectMode;
    selectButton.setAttribute("aria-pressed", String(chart.selectMode));
    ui.say(chart.selectMode ? "Select mode: drag a box, or press ships in the fleet list" : "Select mode off");
  };
  ui.forms["group-send"] = function (form) {
    var to = form.elements.to.value;
    var sent = ui.call("send_many", { ships: ui.selected, to: to }) || [];
    ui.refresh();
    ui.say(sent.length + " ships sent to " + ui.colonyName(to));
  };
  ui.actions.groupPriority = function (data) { ui.selected.forEach(function (id) { ui.setPriority(id, data.level); }); };
  ui.actions.groupClear = function () { ui.select([]); };
  ui.escape.push(function () {
    if (!ui.selected.length || ui.sheetOpen()) return false;
    ui.select([]);
    return true;
  });
  ui.onSnapshot(drawSelection);

  /* ---- R4-TEPC-9: Alt-click a colony for the market and trade posts; Shift-click adds it to the route being drawn. ---- */
  function openTradePost(id) {
    var panel = document.getElementById("pc-market-panel");
    var colony = ui.colony(id);
    if (!panel || !colony) return;
    panel.hidden = false;
    var good = ui.snap.market.filter(function (m) { return m.good === colony.produces; })[0];
    var row = good && document.getElementById("market-" + good.key + "-display");
    var mark = panel.querySelector(".te-here");
    if (mark) mark.classList.remove("te-here");
    if (row) {
      var holder = row.closest(".market-row");
      holder.classList.add("te-here");
      holder.scrollIntoView({ block: "center" });
    }
    var post = document.getElementById("trade-post-button");
    if (post && !post.hidden) post.focus({ preventScroll: true });
    ui.say("Market and trade posts: " + colony.name + " makes " + colony.produces);
  }
  function addStop(id) {
    var stops = ui.stops && ui.stops.length ? ui.stops.slice() : (ui.routeStart ? [ui.routeStart] : []);
    if (stops[stops.length - 1] === id) return;
    stops.push(id);
    ui.setStart(stops.length === 1 ? id : null);
    ui.stops = stops;
    if (stops.length > 1) ui.openRoute(stops.slice());
    ui.say("Route: " + stops.map(ui.colonyName).join(", then "));
  }
  function modified(id, event) {
    if (!event) return false;
    if (event.altKey) { ui.showCard(null); openTradePost(id); return true; }
    if (event.shiftKey) { ui.showCard(null); addStop(id); return true; }
    return false;
  }
  var plainNode = chart.on.node;
  chart.on.node = function (id, event) { if (!modified(id, event)) plainNode(id, event); };
  chart.on.colonyButton = modified;

  /* ---- R4-TEPC-6: control groups. Ctrl+1..9 saves the selected ships (or the colony last pressed); 1..9 goes back. ---- */
  var groupBar = ui.el("div", "te-groups", "te-tools");
  groupBar.setAttribute("role", "group");
  groupBar.setAttribute("aria-label", "Control groups");
  tools.after(groupBar);
  function groups() { return ui.get("groups", {}); }
  function groupText(group) {
    if (group.colony) return ui.colonyName(group.colony);
    return (group.ships || []).map(function (id) { var s = ui.ship(id); return s ? s.name : "Ship " + id; }).join(", ");
  }
  function drawGroups() {
    if (!ui.snap) return;
    var all = groups();
    var html = Object.keys(all).sort().map(function (n) {
      return ui.button(n, "group", { n: n }, ' title="' + ui.esc(groupText(all[n])) + '" aria-label="Group ' + n + ": " + ui.esc(groupText(all[n])) + '"');
    }).join("");
    html = (html ? "<span class='te-roster-title'>Groups</span>" : "") + html;
    if (groupBar.innerHTML !== html) groupBar.innerHTML = html;
    groupBar.hidden = !html;
  }
  function saveGroup(n) {
    var all = groups();
    if (ui.selected.length) all[n] = { ships: ui.selected.slice() };
    else if (ui.lastColony && ui.colony(ui.lastColony)) all[n] = { colony: ui.lastColony };
    else { ui.say("Select ships or press a colony first"); return; }
    ui.set("groups", all);
    ui.say("Group " + n + " saved: " + groupText(all[n]));
    drawGroups();
  }
  function recallGroup(n) {
    var group = groups()[n];
    if (!group) { ui.say("Group " + n + " is empty"); return; }
    if (group.colony) {
      if (!ui.colony(group.colony)) return;
      ui.select([]);
      chart.centreOn([group.colony]);
      ui.lastColony = group.colony;
      window.setTimeout(function () {
        var at = chart.view.layout.nodes[group.colony];
        if (at) { var client = chart.toClient(at); ui.showCard(group.colony, client[0], client[1]); }
      }, 60);
    } else {
      ui.select((group.ships || []).filter(function (id) { return ui.ship(id); }));
      chart.centreOn(ui.selected);
    }
    ui.say("Group " + n + ": " + groupText(group));
  }
  ui.actions.group = function (data) { recallGroup(data.n); };
  ui.forms["group-save"] = function (form) { saveGroup(form.elements.n.value); };
  document.addEventListener("keydown", function (e) {
    var digit = /^(Digit|Numpad)([1-9])$/.exec(e.code || "");
    if (!digit || e.altKey || typing(e.target)) return;
    if (e.ctrlKey || e.metaKey) saveGroup(digit[2]); else if (!e.shiftKey) recallGroup(digit[2]); else return;
    e.preventDefault();
  });
  ui.onSnapshot(drawGroups);

  /* ---- R4-TEPC-7: P shades the routes by what a trip on each is worth, with a different line pattern per third. ---- */
  var BANDS = [
    { name: "best", color: "#8ee6a8", width: 7, dash: [] },
    { name: "middling", color: "#ffd166", width: 5, dash: [12, 6] },
    { name: "weak", color: "#ff8f8f", width: 3, dash: [3, 5] }
  ];
  var overlayOn = false;
  var overlayButton = toolButton("te-overlay-button", "Profit overlay (P)", "overlay", false);
  var legend = ui.el("p", "te-overlay-legend", "map-caption");
  legend.hidden = true;
  legend.textContent = "Profit overlay, credits for one trip: thick solid line = best third, dashed = middle, thin dotted = weakest.";
  if (mapCanvas) mapCanvas.after(legend);
  function ranked() {
    var routes = ui.snap.lanes.slice();
    ui.lanes().forEach(function (lane) {
      if (routes.some(function (r) { return r.from === lane[0] && r.to === lane[1]; })) return;
      var est = ui.call("estimate", { from: lane[0], to: lane[1] });
      if (est) routes.push({ from: lane[0], to: lane[1], value: est.credits });
    });
    routes = routes.filter(function (r) { return r.value !== null; }).sort(function (a, b) { return b.value - a.value; });
    return routes.map(function (r, i) { return { from: r.from, to: r.to, value: r.value, band: BANDS[Math.min(2, Math.floor(i * 3 / routes.length))] }; });
  }
  ui.overlayRoutes = [];
  ui.actions.overlay = function () {
    overlayOn = !overlayOn;
    overlayButton.setAttribute("aria-pressed", String(overlayOn));
    legend.hidden = !overlayOn;
    ui.overlayRoutes = overlayOn && ui.snap ? ranked() : [];
    ui.say(overlayOn ? (ui.overlayRoutes.length ? "Profit overlay on. Best route: " + ui.colonyName(ui.overlayRoutes[0].from) + " to " +
      ui.colonyName(ui.overlayRoutes[0].to) + ", " + ui.overlayRoutes[0].value + " credits a trip" : "Prices are hidden in Blackout") : "Profit overlay off");
    chart.redraw();
  };
  keys.p = ui.actions.overlay;
  ui.onSnapshot(function () { if (overlayOn) ui.overlayRoutes = ranked(); });
  /* ---- R4-TEPC-8: on a wide screen a ribbon along the bottom scrolls what each route has earned. ---- */
  var ribbon = null, track = null, pauseButton = null, ribbonText = "", ribbonPaused = false, ribbonHeld = false;
  function buildRibbon() {
    var stage = document.getElementById("pc-stage"); // made by pc-shell.js after this file has run
    if (ribbon || !stage) return;
    ribbon = ui.el("div", "te-ribbon", "te-ribbon");
    ribbon.setAttribute("role", "region");
    ribbon.setAttribute("aria-label", "Route ledger: credits earned per route since you opened the game");
    ribbon.innerHTML = ui.button("Pause", "ribbon", {}, ' aria-pressed="false"') + "<div id='te-ribbon-track' tabindex='0'></div>";
    stage.appendChild(ribbon);
    track = ribbon.querySelector("#te-ribbon-track");
    pauseButton = ribbon.querySelector("button");
    ribbon.addEventListener("pointerenter", function () { ribbonHeld = true; });
    ribbon.addEventListener("pointerleave", function () { ribbonHeld = false; });
    window.setInterval(function () {
      var still = document.documentElement.classList.contains("reduce-motion") ||
        window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      var copy = track.firstElementChild;
      if (still || ribbonPaused || ribbonHeld || track.contains(document.activeElement) || !copy) return;
      if (copy.offsetWidth <= track.clientWidth) return;
      track.scrollLeft = track.scrollLeft >= copy.offsetWidth ? track.scrollLeft - copy.offsetWidth + 1 : track.scrollLeft + 1;
    }, 40);
  }
  ui.actions.ribbon = function () {
    ribbonPaused = !ribbonPaused;
    pauseButton.setAttribute("aria-pressed", String(ribbonPaused));
    pauseButton.textContent = ribbonPaused ? "Scroll" : "Pause";
  };
  ui.onSnapshot(function (snap) {
    buildRibbon();
    if (!ribbon) return;
    var items = snap.totals.slice().sort(function (a, b) { return b.total - a.total; }).map(function (row) {
      return "<span class='te-ribbon-item'>" + ui.esc(ui.colonyName(row.from)) + " → " + ui.esc(ui.colonyName(row.to)) + ": last " + row.last +
        ", total " + row.total + " (" + row.trips + (row.trips === 1 ? " trip" : " trips") + ")</span>";
    }).join("");
    var text = items || "<span class='te-ribbon-item'>Route ledger: earnings appear here after the first delivery.</span>";
    if (text === ribbonText) return;
    ribbonText = text;
    var left = track.scrollLeft;
    track.innerHTML = "<div>" + text + "</div>";
    if (track.firstElementChild.offsetWidth > track.clientWidth) track.innerHTML += "<div aria-hidden='true'>" + text + "</div>";
    track.scrollLeft = left;
  });

  chart.decorators.push(function (ctx, view) {
    ui.overlayRoutes.forEach(function (route) {
      var a = view.layout.nodes[route.from], b = view.layout.nodes[route.to];
      if (!a || !b) return;
      var angle = Math.atan2(b[1] - a[1], b[0] - a[0]), c = Math.cos(angle), s = Math.sin(angle);
      ui.drawLine(ctx, [a[0] + c * 24, a[1] + s * 24], [b[0] - c * 24, b[1] - s * 24], route.band.color, route.band.width, route.band.dash);
      var x = (a[0] + b[0]) / 2, y = (a[1] + b[1]) / 2, text = String(route.value);
      ctx.font = "bold 12px sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      var width = ctx.measureText(text).width + 8;
      ctx.fillStyle = "#0b0d18";
      ctx.fillRect(x - width / 2, y - 8, width, 16);
      ctx.fillStyle = route.band.color;
      ctx.fillText(text, x, y);
    });
  });

})();
