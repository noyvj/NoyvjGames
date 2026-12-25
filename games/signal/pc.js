/* Signal, Desktop boot only (loaded by pc.html). The guided tutorial for the Desktop layout: the Classic
   walkthrough points at sections the Desktop layout rearranges (the status line becomes readout chips, the
   tool toggle and answer buttons move to a side column). index.html uses these steps when they exist
   (window.SIGNAL_PC_TUTORIAL_STEPS) and its own otherwise. */
window.SIGNAL_PC_TUTORIAL_STEPS = [
  {
    title: "Welcome to Signal",
    text: "Hidden transmitters are broadcasting somewhere on this grid. You can only listen at a few tiles, and each listen returns one number: the summed signal of every transmitter at that tile. This walkthrough covers the Desktop layout. Skip it any time, and reopen it later from the Menu (or press Escape).",
  },
  {
    selector: "#pc-readouts",
    title: "Your puzzle at a glance",
    text: "The chips show which puzzle you are on, how many pings you have left, par (how many pings a solver needed) and how many markers you have placed against how many transmitters there are. The mode tabs above the grid switch between the Easy and Hard dailies, the archive of past days and endless practice.",
  },
  {
    selector: "#board",
    title: "Ping a tile",
    text: "Click a tile to ping it, or move with the arrow keys and press Enter (or type a column letter and a row number, like D4, to jump). Each ping spends one from your budget. Nothing broadcasts from the outer ring. A single transmitter reads its radius minus the distance, and nothing beyond that, so a 5 could be one close transmitter or several far ones.",
  },
  {
    selector: "#waterfall-section",
    title: "Read the number",
    text: "Every reading appears here in the order you pinged. The number, the bar glyph and the fill height all say the same thing, so you never need colour to read them. Compare readings to work out where the transmitters must be: tiles your readings have ruled out are hatched in Easy.",
  },
  {
    selector: "#tool-toggle-button",
    title: "Mark your suspects",
    text: "Switch the tool to Mark (or press Space on a tile, or Shift+click it) to drop a diamond where you think a transmitter is. You need exactly one marker per transmitter. Right-click (or P) leaves a pencil note that does not count; Ctrl+Z and Ctrl+Y step back and forward. Hold Space to see how far your pings reach.",
  },
  {
    selector: "#commit-button",
    title: "Commit",
    text: "When your markers match the transmitter count, commit. Every transmitter must be exactly right to win. Fewer pings than par is the boast. Then copy a spoiler-free result to share.",
  },
  {
    selector: "#pc-menu-button",
    title: "Icons and the Menu",
    text: "The four icons are the Archive of past days, Stats, Achievements and Settings. The Menu (or Escape, when nothing else is open) holds the rest: this tutorial, How to Play, About Signal, What's New, the community leaderboard and feedback. Each opens as a window over the game, and Escape closes the top one.",
  },
  {
    title: "You're ready",
    text: "That's the loop: ping, read, narrow it down, mark, commit. A new daily puzzle goes on the air every UTC midnight, and endless practice has bigger boards if you want more. Good luck.",
  },
];

// The Desktop layout is for wide windows, so the shared mobile dock (which would lift the answer buttons
// out of the side column into a fixed bar below 640px, and drop them back in the wrong place on widening)
// is switched off here. shared/mobile-dock.js assigns window.MobileDock after this file runs; the setter
// below keeps this inert stand-in in its place.
Object.defineProperty(window, "MobileDock", { configurable: true, get() { return { init() {} }; }, set() {} });

// Hover preview for R4-SIPC-1
(function () {
  var preview = document.createElement("div");
  preview.id = "hover-preview";
  preview.hidden = true;
  // pc.js loads in <head>, before the body exists and before the shell builds #pc-stage, so wait for "load".
  window.addEventListener("load", function () { document.body.appendChild(preview); });

  function updatePreview(cell) {
    var activeBtn = document.querySelector("#mode-tabs button[aria-pressed='true']");
    var r = 4;
    if (activeBtn) {
      var mode = activeBtn.getAttribute("data-mode-tab");
      if (mode === "wide") r = 5;
      else if (mode === "bigsky") r = 6;
    }
    var lines = [];
    for (var d = 0; d <= r; d++) {
      var val = Math.max(0, r - d);
      lines.push("d" + d + ": +" + val);
    }
    preview.innerHTML = lines.join("<br>");

    var rect = cell.getBoundingClientRect();
    var stage = document.querySelector("#pc-stage");
    if (stage) {
      var stageRect = stage.getBoundingClientRect();
      preview.style.left = (rect.right - stageRect.left + 8) + "px";
      preview.style.top = (rect.top - stageRect.top) + "px";
    }
    preview.hidden = false;
  }

  function hidePreview() {
    preview.hidden = true;
  }

  window.addEventListener("load", function () {
    var stage = document.querySelector("#pc-stage");
    if (!stage) return;
    stage.addEventListener("mouseover", function (e) {
      var cell = e.target.closest(".cell");
      if (cell) updatePreview(cell);
    });
    stage.addEventListener("mouseout", function (e) {
      var cell = e.target.closest(".cell");
      if (cell && !stage.contains(e.relatedTarget)) hidePreview();
    });
  });
})();

// R4-SIPC-6: Archive hover previews
(function () {
  var preview = null;
  var MODE_SIZES = { easy: "9×9", hard: "9×9", wide: "13×13", bigsky: "15×15" };

  function showPreview(dayEl) {
    if (!preview) {
      preview = document.createElement("div");
      preview.className = "cal-hover-preview";
      dayEl.appendChild(preview);
    }
    var date = dayEl.getAttribute("data-date") || "";
    var mode = (dayEl.getAttribute("data-mode") || "").toLowerCase();
    var result = (dayEl.getAttribute("data-result") || "").toLowerCase();
    var lines = [];
    if (date) lines.push(date);
    if (mode) {
      var size = MODE_SIZES[mode] || "?×?";
      lines.push(size + " " + mode.charAt(0).toUpperCase() + mode.slice(1));
    }
    if (result) {
      var resText = result === "won" ? "✔ Won" : result === "lost" ? "✖ Lost" : result === "in-progress" ? "… In progress" : "";
      if (resText) lines.push(resText);
    }
    preview.textContent = lines.join(" • ");
    preview.hidden = false;
  }

  function hidePreview() {
    if (preview && preview.parentNode) {
      preview.parentNode.removeChild(preview);
    }
    preview = null;
  }

  window.addEventListener("load", function () {
    var grid = document.getElementById("calendar-grid");
    if (!grid) return;

    grid.addEventListener("mouseover", function (e) {
      var day = e.target.closest(".cal-day");
      if (day) showPreview(day);
    });
    grid.addEventListener("mouseout", function (e) {
      var day = e.target.closest(".cal-day");
      if (day && !grid.contains(e.relatedTarget)) hidePreview();
    });
  });
})();

// R4-SIPC-7: Mouse-wheel zoom and drag pan for large boards (PC view)
(function () {
  var board = document.getElementById("board");
  if (!board) return;
  var wrap = board.parentElement;
  var SCALE_KEY = "signal-zoom-scale";
  var PAN_X_KEY = "signal-zoom-x";
  var PAN_Y_KEY = "signal-zoom-y";

  function getScale() {
    var v = parseFloat(localStorage.getItem(SCALE_KEY));
    return (!isNaN(v) && v >= 0.5 && v <= 3.0) ? v : 1.0;
  }
  function getX() {
    var v = parseFloat(localStorage.getItem(PAN_X_KEY));
    return isNaN(v) ? 0 : v;
  }
  function getY() {
    var v = parseFloat(localStorage.getItem(PAN_Y_KEY));
    return isNaN(v) ? 0 : v;
  }

  var s = getScale();
  var x = getX();
  var y = getY();
  board.style.transform = "translate(" + x + "px, " + y + "px) scale(" + s + ")";

  function applyTransform() {
    board.style.transform = "translate(" + x + "px, " + y + "px) scale(" + s + ")";
  }

  function recentre() {
    s = 1.0; x = 0; y = 0;
    applyTransform();
    localStorage.setItem(SCALE_KEY, "1");
    localStorage.setItem(PAN_X_KEY, "0");
    localStorage.setItem(PAN_Y_KEY, "0");
  }

  // Wheel zoom
  wrap.addEventListener("wheel", function (e) {
    if (document.documentElement.getAttribute("data-reduced-motion") === "true") return;
    e.preventDefault();
    var delta = e.deltaY > 0 ? 0.9 : 1.1;
    var newS = Math.max(0.5, Math.min(3.0, s * delta));
    var rect = wrap.getBoundingClientRect();
    var cx = e.clientX - rect.left - rect.width / 2;
    var cy = e.clientY - rect.top - rect.height / 2;
    x += (cx - x) * (1 - newS / s);
    y += (cy - y) * (1 - newS / s);
    s = newS;
    applyTransform();
    localStorage.setItem(SCALE_KEY, s.toFixed(3));
    localStorage.setItem(PAN_X_KEY, x.toFixed(2));
    localStorage.setItem(PAN_Y_KEY, y.toFixed(2));
  }, { passive: false });

  // Drag pan
  var dragging = false;
  var startX, startY, startPanX, startPanY;
  wrap.addEventListener("mousedown", function (e) {
    if (document.documentElement.getAttribute("data-reduced-motion") === "true") return;
    if (e.button !== 0) return;
    dragging = true;
    startX = e.clientX;
    startY = e.clientY;
    startPanX = x;
    startPanY = y;
    wrap.classList.add("grabbing");
  });
  document.addEventListener("mousemove", function (e) {
    if (!dragging) return;
    x = startPanX + (e.clientX - startX);
    y = startPanY + (e.clientY - startY);
    applyTransform();
    localStorage.setItem(PAN_X_KEY, x.toFixed(2));
    localStorage.setItem(PAN_Y_KEY, y.toFixed(2));
  });
  document.addEventListener("mouseup", function () {
    if (dragging) {
      dragging = false;
      wrap.classList.remove("grabbing");
    }
  });

  // Recentre key 'R' or double-click
  document.addEventListener("keydown", function (e) {
    if ((e.key === "r" || e.key === "R") && !e.ctrlKey && !e.altKey && !e.metaKey) {
      var target = e.target;
      if (target.closest("#pc-stage")) recentre();
    }
  });
  wrap.addEventListener("dblclick", function () {
    recentre();
  });
})();

// R4-SIPC-9: a held mouse button sweeps markers across tiles (Mark tool, or with Shift). The first tile decides whether the
// stroke places or lifts markers; every change goes through the engine, so it is saved and can be undone.
(function () {
  // listens on the document: this script runs in <head>, before the board exists
  var start = null, place = true, done = null, swept = false;

  function marked(cell) {
    var A = window.SignalPage, r = +cell.getAttribute("data-r"), c = +cell.getAttribute("data-c");
    return A.view.marks.some(function (m) { return m[0] === r && m[1] === c; });
  }
  function keyOf(cell) { return cell.getAttribute("data-r") + "," + cell.getAttribute("data-c"); }
  function paint(cell) {
    var key = keyOf(cell);
    if (done[key]) return;
    done[key] = true;
    if (marked(cell) !== place) {
      window.SignalPage.act({ action: "mark", r: +cell.getAttribute("data-r"), c: +cell.getAttribute("data-c") });
    }
  }

  document.addEventListener("mousedown", function (e) {
    var A = window.SignalPage, cell = e.target.closest && e.target.closest("#board .cell");
    start = null; swept = false;
    if (e.button !== 0 || !cell || !A || !A.view || A.view.status !== "inprogress") return;
    if (A.tool !== "mark" && !e.shiftKey) return;   // in ping mode a drag must not mark, and a click still pings
    e.preventDefault();
    start = cell; done = {}; place = !marked(cell);
  });

  document.addEventListener("mouseover", function (e) {
    if (!start || !(e.buttons & 1)) return;
    var cell = e.target.closest && e.target.closest("#board .cell");
    if (!cell || (!swept && keyOf(cell) === keyOf(start))) return;
    if (!swept) {
      swept = true;
      var first = document.querySelector('#board .cell[data-r="' + start.getAttribute("data-r") + '"][data-c="' + start.getAttribute("data-c") + '"]');
      paint(first || start);
    }
    paint(cell);
  });

  document.addEventListener("mouseup", function () {
    start = null;
    setTimeout(function () { swept = false; }, 0);
  });
  // a stroke that ends back on its first tile would otherwise also count as a click there and undo it
  document.addEventListener("click", function (e) {
    if (swept && e.target.closest && e.target.closest("#board")) { e.stopPropagation(); e.preventDefault(); }
  }, true);
})();

// R4-SIPC-8: Shift ruler line
(function () {
  var overlay = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  overlay.id = "ruler-overlay";
  overlay.innerHTML = '<line id="ruler-line" x1="0" y1="0" x2="0" y2="0" />' +
                      '<text id="ruler-label" x="0" y="0"></text>';
  window.addEventListener("load", function () {
    var stage = document.getElementById("pc-stage");
    if (stage) stage.appendChild(overlay);
  });

  function getCellCenter(cell) {
    var rect = cell.getBoundingClientRect();
    return { x: rect.left + rect.width / 2, y: rect.top + rect.height / 2 };
  }

  function updateRuler() {
    var cursor = document.querySelector("#board .cursor, #board .active, #board .cell[aria-current='true']");
    if (!cursor) return;
    var pings = Array.from(document.querySelectorAll("#board .cell:has(.cell-num)"));
    if (pings.length === 0) return;

    var cRect = getCellCenter(cursor);
    var board = document.getElementById("board");
    var n = parseInt(board.style.getPropertyValue("--n") || "9", 10);
    var cols = n + 1; // includes axis column
    var cells = Array.from(board.querySelectorAll(".cell"));
    var cursorIdx = cells.indexOf(cursor);
    var r1 = Math.floor(cursorIdx / cols);
    var c1 = cursorIdx % cols;
    var cursorReading = parseInt(cursor.querySelector(".cell-num")?.textContent || "0", 10);

    var nearest = null;
    var minDist = Infinity;
    var diff = 0;

    for (var i = 0; i < pings.length; i++) {
      var pIdx = cells.indexOf(pings[i]);
      var r2 = Math.floor(pIdx / cols);
      var c2 = pIdx % cols;
      var manhattan = Math.abs(r1 - r2) + Math.abs(c1 - c2);
      if (manhattan < minDist) {
        minDist = manhattan;
        nearest = pings[i];
        diff = Math.abs(cursorReading - parseInt(pings[i].querySelector(".cell-num")?.textContent || "0", 10));
      }
    }

    if (!nearest) return;

    var nRect = getCellCenter(nearest);
    overlay.classList.add("active");
    document.getElementById("ruler-line").setAttribute("x1", cRect.x);
    document.getElementById("ruler-line").setAttribute("y1", cRect.y);
    document.getElementById("ruler-line").setAttribute("x2", nRect.x);
    document.getElementById("ruler-line").setAttribute("y2", nRect.y);

    var label = "d=" + minDist;
    if (cursorReading !== 0 || parseInt(nearest.querySelector(".cell-num").textContent, 10) !== 0) {
      label += " | Δ=" + diff;
    }
    var textEl = document.getElementById("ruler-label");
    textEl.textContent = label;
    textEl.setAttribute("x", (cRect.x + nRect.x) / 2);
    textEl.setAttribute("y", (cRect.y + nRect.y) / 2 - 5);
    textEl.setAttribute("text-anchor", "middle");
    textEl.setAttribute("dominant-baseline", "middle");
  }

  document.addEventListener("keydown", function (e) {
    if (e.key === "Shift") updateRuler();
  });
  document.addEventListener("keyup", function (e) {
    if (e.key === "Shift") overlay.classList.remove("active");
  });
})();

// R4-SIPC-10: History panel beside the board
(function () {
  var panel = document.createElement("div");
  panel.id = "history-panel";
  panel.className = "history-panel";
  panel.innerHTML = '<h3>History</h3><div id="hist-streak" class="history-chart"></div><div id="hist-par" class="history-chart"></div>';

  function render() {
    var stateStr = localStorage.getItem("signal:state");
    if (!stateStr) return;
    try {
      var state = JSON.parse(stateStr);
      var mode = (document.querySelector("#mode-tabs button[aria-pressed='true']") || {}).getAttribute("data-mode-tab") || "easy";
      var days = state.days || {};
      var showStreaks = !!(state.settings && state.settings.show_streaks);
      var streak = 0;
      var counting = true;
      var parBars = "";

      // Newest day first; a day counts as won/lost when its record for this mode is finished.
      for (var i = 0; i < 7; i++) {
        var d = new Date();
        d.setDate(d.getDate() - i);
        var ds = d.toISOString().split("T")[0];
        var rec = days[ds + ":" + mode];
        var res = rec && rec.kind === "daily" ? rec.result : null;
        if (counting) {
          if (res === "won") streak++; else if (res === "lost") counting = false;
        }
        var cls = res === "won" ? "won" : res === "lost" ? "lost" : "empty";
        var word = res === "won" ? "won" : res === "lost" ? "not solved" : "not played";
        parBars += '<span class="hist-bar ' + cls + '" title="' + ds + ": " + word + '"></span>';
      }

      document.getElementById("hist-streak").textContent = showStreaks ? "Daily run: " + streak + " won in a row" : "Last seven days (each bar is one daily puzzle)";
      document.getElementById("hist-par").innerHTML = parBars;
    } catch(e) {}
  }

  window.addEventListener("load", function () {
    var side = document.getElementById("pc-side") || document.querySelector("#pc-body");
    if (side) side.appendChild(panel);
    render();
    
    // Update when mode tabs change
    document.addEventListener("click", function(e) {
      if (e.target.closest("[data-mode-tab]")) render();
    });
  });
})();

// R4-SIPC-2 + R4-SIPC-4: pencil "maybe" notes (right-click, or P on a tile) and Ctrl+Z / Ctrl+Y for markers and notes, with a
// visible move history. Notes are this device's thinking aid: kept in localStorage per puzzle, never sent to the engine or the
// save. The history lasts for this visit. Marker steps are read off the engine's view after each board redraw, so clicks, keys
// and "Clear markers" are all caught; undoing one just toggles the same tile again.
(function () {
  var PENCIL_KEY = "signal:pencil";
  var MAX_STEPS = 200, MAX_PUZZLES = 40;
  var histories = {};      // puzzle key -> { steps: [], at: 0, marks: [] }
  var current = null;      // puzzle key on screen
  var panel = null, list = null, undoButton = null, redoButton = null, listEmpty = null;

  function page() { return window.SignalPage; }
  function keyOf(view) {
    var s = view.session;
    return s.type === "practice" ? "practice:" + s.code : s.date + ":" + s.mode;
  }
  function tile(k) { var p = k.split(","); return String.fromCharCode(65 + Number(p[1])) + (Number(p[0]) + 1); }
  function markKeys(view) { return view.marks.map(function (m) { return m[0] + "," + m[1]; }); }

  function allNotes() {
    try {
      var data = JSON.parse(localStorage.getItem(PENCIL_KEY) || "{}");
      return data && typeof data === "object" && !Array.isArray(data) ? data : {};
    } catch (e) { return {}; }
  }
  function notes(key) {
    var found = allNotes()[key];
    return Array.isArray(found) ? found.filter(function (k) { return /^\d+,\d+$/.test(k); }) : [];
  }
  function saveNotes(key, values) {
    var data = allNotes();
    delete data[key];
    if (values.length) data[key] = values;
    var keys = Object.keys(data);
    while (keys.length > MAX_PUZZLES) delete data[keys.shift()];
    try { localStorage.setItem(PENCIL_KEY, JSON.stringify(data)); } catch (e) { /* notes are a convenience */ }
  }

  function history() { return histories[current]; }
  function push(step) {
    var h = history();
    h.steps.length = h.at;
    h.steps.push(step);
    if (h.steps.length > MAX_STEPS) h.steps.shift();
    h.at = h.steps.length;
  }

  function paint() {
    var set = current ? notes(current) : [];
    var cells = document.querySelectorAll("#board .cell");
    for (var i = 0; i < cells.length; i++) {
      var has = set.indexOf(cells[i].getAttribute("data-r") + "," + cells[i].getAttribute("data-c")) !== -1;
      cells[i].classList.toggle("maybe", has);
      var label = (cells[i].getAttribute("aria-label") || "").replace(/, pencil note$/, "");
      cells[i].setAttribute("aria-label", label + (has ? ", pencil note" : ""));
    }
  }

  function sync() {
    var A = page();
    if (!A || !A.view) return;
    var key = keyOf(A.view);
    var marks = markKeys(A.view);
    current = key;
    var h = histories[key] || (histories[key] = { steps: [], at: 0, marks: marks });
    var added = marks.filter(function (k) { return h.marks.indexOf(k) === -1; });
    var removed = h.marks.filter(function (k) { return marks.indexOf(k) === -1; });
    h.marks = marks;
    if (added.length || removed.length) push({ kind: "mark", add: added, remove: removed });
    paint();
    renderList();
  }

  function describe(step) {
    var what = step.kind === "mark" ? "marker" : "pencil note";
    var parts = [];
    if (step.add.length) parts.push(what + " on " + step.add.map(tile).join(", "));
    if (step.remove.length) parts.push("removed " + what + " " + step.remove.map(tile).join(", "));
    var text = parts.join("; ");
    return text.charAt(0).toUpperCase() + text.slice(1);
  }

  function setNote(k, on) {
    var values = notes(current).filter(function (v) { return v !== k; });
    if (on) values.push(k);
    saveNotes(current, values);
  }

  function togglePencil(cell) {
    sync();
    if (!current) return;
    var k = cell.getAttribute("data-r") + "," + cell.getAttribute("data-c");
    var on = notes(current).indexOf(k) === -1;
    setNote(k, on);
    push(on ? { kind: "pencil", add: [k], remove: [] } : { kind: "pencil", add: [], remove: [k] });
    paint();
    renderList();
    page().setMessage((on ? "Pencil note on " : "Removed the pencil note on ") + tile(k) + ". It does not count as an answer.");
  }

  // Applies one step, or its inverse. Returns false (and changes nothing) when it cannot be done now.
  function apply(step, inverse) {
    var A = page();
    var add = inverse ? step.remove : step.add;
    var remove = inverse ? step.add : step.remove;
    if (step.kind === "pencil") {
      remove.forEach(function (k) { setNote(k, false); });
      add.forEach(function (k) { setNote(k, true); });
      paint();
      return true;
    }
    if (!A.engineReady) { A.setMessage("Receiver warming up... try again in a moment."); return false; }
    if (A.view.status !== "inprogress") { A.setMessage("This puzzle is finished, so its markers stay as they are."); return false; }
    function toggle(k, wanted) {
      if ((markKeys(A.view).indexOf(k) !== -1) === wanted) return;
      var p = k.split(",");
      A.act({ action: "mark", r: Number(p[0]), c: Number(p[1]) });   // applied at once: the engine is ready
    }
    remove.forEach(function (k) { toggle(k, false); });
    add.forEach(function (k) { toggle(k, true); });
    history().marks = markKeys(A.view);
    return true;
  }

  function move(back) {
    sync();
    var h = history();
    if (!h) return false;
    if (back ? h.at === 0 : h.at === h.steps.length) { page().setMessage(back ? "Nothing to undo." : "Nothing to redo."); return false; }
    var step = h.steps[back ? h.at - 1 : h.at];
    if (!apply(step, back)) return false;
    h.at += back ? -1 : 1;
    page().setMessage((back ? "Undid: " : "Redid: ") + describe(step) + ".");
    renderList();
    return true;
  }

  function renderList() {
    if (!panel) return;
    var h = current ? history() : null;
    var steps = h ? h.steps : [];
    list.textContent = "";
    steps.forEach(function (step, i) {
      var li = document.createElement("li");
      var b = document.createElement("button");
      b.type = "button";
      b.textContent = describe(step) + (i >= h.at ? " (undone)" : "");
      b.setAttribute("data-step", String(i));
      b.title = "Go to just after this move";
      if (i >= h.at) li.className = "undone";
      if (i === h.at - 1) b.setAttribute("aria-current", "step");
      li.appendChild(b);
      list.appendChild(li);
    });
    listEmpty.hidden = steps.length > 0;
    undoButton.disabled = !h || h.at === 0;
    redoButton.disabled = !h || h.at === steps.length;
    list.scrollTop = list.scrollHeight;
  }

  function typing(node) { return /^(INPUT|TEXTAREA|SELECT)$/.test((node && node.tagName) || "") || Boolean(node && node.isContentEditable); }

  document.addEventListener("keydown", function (e) {
    if (typing(e.target) || e.altKey) return;
    var key = (e.key || "").toLowerCase();
    if ((e.ctrlKey || e.metaKey) && (key === "z" || key === "y")) {
      e.preventDefault();
      move(key === "z" && !e.shiftKey);
      return;
    }
    if (key === "p" && !e.ctrlKey && !e.metaKey && e.target.closest && e.target.closest("#board .cell")) {
      e.preventDefault();
      togglePencil(e.target.closest(".cell"));
    }
  });

  window.addEventListener("load", function () {
    var board = document.getElementById("board");
    var stage = document.getElementById("pc-stage");
    var side = document.getElementById("pc-side");
    if (!board || !stage) return;
    // Capture phase, so the Classic right-click handler (a real marker) on the board does not also run here.
    stage.addEventListener("contextmenu", function (e) {
      var cell = e.target.closest(".cell");
      if (!cell) return;
      e.preventDefault();
      e.stopPropagation();
      togglePencil(cell);
    }, true);
    panel = document.createElement("section");
    panel.id = "move-history";
    panel.setAttribute("aria-label", "Move history");
    panel.innerHTML = '<h3>Move history</h3><div class="move-buttons">' +
      '<button type="button" id="undo-button" class="secondary" aria-keyshortcuts="Control+Z">Undo (Ctrl+Z)</button>' +
      '<button type="button" id="redo-button" class="secondary" aria-keyshortcuts="Control+Y">Redo (Ctrl+Y)</button></div>' +
      '<p class="move-empty">No moves yet. Markers and pencil notes (right-click a tile, or P) are listed here.</p><ol></ol>';
    (side || stage).appendChild(panel);
    list = panel.querySelector("ol");
    listEmpty = panel.querySelector(".move-empty");
    undoButton = panel.querySelector("#undo-button");
    redoButton = panel.querySelector("#redo-button");
    undoButton.addEventListener("click", function () { move(true); });
    redoButton.addEventListener("click", function () { move(false); });
    list.addEventListener("click", function (e) {
      var b = e.target.closest("[data-step]");
      if (!b) return;
      var target = Number(b.getAttribute("data-step")) + 1;
      var h = history();
      while (h.at > target && move(true)) { /* step back */ }
      while (h.at < target && move(false)) { /* step forward */ }
    });
    new MutationObserver(sync).observe(board, { childList: true });
    sync();
  });
})();

// R4-SIPC-5: hold Space to overlay every ping's reach rings on the board (or press the "Reach rings" button to keep them on).
// It draws only what the pings and the radius already say, never where a transmitter is. A tile shows how many non-zero pings
// can hear it; a tile inside the reach of a 0 reading is crossed out; a solid ring is where one transmitter on its own would
// sit, a dashed ring is the edge of that ping's hearing. A quick tap of Space still marks the tile, as before.
(function () {
  var HOLD_MS = 220;
  var SVG = "http://www.w3.org/2000/svg";
  var held = false, pinned = false, down = false, timer = null, downCell = null;
  var button = null, legend = null, summary = null;

  function page() { return window.SignalPage; }
  function shown() { return held || pinned; }

  function clear() {
    var old = document.querySelectorAll("#board .reach-ring-layer, #board .reach-badge");
    for (var i = 0; i < old.length; i++) old[i].remove();
    var cells = document.querySelectorAll("#board .cell");
    for (var j = 0; j < cells.length; j++) cells[j].classList.remove("reach-none", "reach-best", "reach-some");
  }

  function diamond(svg, cell, d, cls) {
    var x = cell.offsetLeft + cell.offsetWidth / 2;
    var y = cell.offsetTop + cell.offsetHeight / 2;
    var gap = parseFloat(getComputedStyle(cell.parentNode).columnGap) || 0;
    var w = (d + 0.5) * (cell.offsetWidth + gap);
    var h = (d + 0.5) * (cell.offsetHeight + gap);
    var shape = document.createElementNS(SVG, "polygon");
    shape.setAttribute("points", [x, y - h, x + w, y, x, y + h, x - w, y].join(" "));
    shape.setAttribute("class", cls);
    svg.appendChild(shape);
  }

  function draw() {
    clear();
    if (legend) legend.hidden = !shown();
    var A = page();
    var board = document.getElementById("board");
    if (!shown() || !A || !A.view || !board) { if (summary) summary.textContent = ""; return; }
    var radius = A.view.board.radius;
    var pings = A.view.pings;
    if (!pings.length) { summary.textContent = "Ping a tile first: there are no readings to draw yet."; return; }
    var svg = document.createElementNS(SVG, "svg");
    svg.setAttribute("class", "reach-ring-layer");
    svg.setAttribute("aria-hidden", "true");
    var cells = Array.prototype.slice.call(board.querySelectorAll(".cell"));
    var best = 0;
    var counts = cells.map(function (cell) {
      var r = Number(cell.getAttribute("data-r")), c = Number(cell.getAttribute("data-c"));
      var n = A.view.board.n;
      if (r === 0 || c === 0 || r === n - 1 || c === n - 1) return -1;       // nothing broadcasts from the outer ring
      var heard = 0, silent = false;
      pings.forEach(function (p) {
        if (Math.abs(p.r - r) + Math.abs(p.c - c) >= radius) return;
        if (p.v === 0) silent = true; else heard += 1;
      });
      if (silent) return 0;
      if (heard > best) best = heard;
      return heard || -1;
    });
    var bestTiles = [];
    cells.forEach(function (cell, i) {
      var count = counts[i];
      if (count === 0) cell.classList.add("reach-none");
      if (count < 0) return;
      var badge = document.createElement("span");
      badge.className = "reach-badge";
      badge.setAttribute("aria-hidden", "true");
      badge.textContent = count === 0 ? "\u2715" : String(count);
      cell.appendChild(badge);
      if (count > 0) cell.classList.add("reach-some");
      if (count === best && best > 0) {
        cell.classList.add("reach-best");
        bestTiles.push(String.fromCharCode(65 + Number(cell.getAttribute("data-c"))) + (Number(cell.getAttribute("data-r")) + 1));
      }
    });
    pings.forEach(function (p) {
      var cell = board.querySelector('.cell[data-r="' + p.r + '"][data-c="' + p.c + '"]');
      if (!cell) return;
      diamond(svg, cell, radius - 1, p.v === 0 ? "reach-edge reach-zero" : "reach-edge");
      if (p.v > 0 && p.v <= radius) diamond(svg, cell, radius - p.v, "reach-exact");
    });
    board.appendChild(svg);
    summary.textContent = best
      ? "Heard by the most pings (" + best + "): " + bestTiles.slice(0, 8).join(", ") + (bestTiles.length > 8 ? " and " + (bestTiles.length - 8) + " more" : "") + "."
      : "No ping has heard anything yet. Crossed tiles cannot hold a transmitter.";
  }

  function setPinned(on) {
    pinned = on;
    if (button) button.setAttribute("aria-pressed", String(on));
    draw();
  }

  function blocked() {
    return Boolean(document.querySelector(".pc-window-frame:not([hidden]), #opening-screen, #confirm-dialog-overlay:not([hidden]), #tutorial-card"));
  }

  function release() {
    clearTimeout(timer);
    down = false;
    if (held) { held = false; draw(); }
  }

  window.addEventListener("keydown", function (e) {
    if (e.key !== " " || e.ctrlKey || e.metaKey || e.altKey) return;
    var t = e.target;
    var cell = t && t.closest ? t.closest("#board .cell") : null;
    if (!cell && t !== document.body && t !== document.documentElement) return;    // buttons and boxes keep their Space
    if (blocked()) return;
    e.preventDefault();
    e.stopPropagation();
    if (down) return;
    down = true;
    downCell = cell;
    timer = setTimeout(function () { held = true; draw(); }, HOLD_MS);
  }, true);

  window.addEventListener("keyup", function (e) {
    if (e.key !== " " || !down) return;
    e.preventDefault();
    e.stopPropagation();
    var tap = !held;
    var cell = downCell;
    release();
    var A = page();
    if (!tap || !cell || !A || !A.view) return;
    if (A.view.status !== "inprogress") { A.setMessage("This puzzle is finished. Open another from the tabs or the archive."); return; }
    A.cursor = { r: Number(cell.getAttribute("data-r")), c: Number(cell.getAttribute("data-c")) };
    A.saveResumeState();
    A.act({ action: "mark", r: A.cursor.r, c: A.cursor.c });
  }, true);

  window.addEventListener("blur", release);
  window.addEventListener("resize", function () { if (shown()) draw(); });

  window.addEventListener("load", function () {
    var board = document.getElementById("board");
    var side = document.getElementById("pc-side");
    if (!board || !side) return;
    button = document.createElement("button");
    button.type = "button";
    button.id = "reach-button";
    button.className = "secondary";
    button.textContent = "Reach rings (hold Space)";
    button.setAttribute("aria-pressed", "false");
    button.addEventListener("click", function () { setPinned(!pinned); });
    legend = document.createElement("p");
    legend.id = "reach-legend";
    legend.hidden = true;
    legend.textContent = "Number: pings that can hear this tile. \u2715: a 0 reading rules it out. Solid ring: where one transmitter alone would be. Dashed ring: how far that ping hears.";
    summary = document.createElement("p");
    summary.id = "reach-summary";
    summary.setAttribute("role", "status");
    side.appendChild(button);
    side.appendChild(legend);
    side.appendChild(summary);
    new MutationObserver(function (changes) {
      // Redraw after the board is rebuilt; ignore the badges and rings this overlay adds itself.
      var rebuilt = changes.some(function (m) {
        return Array.prototype.some.call(m.addedNodes, function (n) { return n.classList && (n.classList.contains("cell") || n.classList.contains("axis")); });
      });
      if (rebuilt && shown()) draw();
    }).observe(board, { childList: true });
  });
})();

// R4-SIPC-3: Readings sheet beside the board (Desktop only; the hidden #readings-sheet section in index.html is moved into
// the side column by the "side" zone in pc-config.json and shown here). It is rebuilt from the page's own #waterfall, which
// app.js redraws in ping order after every engine answer, so it never goes stale and reads no storage.
(function () {
  var sortKey = "order";
  var sortDown = false;
  var sheet = null;
  var body = null;
  var pending = false;
  var clearTimer = null;

  function readings() {
    var out = [];
    var items = document.querySelectorAll("#waterfall .wf-item");
    for (var i = 0; i < items.length; i++) {
      var spans = items[i].querySelectorAll("span");
      var tile = spans[2] ? spans[2].textContent.trim() : "";
      var m = /^([A-Z])(\d+)$/.exec(tile);
      if (!m) continue;
      out.push({ order: i + 1, tile: tile, col: m[1].charCodeAt(0) - 65, row: parseInt(m[2], 10) - 1,
                 value: parseInt(spans[1].textContent, 10), glyph: spans[0].textContent });
    }
    return out;
  }

  function sorted(list) {
    var key = sortKey;
    var dir = sortDown ? -1 : 1;
    return list.slice().sort(function (a, b) {
      var d;
      if (key === "tile") d = a.col - b.col || a.row - b.row;
      else d = a[key] - b[key];
      return (d || a.order - b.order) * dir;
    });
  }

  function render() {
    pending = false;
    if (!sheet) return;
    var list = readings();
    body.textContent = "";
    var empty = sheet.querySelector(".sheet-empty");
    empty.hidden = list.length > 0;
    sorted(list).forEach(function (p) {
      var tr = document.createElement("tr");
      var n = document.createElement("td");
      n.textContent = String(p.order);
      var tileCell = document.createElement("td");
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "sheet-tile";
      btn.textContent = p.tile;
      btn.setAttribute("data-r", String(p.row));
      btn.setAttribute("data-c", String(p.col));
      btn.setAttribute("aria-label", "Show tile " + p.tile + " on the board");
      tileCell.appendChild(btn);
      var v = document.createElement("td");
      v.textContent = p.glyph + " " + p.value;
      tr.appendChild(n);
      tr.appendChild(tileCell);
      tr.appendChild(v);
      body.appendChild(tr);
    });
    var heads = sheet.querySelectorAll("th");
    for (var i = 0; i < heads.length; i++) {
      var b = heads[i].querySelector("[data-sort]");
      heads[i].setAttribute("aria-sort", b.getAttribute("data-sort") === sortKey ? (sortDown ? "descending" : "ascending") : "none");
    }
  }

  function schedule() {
    if (pending) return;
    pending = true;
    Promise.resolve().then(render);
  }

  function highlight(r, c) {
    var cell = document.querySelector('#board .cell[data-r="' + r + '"][data-c="' + c + '"]');
    if (!cell) return;
    var old = document.querySelectorAll("#board .cell.sheet-highlight");
    for (var i = 0; i < old.length; i++) old[i].classList.remove("sheet-highlight");
    cell.classList.add("sheet-highlight");
    clearTimeout(clearTimer);
    clearTimer = setTimeout(function () { cell.classList.remove("sheet-highlight"); }, 2500);
  }

  window.addEventListener("load", function () {
    sheet = document.getElementById("readings-sheet");
    var water = document.getElementById("waterfall");
    if (!sheet || !water) return;
    body = sheet.querySelector("tbody");
    sheet.hidden = false;
    sheet.addEventListener("click", function (e) {
      var sortBtn = e.target.closest("[data-sort]");
      if (sortBtn) {
        var key = sortBtn.getAttribute("data-sort");
        if (key === sortKey) sortDown = !sortDown;
        else { sortKey = key; sortDown = key === "value"; }
        render();
        return;
      }
      var tileBtn = e.target.closest(".sheet-tile");
      if (tileBtn) highlight(tileBtn.getAttribute("data-r"), tileBtn.getAttribute("data-c"));
    });
    new MutationObserver(schedule).observe(water, { childList: true, subtree: true });
    render();
  });
})();
