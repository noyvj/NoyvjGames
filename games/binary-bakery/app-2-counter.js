/* Binary Bakery, part 2: the order spike and the counter (the slip, the trays and switches, the bell) and the keys. Glue only. */
(function () {
  "use strict";

  var A = window.BinaryBakeryApp;
  var $ = A.$, el = A.el, setText = A.setText, changed = A.changed;

  function renderSpike() {
    var spike = A.view.spike;
    var tabs = $("chapter-tabs");
    if (changed(tabs, spike.chapters.map(function (c) { return c.done + "" + (c.current ? "*" : ""); }).join())) {
      spike.chapters.forEach(function (c) {
        var btn = el("button", "chapter-tab" + (c.current ? " current" : ""));
        btn.type = "button";
        btn.setAttribute("data-chapter", c.number);
        btn.setAttribute("aria-pressed", String(c.current));
        btn.appendChild(el("span", null, c.title));
        btn.appendChild(el("span", "chapter-count", c.done + " of " + c.total + " served"));
        tabs.appendChild(btn);
      });
    }
    setText($("chapter-blurb"), spike.blurb);
    var list = $("slip-list");
    if (changed(list, spike.slips.map(function (s) { return s.id + s.served + s.current; }).join())) {
      spike.slips.forEach(function (s) {
        var li = el("li");
        var btn = el("button", "slip" + (s.served ? " served" : "") + (s.current ? " current" : ""), (s.served ? "✓ " : "") + s.number);
        btn.type = "button";
        btn.setAttribute("data-slip", s.id);
        if (s.current) btn.setAttribute("aria-current", "true");
        btn.setAttribute("aria-label", "Slip " + s.number + ", " + s.title + ", " + s.customer + (s.served ? ", served" : ", waiting"));
        btn.title = s.title + " · " + s.customer;
        li.appendChild(btn);
        list.appendChild(li);
      });
    }
  }

  // ---- the counter -------------------------------------------------------------------------------------------------
  function buildRows(counter) {
    var holder = $("rows");
    counter.rows.forEach(function (row, r) {
      var box = el("div", "row");
      box.setAttribute("role", "group");
      box.setAttribute("aria-label", row.label);
      box.setAttribute("data-row", r);
      var head = el("div", "row-head");
      head.appendChild(el("span", "row-label", row.label));
      var readout = el("span", "row-readout");
      readout.appendChild(el("span", "helper-binary binary"));
      readout.appendChild(el("span", "helper-sum sum"));
      head.appendChild(readout);
      box.appendChild(head);
      var trays = el("div", "trays");
      var n = row.trays.length;
      trays.style.setProperty("--cols", n);
      trays.style.setProperty("--cols-narrow", n <= 5 ? n : Math.ceil(n / 2));
      row.trays.forEach(function (tray, i) {
        var cell = el("div", "tray");
        var size = el("span", "tray-size helper-sizes", String(tray.size));
        if (tray.spare) size.appendChild(el("small", null, "spare"));
        cell.appendChild(size);
        cell.appendChild(el("span", "tray-art"));
        var btn = el("button", "switch");
        btn.type = "button";
        btn.setAttribute("data-row", r);
        btn.setAttribute("data-i", i);
        var knob = el("span", "knob");
        knob.setAttribute("aria-hidden", "true");
        btn.appendChild(knob);
        btn.appendChild(el("span", "word"));
        cell.appendChild(btn);
        trays.appendChild(cell);
      });
      box.appendChild(trays);
      holder.appendChild(box);
    });
  }

  function renderRows(counter) {
    var holder = $("rows");
    var shape = counter.id + ":" + counter.rows.map(function (r) { return r.trays.map(function (t) { return t.size; }).join("."); }).join("/");
    if (changed(holder, shape)) buildRows(counter);
    counter.rows.forEach(function (row, r) {
      var box = holder.children[r];
      var binary = box.querySelector(".binary");
      setText(binary, row.binary);
      binary.setAttribute("aria-label", "binary " + row.binary.split("").join(" "));
      var sum = " = " + row.made + (row.target !== null ? " (needs " + row.target + ")" : "");
      setText(box.querySelector(".sum"), sum);
      row.trays.forEach(function (tray, i) {
        var cell = box.querySelectorAll(".tray")[i];
        cell.classList.toggle("on", tray.on);
        cell.classList.toggle("stuck", tray.stuck);
        var art = cell.querySelector(".tray-art");
        if (art.dataset.on !== String(tray.on)) { art.innerHTML = tray.art; art.dataset.on = String(tray.on); }   // engine-built SVG, no user text
        var btn = cell.querySelector(".switch");
        btn.setAttribute("aria-pressed", String(tray.on));
        btn.setAttribute("aria-label", tray.size + " tray" + (tray.spare ? " (spare)" : "") + ", " + tray.word);
        if (tray.movable) btn.removeAttribute("aria-disabled"); else btn.setAttribute("aria-disabled", "true");
        setText(btn.querySelector(".word"), tray.word);
        var ghost = ((A.view.hint.ghosts || {})[String(r)] || []).indexOf(i) !== -1;
        btn.classList.toggle("ghost", ghost);
        if (ghost) btn.setAttribute("aria-label", btn.getAttribute("aria-label") + ", the hint says turn on");
      });
    });
  }

  function renderCarry(counter) {
    var holder = $("carry");
    holder.hidden = !counter.carry;
    if (!changed(holder, counter.carry ? counter.id + JSON.stringify(counter.carry) : "")) return;
    if (!counter.carry) return;
    var table = el("table");
    table.appendChild(el("caption", "sr-only", "Adding the two rows, column by column, with the carries"));
    [["Tray", "size", "th"], ["Carry", "carry"], ["Drawer", "top"], ["Yours", "yours"], ["Together", "sum"]].forEach(function (spec) {
      var tr = el("tr");
      var head = el("th", null, spec[0]);
      head.scope = "row";
      tr.appendChild(head);
      counter.carry.forEach(function (col) { tr.appendChild(el(spec[2] || "td", null, String(col[spec[1]]))); });
      table.appendChild(tr);
    });
    holder.appendChild(table);
  }

  function renderCard(counter) {
    var card = $("code-card");
    card.hidden = !counter.card;
    if (!counter.card || !changed($("code-cells"), counter.card.title)) return;
    setText($("code-card-title"), counter.card.title);
    counter.card.cells.forEach(function (cell) { $("code-cells").appendChild(el("span", "code-cell", cell[0] + " = " + cell[1])); });
  }

  function renderCounter() {
    var c = A.view.counter;
    setText($("slip-number"), c.where);
    setText($("counter-heading"), c.title);
    var art = $("counter-art");
    if (art.dataset.done !== String(c.done)) { art.innerHTML = c.art; art.dataset.done = String(c.done); }   // engine-built SVG, no user text
    setText($("customer"), c.customer);
    setText($("customer-line"), c.line);
    setText($("ask"), c.ask);
    setText($("how"), c.how);
    renderCard(c);
    setText($("next-button"), c.practice ? "Next practice slip" : "Next slip");
    renderRows(c);
    var total = $("row-total");
    total.hidden = !(c.rows.length > 1 && (c.kind === "add" || c.kind === "batch"));
    setText(total, "Both rows together: " + c.made + (c.total !== null ? " of " + c.total : ""));
    renderCarry(c);
    var ring = $("ring-button");
    ring.disabled = false;
    if (c.done) ring.setAttribute("aria-disabled", "true"); else ring.removeAttribute("aria-disabled");
    setText($("clear-button"), c.done ? "Make it again" : "Start this slip again");
    setText($("flip-count"), "Flips this time: " + c.flips + (c.best !== null ? " · your fewest: " + c.best : "") + " · the slip can be done in " + c.fewest);
    $("thanks-card").hidden = !c.done;
    setText($("thanks-text"), c.thanks);
  }

  function renderStats() {
    setText($("stat-served"), A.view.totals.served + "/" + A.view.totals.total);
    setText($("stat-bakes"), A.view.totals.bakes + "/" + A.view.totals.bakes_total);
    setText($("stat-flips"), A.view.totals.flips);
    setText($("stat-practice"), A.view.totals.practice);
  }

  // ---- input -------------------------------------------------------------------------------------------------------
  A.flip = function (row, i) {
    var result = A.send({ action: "flip", row: row, i: i });
    if (result && result.ok) A.sound(result.counter.rows[row].trays[i].on ? "click_high" : "click_low");
    return result;
  };
  A.ring = function () {
    var result = A.send({ action: "ring" });
    if (!result) return;
    A.sound(result.ok ? "bell" : "soft_error");
  };

  // Number keys flip a tray counted from the right (1 is the smallest) on the row holding the focus, or the first row that can change.
  function keyRow() {
    var here = document.activeElement && document.activeElement.closest ? document.activeElement.closest("[data-row]") : null;
    if (here) return Number(here.getAttribute("data-row"));
    var rows = A.view.counter.rows;
    for (var r = 0; r < rows.length; r++) if (!rows[r].fixed) return r;
    return 0;
  }
  function onKey(e) {
    if (!A.view || e.ctrlKey || e.metaKey || e.altKey) return;
    var t = e.target;
    if (t && (t.tagName === "INPUT" || t.tagName === "SELECT" || t.tagName === "TEXTAREA")) return;
    if (document.querySelector("#opening-screen, #tutorial-overlay:not([hidden]), #confirm-dialog-overlay:not([hidden])")) return;
    if (t && t.classList && t.classList.contains("switch") && (e.key === "ArrowLeft" || e.key === "ArrowRight")) {
      var all = Array.prototype.slice.call($("rows").querySelectorAll(".switch"));
      var next = all[all.indexOf(t) + (e.key === "ArrowRight" ? 1 : -1)];
      if (next) next.focus();
      e.preventDefault();
      return;
    }
    if (/^[1-9]$/.test(e.key)) {
      var r = keyRow();
      var i = A.view.counter.rows[r].trays.length - Number(e.key);
      if (i >= 0) {
        var switchNode = $("rows").querySelector('.switch[data-row="' + r + '"][data-i="' + i + '"]');
        var said = A.flip(r, i);
        if (said && said.ok && document.activeElement !== switchNode) A.announce(said.message);
        e.preventDefault();
      }
      return;
    }
    var k = e.key.toLowerCase();
    if (k === "b") A.ring();
    else if (k === "r") A.send({ action: "clear" });
    else if (k === "n") A.send({ action: "next" });
    else return;
    e.preventDefault();
  }

  A.wireCounter = function () {
    $("chapter-tabs").addEventListener("click", function (e) {
      var btn = e.target.closest("[data-chapter]");
      if (!btn) return;
      var number = btn.getAttribute("data-chapter");
      A.send({ action: "chapter", number: Number(number) });
      var again = $("chapter-tabs").querySelector('[data-chapter="' + number + '"]');
      if (again) again.focus();
    });
    $("slip-list").addEventListener("click", function (e) {
      var btn = e.target.closest("[data-slip]");
      if (!btn) return;
      A.send({ action: "slip", id: btn.getAttribute("data-slip") });
      if (window.NOYVJ_LAYOUT !== "pc") $("counter-panel").scrollIntoView({ block: "start" });
      var first = $("rows").querySelector(".switch:not([aria-disabled])");
      if (first) first.focus({ preventScroll: true });
    });
    $("rows").addEventListener("click", function (e) {
      var btn = e.target.closest(".switch");
      if (btn) A.flip(Number(btn.getAttribute("data-row")), Number(btn.getAttribute("data-i")));
    });
    $("ring-button").addEventListener("click", function () { A.ring(); });
    $("clear-button").addEventListener("click", function () { A.send({ action: "clear" }); });
    $("next-button").addEventListener("click", function () { A.send({ action: "next" }); });
    document.addEventListener("keydown", onKey);
  };
  A.renderers.push(renderSpike, renderCounter, renderStats);
})();
