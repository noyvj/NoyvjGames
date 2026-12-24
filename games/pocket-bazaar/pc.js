/* Pocket Bazaar, Desktop boot only (loaded by pc.html). The guided tutorial for the Desktop layout: the Classic
   walkthrough names the toolbar buttons, which the Desktop layout turns into icons, the Menu and windows, and the
   crates and tools sit in a side column. index.html uses these steps when they exist
   (window.POCKET_BAZAAR_PC_TUTORIAL_STEPS) and its own otherwise. */
window.POCKET_BAZAAR_PC_TUTORIAL_STEPS = [
  {
    title: "Welcome to the stall",
    text: "Customers ask for goods; you make them by merging and hand them over. Nothing here runs on a clock: customers wait in beats, which are your own actions, so you can stop and think as long as you like. This walkthrough covers the Desktop layout. Skip it any time, and reopen it from the Menu.",
  },
  {
    selector: "#stats",
    title: "Your numbers",
    text: "Coins, the day, how many customers you have served, and your combo. Every action you take moves one of these, or the tally in the side column.",
  },
  {
    selector: "#queue",
    title: "The customers",
    text: "Up to three customers stand at the stall with their orders and a patience bar counted in beats. Pick up a good, then click a customer who wants it (they get a dashed outline), or drag the good onto them.",
  },
  {
    selector: "#board",
    title: "The counter",
    text: "Click a good to pick it up and click an identical one (marked with a +) to merge them into the next tier. Three together jump two tiers, and a merge that lines up with a neighbour keeps going as a chain. Drag works too.",
  },
  {
    selector: "#pc-side",
    title: "Crates, Sell and Broom",
    text: "Crates are free and never run out. Sell turns any good into coins and Broom sweeps it away, so the counter can never jam. Only crates, merges, sweeps and hand-overs are beats; moving and selling are free.",
  },
  {
    selector: "#start-day-button",
    title: "Open the stall",
    text: "Each market day has a festival that changes one rule, and it says plainly whether it makes the day easier or harder. Between days you can spend coins on permanent upgrades and decorations.",
  },
  {
    selector: "#pc-menu-button",
    title: "Icons and the Menu",
    text: "The icons open Achievements, the Regulars and Settings. The Menu, or Escape when nothing else is open, holds the rest: this tutorial, About Pocket Bazaar with the pledge, and What's New. Each opens as a window over the game, and Escape closes the top one.",
  },
  {
    title: "You are ready",
    text: "Take your time. Your stall is saved after every action, and nothing is lost by leaving.",
  },
];

/* Desktop extras. pc.js is loaded in the head, before the board exists, so every block waits for DOMContentLoaded or
   for the game's own redraw hook, and reads the game through window.pocketBazaarApi (set by app.js). */
function pbPcView() {
  return window.pocketBazaarApi ? window.pocketBazaarApi.view() : null;
}
function pbPcCell(i) {
  return document.querySelector('#board .cell[data-cell="' + i + '"]');
}
/* Blocks add their redraw work here; app.js calls it after every redraw (the cells are rebuilt each time). */
window.pbPcAfterRender = [];
window.pocketBazaarAfterRender = function () {
  window.pbPcAfterRender.forEach(function (fn) { fn(); });
};

/* R4-PBPC-1: hover a piece to see every piece it can merge with and what the merge makes. */
(function () {
  "use strict";
  var hovered = null;

  function clearHover() {
    document.querySelectorAll("#board .cell[data-hover-target]").forEach(function (el) {
      el.removeAttribute("data-hover-target");
      el.removeAttribute("data-result");
    });
  }

  function showHover() {
    clearHover();
    var view = pbPcView();
    if (hovered === null || !view || view.phase !== "open" || !view.board) return;
    var mine = view.board.cells[hovered];
    var partners = window.PocketBazaarApp.difficulty() === "hard" ? [] : view.partners[String(hovered)] || [];
    if (!mine) return;
    partners.forEach(function (p) {
      var el = pbPcCell(p);
      var other = view.board.cells[p];
      if (!el || !other) return;
      el.setAttribute("data-hover-target", "true");
      el.setAttribute("data-result", "Makes " + (mine.next || other.next || "a showpiece"));
    });
  }

  window.pbPcAfterRender.push(showHover);

  document.addEventListener("DOMContentLoaded", function () {
    var board = document.getElementById("board");
    if (!board) return;
    board.addEventListener("mouseover", function (e) {
      var cell = e.target.closest(".cell");
      hovered = cell && cell.classList.contains("has-good") ? Number(cell.dataset.cell) : null;
      showHover();
    });
    board.addEventListener("mouseleave", function () {
      hovered = null;
      showHover();
    });
  });
})();

/* The keys in use: the defaults, or the ones the player set in Settings, Controls (R4-PBPC-9, window.NOYVJ_PC_CUSTOM_KEYS).
   crates is null until the player sets one: the number keys always open crates, a set key opens the highlighted one. */
function pbPcKeys() {
  var c = window.NOYVJ_PC_CUSTOM_KEYS || {};
  return {
    handover: (c.handover || "d").toUpperCase(),
    sell: (c.sell || "s").toUpperCase(),
    broom: (c.broom || "b").toUpperCase(),
    crates: c.crates ? c.crates.toUpperCase() : null,
  };
}

/* R4-PBPC-9: Settings, Controls: rebind the crate, hand-over, sell and broom keys. A per-device choice (localStorage,
   never the save). Keys are single letters a-z; C is taken (it moves along the crates) and no two actions may share one.
   The crate key is an extra: it opens the highlighted crate, and the number keys keep working. app.js reads
   window.NOYVJ_PC_CUSTOM_KEYS on every key press. */
(function () {
  "use strict";
  var KEY = "pocket-bazaar-pc-keys";
  var ACTIONS = [
    ["crates", "Open the highlighted crate", ""],
    ["handover", "Hand over", "d"],
    ["sell", "Sell", "s"],
    ["broom", "Broom", "b"],
  ];

  function load() {
    var out = {};
    var raw = null;
    try { raw = JSON.parse(window.localStorage.getItem(KEY) || "null"); } catch (e) { raw = null; }
    if (!raw || typeof raw !== "object") return out;
    ACTIONS.forEach(function (a) {
      var v = raw[a[0]];
      if (typeof v === "string" && /^[a-z]$/.test(v) && v !== "c") out[a[0]] = v;
    });
    // Two actions on one key would make one unreachable: drop the whole set rather than guess which to keep.
    var used = ACTIONS.map(function (a) { return out[a[0]] || a[2]; }).filter(Boolean);
    return used.length === new Set(used).size ? out : {};
  }
  function save(keys) {
    try {
      if (Object.keys(keys).length) window.localStorage.setItem(KEY, JSON.stringify(keys));
      else window.localStorage.removeItem(KEY);
    } catch (e) { /* convenience only */ }
  }

  window.NOYVJ_PC_CUSTOM_KEYS = load();

  // Registered at once on window (capture), so it runs before the shell's own Escape handling and the game's keys.
  var handler = null;
  window.addEventListener("keydown", function (e) { if (handler) handler(e); }, true);

  document.addEventListener("DOMContentLoaded", function () {
    var panel = document.getElementById("settings-panel");
    var reset = document.getElementById("display-reset-button");
    if (!panel || !reset) return;
    var box = document.createElement("section");
    box.className = "controls-section";
    box.setAttribute("aria-labelledby", "controls-heading");
    var h = document.createElement("h3");
    h.id = "controls-heading";
    h.className = "settings-sub";
    h.textContent = "Controls";
    var note = document.createElement("p");
    note.className = "note";
    note.textContent = "Choose a button, then press a letter. Esc cancels. C always moves along the crates, and the number keys always open a crate.";
    var status = document.createElement("p");
    status.className = "note";
    status.setAttribute("role", "status");
    status.setAttribute("aria-live", "polite");
    box.appendChild(h);
    box.appendChild(note);
    var buttons = {};
    var capturing = null;

    function effective(name) {
      var a = ACTIONS.filter(function (x) { return x[0] === name; })[0];
      return window.NOYVJ_PC_CUSTOM_KEYS[name] || a[2];
    }
    function paint() {
      ACTIONS.forEach(function (a) {
        var k = effective(a[0]);
        buttons[a[0]].textContent = k ? k.toUpperCase() : "None";
        buttons[a[0]].setAttribute("aria-label", a[1] + " key: " + (k ? k.toUpperCase() : "none set") + ". Press to change.");
      });
    }
    function stop() {
      if (capturing) buttons[capturing].removeAttribute("aria-pressed");
      capturing = null;
    }
    ACTIONS.forEach(function (a) {
      var row = document.createElement("div");
      row.className = "settings-row";
      var label = document.createElement("span");
      label.textContent = a[1];
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "key-button";
      btn.addEventListener("click", function () {
        stop();
        capturing = a[0];
        btn.setAttribute("aria-pressed", "true");
        status.textContent = "Press a letter for: " + a[1] + ". Esc cancels.";
      });
      buttons[a[0]] = btn;
      row.appendChild(label);
      row.appendChild(btn);
      box.appendChild(row);
    });
    var clear = document.createElement("button");
    clear.type = "button";
    clear.textContent = "Reset keys";
    clear.addEventListener("click", function () {
      stop();
      window.NOYVJ_PC_CUSTOM_KEYS = {};
      save({});
      paint();
      status.textContent = "Keys are back to the defaults.";
    });
    var clearRow = document.createElement("div");
    clearRow.className = "settings-row";
    clearRow.appendChild(clear);
    box.appendChild(clearRow);
    box.appendChild(status);
    reset.parentNode.parentNode.insertBefore(box, reset.parentNode);
    paint();

    // While a button waits for a key, the key is taken here and never reaches the game.
    handler = function (e) {
      if (!capturing) return;
      if (e.key === "Shift" || e.key === "Control" || e.key === "Alt" || e.key === "Meta") return;
      e.preventDefault();
      e.stopPropagation();
      e.__pcMenuOpened = true;
      var name = capturing;
      var k = e.key.toLowerCase();
      if (e.key === "Escape") { status.textContent = "Cancelled."; stop(); return; }
      if (!/^[a-z]$/.test(k) || k === "c") { status.textContent = "Use a letter from A to Z other than C."; return; }
      var clash = ACTIONS.filter(function (a) { return a[0] !== name && effective(a[0]) === k; })[0];
      if (clash) { status.textContent = k.toUpperCase() + " is already used for " + clash[1] + ". Pick another letter."; return; }
      var next = Object.assign({}, window.NOYVJ_PC_CUSTOM_KEYS);
      next[name] = k;
      window.NOYVJ_PC_CUSTOM_KEYS = next;
      save(next);
      status.textContent = ACTIONS.filter(function (a) { return a[0] === name; })[0][1] + " is now " + k.toUpperCase() + ".";
      stop();
      paint();
    };
  });
})();

/* R4-PBPC-8: hold Alt to see the key for every crate and tool. Labels come from data-hotkey on the buttons (set after
   every redraw, since the crates are rebuilt) and are drawn by CSS only while html has pc-show-keys. */
(function () {
  "use strict";

  function mark() {
    var keys = pbPcKeys();
    document.querySelectorAll("#crates .crate-btn").forEach(function (btn, n) {
      btn.setAttribute("data-hotkey", String(n + 1));
    });
    var sell = document.getElementById("sell-button");
    var broom = document.getElementById("broom-button");
    if (sell) sell.setAttribute("data-hotkey", keys.sell);
    if (broom) broom.setAttribute("data-hotkey", keys.broom);
  }
  function show() {
    mark();
    document.documentElement.classList.add("pc-show-keys");
  }
  function hide() {
    document.documentElement.classList.remove("pc-show-keys");
  }

  window.pbPcAfterRender.push(mark);
  document.addEventListener("keydown", function (e) { if (e.key === "Alt") show(); });
  document.addEventListener("keyup", function (e) { if (e.key === "Alt") hide(); });
  window.addEventListener("blur", hide);
})();

/* R4-PBPC-7: board size slider (80 to 160 percent) in Settings. A per-device display choice: localStorage, never the save. */
(function () {
  "use strict";
  var KEY = "pocket-bazaar-board-scale";
  var MIN = 0.8;
  var MAX = 1.6;

  function read() {
    var raw = null;
    try { raw = window.localStorage.getItem(KEY); } catch (e) { raw = null; }
    var val = raw === null ? NaN : parseFloat(raw);
    return isFinite(val) && val >= MIN && val <= MAX ? val : 1;
  }
  function apply(val, remember) {
    document.documentElement.style.setProperty("--board-scale", String(val));
    if (!remember) return;
    try { window.localStorage.setItem(KEY, String(val)); } catch (e) { /* convenience only */ }
  }

  apply(read(), false);

  document.addEventListener("DOMContentLoaded", function () {
    var reset = document.getElementById("display-reset-button");
    var panel = document.getElementById("settings-panel");
    if (!panel || !reset) return;
    var row = document.createElement("div");
    row.className = "settings-row board-size-row";
    var label = document.createElement("label");
    label.setAttribute("for", "board-scale-slider");
    label.textContent = "Board size ";
    var slider = document.createElement("input");
    slider.type = "range";
    slider.id = "board-scale-slider";
    slider.min = String(MIN);
    slider.max = String(MAX);
    slider.step = "0.05";
    var out = document.createElement("span");
    out.id = "board-scale-value";
    function show(val) {
      slider.value = String(val);
      out.textContent = Math.round(val * 100) + "%";
      slider.setAttribute("aria-valuetext", out.textContent);
    }
    show(read());
    slider.addEventListener("input", function () {
      var val = Math.min(MAX, Math.max(MIN, parseFloat(slider.value) || 1));
      show(val);
      apply(val, true);
    });
    row.appendChild(label);
    row.appendChild(slider);
    row.appendChild(out);
    reset.parentNode.parentNode.insertBefore(row, reset.parentNode);
    reset.addEventListener("click", function () {
      try { window.localStorage.removeItem(KEY); } catch (e) { /* convenience only */ }
      apply(1, false);
      show(1);
    });
  });
})();

/* R4-PBPC-6: a large combo counter under the stats. It grows with the multiplier and says how many orders in a row.
   It only restates what the Combo stat already says (aria-hidden) and has no animation of its own. */
(function () {
  "use strict";
  var big = null;

  function refresh() {
    var view = pbPcView();
    var stats = document.getElementById("stats");
    if (!stats || !view) return;
    if (!big) {
      big = document.createElement("div");
      big.id = "combo-display";
      big.setAttribute("aria-hidden", "true");
      stats.insertAdjacentElement("afterend", big);
    }
    var day = view.phase === "open" ? view.day : null;
    if (!day || !day.streak) {
      big.textContent = "";
      big.className = "";
      return;
    }
    big.className = "active combo-x" + day.mult;
    big.textContent = "";
    var num = document.createElement("span");
    num.className = "combo-num";
    num.textContent = "x" + day.mult;
    var line = document.createElement("span");
    line.className = "combo-line";
    line.textContent = day.streak + (day.streak === 1 ? " order in a row" : " orders in a row");
    big.appendChild(num);
    big.appendChild(line);
  }

  window.pbPcAfterRender.push(refresh);
})();

/* R4-PBPC-3: hover a customer to read what they want and their patience in beats. The card's own aria-label already
   says the same, so the tip is a visual extra (aria-hidden). */
(function () {
  "use strict";
  var tip = null;
  var current = null;

  function tipText(c) {
    var wants = c.items.map(function (i) { return i.label + (i.done ? " (handed over)" : ""); }).join(", ");
    return c.name + " (" + c.kind + ") wants " + wants + ". Patience: " + c.patience + " of " + c.max + " beats. Pays " + c.pay + " coins.";
  }

  function place(card) {
    var r = card.getBoundingClientRect();
    tip.hidden = false;
    var w = tip.getBoundingClientRect().width;
    var left = r.right + 8;
    if (left + w > window.innerWidth - 8) left = Math.max(8, r.left - w - 8);
    tip.style.left = left + "px";
    tip.style.top = Math.max(8, r.top) + "px";
  }

  function refresh() {
    var view = pbPcView();
    if (!tip || current === null || !view || view.phase !== "open" || !view.customers[current]) {
      if (tip) tip.hidden = true;
      return;
    }
    tip.textContent = tipText(view.customers[current]);
    var card = document.querySelector('#queue .customer[data-drop="customer:' + current + '"]');
    if (card) place(card); else tip.hidden = true;
  }

  window.pbPcAfterRender.push(refresh);

  document.addEventListener("DOMContentLoaded", function () {
    var queue = document.getElementById("queue");
    if (!queue) return;
    tip = document.createElement("div");
    tip.id = "pc-customer-tip";
    tip.setAttribute("aria-hidden", "true");
    tip.hidden = true;
    document.body.appendChild(tip);
    queue.addEventListener("mouseover", function (e) {
      var card = e.target.closest(".customer");
      current = card && !card.classList.contains("empty") ? Number(card.dataset.drop.slice(9)) : null;
      refresh();
    });
    queue.addEventListener("mouseleave", function () { current = null; refresh(); });
  });
})();

/* R4-PBPC-2: right-click a piece for Pick up, Sell and Hand over at the cursor. app.js does the work (pb-action). */
(function () {
  "use strict";
  var menu = null;
  var board = null;
  var forCell = null;
  var handBtn = null;

  function hideMenu() {
    if (menu) menu.hidden = true;
    forCell = null;
  }

  // Escape closes this menu first. Registered at once (before the shell's own capture listener) and marking the event
  // as handled with the shell's flag, so the same Escape does not also open the shell's Menu window.
  document.addEventListener("keydown", function (e) {
    if (e.key !== "Escape" || !menu || menu.hidden) return;
    e.preventDefault();
    e.__pcMenuOpened = true;
    hideMenu();
  }, true);

  function build() {
    menu = document.createElement("div");
    menu.id = "pc-context-menu";
    menu.setAttribute("role", "menu");
    menu.setAttribute("aria-label", "Piece actions");
    menu.hidden = true;
    [["pick-up", "Pick up"], ["sell", "Sell"], ["hand-over", "Hand over"]].forEach(function (pair) {
      var btn = document.createElement("button");
      btn.type = "button";
      btn.textContent = pair[1];
      btn.dataset.action = pair[0];
      btn.setAttribute("role", "menuitem");
      btn.addEventListener("click", function () {
        var cell = forCell;
        hideMenu();
        if (cell !== null) board.dispatchEvent(new CustomEvent("pb-action", { detail: { action: pair[0], cell: cell } }));
      });
      if (pair[0] === "hand-over") handBtn = btn;
      menu.appendChild(btn);
    });
    menu.addEventListener("keydown", function (e) {
      var items = Array.prototype.slice.call(menu.querySelectorAll("button"));
      var at = items.indexOf(document.activeElement);
      if (e.key === "ArrowDown") { e.preventDefault(); items[(at + 1) % items.length].focus(); }
      else if (e.key === "ArrowUp") { e.preventDefault(); items[(at + items.length - 1) % items.length].focus(); }
    });
    document.body.appendChild(menu);
  }

  document.addEventListener("DOMContentLoaded", function () {
    board = document.getElementById("board");
    if (!board) return;
    build();
    board.addEventListener("contextmenu", function (e) {
      var cell = e.target.closest(".cell.has-good");
      var view = pbPcView();
      if (!cell || !view || view.phase !== "open") return;
      e.preventDefault();
      forCell = Number(cell.dataset.cell);
      var takers = view.deliverable[String(forCell)] || [];
      var who = takers.length && view.customers[takers[0]] ? view.customers[takers[0]].name : "";
      handBtn.textContent = who ? "Hand over to " + who : "Hand over";
      menu.hidden = false;
      var rect = menu.getBoundingClientRect();
      menu.style.left = Math.max(0, Math.min(e.clientX, window.innerWidth - rect.width - 8)) + "px";
      menu.style.top = Math.max(0, Math.min(e.clientY, window.innerHeight - rect.height - 8)) + "px";
      menu.querySelector("button").focus();
    });
    document.addEventListener("click", function (e) { if (menu && !menu.contains(e.target)) hideMenu(); });
    window.addEventListener("resize", hideMenu);
    window.addEventListener("scroll", hideMenu, true);
  });
})();

/* R4-PBPC-4: the stall scene. The decorations that are out stand in a drawn stall that you arrange yourself: drag one,
   or click it and then click where it should go, or focus it and use the arrow keys (Shift for bigger steps). The places
   are part of the game (the engine's `decor_layout`, saved as `layout`). All art is drawn here as SVG. */
(function () {
  "use strict";
  var NAMES = ["awning", "sign", "cat", "banner", "plant", "lantern"];
  var COLOURS = ["#c8553d", "#d99a3f", "#6f9e57", "#4f8fa8", "#8a6fb5", "#c86a8c", "#7b7f8c", "#c9a227"];
  var held = null;      // the slot picked up by a click, waiting for a place
  var focusSlot = null;

  function art(slot, colour) {
    var shapes = {
      awning: '<path d="M4 8h92v14H4z" fill="C"/><path d="M4 22q11 16 23 0q11 16 23 0q11 16 23 0q11 16 23 0z" fill="C"/><path d="M27 8v14M50 8v14M73 8v14" stroke="#fff" stroke-width="7" opacity="0.55"/>',
      sign: '<path d="M30 2v10M70 2v10" stroke="#6b4a2b" stroke-width="3"/><rect x="12" y="12" width="76" height="32" rx="6" fill="C" stroke="#3b2a1a" stroke-width="3"/><path d="M24 24h52M30 33h40" stroke="#fff" stroke-width="4" opacity="0.7"/>',
      cat: '<path d="M30 46q-6-24 20-24t20 24z" fill="C"/><circle cx="50" cy="18" r="13" fill="C"/><path d="M38 12l1-11 10 7zM62 12l-1-11-10 7z" fill="C"/><circle cx="45" cy="17" r="2" fill="#111"/><circle cx="55" cy="17" r="2" fill="#111"/><path d="M70 44q18 0 12-18" fill="none" stroke="C" stroke-width="5"/>',
      banner: '<path d="M2 8q48 18 96 0" fill="none" stroke="#6b4a2b" stroke-width="3"/><path d="M10 11l8 24 8-22zM34 16l8 24 8-23zM58 17l8 24 8-25zM80 13l7 22 8-26z" fill="C"/>',
      plant: '<path d="M34 30h32l-6 18H40z" fill="#a8603a"/><path d="M50 30q-26-4-24-24q22 0 24 24q2-28 26-28q0 26-26 28z" fill="C"/><path d="M50 30V12" stroke="C" stroke-width="4"/>',
      lantern: '<path d="M50 0v8" stroke="#6b4a2b" stroke-width="3"/><rect x="38" y="8" width="24" height="5" fill="#3b2a1a"/><ellipse cx="50" cy="28" rx="20" ry="16" fill="C"/><ellipse cx="50" cy="28" rx="8" ry="12" fill="#ffe9a8"/><rect x="40" y="43" width="20" height="5" fill="#3b2a1a"/>'
    };
    return '<svg viewBox="0 0 100 50" aria-hidden="true" focusable="false">' + shapes[slot].split('"C"').join('"' + colour + '"') + "</svg>";
  }

  // What is out, as [{slot, name, colour}], from the engine's decoration lists.
  function outNow(decor) {
    var out = [];
    (decor || []).forEach(function (group) {
      group.items.forEach(function (item, n) {
        if (item.put && NAMES.indexOf(group.slot) !== -1) out.push({ slot: group.slot, name: item.name, colour: COLOURS[n % COLOURS.length] });
      });
    });
    return out;
  }

  function send(request) { return window.PocketBazaarApp.send(request); }
  function clamp(n) { return Math.max(0, Math.min(100, Math.round(n))); }
  function place(slot, x, y) { send({ action: "place_decor", slot: slot, x: clamp(x), y: clamp(y) }); }
  function pointIn(scene, e) {
    var r = scene.getBoundingClientRect();
    return { x: clamp(100 * (e.clientX - r.left) / r.width), y: clamp(100 * (e.clientY - r.top) / r.height) };
  }

  function build() {
    var card = document.getElementById("closed-card");
    if (!card) return null;
    var wrap = document.createElement("section");
    wrap.id = "pc-scene-wrap";
    wrap.setAttribute("aria-label", "Your stall scene");
    wrap.innerHTML = '<h3>Your stall</h3><p class="note" id="pc-scene-help">Drag a decoration, or click it and then click where it goes, or use the arrow keys.</p>' +
      '<div id="pc-scene" role="group" aria-label="Stall scene"><div class="scene-posts" aria-hidden="true"></div><div class="scene-counter" aria-hidden="true"></div></div>' +
      '<button type="button" id="pc-scene-reset">Put everything back</button>';
    card.insertBefore(wrap, document.getElementById("front-line"));
    var scene = wrap.querySelector("#pc-scene");
    scene.addEventListener("click", function (e) {
      if (!held || e.target.closest(".pc-decor")) return;
      var at = pointIn(scene, e), slot = held;
      held = null;
      focusSlot = slot;
      place(slot, at.x, at.y);
    });
    wrap.querySelector("#pc-scene-reset").addEventListener("click", function () { held = null; send({ action: "reset_layout" }); });
    return wrap;
  }

  function wireItem(node, scene, slot) {
    var drag = null;
    node.addEventListener("pointerdown", function (e) {
      if (e.button !== 0) return;
      var r = scene.getBoundingClientRect(), own = node.getBoundingClientRect();
      drag = { id: e.pointerId, x: e.clientX, y: e.clientY, moved: false,
               offX: e.clientX - (own.left + own.width / 2), offY: e.clientY - (own.top + own.height / 2), r: r };
      node.setPointerCapture(e.pointerId);
    });
    node.addEventListener("pointermove", function (e) {
      if (!drag || e.pointerId !== drag.id) return;
      if (!drag.moved && Math.abs(e.clientX - drag.x) + Math.abs(e.clientY - drag.y) < 5) return;
      drag.moved = true;
      drag.to = { x: clamp(100 * (e.clientX - drag.offX - drag.r.left) / drag.r.width), y: clamp(100 * (e.clientY - drag.offY - drag.r.top) / drag.r.height) };
      node.style.left = drag.to.x + "%";
      node.style.top = drag.to.y + "%";
    });
    node.addEventListener("pointerup", function (e) {
      if (!drag || e.pointerId !== drag.id) return;
      var d = drag;
      drag = null;
      if (!d.moved) return;
      node.dataset.dragged = "1";
      held = null;
      focusSlot = slot;
      place(slot, d.to.x, d.to.y);
    });
    node.addEventListener("pointercancel", function () { drag = null; draw(); });
    node.addEventListener("click", function (e) {
      e.stopPropagation();
      if (node.dataset.dragged === "1") { node.dataset.dragged = ""; return; }
      held = held === slot ? null : slot;
      focusSlot = slot;
      draw();
    });
    node.addEventListener("keydown", function (e) {
      var step = e.shiftKey ? 10 : 2;
      var by = { ArrowLeft: [-step, 0], ArrowRight: [step, 0], ArrowUp: [0, -step], ArrowDown: [0, step] }[e.key];
      if (!by) return;
      e.preventDefault();
      e.stopPropagation();
      var at = pbPcView().decor_layout[slot];
      focusSlot = slot;
      place(slot, at[0] + by[0], at[1] + by[1]);
    });
  }

  function draw() {
    var view = pbPcView();
    if (!view || view.phase === "open" || !view.decor_layout) return;
    var wrap = document.getElementById("pc-scene-wrap") || build();
    if (!wrap) return;
    var scene = wrap.querySelector("#pc-scene");
    var had = scene.contains(document.activeElement);
    Array.prototype.forEach.call(scene.querySelectorAll(".pc-decor, .scene-empty"), function (n) { n.remove(); });
    var items = outNow(view.decor);
    if (held && !items.some(function (i) { return i.slot === held; })) held = null;
    items.forEach(function (item) {
      var node = document.createElement("button");
      node.type = "button";
      node.className = "pc-decor slot-" + item.slot;
      node.dataset.slot = item.slot;
      var at = view.decor_layout[item.slot];
      node.style.left = at[0] + "%";
      node.style.top = at[1] + "%";
      node.innerHTML = art(item.slot, item.colour) + '<span class="pc-decor-name"></span>';
      node.querySelector(".pc-decor-name").textContent = item.name;
      node.setAttribute("aria-label", item.name + ", " + at[0] + " across, " + at[1] + " down. Arrow keys move it.");
      node.setAttribute("aria-pressed", String(held === item.slot));
      wireItem(node, scene, item.slot);
      scene.appendChild(node);
      if (had && focusSlot === item.slot) node.focus({ preventScroll: true });
    });
    if (!items.length) {
      var empty = document.createElement("p");
      empty.className = "scene-empty";
      empty.textContent = "Nothing is out yet. Buy a decoration under Upgrades and it appears here.";
      scene.appendChild(empty);
    }
  }

  window.pbPcAfterRender.push(draw);
  window.PocketBazaarScene = { art: art, outNow: outNow };     // the save-slot thumbnails draw the same stall
})();

/* R4-PBPC-10: saved stalls, shown like the files in a PC game's load menu. Six files on this computer, each holding
   the whole stall with its coins, day and a small picture of it. This is separate from the account save. */
(function () {
  "use strict";
  var KEY = "pocket-bazaar:slots";
  var COUNT = 6;
  var selected = 0;

  function read() {
    var data = null;
    try { data = JSON.parse(window.localStorage.getItem(KEY) || "[]"); } catch (e) { data = null; }
    var out = [];
    for (var i = 0; i < COUNT; i++) {
      var f = Array.isArray(data) ? data[i] : null;
      out.push(f && typeof f === "object" && f.state && typeof f.state === "object" ? f : null);
    }
    return out;
  }
  function write(files) {
    try { window.localStorage.setItem(KEY, JSON.stringify(files)); return true; } catch (e) { return false; }
  }
  function say(text) { var n = document.getElementById("slots-note"); if (n) n.textContent = text; }
  function fileName(i) { return "stall-" + (i + 1) + ".sav"; }

  function currentState() {
    var A = window.PocketBazaarApp;
    var proxy = A.engine.getState();
    var state = proxy.toJs({ dict_converter: Object.fromEntries });
    if (proxy.destroy) proxy.destroy();
    return state;
  }

  function snapshot() {
    var view = pbPcView(), scene = window.PocketBazaarScene;
    var items = scene.outNow(view.decor).map(function (i) {
      var at = view.decor_layout[i.slot];
      return { slot: i.slot, colour: i.colour, x: at[0], y: at[1] };
    });
    return { saved: window.PocketBazaarMarket ? window.PocketBazaarMarket.today() : "", coins: view.coins,
             day: view.day ? view.day.number : view.next_day, open: view.phase === "open", thumb: items, state: currentState() };
  }

  function thumb(file) {
    var box = document.createElement("span");
    box.className = "slot-thumb";
    box.setAttribute("aria-hidden", "true");
    (file && Array.isArray(file.thumb) ? file.thumb : []).forEach(function (t) {
      if (!t || !/^(awning|sign|cat|banner|plant|lantern)$/.test(t.slot) || !/^#[0-9a-f]{6}$/i.test(t.colour)) return;
      var item = document.createElement("span");
      item.className = "thumb-item";
      item.style.left = Number(t.x) + "%";
      item.style.top = Number(t.y) + "%";
      item.innerHTML = window.PocketBazaarScene.art(t.slot, t.colour);
      box.appendChild(item);
    });
    return box;
  }

  function ask(id, message, label, skippable, go) {
    if (window.ConfirmDialog) window.ConfirmDialog.ask({ id: id, message: message, confirmLabel: label, allowSkip: skippable, onConfirm: go });
    else go();
  }

  function saveHere() {
    var files = read(), n = selected;
    function go() {
      files[n] = snapshot();
      var ok = write(files);
      draw(true);
      say(ok ? "Saved to " + fileName(n) + "." : "This browser would not store the file.");
    }
    if (files[n]) ask("pocket-bazaar-slot-overwrite", "Save over " + fileName(n) + "? What it holds now is replaced.", "Save over it", true, go);
    else go();
  }
  function loadIt() {
    var files = read(), n = selected, file = files[n];
    if (!file) { say(fileName(n) + " is empty."); return; }
    ask("pocket-bazaar-slot-load", "Load " + fileName(n) + "? The stall on screen is replaced; save it to a file first if you want to keep it.", "Load", true, function () {
      var state = JSON.parse(JSON.stringify(file.state));
      var days = currentState().market_days;                 // Daily Market results belong to their dates: keep them
      if (days) state.market_days = Object.assign({}, state.market_days || {}, days);
      window.PocketBazaarApp.engine.loadState(window.pyodide.toPy(state));
      draw(false);
      say("Loaded " + fileName(n) + ".");
    });
  }
  function remove() {
    var n = selected;
    if (!read()[n]) return;
    ask("pocket-bazaar-slot-delete", "Delete " + fileName(n) + "? This cannot be undone.", "Delete", false, function () {
      var files = read();
      files[n] = null;
      write(files);
      draw(true);
      say("Deleted " + fileName(n) + ".");
    });
  }

  function command(box, label, go, off) {
    var b = document.createElement("button");
    b.type = "button";
    b.textContent = label;
    b.disabled = off;
    b.dataset.command = label.split(" ")[0].toLowerCase();
    b.addEventListener("click", go);
    box.appendChild(b);
  }

  function draw(focus) {
    var body = document.getElementById("slots-body");
    if (!body) return;
    var ready = Boolean(window.PocketBazaarApp && window.PocketBazaarApp.engine && pbPcView());
    var note = document.getElementById("slots-note") ? document.getElementById("slots-note").textContent : "";
    body.textContent = "";
    var list = document.createElement("div");
    list.className = "slot-list";
    list.setAttribute("role", "listbox");
    list.setAttribute("aria-label", "Saved stall files");
    var files = read();
    files.forEach(function (file, n) {
      var row = document.createElement("button");
      row.type = "button";
      row.className = "slot-row";
      row.setAttribute("role", "option");
      row.setAttribute("aria-selected", String(n === selected));
      row.tabIndex = n === selected ? 0 : -1;
      row.appendChild(thumb(file));
      var cells = [["slot-file", fileName(n)], ["slot-coins", file ? (Number(file.coins) || 0) + " coins" : "empty"],
                   ["slot-day", file ? "Day " + (Number(file.day) || 1) : ""], ["slot-date", file ? (file.open ? "mid-day, " : "") + String(file.saved) : ""]];
      cells.forEach(function (c) {
        var cell = document.createElement("span");
        cell.className = c[0];
        cell.textContent = c[1];
        row.appendChild(cell);
      });
      row.addEventListener("click", function () { if (selected !== n) { selected = n; draw(true); } });
      row.addEventListener("dblclick", function () { selected = n; if (read()[n]) loadIt(); else saveHere(); });
      list.appendChild(row);
    });
    list.addEventListener("keydown", function (e) {
      var by = { ArrowUp: -1, ArrowDown: 1 }[e.key];
      if (by) { selected = (selected + by + COUNT) % COUNT; draw(true); }
      else if (e.key === "Enter") { if (read()[selected]) loadIt(); else saveHere(); }
      else if (e.key === "Delete" || e.key === "Backspace") remove();
      else return;
      e.preventDefault();
      e.stopPropagation();
    });
    body.appendChild(list);
    var bar = document.createElement("div");
    bar.className = "slot-commands";
    command(bar, "Load", loadIt, !ready || !files[selected]);
    command(bar, "Save here", saveHere, !ready);
    command(bar, "Delete", remove, !files[selected]);
    body.appendChild(bar);
    var help = document.createElement("p");
    help.className = "note";
    help.textContent = "Arrow keys choose a file, Enter loads it (or saves into an empty one), Delete removes it. Double-click works too. Files stay on this computer.";
    body.appendChild(help);
    var out = document.createElement("p");
    out.id = "slots-note";
    out.setAttribute("role", "status");
    out.textContent = note;
    body.appendChild(out);
    if (focus) list.children[selected].focus({ preventScroll: true });
  }

  document.addEventListener("DOMContentLoaded", function () {
    var toggle = document.getElementById("slots-toggle-button"), panel = document.getElementById("slots-panel");
    if (!toggle || !panel) return;
    toggle.hidden = false;
    toggle.addEventListener("click", function () { if (panel.hidden) return;
      say("");
      draw(false);
      setTimeout(function () { var row = panel.querySelector('.slot-row[tabindex="0"]'); if (row) row.focus({ preventScroll: true }); }, 50);   // after the window takes focus
    });
  });
})();
