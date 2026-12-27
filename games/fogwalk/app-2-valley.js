/* Fogwalk, part 2: the valley: the grid of squares, the lantern tools, the landmark list beside it and the keys. Glue only: what a square shows,
   whether a lantern may stand there and what gets catalogued are always the engine's answers. */
(function () {
  "use strict";

  var A = window.FogwalkApp;
  var $ = A.$, el = A.el, setText = A.setText, changed = A.changed, send = A.send, button = A.button;
  var tool = "lantern";
  var focusAt = null;       // the square that holds the grid's one tab stop (null: the gate)
  var lastInfo = "";

  function fx(name) {
    var root = document.documentElement;
    return root.getAttribute("data-fx-" + name) !== "off" && root.getAttribute("data-reduced-motion") !== "true";
  }
  function replay(node, cls) { node.classList.remove(cls); void node.offsetWidth; node.classList.add(cls); }
  function valley() { return A.view ? A.view.valley : null; }
  // The Desktop frame never scrolls as a whole (only its panels do), so only the Classic page is scrolled to what matters.
  function reveal(node, block) {
    if (document.documentElement.getAttribute("data-layout") === "pc" && window.innerWidth >= 960) return;
    node.scrollIntoView({ block: block });
  }
  function cellNode(index) { return $("ground").querySelector('[data-cell="' + index + '"]'); }

  function build(v) {
    var grid = $("ground");
    if (!changed(grid, v.id + ":" + v.n)) return;
    grid.style.setProperty("--n", v.n);
    v.cells.forEach(function (cell) {
      var node = button("cell", undefined, "fogwalk-cell-" + cell.c);
      node.setAttribute("data-cell", cell.c);
      node.setAttribute("data-touch-exempt", "");
      node.tabIndex = -1;
      grid.appendChild(node);
    });
    focusAt = null;
  }

  function renderGrid(v) {
    build(v);
    var gate = 0;
    v.cells.forEach(function (cell) { if (cell.label.indexOf("the gate") !== -1) gate = cell.c; });
    if (focusAt === null || focusAt >= v.cells.length) focusAt = gate;
    v.cells.forEach(function (cell) {
      var node = cellNode(cell.c);
      var cls = "cell " + cell.state + (cell.lamp ? " " + cell.lamp : "") + (cell.open ? " open" : "") + (cell.glimmer ? " has-glimmer" : "");
      if (node.className !== cls) node.className = cls;
      if (node.dataset.art !== cell.svg) { node.dataset.art = cell.svg; node.innerHTML = cell.svg; }   // engine-built SVG only
      node.setAttribute("aria-label", cell.label);
      node.title = cell.label;
      node.tabIndex = cell.c === focusAt ? 0 : -1;
    });
  }

  function renderMarks(v) {
    var list = $("mark-list");
    if (!changed(list, v.id + JSON.stringify(v.marks.map(function (m) { return [m.name, m.found, m.glyph, m.where]; })))) return;
    v.marks.forEach(function (m) {
      var li = el("li", "mark-row" + (m.found ? " found" : ""));
      if (m.art) li.appendChild(A.art("span", "mark-row-art", m.art));
      else li.appendChild(el("span", "mark-row-art unknown", "?"));
      var words = el("span", "mark-row-words");
      words.appendChild(el("strong", null, (m.found ? "✓ " : "") + m.name));
      if (m.rule) words.appendChild(el("span", "note", m.glyph + " " + m.rule_word + ": " + m.rule));
      if (m.where) words.appendChild(el("span", "note", m.where));
      if (m.note) words.appendChild(el("span", "entry-note", m.note));
      li.appendChild(words);
      list.appendChild(li);
    });
  }

  function renderMarksStrip(v) {
    var list = $("star-list");
    if (!changed(list, v.id + v.stars.map(function (s) { return s.on + s.word; }).join())) return;
    v.stars.forEach(function (s) {
      list.appendChild(el("li", s.on ? "on" : "", (s.on ? "★ " : "☆ ") + s.word));
    });
  }

  function renderTable() {
    var v = valley();
    $("table-idle").hidden = Boolean(v);
    $("table-run").hidden = !v;
    if (!v) {
      var btn = $("idle-start-button");
      var next = A.view.stats.next_valley;
      var row;
      A.view.board.forEach(function (r) { if (r.id === next) row = r; });
      btn.hidden = false;
      setText(btn, (A.view.stats.valleys ? "Walk on: " : "Start at: ") + row.title);
      btn.setAttribute("data-valley", next);
      setText($("idle-text"), A.view.stats.valleys === A.view.stats.valleys_total
        ? "Every valley is catalogued. Chart the last squares, or take a Night walk." : "You are at the gate. Choose a valley.");
      return;
    }
    setText($("run-title"), v.name);
    setText($("run-status"), v.found + " of " + v.total + " landmarks · " + v.mapped + "% charted · " +
      v.spare + " of " + v.lanterns + " lanterns in hand · " + v.moves + " set");
    renderGrid(v);
    renderMarks(v);
    renderMarksStrip(v);
    var hint = $("hint-text");
    hint.hidden = !v.hint;
    setText(hint, v.hint);
    var done = $("done-box");
    done.hidden = !v.complete;
    if (v.complete) {
      setText($("done-title"), v.walk ? "Night walk finished" : "Valley catalogued");
      setText($("done-text"), v.walk ? "Every landmark on this walk is found." :
        "All four landmarks are in the book. Chart every square, try the Light step mark, or move on.");
      var next2 = $("done-next-button");
      next2.setAttribute("data-valley", v.next);
      setText(next2, v.walk ? "Next Night walk" : "Next valley");
    }
  }

  // ---- what happens after a move ----
  function ripple(index) {
    var node = cellNode(index);
    if (!node || !fx("ping")) return;
    var ring = el("span", "ripple");
    ring.setAttribute("aria-hidden", "true");
    node.appendChild(ring);
    setTimeout(function () { ring.remove(); }, 1200);
  }

  function after(result, request) {
    if (!result || !result.valley) return;
    var box = $("feedback");
    var quiet = ["open", "difficulty", "leave", "reset"].indexOf(A.lastAction) !== -1;
    setText(box, quiet || A.lastAction === "hint" ? "" : result.message);
    box.className = "feedback" + (result.refused ? " wrong" : "");
    if (result.refused) {
      if (fx("wobble")) replay($("ground"), "wobble");
      A.sound("soft_error");
    } else if (result.done || result.charted) {
      A.sound("success");
    } else if (result.new && result.new.length) {
      A.sound("bell");
      result.valley.marks.forEach(function (m) { if (result.new.indexOf(m.id) !== -1) A.showToast(A.unlocked.length ? $("toast").textContent : "Found: " + m.name); });
    } else if (request.action === "set" || result.moved !== undefined) A.sound("tap");
    if (request.action === "set" && !result.refused) ripple(request.cell);
    if (result.moved !== undefined) ripple(result.moved);
  }

  function act(request) { after(send(request), request); }
  A.act = act;

  A.startValley = function (id) {
    act({ action: "start", valley: id });
    reveal($("table-panel"), "start");
    var v = valley();
    if (!v) return;
    var first = cellNode(focusAt === null ? 0 : focusAt);
    if (first) first.focus({ preventScroll: true });
  };
  A.startWalk = function (id) {
    var v = valley();
    var walk = A.view.stats.walk_in_hand;
    var go = function () { A.startValley(id); };
    if (walk && walk !== id && !(v && v.walk && v.complete)) {
      A.askThen("fogwalk-swap", "A Night walk is already begun. Leave it and take a different one? Its lanterns and map will be forgotten.", "Take the other walk", go);
    } else go();
  };

  function useCell(index, how) {
    var v = valley();
    if (!v) return;
    var cell = v.cells[index];
    focusAt = index;
    if (how === "keep") { act({ action: "pin", cell: index }); return; }
    if (how === "lift" || (how === "lantern" && cell.lamp)) { act({ action: "lift", cell: index }); return; }
    if (how === "look") {
      lastInfo = cell.label;
      setText($("feedback"), cell.label);
      $("feedback").className = "feedback";
      A.announce(cell.label);
      renderGrid(v);
      return;
    }
    act({ action: "set", cell: index });
  }

  function moveFocus(dx, dy) {
    var v = valley();
    var x = focusAt % v.n + dx, y = Math.floor(focusAt / v.n) + dy;
    if (x < 0 || y < 0 || x >= v.n || y >= v.n) return;
    cellNode(y * v.n + x).focus();
  }

  var ARROWS = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };
  var KEYS = { l: "lantern", x: "lift", k: "keep", i: "look" };

  A.wireValley = function () {
    $("ground").addEventListener("click", function (e) {
      var cell = e.target.closest("[data-cell]");
      if (cell) useCell(Number(cell.getAttribute("data-cell")), tool);
    });
    $("ground").addEventListener("focusin", function (e) {
      if (!e.target.hasAttribute("data-cell")) return;
      var old = cellNode(focusAt);
      if (old) old.tabIndex = -1;
      focusAt = Number(e.target.getAttribute("data-cell"));
      e.target.tabIndex = 0;
    });
    $("ground").addEventListener("keydown", function (e) {
      if (ARROWS[e.key]) { e.preventDefault(); moveFocus(ARROWS[e.key][0], ARROWS[e.key][1]); return; }
      var how = KEYS[e.key.toLowerCase()];
      if (!how || e.ctrlKey || e.metaKey || e.altKey || !e.target.hasAttribute("data-cell")) return;
      e.preventDefault();
      useCell(Number(e.target.getAttribute("data-cell")), how);
    });
    document.addEventListener("keydown", function (e) {
      if (e.key.toLowerCase() !== "h" || e.ctrlKey || e.metaKey || e.altKey || !valley()) return;
      var tag = (e.target.tagName || "").toLowerCase();
      if (tag === "input" || tag === "textarea" || tag === "select") return;
      if (document.querySelector("#confirm-dialog-overlay:not([hidden])")) return;
      e.preventDefault();
      act({ action: "hint" });
    });
    $("tool-bar").addEventListener("click", function (e) {
      var btn = e.target.closest("[data-tool]");
      if (!btn) return;
      tool = btn.getAttribute("data-tool");
      $("tool-bar").querySelectorAll("[data-tool]").forEach(function (b) { b.setAttribute("aria-pressed", String(b === btn)); });
    });
    $("hint-button").addEventListener("click", function () { act({ action: "hint" }); });
    $("restart-button").addEventListener("click", function () {
      var v = valley();
      if (!v) return;
      if (v.fresh) { act({ action: "restart" }); return; }
      A.askThen("fogwalk-restart", "Walk this valley again? Your lanterns come back to you. The map, the book and your marks stay.", "Walk again",
        function () { act({ action: "restart" }); });
    });
    $("leave-button").addEventListener("click", function () { act({ action: "leave" }); });
    $("idle-start-button").addEventListener("click", function () { A.startValley($("idle-start-button").getAttribute("data-valley")); });
    $("done-next-button").addEventListener("click", function () {
      var id = $("done-next-button").getAttribute("data-valley");
      A.startValley(id);
    });
  };
  A.renderers.push(renderTable);
})();
