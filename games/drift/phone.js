/*
 * Drift on a phone (R4-DRMO). Everything here is built only at phone widths (600px and under) and never on the
 * Desktop page; going wider takes it down again. It changes no rule of the game: every purchase goes through the
 * page's own Invest and Fund buttons, and every number shown is read from the page or from phone_view_json().
 */
(function () {
  var game = document.getElementById("game");
  if (!game || window.NOYVJ_LAYOUT === "pc") return;

  var PHONE = window.matchMedia("(max-width: 600px)");
  var root = document.documentElement;
  var features = []; // { mount(), unmount(), refresh() }
  var mounted = false;

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function button(className, text, onClick) {
    var node = el("button", className, text);
    node.type = "button";
    if (onClick) node.addEventListener("click", onClick);
    return node;
  }

  function view() {
    var fn = window.pyodide && window.pyodide.globals.get("phone_view_json");
    return fn ? JSON.parse(fn()) : null;
  }

  // Writes only on a real change, so the observer below never chases its own work.
  function setText(node, text) {
    if (node && node.textContent !== text) node.textContent = text;
  }

  function textOf(id) {
    var node = document.getElementById(id);
    return node ? node.textContent.trim() : "";
  }

  // --- R4-DRMO-1: the region as a portrait map of buildings, with a bottom sheet -------------------------------
  var BUILDINGS = [
    { key: "housing", button: "housing-invest-button", name: "housing-name", verb: "Invest" },
    { key: "services", button: "services-invest-button", name: "services-name", verb: "Invest" },
    { key: "infrastructure", button: "infrastructure-invest-button", name: "infrastructure-name", verb: "Invest" },
    { key: "credentialing", button: "policy-credentialing-button", name: "policy-credentialing-name", policy: true },
    { key: "language-access", button: "policy-language-access-button", name: "policy-language-access-name", policy: true },
    { key: "sponsorship", button: "policy-sponsorship-button", name: "policy-sponsorship-name", policy: true },
  ];

  (function regionMap() {
    var map = null;
    var sheet = null;
    var parts = {};
    var openKey = null;

    function spec(key) {
      return BUILDINGS.filter(function (b) { return b.key === key; })[0];
    }

    function effectOf(b) {
      if (!b.policy) return textOf(b.key + "-effect-display");
      var real = document.getElementById(b.button);
      var effect = real && real.parentNode.querySelector(".invest-effect");
      return effect ? effect.textContent.trim() : "";
    }

    // Capacity buildings say how much is built; policy halls say their level.
    function standing(b) {
      if (!b.policy) return { count: textOf(b.key + "-count") + " built", share: Number(textOf(b.key + "-count")) / 150 };
      var level = /\((\d+)\/(\d+)\)/.exec(textOf(b.name));
      return level ? { count: "Level " + level[1] + " of " + level[2], share: Number(level[1]) / Number(level[2]) }
        : { count: "Level 0", share: 0 };
    }

    function shortName(b) {
      return textOf(b.name).replace(/\s*\(\d+\/\d+\)\s*$/, "");
    }

    function buySheetLabel(b) {
      var real = document.getElementById(b.button);
      if (b.policy) return real.textContent.trim();
      return "Invest: " + real.textContent.trim();
    }

    function closeSheet(giveFocusBack) {
      if (!sheet || sheet.hidden) return;
      sheet.hidden = true;
      var from = map.querySelector('[data-key="' + openKey + '"]');
      openKey = null;
      if (giveFocusBack && from) from.focus({ preventScroll: true });
    }

    function setSize(size) {
      sheet.setAttribute("data-size", size);
      parts.handle.setAttribute("aria-expanded", size === "full" ? "true" : "false");
      setText(parts.handle, size === "full" ? "▼ Less" : "▲ More");
    }

    function openSheet(key) {
      openKey = key;
      setSize("peek");
      sheet.hidden = false;
      fillSheet();
      (parts.invest.disabled ? parts.close : parts.invest).focus({ preventScroll: true });
    }

    function fillSheet() {
      if (!sheet || sheet.hidden || !openKey) return;
      var b = spec(openKey);
      var real = document.getElementById(b.button);
      setText(parts.title, shortName(b));
      setText(parts.count, standing(b).count + " · " + textOf("funds-display"));
      setText(parts.invest, buySheetLabel(b));
      parts.invest.disabled = real.disabled;
      setText(parts.effect, effectOf(b));
      setText(parts.more, [textOf("total-capacity-display"), textOf("strain-display"), textOf("integrated-display"),
        textOf("pending-display")].join("\n"));
    }

    function build() {
      map = el("section", "region-map");
      map.id = "region-map";
      map.setAttribute("aria-label", "Region map");
      map.appendChild(el("p", "region-map-title", "Your region: tap a building"));
      var lots = el("div", "region-map-grid");
      BUILDINGS.forEach(function (b) {
        var tile = button("map-building" + (b.policy ? " map-building--policy" : ""), "", function () { openSheet(b.key); });
        tile.setAttribute("data-key", b.key);
        tile.setAttribute("aria-haspopup", "dialog");
        var lot = el("span", "map-lot");
        lot.setAttribute("aria-hidden", "true");
        lot.appendChild(el("span", "map-block"));
        tile.appendChild(lot);
        tile.appendChild(el("span", "map-name"));
        tile.appendChild(el("span", "map-count"));
        lots.appendChild(tile);
      });
      map.appendChild(lots);
      var picture = document.getElementById("region-visual");
      picture.parentNode.insertBefore(map, picture);

      sheet = el("div", "region-sheet");
      sheet.id = "region-sheet";
      sheet.hidden = true;
      sheet.setAttribute("role", "dialog");
      sheet.setAttribute("aria-labelledby", "region-sheet-title");
      parts.handle = button("secondary region-sheet-handle", "", function () {
        setSize(sheet.getAttribute("data-size") === "full" ? "peek" : "full");
      });
      parts.handle.addEventListener("keydown", function (e) {
        if (e.key !== "ArrowUp" && e.key !== "ArrowDown") return;
        e.preventDefault();
        setSize(e.key === "ArrowUp" ? "full" : "peek");
      });
      parts.title = el("h2", "region-sheet-title");
      parts.title.id = "region-sheet-title";
      parts.count = el("p", "region-sheet-count");
      parts.invest = button("region-sheet-invest", "", function () {
        var real = document.getElementById(spec(openKey).button);
        if (real && !real.disabled) real.click();
      });
      parts.effect = el("p", "region-sheet-effect");
      parts.more = el("p", "region-sheet-more");
      parts.close = button("secondary region-sheet-close", "Close", function () { closeSheet(true); });
      [parts.handle, parts.title, parts.count, parts.invest, parts.effect, parts.more, parts.close].forEach(function (node) {
        sheet.appendChild(node);
      });
      document.body.appendChild(sheet);
    }

    // On the document, so Escape still closes the sheet after Invest greys out and drops the focus.
    document.addEventListener("keydown", function (e) {
      if (e.key !== "Escape" || !sheet || sheet.hidden) return;
      var confirm = document.getElementById("confirm-dialog-overlay");
      if (confirm && !confirm.hidden) return;
      e.preventDefault();
      e.stopPropagation();
      closeSheet(true);
    }, true);

    document.addEventListener("pointerdown", function (e) {
      if (!sheet || sheet.hidden) return;
      if (e.target.closest("#region-sheet, #region-map, #confirm-dialog-overlay")) return;
      closeSheet(false);
    });

    features.push({
      mount: build,
      unmount: function () {
        closeSheet(false);
        map.remove();
        sheet.remove();
        map = sheet = null;
      },
      refresh: function () {
        BUILDINGS.forEach(function (b) {
          var tile = map.querySelector('[data-key="' + b.key + '"]');
          var now = standing(b);
          setText(tile.querySelector(".map-name"), shortName(b));
          setText(tile.querySelector(".map-count"), now.count);
          var share = Math.max(0, Math.min(1, now.share || 0));
          tile.querySelector(".map-block").style.height = Math.round(14 + share * 46) + "px";
        });
        fillSheet();
      },
    });
  })();

  // --- R4-DRMO-4: the investment lists fold into groups, each with a header that stays in view ------------------
  var GROUPS_KEY = "drift-phone-groups";

  function readJson(key) {
    try { return JSON.parse(window.localStorage.getItem(key)) || {}; } catch (e) { return {}; }
  }

  function writeJson(key, value) {
    try { window.localStorage.setItem(key, JSON.stringify(value)); } catch (e) { /* blocked storage */ }
  }

  (function investGroups() {
    var groups = [];

    function capacity() { return document.getElementById("capacity"); }

    // Where the sticky header stops: under the fixed bars at the top of a phone.
    function stickTop() {
      var top = 0;
      ["mobile-hud-bar", "arrivals-bar"].forEach(function (id) {
        var node = document.getElementById(id);
        if (node && !node.hidden) top = Math.max(top, node.getBoundingClientRect().bottom);
      });
      return top;
    }

    // The game card sits inside a sideways scroller, where position: sticky cannot work, so the header is moved.
    function stick() {
      var top = stickTop();
      groups.forEach(function (g) {
        var rect = g.box.getBoundingClientRect();
        var shift = Math.max(0, Math.min(top - rect.top, rect.height - g.header.offsetHeight));
        g.header.style.transform = shift ? "translateY(" + Math.round(shift) + "px)" : "";
      });
    }

    function paint(g) {
      var open = !readJson(GROUPS_KEY)[g.key];
      g.body.hidden = !open;
      g.header.setAttribute("aria-expanded", open ? "true" : "false");
      var total = 0;
      Array.prototype.forEach.call(g.body.querySelectorAll(".invest-row button"), function (b) {
        var cost = /\((\d+)\)/.exec(b.textContent);
        if (cost) total += Number(cost[1]);
      });
      setText(g.header, (open ? "▾ " : "▸ ") + g.title + " · " + (total ? "one of each: " + total + " funds" : "all maxed"));
    }

    function makeGroup(key, title, nodes) {
      var box = el("div", "invest-group");
      var body = el("div", "invest-group-body");
      body.id = "invest-group-" + key;
      var g = { key: key, title: title, box: box, body: body };
      g.header = button("secondary invest-group-header", "", function () {
        var folded = readJson(GROUPS_KEY);
        folded[key] = !folded[key];
        writeJson(GROUPS_KEY, folded);
        paint(g);
        stick();
      });
      g.header.setAttribute("aria-controls", body.id);
      nodes[0].parentNode.insertBefore(box, nodes[0]);
      nodes.forEach(function (node) { body.appendChild(node); });
      box.appendChild(g.header);
      box.appendChild(body);
      return g;
    }

    features.push({
      mount: function () {
        var all = Array.prototype.slice.call(capacity().children);
        var legacy = all.indexOf(document.getElementById("legacy-capacity"));
        var policy = legacy + 1; // the "Policy toolkit" heading follows it
        var last = all.indexOf(document.getElementById("policy-sponsorship-button").closest(".invest-row"));
        groups = [
          makeGroup("capacity", "Capacity investments", all.slice(0, legacy + 1)),
          makeGroup("policy", "Policy toolkit", all.slice(policy, last + 1)),
        ];
        window.addEventListener("scroll", stick, { passive: true });
      },
      unmount: function () {
        window.removeEventListener("scroll", stick);
        groups.forEach(function (g) {
          while (g.body.firstChild) g.box.parentNode.insertBefore(g.body.firstChild, g.box);
          g.box.remove();
        });
        groups = [];
      },
      refresh: function () {
        groups.forEach(paint);
        stick();
      },
    });
  })();

  // --- R4-DRMO-5: each gauge is a three-sided card (value, last ten rounds, what it means) ---------------------
  var GAUGES = [
    { key: "service", card: "wellbeing-gauge--service", name: "Service quality",
      about: "Service quality falls when arrivals outrun the capacity you have built, and it remembers strain from " +
        "earlier rounds. Build before the pressure arrives." },
    { key: "economy", card: "wellbeing-gauge--economy", name: "Economic health",
      about: "Economic health is your funds against a fixed mark of 1000. Integrated people add funds back each round." },
    { key: "cohesion", card: "wellbeing-gauge--cohesion", name: "Social cohesion",
      about: "Social cohesion is the share of everyone who has arrived that is now integrated. Only Integration " +
        "Services moves people across." },
  ];
  var SIDES = ["value", "last ten rounds", "what it means"];

  function sideways(node, onStep) {
    var start = null;
    node.addEventListener("touchstart", function (e) {
      start = e.touches.length === 1 ? { x: e.touches[0].clientX, y: e.touches[0].clientY } : null;
    }, { passive: true });
    node.addEventListener("touchend", function (e) {
      if (!start) return;
      var dx = e.changedTouches[0].clientX - start.x;
      var dy = e.changedTouches[0].clientY - start.y;
      start = null;
      if (Math.abs(dx) < 40 || Math.abs(dx) < 2 * Math.abs(dy)) return;
      e.preventDefault();
      onStep(dx < 0 ? 1 : -1);
    });
    node.addEventListener("touchcancel", function () { start = null; });
  }

  (function gaugeCards() {
    var cards = [];

    function show(c, side) {
      c.side = (side + SIDES.length) % SIDES.length;
      c.faces.forEach(function (face, i) { face.hidden = i !== c.side; });
      setText(c.turn, "↻ " + (c.side + 1) + " of 3");
      c.turn.setAttribute("aria-label", c.gauge.name + ": showing " + SIDES[c.side] + ". Turn the card");
      if (c.side === 1) graph(c);
    }

    function graph(c) {
      var now = view();
      var values = now ? now.history[c.gauge.key] : [];
      var chart = c.faces[1];
      var summary = values.length ? c.gauge.name + " over the last " + values.length + " rounds: " + values.join(", ")
        : "No rounds played yet, so there is nothing to draw.";
      if (chart.getAttribute("data-summary") === summary) return;
      chart.setAttribute("data-summary", summary);
      chart.textContent = "";
      var bars = el("div", "gauge-bars");
      bars.setAttribute("role", "img");
      bars.setAttribute("aria-label", summary);
      values.forEach(function (value) {
        var bar = el("span", "gauge-bar");
        bar.style.height = Math.max(3, Math.min(100, value)) + "%";
        bars.appendChild(bar);
      });
      if (values.length) chart.appendChild(bars);
      chart.appendChild(el("p", "gauge-caption", values.length
        ? "Last " + values.length + " rounds: " + values[0] + " to " + values[values.length - 1] : summary));
    }

    features.push({
      mount: function () {
        cards = GAUGES.map(function (gauge) {
          var box = document.querySelector("." + gauge.card);
          var front = el("div", "gauge-face gauge-face--value");
          while (box.firstChild) front.appendChild(box.firstChild);
          var chart = el("div", "gauge-face gauge-face--graph");
          var about = el("div", "gauge-face gauge-face--about");
          about.appendChild(el("p", "gauge-caption", gauge.name + ". " + gauge.about));
          var c = { gauge: gauge, box: box, faces: [front, chart, about], side: 0 };
          c.turn = button("secondary gauge-turn", "", function () { show(c, c.side + 1); });
          c.faces.forEach(function (face) { box.appendChild(face); });
          box.appendChild(c.turn);
          if (!box.__swipes) { // the listeners stay with the card across a rotation
            sideways(box, function (step) { if (box.__step) box.__step(step); });
            box.__swipes = true;
          }
          box.__step = function (step) { show(c, c.side + step); };
          show(c, 0);
          return c;
        });
      },
      unmount: function () {
        cards.forEach(function (c) {
          while (c.faces[0].firstChild) c.box.insertBefore(c.faces[0].firstChild, c.faces[0]);
          c.faces.forEach(function (face) { face.remove(); });
          c.turn.remove();
          c.box.__step = null;
        });
        cards = [];
      },
      refresh: function () {
        cards.forEach(function (c) { if (c.side === 1) graph(c); });
      },
    });
  })();

  // --- R4-DRMO-6: a text size picker with a live preview --------------------------------------------------------
  var TEXT_KEY = "drift-text-scale"; // the same setting the A- and A+ buttons keep
  var TEXT_SIZES = [{ label: "Small", scale: 0.9 }, { label: "Normal", scale: 1 }, { label: "Large", scale: 1.25 }];

  (function textSize() {
    var row = null;

    function current() {
      var value = parseFloat(document.documentElement.getAttribute("data-text-scale"));
      return isNaN(value) ? 1 : value;
    }

    function paint() {
      TEXT_SIZES.forEach(function (size, i) {
        var choice = row.querySelectorAll("button")[i];
        choice.setAttribute("aria-pressed", Math.abs(current() - size.scale) < 0.001 ? "true" : "false");
      });
    }

    var watcher = new MutationObserver(function () { if (row) paint(); });

    features.push({
      mount: function () {
        var panel = document.getElementById("settings-panel");
        if (!panel || !window.DriftSettings) return;
        row = el("div", "text-picker");
        row.appendChild(el("span", "settings-row-label", "Phone text size"));
        var group = el("div", "text-picker-choices");
        group.setAttribute("role", "group");
        group.setAttribute("aria-label", "Phone text size");
        TEXT_SIZES.forEach(function (size) {
          group.appendChild(button("secondary", size.label, function () {
            window.DriftSettings.applyScale(size.scale); // stored on this device
            paint();
          }));
        });
        row.appendChild(group);
        row.appendChild(el("p", "text-picker-preview",
          "Preview: Integration Services reduces strain and moves waiting arrivals to integrated."));
        panel.insertBefore(row, panel.firstChild);
        watcher.observe(document.documentElement, { attributes: true, attributeFilter: ["data-text-scale"] });
        paint();
      },
      unmount: function () {
        watcher.disconnect();
        if (row) row.remove();
        row = null;
      },
    });
  })();

  // --- R4-DRMO-7: investment cards; a swipe to the right offers to buy, a tap on the button buys -----------------
  // The swipe only asks: nothing is spent until "Buy" is tapped (a scroll that drifts sideways cannot spend).
  (function swipeCards() {
    var cards = [];

    function offer(card) {
      var real = card.querySelector("button");
      var name = card.querySelector(".invest-name").textContent.trim();
      var cost = /\((\d+)\)/.exec(real.textContent);
      if (real.disabled || !cost) {
        setText(card.querySelector(".invest-swipe-hint"),
          cost ? "Not enough funds yet (" + cost[1] + " needed)" : "Nothing more to fund here");
        return;
      }
      if (!window.ConfirmDialog) return;
      window.ConfirmDialog.ask({
        id: "drift-swipe-buy",
        message: "Buy " + name + " for " + cost[1] + " funds?",
        confirmLabel: "Buy",
        allowSkip: false,
        onConfirm: function () { if (!real.disabled) real.click(); },
      });
    }

    function wire(card) {
      var start = null;
      function reset() {
        start = null;
        card.style.transform = "";
      }
      card.addEventListener("touchstart", function (e) {
        start = e.touches.length === 1 ? { x: e.touches[0].clientX, y: e.touches[0].clientY } : null;
      }, { passive: true });
      card.addEventListener("touchmove", function (e) {
        if (!start || !mounted) return;
        var dx = e.touches[0].clientX - start.x;
        var dy = e.touches[0].clientY - start.y;
        card.style.transform = dx > 10 && dx > Math.abs(dy) ? "translateX(" + Math.round(Math.min(dx, 90)) + "px)" : "";
      }, { passive: true });
      card.addEventListener("touchend", function (e) {
        if (!start || !mounted) return reset();
        var dx = e.changedTouches[0].clientX - start.x;
        var dy = e.changedTouches[0].clientY - start.y;
        reset();
        if (dx < 80 || dx < 2 * Math.abs(dy)) return;
        e.preventDefault();
        offer(card);
      });
      card.addEventListener("touchcancel", reset);
    }

    features.push({
      mount: function () {
        cards = Array.prototype.slice.call(document.querySelectorAll("#capacity .invest-row"));
        cards.forEach(function (card) {
          card.classList.add("invest-card");
          card.appendChild(el("p", "invest-swipe-hint", "Swipe right to buy →"));
          if (!card.__wired) wire(card);
          card.__wired = true;
        });
      },
      unmount: function () {
        cards.forEach(function (card) {
          card.classList.remove("invest-card");
          card.querySelector(".invest-swipe-hint").remove();
        });
        cards = [];
      },
      refresh: function () {
        cards.forEach(function (card) { setText(card.querySelector(".invest-swipe-hint"), "Swipe right to buy →"); });
      },
    });
  })();

  // --- R4-DRMO-8: a bar that stays at the top: who arrives next, and which way that is going -------------------
  var HUD = { id: "mobile-hud-bar" }; // written by shared/mobile-hud.js
  var TRENDS = {
    up: { arrow: "▲", words: "rising" },
    down: { arrow: "▼", words: "falling" },
    steady: { arrow: "▶", words: "steady" },
  };

  (function arrivalsBar() {
    var bar = null;

    function place() {
      if (!bar) return;
      var hud = document.getElementById(HUD.id);
      bar.style.top = (hud ? Math.round(hud.getBoundingClientRect().height) : 0) + "px";
    }

    features.push({
      mount: function () {
        bar = el("div", "arrivals-bar");
        bar.id = "arrivals-bar";
        bar.setAttribute("role", "status");
        document.body.appendChild(bar);
        window.addEventListener("resize", place);
      },
      unmount: function () {
        window.removeEventListener("resize", place);
        bar.remove();
        bar = null;
      },
      refresh: function () {
        var now = view();
        if (!now) return;
        var trend = TRENDS[now.trend] || TRENDS.steady;
        setText(bar, "Next round: " + now.arriving + " arriving " + trend.arrow + " " + trend.words);
        place();
      },
    });
  })();

  // --- R4-DRMO-10: dusk mode, one word and no numbers ------------------------------------------------------------
  (function duskMode() {
    var opener = null;
    var dusk = null;

    function paint() {
      var now = dusk && view();
      if (now) setText(dusk.querySelector(".dusk-word"), now.word);
    }

    function close() {
      if (!dusk) return;
      dusk.remove();
      dusk = null;
      document.removeEventListener("keydown", keys, true);
      if (opener) opener.focus({ preventScroll: true });
    }

    function keys(e) {
      // Game keys do nothing behind the dusk view; Tab moves between its two buttons.
      if (e.key === "Escape") {
        e.preventDefault();
        close();
      } else if (e.key === "Tab") {
        e.preventDefault();
        var stops = Array.prototype.slice.call(dusk.querySelectorAll("button"));
        stops[(stops.indexOf(document.activeElement) + 1) % stops.length].focus();
      }
      if (e.key !== "Enter" && e.key !== " ") e.stopPropagation();
    }

    function open() {
      if (dusk) return;
      dusk = el("div", "dusk-view");
      dusk.id = "dusk-view";
      dusk.setAttribute("role", "dialog");
      dusk.setAttribute("aria-modal", "true");
      dusk.setAttribute("aria-label", "Dusk view");
      var skyline = el("div", "dusk-skyline");
      skyline.setAttribute("aria-hidden", "true");
      var buildings = document.querySelectorAll(".region-visual-building:not([hidden])");
      for (var i = 0; i < Math.max(3, Math.min(6, buildings.length)); i += 1) skyline.appendChild(el("span", "dusk-block"));
      var word = el("p", "dusk-word");
      word.setAttribute("role", "status");
      var advance = button("dusk-button", "Next round", function () {
        document.getElementById("advance-round-button").click();
        paint();
      });
      var leave = button("dusk-button", "Leave dusk", close);
      [word, skyline, advance, leave].forEach(function (node) { dusk.appendChild(node); });
      document.body.appendChild(dusk);
      document.addEventListener("keydown", keys, true);
      leave.focus();
      paint();
    }

    features.push({
      mount: function () {
        opener = button("secondary dusk-open", "🌆 Dusk mode", open);
        opener.id = "dusk-open";
        var map = document.getElementById("region-map");
        map.parentNode.insertBefore(opener, map);
      },
      unmount: function () {
        close();
        opener.remove();
        opener = null;
      },
      refresh: paint,
    });
  })();

  // --- Mounting -----------------------------------------------------------------------------------------------
  var queued = false;

  function refresh() {
    queued = false;
    if (mounted) features.forEach(function (f) { if (f.refresh) f.refresh(); });
  }

  function queueRefresh() {
    if (queued) return;
    queued = true;
    window.setTimeout(refresh, 0);
  }

  function apply() {
    if (PHONE.matches && !mounted) {
      mounted = true;
      root.classList.add("drift-phone");
      features.forEach(function (f) { f.mount(); });
      refresh();
    } else if (!PHONE.matches && mounted) {
      features.slice().reverse().forEach(function (f) { f.unmount(); });
      mounted = false;
      root.classList.remove("drift-phone");
    }
  }

  function start() {
    // Every render() rewrites these readouts, which is the cue to redraw the phone view.
    var watcher = new MutationObserver(queueRefresh);
    ["round-display", "funds-display", "total-capacity-display", "arrivals-display", "wellbeing-display"].forEach(function (id) {
      var node = document.getElementById(id);
      if (node) watcher.observe(node, { childList: true });
    });
    PHONE.addEventListener("change", apply);
    apply();
  }

  var waiting = window.setInterval(function () {
    if (!window.pyodide || !window.pyodide.globals.get("get_state")) return;
    var invest = document.getElementById("housing-invest-button");
    if (!invest || !/\(\d+\)/.test(invest.textContent) || textOf("housing-count") === "") return;
    window.clearInterval(waiting);
    start();
  }, 300);
})();
