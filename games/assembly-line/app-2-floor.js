/* Assembly Line, part 2: the workshop floor: the squares, the pieces palette, running the line and the parts riding along it, and the keys. Glue only:
   what goes where, what a machine does and whether a line works are always the engine's answers. */
(function () {
  "use strict";

  var A = window.AssemblyLineApp;
  var $ = A.$, el = A.el, setText = A.setText, changed = A.changed, send = A.send, button = A.button;
  var tool = "belt";          // the chosen piece, "erase" or "turn"
  var dir = "auto";
  var focusAt = 0;            // the square that holds the grid's one tab stop
  var riding = [];            // timers of a running replay

  function fx(name) {
    var root = document.documentElement;
    return root.getAttribute("data-fx-" + name) !== "off" && root.getAttribute("data-reduced-motion") !== "true";
  }
  function replay(node, cls) { node.classList.remove(cls); void node.offsetWidth; node.classList.add(cls); }
  function chart() { return A.view ? A.view.chart : null; }
  function follow() { return A.lsGet("assembly-line-follow") !== "false"; }
  // The Desktop frame never scrolls as a whole (only its panels do), so only the Classic page is scrolled to what matters.
  function reveal(node, block) {
    if (document.documentElement.getAttribute("data-layout") === "pc" && window.innerWidth >= 960) return;
    node.scrollIntoView({ block: block });
  }
  function square(c) { return $("floor").querySelector('[data-cell="' + c + '"]'); }

  // ---- the floor ----
  function buildFloor(c) {
    var floor = $("floor");
    if (!changed(floor, c.id + ":" + c.w + "x" + c.h)) return;
    floor.style.setProperty("--w", c.w);
    floor.parentNode.style.setProperty("--w", c.w);
    for (var i = 0; i < c.w * c.h; i++) {
      var cell = button("cell", undefined, "assembly-line-cell-" + i);
      cell.setAttribute("data-cell", i);
      cell.setAttribute("data-touch-exempt", "");
      cell.tabIndex = -1;
      cell.appendChild(el("span", "cell-art"));
      cell.appendChild(el("span", "cell-item"));
      floor.appendChild(cell);
    }
    focusAt = 0;
  }

  function renderSquares(c) {
    var stuck = c.preview && !c.preview.ok ? c.preview.cell : null;
    var report = A.view.report;
    if (report && !report.ok) stuck = report.cell;
    var hinted = A.view.hint_cells || [];
    c.squares.forEach(function (s) {
      var cell = square(s.cell);
      var cls = "cell " + s.kind + (s.kind === "piece" && s.part ? " tail" : "") + (s.cell === stuck ? " stuck" : "") +
        (hinted.indexOf(s.cell) !== -1 ? " hinted" : "");
      if (cell.className !== cls) cell.className = cls;
      var art = cell.firstChild;
      if (art.dataset.sig !== s.art) { art.dataset.sig = s.art; art.innerHTML = s.art; }          // engine-built SVG only
      var item = cell.lastChild;
      var itemArt = s.item ? s.item.art : "";
      if (item.dataset.sig !== itemArt) { item.dataset.sig = itemArt; item.innerHTML = itemArt; }
      var label = s.label + (s.item ? ", carries a " + s.item.name : "") + (s.cell === stuck ? ", the line stops here" : "");
      if (cell.getAttribute("aria-label") !== label) { cell.setAttribute("aria-label", label); cell.title = label; }
    });
    var keep = square(focusAt) || square(0);
    $("floor").querySelectorAll('[tabindex="0"]').forEach(function (n) { if (n !== keep) n.tabIndex = -1; });
    if (keep) keep.tabIndex = 0;
  }

  // ---- the palette ----
  function renderPalette(c) {
    var box = $("palette");
    var ids = c.tools.map(function (t) { return t.id; });
    if (tool !== "erase" && tool !== "turn" && ids.indexOf(tool) === -1) tool = ids[0];
    if (changed(box, c.id + ":" + ids.join())) {
      var entries = c.tools.concat([
        { id: "turn", name: "Turn", about: "Turns the piece you tap.", cost: null },
        { id: "erase", name: "Take up", about: "Removes the piece you tap.", cost: null }]);
      entries.forEach(function (t, i) {
        var btn = button("tool", undefined, "assembly-line-tool-" + t.id);
        btn.setAttribute("data-tool", t.id);
        btn.setAttribute("data-about", t.about);
        if (t.art) btn.appendChild(A.art("span", "tool-art", t.art));
        else btn.appendChild(el("span", "tool-art glyph", t.id === "turn" ? "↻" : "✕"));
        btn.appendChild(el("span", "tool-name", t.name));
        var key = i < 9 && t.art ? String(i + 1) : t.id === "turn" ? "T" : t.id === "erase" ? "0" : "";
        var cost = t.cost === null ? "" : t.cost + (t.cost === 1 ? " coin" : " coins") + (t.span > 1 ? ", " + t.span + " squares" : "");
        btn.appendChild(el("span", "tool-cost", cost));
        if (key) { btn.setAttribute("aria-keyshortcuts", key); btn.setAttribute("data-key", key); }
        box.appendChild(btn);
      });
    }
    var about = "";
    box.querySelectorAll("[data-tool]").forEach(function (b) {
      var on = b.getAttribute("data-tool") === tool;
      b.setAttribute("aria-pressed", String(on));
      if (on) about = b.getAttribute("data-about");
    });
    setText($("tool-about"), about);
  }

  function chooseTool(id) {
    tool = id;
    if (chart()) renderPalette(chart());
  }
  function chooseDir(value) {
    dir = value;
    $("dir-bar").querySelectorAll("[data-dir]").forEach(function (b) { b.setAttribute("aria-pressed", String(b.getAttribute("data-dir") === String(value))); });
  }

  // ---- the order, its medals and the words under the floor ----
  function renderGoalsRow(c) {
    var row = $("goal-row");
    var sig = c.id + c.goals.map(function (g) { return [g.have, g.held, g.target, c.pieces].join(); }).join("|");
    if (!changed(row, sig)) return;
    c.goals.forEach(function (g) {
      var li = el("li", "medal" + (g.held ? " held" : ""));
      li.setAttribute("data-medal", g.id);
      li.appendChild(el("strong", null, (g.held ? "★ " : "☆ ") + g.name));
      var want = g.target === null ? "target covered" : g.target + " " + g.unit + " or fewer";
      li.appendChild(el("span", "medal-want", want));
      var now = c.pieces ? "Floor: " + g.have + (g.target !== null && g.have > g.target ? " (" + (g.have - g.target) + " over)" : "") : "Floor: empty";
      li.appendChild(el("span", "medal-have", (g.held ? "Held. " : "") + now));
      row.appendChild(li);
    });
  }

  function renderTable() {
    var c = chart();
    $("table-idle").hidden = !!c;
    $("table-run").hidden = !c;
    if (!c) {
      stopRiding();
      var next = A.view.stats.next;
      var b = $("idle-start-button");
      var found = null;
      A.view.board.forEach(function (z) { z.orders.forEach(function (o) { if (o.id === next) found = o; }); });
      b.hidden = !found;
      if (found) { setText(b, "Start: " + found.title); b.setAttribute("data-order", found.id); }
      return;
    }
    buildFloor(c);
    renderSquares(c);
    renderPalette(c);
    renderGoalsRow(c);
    setText($("run-title"), c.free ? c.title : "Order: " + c.title);
    setText($("run-status"), c.target ? "Make a " + c.target.name + " reach the dock." : "Make anything, and send it to the dock.");
    setText($("run-raws"), "Feeders: " + c.raws.map(function (r) { return r.name; }).join(", ") + ". " +
      "Floor now: " + c.figure_words.join(", ") + ".");
    var art = $("order-art");
    var svg = c.target ? c.target.art : "";
    if (art.dataset.sig !== svg) { art.dataset.sig = svg; art.innerHTML = svg; }
    setText($("preview-line"), c.preview ? c.preview.words : "");
    $("undo-button").disabled = !c.can_undo;
    $("clear-button").disabled = !c.pieces;
    $("hint-button").hidden = c.free;
    var next = $("next-button");
    next.hidden = c.free || !c.delivered;
    next.setAttribute("data-order", A.view.stats.next);
    var hint = A.view.hint_cells ? A.view.message : "";
    $("hint-text").hidden = !hint;
    setText($("hint-text"), hint);
  }

  // ---- what happens after a move ----
  function stopRiding() {
    riding.forEach(clearTimeout);
    riding = [];
    var layer = $("riders");
    if (layer) layer.textContent = "";
  }

  function puff(cell) {
    var node = square(cell);
    if (!node || !fx("puff")) return;
    var p = el("span", "puff");
    p.setAttribute("aria-hidden", "true");
    node.appendChild(p);
    riding.push(setTimeout(function () { p.remove(); }, 600));
  }

  function place(node, cell, c) {
    node.style.left = (100 * (cell % c.w) / c.w) + "%";
    node.style.top = (100 * Math.floor(cell / c.w) / c.h) + "%";
  }

  /* Each part hops along the squares of its path, changing where a machine changed it. */
  function ride(report) {
    stopRiding();
    var c = chart();
    if (!c || !fx("ride")) return 0;
    var longest = 0;
    report.paths.forEach(function (path, n) {
      var node = el("span", "rider");
      node.style.width = (100 / c.w) + "%";
      node.style.height = (100 / c.h) + "%";
      $("riders").appendChild(node);
      var delay = n * 260, shown = "";
      path.forEach(function (step, i) {
        var t = delay + i * 170;
        longest = Math.max(longest, t);
        riding.push(setTimeout(function () {
          var cell = step[0], item = step[1];
          place(node, cell, c);
          if (shown !== item) {
            if (shown) puff(cell);
            shown = item;
            node.innerHTML = report.art[item];          // engine-built SVG only
          }
        }, t));
      });
    });
    riding.push(setTimeout(function () { $("riders").textContent = ""; }, longest + 700));
    return longest + 200;
  }

  function stamp(text) {
    var node = $("stamp");
    if (!fx("stamp")) return;
    node.textContent = text;
    node.hidden = false;
    replay(node, "on");
    riding.push(setTimeout(function () { node.hidden = true; }, 1600));
  }

  function after(result) {
    if (!result) return;
    var box = $("feedback");
    var quiet = ["open", "difficulty", "leave", "reset", "book"].indexOf(A.lastAction) !== -1;
    var bad = !!result.refused || (result.ran && !result.shipped);
    setText(box, quiet || result.hint_cells ? "" : result.message);
    box.className = "feedback" + (bad ? " wrong" : result.shipped ? " good" : "");
    if (A.lastAction !== "run" && ["open", "difficulty", "book"].indexOf(A.lastAction) === -1) stopRiding();
    if (bad) {
      if (result.ran) ride(result.report);
      if (fx("wobble")) replay($("floor"), "wobble");
      A.sound("soft_error");
    } else if (result.shipped) {
      var wait = ride(result.report);
      var fresh = result.report.new;
      A.sound("success");
      if (fresh.first || fresh.medals.length) {
        riding.push(setTimeout(function () { stamp(fresh.first ? "Delivered" : "New medal"); }, wait));
      }
      if (fresh.first) document.dispatchEvent(new CustomEvent("noyvj-level-complete"));
    } else if (result.placed !== undefined) A.sound("tap");
  }

  function act(request) { var r = send(request); after(r); return r; }
  A.act = act;

  A.startOrder = function (id) {
    stopRiding();
    act({ action: "start", order: id });
    reveal($("table-panel"), "start");
    var first = square(0);
    if (first) first.focus({ preventScroll: true });
  };

  function useCell(index) {
    var c = chart();
    if (!c) return;
    focusAt = index;
    if (tool === "erase") act({ action: "erase", cell: index });
    else if (tool === "turn") act({ action: "rotate", cell: index });
    else act({ action: "place", cell: index, tool: tool, dir: dir === "auto" ? "auto" : Number(dir), follow: follow() });
  }

  var ARROWS = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };

  function typing(e) {
    var tag = (e.target.tagName || "").toLowerCase();
    return tag === "input" || tag === "textarea" || tag === "select" || e.ctrlKey || e.metaKey || e.altKey ||
      !!document.querySelector("#confirm-dialog-overlay:not([hidden])");
  }

  A.wireFloor = function () {
    $("floor").addEventListener("click", function (e) {
      var cell = e.target.closest("[data-cell]");
      if (cell) useCell(Number(cell.getAttribute("data-cell")));
    });
    $("floor").addEventListener("focusin", function (e) {
      if (!e.target.hasAttribute("data-cell")) return;
      var old = square(focusAt);
      if (old) old.tabIndex = -1;
      focusAt = Number(e.target.getAttribute("data-cell"));
      e.target.tabIndex = 0;
    });
    $("floor").addEventListener("keydown", function (e) {
      var c = chart();
      if (!c || !e.target.hasAttribute("data-cell") || e.ctrlKey || e.metaKey || e.altKey) return;
      var at = Number(e.target.getAttribute("data-cell"));
      if (ARROWS[e.key]) {
        e.preventDefault();
        var x = at % c.w + ARROWS[e.key][0], y = Math.floor(at / c.w) + ARROWS[e.key][1];
        if (x >= 0 && y >= 0 && x < c.w && y < c.h) square(y * c.w + x).focus();
      } else if (e.key === "Delete" || e.key === "Backspace" || e.key.toLowerCase() === "x") {
        e.preventDefault();
        focusAt = at;
        act({ action: "erase", cell: at });
      } else if (e.key.toLowerCase() === "r") {
        e.preventDefault();
        focusAt = at;
        act({ action: "rotate", cell: at });
      }
    });
    document.addEventListener("keydown", function (e) {
      var c = chart();
      if (!c || typing(e)) return;
      var key = e.key.toLowerCase();
      var box = $("palette");
      if (/^[0-9]$/.test(key)) {
        var b = box.querySelector('[data-key="' + key + '"]');
        if (b) { e.preventDefault(); chooseTool(b.getAttribute("data-tool")); A.announce(b.querySelector(".tool-name").textContent + " chosen."); }
      } else if (key === "t") { e.preventDefault(); chooseTool("turn"); A.announce("Turn chosen."); }
      else if (key === "d") {
        e.preventDefault();
        var ways = ["auto", "0", "1", "2", "3"];
        chooseDir(ways[(ways.indexOf(String(dir)) + 1) % ways.length]);
        A.announce("Facing " + ["auto", "up", "right", "down", "left"][ways.indexOf(String(dir))] + ".");
      } else if (key === "u") { e.preventDefault(); act({ action: "undo" }); }
      else if (key === "g") { e.preventDefault(); act({ action: "run" }); }
      else if (key === "h" && !c.free) { e.preventDefault(); act({ action: "hint" }); }
    });
    $("palette").addEventListener("click", function (e) {
      var btn = e.target.closest("[data-tool]");
      if (btn) chooseTool(btn.getAttribute("data-tool"));
    });
    $("dir-bar").addEventListener("click", function (e) {
      var btn = e.target.closest("[data-dir]");
      if (btn) chooseDir(btn.getAttribute("data-dir"));
    });
    $("run-button").addEventListener("click", function () { act({ action: "run" }); reveal($("floor"), "nearest"); });
    $("undo-button").addEventListener("click", function () { act({ action: "undo" }); });
    $("clear-button").addEventListener("click", function () { act({ action: "clear" }); });
    $("hint-button").addEventListener("click", function () { act({ action: "hint" }); });
    $("leave-button").addEventListener("click", function () { act({ action: "leave" }); });
    ["idle-start-button", "next-button"].forEach(function (id) {
      $(id).addEventListener("click", function () { A.startOrder($(id).getAttribute("data-order")); });
    });
    ["idle-free-button", "free-button"].forEach(function (id) { $(id).addEventListener("click", function () { A.startOrder("free"); }); });
  };
  A.renderers.push(renderTable);
})();
