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
})();
