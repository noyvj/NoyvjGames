/* Trade Empire on a phone (the Classic page, up to 640px wide): the tools a thumb uses. index.html fetches this file only
   at that width (now, or when a wider window is narrowed). Everything it adds is hidden on wider screens by phone.css. */
(function () {
  "use strict";
  var ui = window.TradeUI, chart = window.TradeChart;
  if (window.NOYVJ_LAYOUT === "pc" || !ui || !chart) return;
  var phone = window.matchMedia("(max-width: 640px)");

  /* ---- R4-TEMO-2: a strip of ships inside the docked panel at the bottom of the screen ---- */
  var dock = document.getElementById("mobile-needs-strip");
  if (!dock) return;
  var strip = ui.el("div", "te-ship-strip", "te-phone-only");
  strip.setAttribute("role", "group");
  strip.setAttribute("aria-label", "Ships: tap one for its orders");
  dock.insertBefore(strip, dock.firstChild);
  var stripHtml = "";
  ui.onSnapshot(function (snap) {
    var html = snap.ships.map(function (s) {
      var mark = ui.priority(s.id) === "high" ? " ▲" : "";
      var state = s.expedition ? "away" : s.automated ? "auto" : !s.location ? "flying" : s.loaded ? "loaded" : "idle";
      return "<span class='te-strip-item' data-ship-menu='" + s.id + "'>" + ui.button(s.name + mark + " · " + state, "openShip", { ship: s.id },
        ' aria-label="Orders for ' + ui.esc(s.name) + ", " + ui.esc(ui.shipState(s)) + '"') + "</span>";
    }).join("");
    if (html === stripHtml) return;
    var key = strip.contains(document.activeElement) && document.activeElement.getAttribute("data-key");
    var left = strip.scrollLeft;
    stripHtml = html;
    strip.innerHTML = html;
    strip.scrollLeft = left;
    if (key) {
      var again = Array.prototype.filter.call(strip.querySelectorAll("[data-key]"), function (n) { return n.getAttribute("data-key") === key; })[0];
      if (again) again.focus({ preventScroll: true });
    }
  });
  /* ---- R4-TEMO-4: one button sends every idle ship back along its route, then says what happened ---- */
  var sendAllButton = ui.el("div", "te-send-all-row", "te-phone-only");
  sendAllButton.innerHTML = ui.button("Send all idle ships", "sendAll", {});
  var dockRow = ui.el("div", "te-dock-row", "te-phone-only");
  strip.before(dockRow);
  dockRow.appendChild(sendAllButton);
  dockRow.appendChild(strip);
  ui.actions.sendAll = function () {
    var out = ui.call("send_all", { assigned: ui.get("assigned", {}), priority: ui.get("priority", {}) });
    if (!out) return;
    ui.refresh();
    ui.openSheet(function () {
      var sent = out.sent.map(function (o) {
        return "<li>" + ui.esc(o.name) + ": " + ui.esc(ui.colonyName(o.from)) + " → " + ui.esc(ui.colonyName(o.to)) + ", " +
          o.qty + " " + ui.esc(o.good) + ", " + ui.money(o.credits) + ", " + o.ticks + " ticks</li>";
      }).join("");
      var skipped = out.skipped.map(function (o) {
        return "<li>" + ui.esc(o.name) + " (at " + ui.esc(ui.colonyName(o.at)) + ") " + ui.esc(o.reason) + ". " +
          ui.button("Choose for " + o.name, "openShip", { ship: o.ship }) + "</li>";
      }).join("");
      var html = (sent ? "<h3>Sent (" + out.sent.length + ")</h3><ul class='te-list'>" + sent + "</ul>" : "") +
        (skipped ? "<h3>Not sent (" + out.skipped.length + ")</h3><ul class='te-list'>" + skipped + "</ul>" : "");
      return { title: "Send all idle ships", html: html || "<p>No ship is idle: they are all flying, automated or away.</p>" };
    });
  };

  /* ---- R4-TEMO-5: a card at the top of the page with the three figures to check first ---- */
  var toolbar = document.querySelector(".game-toolbar");
  var card = ui.el("div", "te-empire-card", "te-phone-only section");
  card.setAttribute("role", "group");
  card.setAttribute("aria-label", "Your empire at a glance");
  card.innerHTML = "<dl><div><dt>Profit per minute</dt><dd id='te-card-rate'>0</dd></div>" +
    "<div><dt>Automation slots used</dt><dd id='te-card-slots'>0 of 0</dd></div>" +
    "<div class='te-card-wide'><dt>Next colony need</dt><dd id='te-card-need'>…</dd></div></dl>";
  // Above the toolbar, not below it: on a narrow phone the toolbar alone fills most of a screen, and the shared "next up" chip and goals box arrive under
  // it a moment later, which pushed the card off the first screen.
  if (toolbar) toolbar.before(card);
  function figure(id, text) {
    var node = card.querySelector(id);
    if (node && node.textContent !== text) node.textContent = text;
  }
  ui.onSnapshot(function (snap) {
    figure("#te-card-rate", snap.perMinute + " credits");
    figure("#te-card-slots", snap.slotsUsed + " of " + snap.slotsMax);
    figure("#te-card-need", snap.nextNeed ? snap.nextNeed.colony + " needs " + snap.nextNeed.good + " (" + snap.nextNeed.pct + "% met)" :
      "Every need is met");
  });

  /* ---- R4-TEMO-7: half-asleep mode: one big card for the idle ship whose next run is worth most ---- */
  var sleep = ui.el("div", "te-sleep", "te-sleep");
  sleep.setAttribute("role", "dialog");
  sleep.setAttribute("aria-modal", "true");
  sleep.setAttribute("aria-label", "Half-asleep mode");
  sleep.hidden = true;
  sleep.innerHTML = "<div class='te-sleep-card'><p id='te-sleep-ship' class='te-sleep-ship'></p><p id='te-sleep-run' class='te-sleep-run'></p>" +
    "<p id='te-sleep-worth' class='te-sleep-worth'></p>" + ui.button("Send", "sleepSend", {}) + "</div>" + ui.button("Wake up", "sleepClose", {});
  document.body.appendChild(sleep);
  var sleepSend = sleep.querySelector("[data-te-act='sleepSend']");
  var sleepShown = "", sleepOpener = null;
  card.insertAdjacentHTML("beforeend", "<p>" + ui.button("😴 Half-asleep mode", "sleepOpen", {}) + "</p>");
  function drawSleep(snap) {
    if (sleep.hidden) return;
    var idle = snap.idle;
    var key = idle ? idle.ship + ">" + idle.to : "";
    sleep.querySelector("#te-sleep-ship").textContent = idle ? idle.name : "Every ship is busy";
    sleep.querySelector("#te-sleep-run").textContent = idle ? ui.colonyName(idle.from) + " → " + ui.colonyName(idle.to) : "Nothing to do. Sleep on.";
    sleep.querySelector("#te-sleep-worth").textContent = idle ? idle.qty + " " + idle.good + " · " + ui.money(idle.credits) + " · " + idle.ticks + " ticks" : "";
    sleepSend.hidden = !idle;
    if (idle) sleepSend.textContent = "Send " + idle.name;
    if (key !== sleepShown) {
      // A new ship has just appeared under the thumb: ignore a second sleepy tap for a moment.
      if (sleepShown) {
        sleepSend.disabled = true;
        window.setTimeout(function () { sleepSend.disabled = false; }, 700);
      }
      sleepShown = key;
    }
  }
  ui.onSnapshot(drawSleep);
  function closeSleep() {
    if (sleep.hidden) return false;
    sleep.hidden = true;
    document.documentElement.classList.remove("te-sleeping");
    if (sleepOpener && sleepOpener.focus) sleepOpener.focus({ preventScroll: true });
    return true;
  }
  ui.escape.push(closeSleep);
  sleep.addEventListener("keydown", function (e) { // Tab stays on the two buttons while the screen is covered
    if (e.key !== "Tab") return;
    var buttons = Array.prototype.filter.call(sleep.querySelectorAll("button"), function (b) { return !b.hidden && !b.disabled; });
    var at = buttons.indexOf(document.activeElement);
    e.preventDefault();
    if (buttons.length) buttons[(at + (e.shiftKey ? buttons.length - 1 : 1)) % buttons.length].focus();
  });
  ui.actions.sleepOpen = function (data, event, target) {
    sleepOpener = target;
    sleepShown = "";
    sleep.hidden = false;
    document.documentElement.classList.add("te-sleeping");
    ui.closeSheet();
    ui.refresh();
    if (ui.snap) drawSleep(ui.snap);
    (sleepSend.hidden ? sleep.querySelector("[data-te-act='sleepClose']") : sleepSend).focus({ preventScroll: true });
  };
  ui.actions.sleepClose = closeSleep;
  ui.actions.sleepSend = function () {
    var idle = ui.snap && ui.snap.idle;
    if (idle && idle.ship + ">" + idle.to === sleepShown) ui.actions.send({ ship: idle.ship, to: idle.to });
  };
  if (phone.addEventListener) phone.addEventListener("change", function () { if (!phone.matches) closeSleep(); });

  /* ---- R4-TEMO-8: battery saver: no ship animation, positions repainted every few seconds ---- */
  var SAVER_KEY = "te-battery";
  var settingsPanel = document.getElementById("settings-panel");
  var saverRow = ui.el("div", "te-battery-row", "te-phone-only settings-row");
  saverRow.innerHTML = "<span class='settings-row-label'>Battery saver</span>" +
    ui.button("Battery saver: Off", "battery", {}, ' aria-pressed="false" aria-describedby="te-battery-note"') +
    "<p id='te-battery-note' class='settings-note'>Stops ship animation and repaints the chart every few seconds. The game itself runs as usual.</p>";
  var resetButton = document.getElementById("settings-reset-button");
  if (settingsPanel) settingsPanel.insertBefore(saverRow, resetButton ? resetButton.closest(".settings-row") : null);
  function saverWanted() {
    try { return window.localStorage.getItem(SAVER_KEY) === "1"; } catch (e) { return false; }
  }
  var saver = saverWanted();
  function applySaver() {
    var on = saver && phone.matches;
    document.documentElement.classList.toggle("battery-saver", on);
    var button = saverRow.querySelector("button");
    button.textContent = "Battery saver: " + (saver ? "On" : "Off");
    button.setAttribute("aria-pressed", String(saver));
    chart.redraw();
  }
  function setSaver(value) {
    saver = value;
    try { window.localStorage.setItem(SAVER_KEY, value ? "1" : "0"); } catch (e) { /* this visit only */ }
    applySaver();
  }
  ui.actions.battery = function () { setSaver(!saver); ui.say("Battery saver " + (saver ? "on" : "off")); };
  if (resetButton) resetButton.addEventListener("click", function () { setSaver(false); });
  if (phone.addEventListener) phone.addEventListener("change", applySaver);
  if (saver) applySaver();

  /* ---- R4-TEMO-9: each colony is one card; swipe left for its needs, right for its stockpile. A swipe only changes
     the view (nothing is bought), and the three buttons on the card do the same. ---- */
  var VIEWS = ["stock", "card", "needs"]; // left to right: swiping left moves to the view on the right
  var cards = [];
  Array.prototype.forEach.call(document.querySelectorAll("#colonies-panel .colony-row"), function (row) {
    var name = row.querySelector(".colony-name");
    if (!name) return;
    var id = name.id.replace(/^colony-/, "").replace(/-name$/, "");
    var tabs = ui.el("div", "te-tabs-" + id, "te-phone-only te-tabs");
    tabs.setAttribute("role", "group");
    tabs.setAttribute("aria-label", "What this card shows");
    tabs.innerHTML = [["stock", "Stockpile"], ["card", "Card"], ["needs", "Needs"]].map(function (tab) {
      return ui.button(tab[1], "cardView", { colony: id, view: tab[0] }, ' aria-pressed="' + (tab[0] === "card") + '"');
    }).join("");
    name.after(tabs);
    var needs = ui.el("div", "te-needs-" + id, "te-phone-only te-needs");
    var stock = ui.el("div", "te-stock-" + id, "te-phone-only te-stock");
    row.appendChild(needs);
    row.appendChild(stock);
    row.setAttribute("data-te-view", "card");
    var entry = { id: id, row: row, tabs: tabs, needs: needs, stock: stock, needsHtml: "", stockHtml: "" };
    cards.push(entry);
    var start = null;
    row.addEventListener("pointerdown", function (e) {
      start = phone.matches && e.pointerType === "touch" && !e.target.closest("button, a, summary, input")
        ? { x: e.clientX, y: e.clientY, id: e.pointerId } : null;
    });
    row.addEventListener("pointerup", function (e) {
      if (!start || e.pointerId !== start.id) return;
      var dx = e.clientX - start.x, dy = e.clientY - start.y;
      start = null;
      if (Math.abs(dx) < 50 || Math.abs(dx) < Math.abs(dy) * 1.5) return;
      var at = VIEWS.indexOf(row.getAttribute("data-te-view")) + (dx < 0 ? 1 : -1);
      showCardView(entry, VIEWS[Math.max(0, Math.min(2, at))]);
    });
    row.addEventListener("pointercancel", function () { start = null; });
  });
  function showCardView(entry, view) {
    entry.row.setAttribute("data-te-view", view);
    Array.prototype.forEach.call(entry.tabs.querySelectorAll("button"), function (b) {
      b.setAttribute("aria-pressed", String(b.getAttribute("data-view") === view));
    });
  }
  ui.actions.cardView = function (data) {
    cards.filter(function (c) { return c.id === data.colony; }).forEach(function (c) { showCardView(c, data.view); });
  };
  ui.actions.showOnChart = function (data) {
    var canvas = document.getElementById("map-canvas");
    canvas.scrollIntoView({ block: "center" });
    chart.centreOn([data.colony], 2);
  };
  ui.onSnapshot(function (snap) {
    cards.forEach(function (entry) {
      var colony = snap.colonies.filter(function (c) { return c.id === entry.id; })[0];
      if (!colony) return;
      var needs = "<ul class='te-list'>" + colony.needs.map(function (n) {
        return "<li>Needs " + ui.esc(n.good) + ": " + n.pct + "% met</li>";
      }).join("") + "</ul>" + ui.button("Show on chart", "showOnChart", { colony: entry.id });
      var stock = "<p>Makes " + ui.esc(colony.produces) + " (output x" + colony.output + "). Your stockpile here:</p><ul class='te-list'>" +
        colony.stockpile.map(function (s) {
          return "<li>" + ui.esc(s.good) + ": " + s.units + " held" + (s.price === null ? "" : ", sells at " + s.price) + "</li>";
        }).join("") + "</ul>";
      if (needs !== entry.needsHtml) { entry.needsHtml = needs; entry.needs.innerHTML = needs; }
      if (stock !== entry.stockHtml) { entry.stockHtml = stock; entry.stock.innerHTML = stock; }
    });
  });

  /* ---- R4-TEMO-10: the market as cards, best earner first; hold a card (or press its button) for price history ---- */
  var marketPanel = document.getElementById("market-panel");
  var deck = ui.el("div", "te-market-cards", "te-phone-only");
  var goods = [];
  Array.prototype.forEach.call(marketPanel ? marketPanel.querySelectorAll(".market-row") : [], function (row) {
    var price = row.querySelector(".market-price");
    if (!price) return;
    var key = price.id.replace(/^market-/, "").replace(/-display$/, "");
    var home = document.createComment("market-" + key);
    row.before(home);
    var extra = ui.el("div", "te-market-" + key, "te-phone-only te-market-extra");
    extra.innerHTML = "<p class='te-market-profit'></p>" + ui.button("Price history", "history", { good: key });
    row.querySelector(".market-row-body").appendChild(extra);
    goods.push({ key: key, row: row, home: home, line: extra.querySelector("p") });
  });
  if (goods.length) goods[0].home.before(deck);
  var holding = null;
  function money(value) { return Math.round(value * 100) / 100; }
  function arrange() {
    var snap = ui.snap;
    if (!snap || holding) return;
    if (!phone.matches) {
      goods.forEach(function (g) { g.row.classList.remove("te-no-market"); if (g.row.parentNode === deck) g.home.after(g.row); });
      return;
    }
    var market = {};
    snap.market.forEach(function (m) { market[m.key] = m; });
    goods.forEach(function (g) {
      var m = market[g.key];
      g.row.classList.toggle("te-no-market", !m);
      var text = m ? "Earned " + m.earned + " credits · " + (m.price === null ? "price hidden" : "sells at " + money(m.price)) : "";
      if (g.line.textContent !== text) g.line.textContent = text;
    });
    function rank(g) { var m = market[g.key]; return m ? [m.earned, m.price === null ? m.base : m.price] : [-1, -1]; }
    var sorted = goods.slice().sort(function (a, b) { var x = rank(a), y = rank(b); return (y[0] - x[0]) || (y[1] - x[1]); });
    var same = sorted.every(function (g, i) { return deck.children[i] === g.row; });
    if (same) return;
    var focused = deck.contains(document.activeElement) ? document.activeElement : null;
    sorted.forEach(function (g) { deck.appendChild(g.row); });
    if (focused) focused.focus({ preventScroll: true });
  }
  ui.onSnapshot(arrange);
  if (phone.addEventListener) phone.addEventListener("change", function () { holding = null; arrange(); });

  function chartSvg(history) {
    var low = Math.min.apply(null, history), high = Math.max.apply(null, history), span = high - low || 1;
    var points = history.map(function (value, i) {
      return (history.length < 2 ? 150 : 6 + i * 288 / (history.length - 1)).toFixed(1) + "," + (114 - (value - low) * 108 / span).toFixed(1);
    }).join(" ");
    return "<svg class='te-history' viewBox='0 0 300 120' role='img' aria-label='Price from " + money(history[0]) + " to " +
      money(history[history.length - 1]) + ", lowest " + money(low) + ", highest " + money(high) + "'>" +
      "<polyline fill='none' stroke='currentColor' stroke-width='3' stroke-linejoin='round' points='" + points + "'/></svg>" +
      "<p>Now " + money(history[history.length - 1]) + " · lowest " + money(low) + " · highest " + money(high) + "</p>";
  }
  ui.openPriceHistory = function (key) {
    ui.openSheet(function (snap) {
      var m = snap.market.filter(function (x) { return x.key === key; })[0];
      if (!m) return null;
      var body = m.price === null ? "<p>Price history is hidden in Blackout until you buy the price feed.</p>" :
        m.history.length ? chartSvg(m.history) : "<p>No history yet: it builds up as the game runs.</p>";
      return { title: m.good + " price history", html: body + "<p>Usual price " + money(m.base) + ". Earned from " + ui.esc(m.good) + " so far: " + m.earned + " credits.</p>" };
    });
  };
  ui.actions.history = function (data) { ui.openPriceHistory(data.good); };
  function release() {
    if (!holding) return;
    window.clearTimeout(holding.timer);
    holding = null;
  }
  deck.addEventListener("pointerdown", function (e) {
    release();
    var row = e.target.closest(".market-row");
    if (!row || e.pointerType === "mouse" || e.target.closest("button, a, input, summary")) return;
    var key = goods.filter(function (g) { return g.row === row; })[0].key;
    holding = { x: e.clientX, y: e.clientY, timer: window.setTimeout(function () {
      ui.openPriceHistory(key);
      if (navigator.vibrate) navigator.vibrate(10);
    }, HOLD_MS) };
  });
  deck.addEventListener("pointermove", function (e) {
    if (holding && Math.hypot(e.clientX - holding.x, e.clientY - holding.y) > 10) release();
  });
  deck.addEventListener("pointerup", release);
  deck.addEventListener("pointercancel", release);
  deck.addEventListener("contextmenu", function (e) { if (phone.matches) e.preventDefault(); });

  ui.actions.openShip = function (data) { ui.openShip(data.ship); };
  chart.on.ship = function (id) { if (phone.matches) ui.openShip(id); };

  /* ---- R4-TEMO-3: press and hold a ship (strip, its panel or its dot) for a round menu of orders ---- */
  var HOLD_MS = 500;
  var press = null;
  var radial = ui.el("div", "te-radial", "te-radial");
  radial.setAttribute("role", "menu");
  radial.hidden = true;
  document.body.appendChild(radial);
  function closeRadial() {
    if (radial.hidden) return false;
    radial.hidden = true;
    return true;
  }
  ui.escape.push(closeRadial);
  function shipAt(event) {
    var target = event.target;
    if (target.id === "map-canvas") return chart.hit(event.clientX, event.clientY).ship;
    if (!target.closest || /^(INPUT|SELECT|TEXTAREA)$/.test(target.tagName)) return null;
    var holder = target.closest("[data-ship-menu], [id^='ship-'][id$='-panel']");
    if (!holder) return null;
    return holder.getAttribute("data-ship-menu") || holder.id.split("-")[1];
  }
  function openRadial(id, x, y) {
    var ship = ui.ship(id);
    if (!ship) return;
    var next = ship.canOrder ? ui.call("next", { ship: id, assigned: ui.assigned(id) }) : null;
    var items = [
      ui.button(next && next.to ? "Send to " + ui.colonyName(next.to) : "Send…", "radialSend", { ship: id, to: (next && next.to) || "" },
        ' role="menuitem"' + (ship.canOrder ? "" : " disabled")),
      ui.button("Assign route", "shipAssign", { ship: id }, ' role="menuitem"' + (ship.automated ? " disabled" : "")),
      ui.button("Rename", "shipRename", { ship: id }, ' role="menuitem"')
    ];
    radial.setAttribute("aria-label", "Orders for " + ship.name);
    radial.innerHTML = items.join("") + "<span class='te-radial-name'>" + ui.esc(ship.name) + "</span>";
    radial.hidden = false;
    var cx = Math.max(112, Math.min(x, window.innerWidth - 112));
    var cy = Math.max(112, Math.min(y, window.innerHeight - 112));
    radial.style.left = cx + "px";
    radial.style.top = cy + "px";
    var first = radial.querySelector("button:not([disabled])");
    if (first) first.focus({ preventScroll: true });
    if (navigator.vibrate) navigator.vibrate(10);
  }
  ui.openRadial = openRadial;
  ["shipAssign", "shipRename"].forEach(function (name) {
    var plain = ui.actions[name];
    ui.actions[name] = function (data) { closeRadial(); plain(data); };
  });
  ui.actions.radialSend = function (data) {
    closeRadial();
    if (data.to) ui.actions.send({ ship: data.ship, to: data.to }); else ui.openShip(data.ship);
  };
  function cancelPress() {
    if (press) window.clearTimeout(press.timer);
    press = null;
  }
  function swallowClick(e) { e.stopPropagation(); e.preventDefault(); }
  document.addEventListener("pointerdown", function (e) {
    cancelPress();
    // A new press is a new gesture: its click must go through, however soon it follows the long-press.
    document.removeEventListener("click", swallowClick, true);
    if (!radial.hidden && !radial.contains(e.target)) closeRadial();
    if (!phone.matches || e.pointerType === "mouse" || radial.contains(e.target)) return;
    var id = shipAt(e);
    if (!id) return;
    var x = e.clientX, y = e.clientY, onChart = e.target.id === "map-canvas";
    press = { x: x, y: y, fired: false, onChart: onChart, timer: window.setTimeout(function () {
      press.fired = true;
      if (onChart) chart.suppressTap = true;
      openRadial(id, x, y);
    }, HOLD_MS) };
  }, true);
  document.addEventListener("pointermove", function (e) {
    if (press && !press.fired && Math.hypot(e.clientX - press.x, e.clientY - press.y) > 10) cancelPress();
  }, true);
  document.addEventListener("pointerup", function () {
    if (press && press.fired && !press.onChart) {
      // The click that ends a long-press must not also open the ship's sheet.
      document.addEventListener("click", swallowClick, true);
      window.setTimeout(function () { document.removeEventListener("click", swallowClick, true); }, 50);
    }
    cancelPress();
  }, true);
  document.addEventListener("pointercancel", cancelPress, true);
  document.addEventListener("contextmenu", function (e) {
    if (phone.matches && ((press && press.fired) || !radial.hidden)) e.preventDefault();
  });
})();
