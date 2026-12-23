/* Radio Decode, part 3: the decoder bench. The signal tiles, the two decoder choices, each decoder's setting and helper, the letter table and the File
   button. Glue only: what a decoder gives is the engine's answer. */
(function () {
  "use strict";

  var A = window.RadioDecodeApp;
  var $ = A.$, el = A.el, send = A.send, setText = A.setText, changed = A.changed;
  var sel = null;            // the symbol the next letter is written in
  var selFor = null;         // the message `sel` belongs to

  function bench() { return A.view && A.view.bench; }
  function tiles(b) {
    var out = [];
    b.words.forEach(function (w) { w.forEach(function (t) { if (!t.fixed) out.push(t); }); });
    return out;
  }
  function keepSelection(b) {
    var mine = tiles(b);
    if (!b.reading || b.filed || !mine.length) { sel = null; return; }
    if (selFor !== b.id || !mine.some(function (t) { return t.i === sel; })) {
      var first = mine.filter(function (t) { return !t.read; })[0] || mine[0];
      sel = first.i;
      selFor = b.id;
    }
  }
  function advance() {
    var b = bench();
    if (!b) return;
    var mine = tiles(b);
    var at = mine.map(function (t) { return t.i; }).indexOf(sel);
    for (var k = 1; k <= mine.length; k++) {
      var t = mine[(at + k) % mine.length];
      if (!t.read) { select(t.i); return; }
    }
  }
  function move(step) {
    var b = bench();
    if (!b || !b.reading) return;
    var mine = tiles(b);
    var at = mine.map(function (t) { return t.i; }).indexOf(sel);
    if (at < 0) return;
    var next = mine[Math.max(0, Math.min(mine.length - 1, at + step))];
    var inTiles = $("tiles").contains(document.activeElement);
    select(next.i);
    if (inTiles) focusTile(next.i);
  }
  function focusTile(i) {
    var node = $("tiles").querySelector('[data-i="' + i + '"]');
    if (node) node.focus();
  }
  function select(i) {
    sel = i;
    renderTiles();
    renderReadNow();
  }

  function renderTiles() {
    var b = bench(), holder = $("tiles");
    var sig = b.id + "|" + b.reading + "|" + b.filed + "|" + sel + "|" + b.words.map(function (w) { return w.map(function (t) { return t.read; }).join(","); }).join(";");
    holder.hidden = !b.words.length;
    if (holder.dataset.sig === sig) return;
    var had = holder.contains(document.activeElement) ? document.activeElement.getAttribute("data-i") : null;
    changed(holder, sig);
    var n = 0;
    b.words.forEach(function (w) {
      var group = el("span", "word");
      w.forEach(function (t) {
        var live = b.reading && !b.filed && !t.fixed;
        var node = el(live ? "button" : "span", "tile " + b.kind + (t.fixed ? " fixed" : "") + (t.i === sel ? " selected" : "") + (t.read ? " read" : ""));
        node.appendChild(el("span", "code", t.code));
        node.appendChild(el("span", "letter", t.read || (t.fixed ? " " : "?")));
        if (!t.fixed) n += 1;
        if (live) {
          node.type = "button";
          node.setAttribute("data-i", t.i);
          node.setAttribute("aria-pressed", String(t.i === sel));
          node.setAttribute("aria-label", "Symbol " + n + ": " + t.code + ", " + (t.read ? "you wrote " + t.read : "not read yet"));
        }
        group.appendChild(node);
      });
      holder.appendChild(group);
    });
    if (had !== null) focusTile(had);
  }

  function renderReadNow() {
    var b = bench();
    var t = b.reading && sel !== null ? tiles(b).filter(function (x) { return x.i === sel; })[0] : null;
    setText($("read-now"), t ? "Now reading " + t.help + ". Press its letter below, or type it." : "");
  }

  function renderTable() {
    var b = bench(), holder = $("letter-table");
    if (!changed(holder, b.reading ? b.kind : "none")) return;
    b.table.forEach(function (row) {
      var btn = el("button", "key-cell");
      btn.type = "button";
      btn.setAttribute("data-letter", row.letter);
      btn.appendChild(el("span", "key-letter", row.letter));
      btn.appendChild(el("span", "key-code", row.code + (row.value && b.kind === "bits" ? " = " + row.value : "")));
      holder.appendChild(btn);
    });
  }

  function renderChoices() {
    var b = bench();
    [1, 2].forEach(function (slot) {
      var select = $("decoder-" + slot);
      var sig = b.id + "|" + slot + "|" + b.choices.map(function (c) { return c.id; }).join();
      if (select.dataset.sig !== sig) {
        select.dataset.sig = sig;
        select.textContent = "";
        var none = el("option", null, slot === 1 ? "Choose a decoder" : "No second step");
        none.value = "";
        select.appendChild(none);
        b.choices.forEach(function (c) {
          if (slot === 2 && !c.second) return;
          var option = el("option", null, c.name);
          option.value = c.id;
          select.appendChild(option);
        });
      }
      var chosen = b.steps[slot - 1] ? b.steps[slot - 1].name : "";
      if (select.value !== chosen) select.value = chosen;
      select.disabled = b.filed || (slot === 2 && !b.steps.length);
    });
    var how = $("how-list-bench");
    if (changed(how, b.how.join("|"))) b.how.forEach(function (t) { how.appendChild(el("li", null, t)); });
  }

  function buildSetting(step) {
    var box = el("div", "setting setting-" + step.name);
    box.setAttribute("data-slot", step.slot + 1);
    var label = "Step " + (step.slot + 1) + ": ";
    if (step.name === "shift") {
      var row = el("div", "shift-row");
      var down = el("button", "shift-btn", "‹ back one");
      down.type = "button"; down.setAttribute("data-shift-by", "-1");
      var up = el("button", "shift-btn", "on one ›");
      up.type = "button"; up.setAttribute("data-shift-by", "1");
      var out = el("strong", "shift-value");
      row.appendChild(down); row.appendChild(out); row.appendChild(up);
      var range = el("input", "shift-range");
      range.type = "range"; range.min = "0"; range.max = "25"; range.step = "1";
      range.setAttribute("aria-label", label + "shift wheel");
      box.appendChild(row);
      box.appendChild(range);
      box.appendChild(el("div", "wheel-holder"));
    } else {
      var wrap = el("label", "key-pick", label + "key word ");
      var input = el("input", "key-input");
      input.type = "text"; input.maxLength = 12; input.autocomplete = "off"; input.spellcheck = false;
      input.setAttribute("autocapitalize", "characters");
      input.setAttribute("data-testid", "radio-decode-key");
      wrap.appendChild(input);
      box.appendChild(wrap);
    }
    return box;
  }

  function renderSettings() {
    var b = bench(), holder = $("decoder-settings");
    var needed = b.steps.filter(function (s) { return s.name === "shift" || s.name === "keyword"; });
    if (changed(holder, b.id + "|" + needed.map(function (s) { return s.slot + s.name; }).join())) {
      needed.forEach(function (s) { holder.appendChild(buildSetting(s)); });
    }
    needed.forEach(function (s) {
      var box = holder.querySelector('[data-slot="' + (s.slot + 1) + '"]');
      Array.prototype.forEach.call(box.querySelectorAll("input, button"), function (node) { node.disabled = b.filed; });
      if (s.name === "shift") {
        setText(box.querySelector(".shift-value"), "Shift " + s.shift);
        var range = box.querySelector(".shift-range");
        if (Number(range.value) !== s.shift) range.value = s.shift;
        var wheel = box.querySelector(".wheel-holder");
        if (wheel.dataset.svg !== s.wheel) { wheel.innerHTML = s.wheel; wheel.dataset.svg = s.wheel; }
      } else {
        var input = box.querySelector(".key-input");
        if (input.value.toUpperCase().replace(/[^A-Z]/g, "") !== s.key) input.value = s.key;
      }
    });
  }

  function renderHelpers() {
    var b = bench(), holder = $("helpers");
    if (!changed(holder, b.helpers.map(function (h) { return h.name + h.lines.join("/"); }).join("|"))) return;
    b.helpers.forEach(function (h) {
      if (!h.lines.length) return;
      var pre = el("pre", "helper helper-" + h.name, h.lines.join("\n"));
      pre.setAttribute("aria-label", "Helper for the " + h.name + " decoder");
      pre.tabIndex = 0;
      holder.appendChild(pre);
    });
  }

  function renderVerdict() {
    var v = A.view.verdict, b = bench(), card = $("verdict-card");
    var filedText = b.filed ? { kind: "filed", title: "In the Logbook", text: b.log, after: b.after } : null;
    var shown = v || filedText;
    card.hidden = !shown;
    if (!shown) return;
    card.className = "verdict-card " + shown.kind;
    setText($("verdict-title"), shown.title);
    setText($("verdict-text"), shown.text);
    setText($("verdict-after"), shown.after || "");
  }

  function renderBench() {
    var b = bench();
    $("bench-empty").hidden = Boolean(b);
    $("bench-body").hidden = !b;
    setText($("bench-message"), A.view.ok ? "" : A.view.message);
    if (!b) { setText($("bench-heading"), "Decoder bench"); setText($("bench-kind"), ""); return; }
    setText($("bench-heading"), b.title);
    setText($("bench-kind"), b.kind_words + (b.filed ? " · decoded" : ""));
    $("bench-clue").hidden = !b.clue;
    setText($("bench-clue"), b.clue);
    $("signal-raw").hidden = !b.raw;
    setText($("signal-raw"), b.raw);
    keepSelection(b);
    renderTiles();
    renderChoices();
    renderSettings();
    renderHelpers();
    $("read-box").hidden = !b.reading || b.filed;
    renderTable();
    renderReadNow();
    setText($("output"), b.output || b.note);
    $("output").classList.toggle("empty", !b.output);
    $("file-button").hidden = b.filed;
    renderVerdict();
  }

  function write(letter) {
    if (sel === null) return;
    var inTiles = $("tiles").contains(document.activeElement);
    var result = send({ action: "read", i: sel, letter: letter, all: $("match-checkbox").checked });
    if (result && result.ok) { A.sound("tap"); if (letter) advance(); }
    if (inTiles) focusTile(sel);                             // the focus ring follows the selected symbol, so there is only ever one
  }
  A.write = write;
  A.moveSelection = move;
  A.reading = function () { var b = bench(); return Boolean(b && b.reading && !b.filed); };

  // Keys: letters write into the selected symbol, the arrows move it, and , . < > turn the knob. Never while a field, a list or a window has the focus.
  function onKey(e) {
    if (e.ctrlKey || e.metaKey || e.altKey || e.defaultPrevented) return;
    var at = e.target;
    if (at && at.closest && at.closest("input, select, textarea")) return;
    var open = document.querySelectorAll("[role='dialog']:not([hidden]), [role='alertdialog']:not([hidden])");
    if (Array.prototype.some.call(open, function (d) { return d.getClientRects().length > 0; })) return;      // a window or question is up
    if (e.key === "," || e.key === ".") { e.preventDefault(); A.turn(e.key === "," ? -1 : 1); return; }
    if (e.key === "<" || e.key === ">") { e.preventDefault(); A.turn(e.key === "<" ? -10 : 10); return; }
    if (!A.reading()) return;
    if (/^[a-zA-Z]$/.test(e.key)) { e.preventDefault(); write(e.key.toUpperCase()); }
    else if (e.key === "Backspace" || e.key === "Delete") { e.preventDefault(); write(""); }
    else if ((e.key === "ArrowLeft" || e.key === "ArrowRight") && $("tiles").contains(at)) { e.preventDefault(); move(e.key === "ArrowLeft" ? -1 : 1); }
  }

  A.wireBench = function () {
    document.addEventListener("keydown", onKey);
    $("tiles").addEventListener("click", function (e) {
      var node = e.target.closest ? e.target.closest("button[data-i]") : null;
      if (node) select(Number(node.getAttribute("data-i")));
    });
    $("letter-table").addEventListener("click", function (e) {
      var node = e.target.closest ? e.target.closest("[data-letter]") : null;
      if (node) write(node.getAttribute("data-letter"));
    });
    [1, 2].forEach(function (slot) {
      $("decoder-" + slot).addEventListener("change", function () {
        send({ action: "decoder", slot: slot, name: $("decoder-" + slot).value });
        if (A.reading() && sel !== null) focusTile(sel);      // so the next key writes a letter, not a new decoder
      });
    });
    var holder = $("decoder-settings");
    function slotOf(node) { return Number(node.closest("[data-slot]").getAttribute("data-slot")); }
    holder.addEventListener("click", function (e) {
      var by = e.target.getAttribute && e.target.getAttribute("data-shift-by");
      if (!by) return;
      var slot = slotOf(e.target);
      var now = bench().steps[slot - 1].shift;
      A.sound("click_high");
      send({ action: "setting", slot: slot, shift: (now + Number(by) + 26) % 26 });
    });
    holder.addEventListener("input", function (e) {
      if (e.target.classList.contains("shift-range")) send({ action: "setting", slot: slotOf(e.target), shift: Number(e.target.value) });
      else if (e.target.classList.contains("key-input")) send({ action: "setting", slot: slotOf(e.target), key: e.target.value });
    });
    $("clear-button").addEventListener("click", function () {
      if (window.ConfirmDialog) {
        window.ConfirmDialog.ask({ id: "radio-decode-rub-out", message: "Rub out everything you have read in this message?", confirmLabel: "Rub it out", onConfirm: function () { send({ action: "clear" }); } });
      } else send({ action: "clear" });
    });
    $("file-button").addEventListener("click", function () {
      var result = send({ action: "file" });
      if (result && result.verdict) A.sound(result.verdict.kind === "filed" ? "success" : "soft_error");
      if (result && result.verdict && result.verdict.kind === "filed") $("verdict-card").scrollIntoView({ block: "nearest" });
    });
    $("match-checkbox").checked = A.lsGet(A.MATCH_KEY) !== "false";
    $("match-checkbox").addEventListener("change", function () { A.lsSet(A.MATCH_KEY, String($("match-checkbox").checked)); });
  };
  A.renderers.push(renderBench);
})();
