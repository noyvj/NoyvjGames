/* Derelict Garden, part 2: the deck (squares, tray, ornaments), picking up, setting down and dragging. Glue only: the engine says what may go where. */
(function () {
  "use strict";

  var A = window.DerelictGardenApp;
  var $ = A.$, el = A.el, changed = A.changed, setText = A.setText;
  var held = null;            // {type: "tray", item} | {type: "board", cell} | {type: "decor", item}
  var decorating = false;
  var focusCell = 0;
  var shownSection = null;
  var lastStages = {};
  var drag = null;
  var suppressClick = false;

  function section() { return A.view.section; }
  function cellData(i) { return section().cells[i]; }
  function trayEntry(item) { return section().tray.filter(function (t) { return t.item === item; })[0]; }

  function release() { held = null; }

  function heldItem() {
    if (!held || !A.view) return "";
    if (held.type === "tray") return held.item;
    if (held.type === "board") return cellData(held.cell).item;
    return "";
  }

  function cellLabel(c) {
    var label = c.label;
    if (held && held.type === "board" && held.cell === c.i) label += ", picked up";
    var helpful = section().helpful[heldItem()];
    if (helpful && helpful.indexOf(c.i) !== -1) label += ", a helpful square";
    return label;
  }

  function buildCell(c) {
    var b = el("button", "cell " + c.kind);
    b.type = "button";
    b.setAttribute("data-cell", c.i);
    b.setAttribute("role", "gridcell");
    b.appendChild(el("span", "cell-art"));
    b.appendChild(el("span", "cell-ghost"));
    b.appendChild(el("span", "cell-name"));
    b.appendChild(el("span", "cell-mark"));
    return b;
  }

  function paintCell(b, c) {
    var art = A.view.art;
    var key = c.art || c.decor;
    var box = b.firstChild;
    if (box.dataset.key !== key) { box.dataset.key = key; box.innerHTML = key ? art[key] : ""; }
    var ghost = b.children[1];
    if (ghost.dataset.key !== c.ghost_art) { ghost.dataset.key = c.ghost_art; ghost.innerHTML = c.ghost_art ? art[c.ghost_art] : ""; }
    var name = c.name || (c.kind === "plot" ? "pot bed" : "");
    setText(b.children[2], name);
    setText(b.children[3], c.ghost ? "?" : (c.stage !== null && c.kind !== "floor" && c.stage >= 3 ? (c.happy ? "✓" : "✓·") : (c.lit && c.kind !== "hull" ? "☼" : "")));
    var grew = c.stage !== null && lastStages[section().id + ":" + c.i] !== undefined && c.stage > lastStages[section().id + ":" + c.i];
    if (c.stage !== null) lastStages[section().id + ":" + c.i] = c.stage;
    var helpful = section().helpful[heldItem()];
    b.className = "cell " + c.kind + (c.lit && c.kind !== "hull" ? " lit" : "") + (c.item ? " filled" : "") + (c.stage !== null ? " planted stage-" + c.stage : "") +
      (c.ghost ? " ghosted" : "") + (held && held.type === "board" && held.cell === c.i ? " held" : "") + (helpful && helpful.indexOf(c.i) !== -1 ? " helpful" : "") +
      (grew ? " grew" : "") + (c.decor ? " decorated" : "");
    b.setAttribute("aria-label", cellLabel(c));
    b.setAttribute("tabindex", c.i === focusCell ? "0" : "-1");
  }

  function renderBoard() {
    var s = section();
    var board = $("board");
    if (shownSection !== s.id) {
      shownSection = s.id;
      release();
      decorating = false;
      focusCell = 0;
      board.textContent = "";
      board.style.setProperty("--n", s.size);
      for (var r = 0; r < s.size; r++) {
        var row = el("div", "board-row");
        row.setAttribute("role", "row");
        for (var c = 0; c < s.size; c++) row.appendChild(buildCell(s.cells[r * s.size + c]));
        board.appendChild(row);
      }
    }
    if (held && held.type === "board" && !s.cells[held.cell].item) release();
    if (held && held.type === "tray" && !(trayEntry(held.item) && trayEntry(held.item).left > 0)) release();
    board.querySelectorAll(".cell").forEach(function (b) { paintCell(b, s.cells[Number(b.getAttribute("data-cell"))]); });
  }

  function renderTray() {
    var s = section();
    var tray = $("tray");
    tray.hidden = decorating;
    if (changed(tray, s.id + s.tray.map(function (t) { return t.item; }).join())) {
      s.tray.forEach(function (t, i) {
        var b = el("button", "tray-btn");
        b.type = "button";
        b.setAttribute("data-item", t.item);
        b.appendChild(A.picture(A.view.art[t.art], "tray-art"));
        b.appendChild(el("span", "tray-name", t.name));
        b.appendChild(el("span", "tray-left"));
        b.title = t.rule + (i < 9 ? " (key " + (i + 1) + ")" : "");
        tray.appendChild(b);
      });
    }
    s.tray.forEach(function (t) {
      var b = tray.querySelector('[data-item="' + t.item + '"]');
      var on = held && held.type === "tray" && held.item === t.item;
      setText(b.children[2], t.left + " of " + t.total);
      b.classList.toggle("held", Boolean(on));
      b.classList.toggle("empty", t.left === 0);
      b.setAttribute("aria-pressed", String(Boolean(on)));
      b.setAttribute("aria-label", t.name + ", " + t.left + " of " + t.total + " in the tray. " + t.rule);
    });

    var orn = $("ornaments");
    orn.hidden = !decorating;
    if (changed(orn, "o")) {
      A.view.ornaments.forEach(function (o) {
        var b = el("button", "tray-btn");
        b.type = "button";
        b.setAttribute("data-ornament", o.id);
        b.appendChild(A.picture(o.art, "tray-art"));
        b.appendChild(el("span", "tray-name", o.name));
        orn.appendChild(b);
      });
    }
    orn.querySelectorAll("button").forEach(function (b) {
      var on = held && held.type === "decor" && held.item === b.getAttribute("data-ornament");
      b.classList.toggle("held", Boolean(on));
      b.setAttribute("aria-pressed", String(Boolean(on)));
    });
  }

  function renderDeckText() {
    var s = section();
    setText($("section-kicker"), "Section " + s.number + " of " + A.view.totals.sections + " · " + s.bloom + " of " + s.total + " beds in bloom");
    setText($("section-title"), s.name);
    if (A.lastAction !== "open" && A.lastAction !== "book" && A.lastAction !== "difficulty") {
      setText($("status"), A.view.message);
      setText($("moss-said"), A.view.said || "Moss waits, lamp dipped.");
      $("status").classList.toggle("problem", !A.view.ok);
    }
    var holder = $("moss-holder");
    if (holder.dataset.sig !== A.view.moss) { holder.dataset.sig = A.view.moss; holder.innerHTML = A.view.moss; }
    var line = $("held-line");
    var text = "";
    if (held && held.type === "tray") text = "Holding a " + trayEntry(held.item).name.toLowerCase() + ". Choose a square.";
    if (held && held.type === "board") text = "Picked up the " + cellData(held.cell).name.toLowerCase() + ". Choose a new square, or put it back.";
    if (decorating) text = held ? "Choose a free square for the " + held.item + ". Press an ornament to remove it." : "Decorate mode: choose an ornament, or press one on the deck to remove it. It changes nothing else.";
    line.hidden = !text;
    setText(line, text);
    $("take-button").hidden = !(held && held.type === "board");
    var deco = $("decorate-button");
    deco.hidden = !s.restored;
    setText(deco, decorating ? "Done decorating" : "Decorate");
    deco.setAttribute("aria-pressed", String(decorating));
    var card = $("restored-card");
    card.hidden = !s.restored;
    setText($("restored-note"), s.full_now ? "Every bed is in full bloom at once. Moss keeps the lamp high." :
      "This section stays restored. Its plants keep their bloom however the pieces move.");
    setText($("tidy-line"), "Tidy: " + s.par + " placements or fewer (this try: " + s.tries + ")" + (s.helped ? ", after the answer" : "") +
      (s.tidy ? ". Tidy mark earned here." : "."));
  }

  function sync() { if (A.view) { renderBoard(); renderTray(); renderDeckText(); } }
  A.redraw = sync;

  function after(reply, sound) {
    if (!reply) return;
    if (reply.message && reply.message.indexOf("Section restored") !== -1) A.sound("level_complete");
    else if (reply.ok && reply.message.indexOf("in full bloom") !== -1) A.sound("success");
    else A.sound(reply.ok ? sound : "soft_error");
  }

  function send(request, sound) { var r = A.send(request); after(r, sound || "tap"); return r; }

  function useCell(i) {
    var c = cellData(i);
    focusCell = i;
    if (decorating) {
      if (held && held.type === "decor" && c.decor !== held.item) send({ action: "decor", cell: i, item: held.item });
      else if (c.decor) send({ action: "decor", cell: i, item: "" });
      else { A.announce("Choose an ornament first."); sync(); }
      return;
    }
    if (held && held.type === "board") {
      if (held.cell === i) { release(); A.announce("Set down where it was."); sync(); return; }
      if (c.item) { held = { type: "board", cell: i }; A.announce("Picked up the " + c.name + "."); sync(); return; }
      var from = held.cell;
      release();
      var moved = send({ action: "move", from: from, to: i });
      if (moved && !moved.ok) { held = { type: "board", cell: from }; sync(); }
      return;
    }
    if (held && held.type === "tray") {
      if (c.item) { held = { type: "board", cell: i }; A.announce("Picked up the " + c.name + "."); sync(); return; }
      send({ action: "place", item: held.item, cell: i });
      return;
    }
    if (c.item) { held = { type: "board", cell: i }; A.announce("Picked up the " + c.name + ". Choose a new square, or put it back."); sync(); return; }
    A.announce(c.label);
    if (c.kind === "floor" || c.kind === "plot") setText($("status"), "Choose a piece from the tray first.");
    sync();
  }

  function takeHeld() {
    if (!held || held.type !== "board") return;
    var cell = held.cell;
    release();
    send({ action: "take", cell: cell });
    var b = $("board").querySelector('[data-cell="' + cell + '"]');
    if (b) b.focus();
  }

  function pickTray(item) {
    var t = trayEntry(item);
    if (!t) return;
    if (t.left === 0) { A.announce("None left in the tray. Pick one up from the deck to move it."); return; }
    held = held && held.type === "tray" && held.item === item ? null : { type: "tray", item: item };
    A.announce(held ? "Holding a " + t.name + "." : "Put down.");
    sync();
  }

  function moveFocus(i) {
    var s = section();
    if (i < 0 || i >= s.size * s.size) return;
    focusCell = i;
    $("board").querySelectorAll(".cell").forEach(function (b) { b.setAttribute("tabindex", Number(b.getAttribute("data-cell")) === i ? "0" : "-1"); });
    var target = $("board").querySelector('[data-cell="' + i + '"]');
    if (target) target.focus();
  }
  A.focusCell = moveFocus;

  // ---- dragging: a pointer drag from the tray or a placed piece; a short press is left to the click handler --------------------------------------------
  function startDrag(e, source) {
    if (e.button !== undefined && e.button !== 0) return;
    drag = { source: source, x: e.clientX, y: e.clientY, ghost: null, id: e.pointerId };
  }
  function moveDrag(e) {
    if (!drag || e.pointerId !== drag.id) return;
    if (!drag.ghost) {
      if (Math.abs(e.clientX - drag.x) + Math.abs(e.clientY - drag.y) < 10) return;
      var key = drag.source.type === "tray" ? trayEntry(drag.source.item).art : cellData(drag.source.cell).art;
      drag.ghost = A.picture(A.view.art[key], "drag-ghost");
      document.body.appendChild(drag.ghost);
    }
    drag.ghost.style.left = e.clientX + "px";
    drag.ghost.style.top = e.clientY + "px";
    e.preventDefault();
  }
  function endDrag(e) {
    if (!drag || e.pointerId !== drag.id) return;
    var d = drag;
    drag = null;
    if (!d.ghost) return;
    d.ghost.remove();
    suppressClick = true;
    setTimeout(function () { suppressClick = false; }, 0);
    if (e.type === "pointercancel") return;
    var under = document.elementFromPoint(e.clientX, e.clientY);
    var cell = under && under.closest("#board .cell");
    var onTray = under && under.closest("#tray");
    release();
    if (cell) {
      var i = Number(cell.getAttribute("data-cell"));
      if (d.source.type === "tray") send({ action: "place", item: d.source.item, cell: i });
      else if (d.source.cell !== i) send({ action: "move", from: d.source.cell, to: i });
      else sync();
    } else if (onTray && d.source.type === "board") send({ action: "take", cell: d.source.cell });
    else sync();
  }

  A.wireDeck = function () {
    var board = $("board");
    board.addEventListener("click", function (e) {
      var b = e.target.closest(".cell");
      if (b && !suppressClick) useCell(Number(b.getAttribute("data-cell")));
    });
    board.addEventListener("keydown", function (e) {
      var b = e.target.closest(".cell");
      if (!b) return;
      var i = Number(b.getAttribute("data-cell")), n = section().size;
      var to = { ArrowUp: i - n, ArrowDown: i + n, ArrowLeft: i % n ? i - 1 : -1, ArrowRight: i % n < n - 1 ? i + 1 : -1, Home: i - i % n, End: i - i % n + n - 1 }[e.key];
      if (to !== undefined) { e.preventDefault(); moveFocus(to); return; }
      if ((e.key === "Delete" || e.key === "Backspace") && cellData(i).item) {
        e.preventDefault();
        release();
        focusCell = i;
        send({ action: "take", cell: i });
      }
    });
    board.addEventListener("pointerdown", function (e) {
      var b = e.target.closest(".cell.filled");
      if (b && !decorating) startDrag(e, { type: "board", cell: Number(b.getAttribute("data-cell")) });
    });
    $("tray").addEventListener("pointerdown", function (e) {
      var b = e.target.closest("[data-item]");
      if (b && trayEntry(b.getAttribute("data-item")).left > 0) startDrag(e, { type: "tray", item: b.getAttribute("data-item") });
    });
    document.addEventListener("pointermove", moveDrag, { passive: false });
    document.addEventListener("pointerup", endDrag);
    document.addEventListener("pointercancel", endDrag);
    $("tray").addEventListener("click", function (e) {
      var b = e.target.closest("[data-item]");
      if (b && !suppressClick) pickTray(b.getAttribute("data-item"));
    });
    $("ornaments").addEventListener("click", function (e) {
      var b = e.target.closest("[data-ornament]");
      if (!b) return;
      var id = b.getAttribute("data-ornament");
      held = held && held.item === id ? null : { type: "decor", item: id };
      sync();
    });
    $("take-button").addEventListener("click", takeHeld);
    $("clear-button").addEventListener("click", function () { release(); send({ action: "clear" }); });
    $("decorate-button").addEventListener("click", function () {
      decorating = !decorating;
      release();
      A.announce(decorating ? "Decorate mode. It is only for looks." : "Back to the fixtures.");
      sync();
    });
    function step(by) {
      var list = A.view.sections, at = 0;
      list.forEach(function (s, i) { if (s.current) at = i; });
      send({ action: "section", id: list[(at + by + list.length) % list.length].id });
    }
    $("prev-button").addEventListener("click", function () { step(-1); });
    $("forward-button").addEventListener("click", function () { step(1); });
    $("next-button").addEventListener("click", function () {
      var list = A.view.sections, at = 0;
      list.forEach(function (s, i) { if (s.current) at = i; });
      for (var k = 1; k <= list.length; k++) {
        var s = list[(at + k) % list.length];
        if (!s.restored) { send({ action: "section", id: s.id }); return; }
      }
      setText($("status"), "Every section is restored. Decorate any of them as you like.");
      A.announce("Every section is restored.");
    });
    document.addEventListener("keydown", function (e) {
      if (!A.view || e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.target && /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) return;
      if (document.querySelector("[role='dialog']:not([hidden])")) return;
      if (e.key === "Escape" && held) { release(); A.announce("Put down."); sync(); return; }
      if (e.key === "[") step(-1);
      else if (e.key === "]") step(1);
      else if (/^[1-9]$/.test(e.key) && !decorating) {
        var t = section().tray[Number(e.key) - 1];
        if (t) pickTray(t.item);
      }
    });
  };
  A.renderers.push(renderBoard, renderTray, renderDeckText);
})();
