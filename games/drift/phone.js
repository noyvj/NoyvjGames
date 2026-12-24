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
      sheet.addEventListener("keydown", function (e) {
        if (e.key !== "Escape") return;
        e.preventDefault();
        e.stopPropagation();
        closeSheet(true);
      });
      document.body.appendChild(sheet);
    }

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
