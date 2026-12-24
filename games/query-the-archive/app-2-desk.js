/* Query the Archive, part 2: the desk: the request slip, the editor and its chips, the Search result table, the verdict, the stacks. Glue only. */
(function () {
  "use strict";

  var A = window.QueryArchiveApp;
  var $ = A.$, el = A.el, changed = A.changed, setText = A.setText;
  var draftTimer = null;
  var shownFor = null;

  function renderSlip() {
    var s = A.view.slip;
    var tables = $("slip-tables");
    $("next-button").hidden = false;
    if (!s) {
      setText($("slip-where"), "The free desk");
      setText($("slip-heading"), "Just explore");
      setText($("slip-ask"), "Ask the Archive anything you like. Nothing is checked and nothing is filed, and every new word you use still fills the Clause Drawer.");
      setText($("slip-wants"), "Open the Archive index to see the tables and their columns.");
      tables.textContent = "";
      tables.dataset.sig = "desk";
      $("slip-note").hidden = true;
      $("fresh-button").hidden = true;
      return;
    }
    setText($("slip-where"), "Shelf " + s.shelf + " " + s.shelf_name + ", drawer " + s.drawer + (s.filed ? " (filed, stamped)" : ""));
    setText($("slip-heading"), s.title);
    setText($("slip-ask"), s.ask);
    setText($("slip-wants"), s.wants);
    if (changed(tables, s.tables.join())) {
      s.tables.forEach(function (name) {
        var table = A.view.index.filter(function (t) { return t.name === name; })[0];
        var li = el("li");
        li.appendChild(el("strong", null, "Table " + name + ": "));
        li.appendChild(document.createTextNode(table.columns.map(function (c) { return c.name; }).join(", ")));
        tables.appendChild(li);
      });
    }
    $("slip-note").hidden = !s.note;
    setText($("slip-note"), s.note ? "Archive note: " + s.note : "");
    $("fresh-button").hidden = !s.filed;
  }

  // ---- the editor and its chips ----
  function chipsShown() {
    var choice = A.lsGet(A.CHIPS_KEY) || "auto";
    if (choice === "on") return true;
    if (choice === "off") return false;
    return !A.view || !A.view.slip || A.view.slip.shelf <= 2;
  }

  /* Write a chip where the cursor is; "|" in its text marks where the cursor goes afterwards. */
  function insert(text) {
    var box = $("editor");
    var start = box.selectionStart, end = box.selectionEnd;
    var before = box.value.slice(0, start), after = box.value.slice(end);
    var mark = text.indexOf("|");
    var piece = text.replace("|", "");
    var at = mark < 0 ? piece.length : mark;
    var tail = before.slice(-1);
    if (piece.charAt(0) === " " && (!tail || /\s/.test(tail))) { piece = piece.slice(1); at -= 1; }
    else if (piece.charAt(0) !== " " && tail && !/[\s(.']/.test(tail)) { piece = " " + piece; at += 1; }
    if (mark >= 0 && at === piece.length && !/\s$/.test(piece) && !after) { piece += " "; at += 1; }
    box.value = before + piece + after;
    box.focus();
    box.selectionStart = box.selectionEnd = start + Math.max(0, at);
    saveDraftSoon();
  }

  function renderChips() {
    var holder = $("chips");
    var c = A.view.chips;
    var groups = [["Words", c.words], ["Tables", c.tables], ["Columns", c.columns]];
    var sig = JSON.stringify(groups.map(function (g) { return g[1].map(function (x) { return x.label; }); }));
    if (changed(holder, sig)) {
      groups.forEach(function (g) {
        if (!g[1].length) return;
        var row = el("div", "chip-row");
        row.setAttribute("role", "group");
        row.setAttribute("aria-label", g[0]);
        row.appendChild(el("span", "chip-label", g[0]));
        g[1].forEach(function (chip) {
          var b = el("button", "chip", chip.label);
          b.type = "button";
          b.setAttribute("data-insert", chip.insert);
          b.setAttribute("aria-label", "Write " + chip.label);
          row.appendChild(b);
        });
        holder.appendChild(row);
      });
    }
    var on = chipsShown();
    holder.hidden = !on;
    var button = $("chips-button");
    setText(button, on ? "Hide clause chips" : "Show clause chips");
    button.setAttribute("aria-expanded", String(on));
    var select = $("chips-select");
    select.value = A.lsGet(A.CHIPS_KEY) || "auto";
  }

  function renderEditor() {
    var box = $("editor");
    var redraw = ["search", "draft", "difficulty"].indexOf(A.lastAction) === -1 && A.lastAction !== "hint";
    if (redraw || shownFor !== A.view.current) box.value = A.view.editor;
    shownFor = A.view.current;
  }

  // ---- the answer ----
  function renderVerdict() {
    var v = A.view.verdict;
    var card = $("verdict-card");
    card.hidden = !v;
    if (!v) return;
    card.className = "verdict-card " + v.kind;
    var mark = v.kind === "filed" ? "✓ " : v.kind === "wrong" ? "… " : v.kind === "error" ? "! " : "";
    setText($("verdict-title"), mark + v.title);
    setText($("verdict-text"), v.text);
    setText($("verdict-backup"), v.backup);
    setText($("verdict-note"), v.note);
    $("verdict-raw-box").hidden = !v.raw;
    setText($("verdict-raw"), v.raw);
  }

  function renderResult() {
    var r = A.view.result;
    $("result-box").hidden = !r;
    var wrap = $("result-wrap");
    if (!r) { wrap.textContent = ""; wrap.dataset.sig = ""; return; }
    setText($("result-count"), "The Archive found " + r.count + ".");
    if (!changed(wrap, JSON.stringify([r.columns, r.rows]))) return;
    var table = el("table", "result-table");
    table.appendChild(el("caption", "sr-only", "Search result, " + r.count));
    var head = el("thead"), tr = el("tr");
    r.columns.forEach(function (name) { var th = el("th", null, name); th.scope = "col"; tr.appendChild(th); });
    head.appendChild(tr);
    table.appendChild(head);
    var body = el("tbody");
    r.rows.forEach(function (row) {
      var line = el("tr");
      row.forEach(function (cell) {
        var td = el("td", cell === null ? "null" : typeof cell === "number" ? "number" : null, cell === null ? "NULL" : String(cell));
        if (cell === null) td.title = "empty";
        line.appendChild(td);
      });
      body.appendChild(line);
    });
    table.appendChild(body);
    wrap.appendChild(table);
    wrap.scrollLeft = 0;
  }

  // ---- the stacks ----
  function renderStacks() {
    var holder = $("stacks");
    var t = A.view.totals;
    $("progress-fill").style.width = t.percent + "%";
    setText($("progress-text"), t.filed + " of " + t.total + " slips filed (" + t.percent + "%)");
    if (!holder.firstChild) {
      A.view.stacks.forEach(function (shelf) {
        var row = el("div", "shelf");
        row.setAttribute("data-shelf", shelf.number);
        var head = el("h3", "shelf-name");
        row.appendChild(head);
        row.appendChild(el("p", "note shelf-line", shelf.line));
        var drawers = el("div", "drawers");
        shelf.drawers.forEach(function (d) {
          var b = el("button", "drawer");
          b.type = "button";
          b.setAttribute("data-slip", d.id);
          drawers.appendChild(b);
        });
        row.appendChild(drawers);
        holder.appendChild(row);
      });
    }
    A.view.stacks.forEach(function (shelf) {
      var row = holder.querySelector('[data-shelf="' + shelf.number + '"]');
      setText(row.querySelector("h3"), "Shelf " + shelf.number + ": " + shelf.name + " (" + shelf.filed + "/" + shelf.total + ")");
      shelf.drawers.forEach(function (d) {
        var b = row.querySelector('[data-slip="' + d.id + '"]');
        var state = d.filed ? "filed" : d.current ? "open" : "closed";
        b.className = "drawer" + (d.filed ? " filed" : "") + (d.current ? " current" : "");
        setText(b, (d.filed ? "✓ " : "") + d.number);
        b.setAttribute("aria-label", "Drawer " + d.number + ": " + d.title + ", " + state + (d.filed && d.current ? ", on the desk" : ""));
        if (d.current) b.setAttribute("aria-current", "true"); else b.removeAttribute("aria-current");
        b.title = d.title;
      });
    });
    $("desk-button").setAttribute("aria-pressed", String(A.view.current === "desk"));
  }

  // ---- wiring ----
  function saveDraftNow() {
    if (!draftTimer) return;
    clearTimeout(draftTimer);
    draftTimer = null;
    A.send({ action: "draft", text: $("editor").value.slice(0, 1200) });
  }
  function saveDraftSoon() {
    clearTimeout(draftTimer);
    draftTimer = setTimeout(saveDraftNow, 600);
  }

  function search() {
    clearTimeout(draftTimer);
    draftTimer = null;
    var result = A.send({ action: "search", text: $("editor").value });
    if (!result || !result.verdict) return;
    $("verdict-card").scrollIntoView({ block: "nearest" });
    A.sound(result.verdict.kind === "filed" ? "success" : result.verdict.kind === "free" ? "tap" : "soft_error");
  }

  function toDesk(id) {
    saveDraftNow();
    A.send({ action: "slip", id: id });
    if (window.NOYVJ_LAYOUT !== "pc") $("slip-panel").scrollIntoView({ block: "start" });
    $("slip-heading").focus({ preventScroll: true });
  }

  A.wireDesk = function () {
    $("search-button").addEventListener("click", search);
    $("editor").addEventListener("input", saveDraftSoon);
    $("editor").addEventListener("blur", saveDraftNow);
    $("editor").addEventListener("keydown", function (e) {
      if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); search(); }
    });
    $("clear-button").addEventListener("click", function () {
      $("editor").value = "";
      $("editor").focus();
      saveDraftSoon();
    });
    $("chips").addEventListener("click", function (e) {
      var chip = e.target.closest("[data-insert]");
      if (chip) insert(chip.getAttribute("data-insert"));
    });
    $("chips-button").addEventListener("click", function () {
      A.lsSet(A.CHIPS_KEY, chipsShown() ? "off" : "on");
      renderChips();
    });
    $("chips-select").addEventListener("change", function () {
      A.lsSet(A.CHIPS_KEY, $("chips-select").value);
      if (A.view) renderChips();
    });
    $("stacks").addEventListener("click", function (e) {
      var b = e.target.closest("[data-slip]");
      if (b) toDesk(b.getAttribute("data-slip"));
    });
    $("desk-button").addEventListener("click", function () { toDesk("desk"); });
    $("next-button").addEventListener("click", function () { saveDraftNow(); A.send({ action: "next" }); $("slip-heading").focus(); });
    $("fresh-button").addEventListener("click", function () { saveDraftNow(); A.send({ action: "fresh" }); $("editor").focus(); });
    window.addEventListener("pagehide", saveDraftNow);
  };
  A.renderers.push(renderSlip, renderChips, renderEditor, renderVerdict, renderResult, renderStacks);
})();
