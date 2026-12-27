/* Sonar Archive, part 2: the chart table: the sea grid, the contacts and instruments beside it, the filed card, and the keys. Glue only: what a square
   holds, what an instrument reads and whether a chart is finished are always the engine's answers. */
(function () {
  "use strict";

  var A = window.SonarArchiveApp;
  var $ = A.$, el = A.el, setText = A.setText, changed = A.changed, send = A.send, button = A.button;
  var tool = "cycle";
  var focusAt = 0;          // the square that holds the grid's one tab stop
  var COLS = "ABCDEFGH";

  function fx(name) {
    var root = document.documentElement;
    return root.getAttribute("data-fx-" + name) !== "off" && root.getAttribute("data-reduced-motion") !== "true";
  }
  function replay(node, cls) { node.classList.remove(cls); void node.offsetWidth; node.classList.add(cls); }
  function chart() { return A.view ? A.view.chart : null; }
  // The Desktop frame never scrolls as a whole (only its panels do), so only the Classic page is scrolled to what matters.
  function reveal(node, block) {
    if (document.documentElement.getAttribute("data-layout") === "pc" && window.innerWidth >= 960) return;
    node.scrollIntoView({ block: block });
  }

  // ---- the sea ----
  function lineNode(row, label, kind, index) {
    if (!row) {
      var span = el("span", "head", label);
      span.setAttribute("aria-hidden", "true");
      return span;
    }
    var btn = button("head line", undefined, "sonar-archive-line-" + kind + "-" + index);
    btn.setAttribute("data-inst", row.i);
    btn.setAttribute("data-touch-exempt", "");
    btn.appendChild(el("span", "head-label", label));
    btn.appendChild(el("span", "head-value", ""));
    return btn;
  }

  function buildSea(c) {
    var sea = $("sea");
    var sig = c.id + ":" + c.n;
    if (!changed(sea, sig)) return;
    sea.style.setProperty("--n", c.n);
    var corner = el("span", "head corner");
    sea.appendChild(corner);
    for (var x = 0; x < c.n; x++) sea.appendChild(lineNode(c.cols[x], COLS[x], "c", x));
    for (var y = 0; y < c.n; y++) {
      sea.appendChild(lineNode(c.rows[y], String(y + 1), "r", y));
      for (var i = 0; i < c.n; i++) {
        var cell = button("cell", undefined, "sonar-archive-cell-" + (y * c.n + i));
        cell.setAttribute("data-cell", y * c.n + i);
        cell.setAttribute("data-touch-exempt", "");
        cell.tabIndex = -1;
        cell.appendChild(el("span", "mark"));
        sea.appendChild(cell);
      }
    }
    focusAt = 0;
  }

  function cellGlyph(cell) {
    if (cell.wrong) return "✕";
    if (cell.inst !== null) {
      if (cell.reading !== null) return String(cell.reading);
      return cell.kind === "d" ? "◇" : "◎";
    }
    if (cell.own !== null) return cell.own === 0 ? "◆" : String(cell.own);
    if (cell.mark === "echo") return "◆";
    if (cell.mark === "water") return "≈";
    return "";
  }

  function renderSea(c) {
    buildSea(c);
    var sea = $("sea");
    c.cells.forEach(function (cell) {
      var node = sea.querySelector('[data-cell="' + cell.c + '"]');
      var cls = "cell";
      if (cell.mark) cls += " " + cell.mark;
      if (cell.inst !== null) cls += " buoy" + (cell.kind === "d" ? " dish" : " sounder") + (cell.reading !== null ? " heard" : "");
      if (cell.own !== null) cls += " own";
      if (cell.ruled) cls += " ruled";
      if (cell.wrong) cls += " wrong-mark";
      if (cell.hint) cls += " hinted";
      if (node.className !== cls) node.className = cls;
      setText(node.firstChild, cellGlyph(cell));
      node.setAttribute("aria-label", cell.label);
      node.tabIndex = cell.c === focusAt ? 0 : -1;
    });
    ["rows", "cols"].forEach(function (key) {
      c[key].forEach(function (row) {
        if (!row) return;
        var node = sea.querySelector('[data-inst="' + row.i + '"]');
        setText(node.lastChild, row.sent ? String(row.reading) : "≋");
        node.classList.toggle("heard", row.sent);
        node.classList.toggle("hinted", row.hint);
        node.setAttribute("aria-label", row.label);
      });
    });
  }

  function renderContacts(c) {
    var list = $("contact-list");
    if (changed(list, c.id + c.contacts.map(function (k) { return k.name; }).join())) {
      c.contacts.forEach(function (k) {
        var li = el("li", "contact" + (k.known ? " known" : ""));
        li.appendChild(A.art("span", "contact-art", k.art));
        var words = el("span", "contact-words");
        words.appendChild(el("strong", null, k.letter + ": " + k.name));
        words.appendChild(el("span", "note contact-places"));
        li.appendChild(words);
        list.appendChild(li);
      });
    }
    c.contacts.forEach(function (k, i) {
      var text = k.size + " squares";
      if (k.places !== null) text += " · " + k.places + (k.places === 1 ? " place left" : " places left");
      setText(list.children[i].querySelector(".contact-places"), text);
    });
  }

  function renderInstruments(c) {
    var list = $("instrument-list");
    if (!changed(list, c.id + c.instruments.map(function (i) { return i.sent + "" + i.hint; }).join())) return;
    c.instruments.forEach(function (row) {
      var li = el("li", row.hint ? "hinted" : "");
      if (row.sent) li.textContent = row.label;
      else {
        var btn = button("instrument", "Send the " + row.name, "sonar-archive-send-" + row.i);
        btn.setAttribute("data-inst", row.i);
        li.appendChild(btn);
      }
      list.appendChild(li);
    });
  }

  function renderIdle() {
    var s = A.view.stats;
    var btn = $("idle-start-button");
    btn.hidden = false;
    var row;
    A.view.board.forEach(function (zone) { zone.charts.forEach(function (r) { if (r.id === s.next_chart) row = r; }); });
    setText(btn, (s.filed ? "Next chart: " : "First chart: ") + row.title);
    btn.setAttribute("data-chart", row.id);
    setText($("idle-text"), s.filed === s.charts ? "Every chart is filed. The drawer stays open for quieter runs." : "The table is clear. Choose a chart below.");
  }

  function renderDone() {
    var d = A.view.done;
    var list = $("done-found");
    if (!changed(list, d.id + d.notes.join())) return;
    setText($("done-title"), "Chart filed: " + d.title);
    var notes = $("done-notes");
    notes.textContent = "";
    d.notes.forEach(function (t) { notes.appendChild(el("li", null, t)); });
    $("done-map").innerHTML = d.map;      // engine-built SVG only
    d.found.forEach(function (f) {
      var li = el("li", "found-card" + (f.new ? " new" : ""));
      li.appendChild(A.art("div", "found-art", f.art));
      li.appendChild(el("p", "found-name", f.name));
      li.appendChild(el("p", "note", (f.new ? "New entry · " : "") + f.kind));
      li.appendChild(el("p", null, f.note));
      if (f.log) li.appendChild(el("p", "wreck-log", f.log));
      list.appendChild(li);
    });
    $("done-next-button").setAttribute("data-chart", d.next);
  }

  function renderTable() {
    var c = chart(), done = A.view.done;
    $("table-idle").hidden = Boolean(c || done);
    $("table-run").hidden = !c;
    $("table-done").hidden = !done;
    if (!c && !done) renderIdle();
    if (done) {
      renderDone();
      setText($("feedback"), "");
      return;
    }
    $("done-found").dataset.sig = "";
    if (!c) return;
    setText($("run-title"), c.title + " · " + c.zone);
    setText($("run-status"), c.marked + " of " + c.total + " contact squares marked · " +
      (c.unsent ? c.unsent + " instrument" + (c.unsent === 1 ? "" : "s") + " not heard" : "every instrument heard") +
      (c.silent ? " · Silent" : " · own ping used"));
    renderSea(c);
    renderContacts(c);
    renderInstruments(c);
    $("send-all-button").hidden = !c.unsent;
    var hint = $("hint-text");
    hint.hidden = !c.rung;
    setText(hint, c.rung ? (c.rung === 1 ? c.look : c.say) + (c.rung === 1 ? " Ask again for what follows." : " Ask again and it is done for you.") : "");
  }

  // ---- what happens after a move ----
  function ripple(cellIndex) {
    var node = $("sea").querySelector('[data-cell="' + cellIndex + '"]');
    if (!node || !fx("ping")) return;
    var ring = el("span", "ripple");
    ring.setAttribute("aria-hidden", "true");
    node.appendChild(ring);
    setTimeout(function () { ring.remove(); }, 1200);
  }

  function after(result) {
    if (!result) return;
    var box = $("feedback");
    var quiet = ["open", "difficulty", "leave", "reset"].indexOf(A.lastAction) !== -1;
    var bad = result.refused || result.wrong > 0;
    setText(box, quiet || result.filed || (A.view.chart && A.view.chart.rung && A.lastAction === "hint") ? "" : result.message);
    box.className = "feedback" + (bad ? " wrong" : "");
    if (bad) {
      if (fx("wobble")) replay($("sea"), "wobble");
      A.sound("soft_error");
    } else if (result.filed) {
      A.sound("success");
      $("done-title").focus({ preventScroll: true });
      reveal($("table-panel"), "start");
    } else if (result.pinged) {
      A.sound("bell");
      var p = result.pinged;
      if (p.cell !== undefined) ripple(p.cell);
      else A.view.chart.cells.forEach(function (cell) { if (cell.inst !== null && (p.inst === "all" || cell.inst === p.inst)) ripple(cell.c); });
    } else if (A.lastAction === "mark") A.sound("tap");
  }

  function act(request) { after(send(request)); }

  A.startChart = function (id) {
    var c = chart();
    var go = function () {
      act({ action: "start", chart: id });
      reveal($("table-panel"), "start");
      var first = $("sea").querySelector('[data-cell="0"]');
      if (first) first.focus({ preventScroll: true });
    };
    if (c && !c.fresh && c.id !== id) {
      A.askThen("sonar-archive-swap", "There is a part marked chart on the table. Put it away and open this one? Its marks will be wiped.", "Open the other chart", go);
    } else if (c && c.id === id) reveal($("table-panel"), "start");
    else go();
  };

  function useCell(index, how) {
    var c = chart();
    if (!c) return;
    var cell = c.cells[index];
    focusAt = index;
    if (cell.inst !== null) { act({ action: "send", inst: cell.inst }); return; }
    if (how === "ping") { act({ action: "ping", cell: index }); return; }
    var to = how;
    if (how === "cycle") to = cell.mark === "" ? "echo" : cell.mark === "echo" ? "water" : "clear";
    else if (how !== "clear" && cell.mark === how) to = "clear";
    act({ action: "mark", cell: index, to: to });
  }

  function moveFocus(dx, dy) {
    var c = chart();
    var node = document.activeElement;
    var x, y;
    if (node.hasAttribute("data-cell")) {
      var at = Number(node.getAttribute("data-cell"));
      x = at % c.n; y = Math.floor(at / c.n);
    } else {          // a line sweep button in the edge row or column
      var row = c.instruments[Number(node.getAttribute("data-inst"))];
      var index = -1;
      c.rows.concat(c.cols).forEach(function (r, i) { if (r && r.i === row.i) index = i; });
      if (index < c.n) { x = -1; y = index; } else { x = index - c.n; y = -1; }
    }
    for (var step = 0; step <= c.n; step++) {
      x += dx; y += dy;
      if (x < -1 || y < -1 || x >= c.n || y >= c.n || (x < 0 && y < 0)) return;
      var target = null;
      if (x >= 0 && y >= 0) target = $("sea").querySelector('[data-cell="' + (y * c.n + x) + '"]');
      else {
        var line = x < 0 ? c.rows[y] : c.cols[x];
        if (line) target = $("sea").querySelector('[data-inst="' + line.i + '"]');
      }
      if (target) { target.focus(); return; }
    }
  }

  var ARROWS = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };
  var KEYS = { c: "echo", w: "water", x: "clear", p: "ping" };

  A.wireBench = function () {
    $("sea").addEventListener("click", function (e) {
      var line = e.target.closest("[data-inst]");
      if (line) { act({ action: "send", inst: Number(line.getAttribute("data-inst")) }); return; }
      var cell = e.target.closest("[data-cell]");
      if (cell) useCell(Number(cell.getAttribute("data-cell")), tool);
    });
    $("sea").addEventListener("focusin", function (e) {
      if (!e.target.hasAttribute("data-cell")) return;
      var old = $("sea").querySelector('[data-cell="' + focusAt + '"]');
      if (old) old.tabIndex = -1;
      focusAt = Number(e.target.getAttribute("data-cell"));
      e.target.tabIndex = 0;
    });
    $("sea").addEventListener("keydown", function (e) {
      if (ARROWS[e.key]) { e.preventDefault(); moveFocus(ARROWS[e.key][0], ARROWS[e.key][1]); return; }
      var how = KEYS[e.key.toLowerCase()];
      if (!how || e.ctrlKey || e.metaKey || e.altKey || !e.target.hasAttribute("data-cell")) return;
      e.preventDefault();
      useCell(Number(e.target.getAttribute("data-cell")), how);
    });
    document.addEventListener("keydown", function (e) {
      if (e.key.toLowerCase() !== "h" || e.ctrlKey || e.metaKey || e.altKey || !chart()) return;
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
    $("instrument-list").addEventListener("click", function (e) {
      var btn = e.target.closest("[data-inst]");
      if (btn) act({ action: "send", inst: Number(btn.getAttribute("data-inst")) });
    });
    $("send-all-button").addEventListener("click", function () { act({ action: "send_all" }); });
    $("hint-button").addEventListener("click", function () { act({ action: "hint" }); });
    $("check-button").addEventListener("click", function () { act({ action: "check" }); });
    $("restart-button").addEventListener("click", function () {
      var c = chart();
      if (!c) return;
      if (c.fresh) { act({ action: "restart" }); return; }
      A.askThen("sonar-archive-restart", "Wipe every mark and ping on this chart?", "Wipe it", function () { act({ action: "restart" }); });
    });
    $("leave-button").addEventListener("click", function () {
      var c = chart();
      var go = function () { act({ action: "leave" }); };
      if (c && !c.fresh) A.askThen("sonar-archive-leave", "Put this chart away? Its marks will be wiped.", "Put it away", go);
      else go();
    });
    $("idle-start-button").addEventListener("click", function () { A.startChart($("idle-start-button").getAttribute("data-chart")); });
    $("done-next-button").addEventListener("click", function () { A.startChart($("done-next-button").getAttribute("data-chart")); });
    $("done-close-button").addEventListener("click", function () { act({ action: "leave" }); });
  };
  A.renderers.push(renderTable);
})();
