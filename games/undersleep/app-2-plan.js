/* Undersleep, part 2: who and how they are, the ring, the block list, adding and moving blocks, the question card and the day's debrief. */
(function () {
  "use strict";

  var A = window.UndersleepApp;
  var $ = A.$, el = A.el, setText = A.setText;
  var chosen = "work";
  var held = null;           // the debrief on screen until it is closed
  var drag = null;
  var gesture = 0;           // one number per drag, so the whole drag is one undo step

  function pad(n) { return (n < 10 ? "0" : "") + n; }
  function clock(m) { m = ((m % 1440) + 1440) % 1440; return pad(Math.floor(m / 60)) + ":" + pad(m % 60); }

  function renderWho() {
    var v = A.view;
    v.meters.forEach(function (m) { var node = $("hud-" + m.id); if (node) setText(node, String(m.value)); });
    A.svg($("who-portrait"), v.who.portrait);
    setText($("who-name"), v.who.name);
    setText($("day-label"), "Day " + v.day);
    setText($("who-line"), v.who.chronotype + ". " + v.who.blurb);
    var box = $("meters");
    if (!A.changed(box, JSON.stringify(v.meters))) return;
    v.meters.forEach(function (m) {
      var card = el("div", "meter");
      var head = el("div", "meter-head");
      head.appendChild(el("span", null, m.icon + " " + m.label));
      head.appendChild(el("span", "meter-value", String(m.value)));
      card.appendChild(head);
      var bar = el("span", "bar");
      bar.setAttribute("aria-hidden", "true");
      var fill = el("span");
      fill.style.width = m.value + "%";
      bar.appendChild(fill);
      card.appendChild(bar);
      card.appendChild(el("span", "meter-note", m.note));
      box.appendChild(card);
    });
  }

  function select(i) {
    A.selected = i;
    A.send({ action: "open" });
  }

  function keyOnRow(event, b) {
    var keys = { ArrowLeft: ["nudge", -1], ArrowRight: ["nudge", 1], ArrowUp: ["resize", 1], ArrowDown: ["resize", -1] };
    if (keys[event.key]) {
      event.preventDefault();
      A.selected = b.i;
      var hour = event.shiftKey && window.NOYVJ_LAYOUT === "pc" && keys[event.key][0] === "nudge" ? 4 : 1;
      A.send({ action: keys[event.key][0], i: b.i, by: keys[event.key][1] * hour });
    } else if (event.key === "Delete" || event.key === "Backspace") {
      event.preventDefault();
      A.selected = null;
      A.send({ action: "remove", i: b.i });
    }
  }

  function tool(text, label, key, click) {
    var b = A.button("", text, key, click);
    b.setAttribute("aria-label", label);
    return b;
  }

  function renderList() {
    var v = A.view, list = $("block-list");
    if (!A.changed(list, JSON.stringify(v.blocks) + A.selected)) return;
    v.blocks.forEach(function (b, n) {
      var locked = b.i < 0;
      var row = el("li", "block-row" + (locked ? " locked" : "") + (b.i === A.selected ? " selected" : ""));
      row.dataset.start = String(b.start);
      row.dataset.i = String(b.i);
      var main = el("div", "block-main");
      main.appendChild(el("strong", null, b.icon + " " + b.label));
      main.appendChild(el("span", "block-time", b.time + " (" + b.lasting + ")"));
      if (b.fit_words) main.appendChild(el("span", "block-fit", b.fit_words));
      if (locked) main.appendChild(el("span", "block-fit", "\uD83D\uDD12 " + b.note));
      if (b.pinned) main.appendChild(el("span", "block-fit", "\uD83D\uDCCC Locked in place"));
      row.appendChild(main);
      if (!locked) {
        row.tabIndex = 0;
        row.setAttribute("data-key", "row-" + b.i);
        row.setAttribute("aria-label", b.label + ", " + b.time + ". Arrows move or resize, Delete removes.");
        row.addEventListener("keydown", function (e) { if (e.target === row) keyOnRow(e, b); });
        var tools = el("div", "block-tools");
        var name = b.label + " " + b.time;
        function act(request) { return function () { A.selected = b.i; request.i = b.i; A.send(request); }; }
        tools.appendChild(tool("\u25C0 15", "Move " + name + " earlier", "e-" + n, act({ action: "nudge", by: -1 })));
        tools.appendChild(tool("15 \u25B6", "Move " + name + " later", "l-" + n, act({ action: "nudge", by: 1 })));
        tools.appendChild(tool("\u2212", "Shorten " + name, "s-" + n, act({ action: "resize", by: -1 })));
        tools.appendChild(tool("+", "Lengthen " + name, "g-" + n, act({ action: "resize", by: 1 })));
        tools.appendChild(tool("\u2715", "Remove " + name, "x-" + n, function () { A.selected = null; A.send({ action: "remove", i: b.i }); }));
        if (window.NOYVJ_LAYOUT === "pc") {
          var more = tool("\u22EF", "More for " + name, "m-" + n, null);
          more.className = "more-button";
          more.setAttribute("aria-haspopup", "menu");
          tools.appendChild(more);
        }
        row.appendChild(tools);
      }
      list.appendChild(row);
    });
    if (!v.blocks.length) list.appendChild(el("li", "note", "The ring is empty. Choose a block above and press Add."));
    A.restoreFocus(list);
  }

  function renderPalette() {
    var v = A.view, box = $("palette");
    if (!v.palette.some(function (p) { return p.kind === chosen; })) chosen = "work";
    if (!A.changed(box, v.palette.map(function (p) { return p.kind; }).join() + chosen)) return;
    v.palette.forEach(function (p) {
      var b = A.button("", "", "p-" + p.kind, function () { chosen = p.kind; renderPalette(); });
      b.appendChild(el("span", "ico", p.icon));
      b.appendChild(el("span", null, p.label));
      b.setAttribute("aria-pressed", String(p.kind === chosen));
      b.setAttribute("data-kind", p.kind);
      b.title = p.lasting;
      box.appendChild(b);
    });
    A.restoreFocus(box);
  }

  function renderDay() {
    var v = A.view;
    setText($("clock-words"), v.clock_words);
    setText($("routine-note"), v.routine);
    A.svg($("ring-holder"), v.ring);
    setText($("covered-line"), v.covered);
    setText($("hidden-note"), v.hidden.length ? "Sitting out today because a fixed block is in the way: " + v.hidden.join(", ") + "." : "");
    var row = $("template-row");
    if (A.changed(row, JSON.stringify(v.templates) + v.has_my_plan)) {
      v.templates.forEach(function (t) {
        row.appendChild(A.button("", t.label, "t-" + t.id, function () { A.selected = null; A.send({ action: "template", id: t.id }); }));
      });
      if (v.has_my_plan) row.appendChild(A.button("", "My own day", "t-mine", function () { A.selected = null; A.send({ action: "template", id: "mine" }); }));
      A.restoreFocus(row);
    }
    $("run-button").setAttribute("aria-disabled", String(Boolean(v.pending)));
  }

  function renderRhythm() {
    var v = A.view, card = $("rhythm-card");
    if (A.changed(card, JSON.stringify(v.rhythm_card) + v.recent_stars.join())) {
      card.appendChild(el("p", "strong", "\uD83C\uDFB5 Rhythm " + v.rhythm_card.rhythm + ", bonus " + v.rhythm_card.bonus));
      v.rhythm_card.lines.forEach(function (t) { card.appendChild(el("p", "note", t)); });
      if (v.recent_stars.length) card.appendChild(el("p", "note", "Recent days: " + v.recent_stars.map(function (n) { return "\u2605\u2605\u2605".slice(0, n); }).join("  ")));
    }
    var row = $("preset-row");
    row.hidden = !(v.char === "you" && v.mode === "days" && v.days_done === 0);
    if (row.hidden) return;
    if (!A.changed(row, JSON.stringify(v.presets))) return;
    row.appendChild(el("p", "note", "Start as (you can change it later):"));
    v.presets.forEach(function (p) {
      var b = A.button("", p.label, "pr-" + p.id, function () { A.send({ action: "preset", id: p.id }); });
      b.setAttribute("aria-pressed", String(p.on));
      b.title = p.blurb;
      row.appendChild(b);
    });
    A.restoreFocus(row);
  }

  function renderPending() {
    var v = A.view, card = $("pending-card");
    var was = card.hidden;
    card.hidden = !v.pending;
    if (!v.pending) { card.dataset.id = ""; return; }
    if (card.dataset.id !== v.pending.id) {
      card.dataset.id = v.pending.id;
      setText($("pending-title"), v.pending.title);
      setText($("pending-text"), v.pending.text);
      var row = $("pending-choices");
      row.textContent = "";
      v.pending.choices.forEach(function (c, i) {
        var b = A.button("", c, "c-" + i, function () { A.send({ action: v.pending.action, i: i }); });
        b.setAttribute("data-testid", "undersleep-choice-" + i);
        row.appendChild(b);
      });
    }
    if (was && A.lastAction !== "open") { card.focus(); card.scrollIntoView({ block: "nearest" }); }
  }

  function renderDebrief() {
    var v = A.view, card = $("debrief-card");
    if (v.debrief) held = v.debrief;          // only the reply that finished a day carries it
    var was = card.hidden;
    card.hidden = !held;
    if (!held || !v.debrief) return;
    var r = held.report;
    setText($("debrief-title"), held.name + ": how the day went");
    setText($("debrief-stars"), "\u2605\u2605\u2605".slice(0, r.stars) + "\u2606\u2606\u2606".slice(0, 3 - r.stars) + "  " + r.stars + " of 3 stars, day " + r.day);
    A.svg($("debrief-scene"), held.scene);
    var chips = $("debrief-numbers");
    chips.textContent = "";
    function chip(text) { chips.appendChild(el("li", null, text)); }
    function signed(n) { return (n > 0 ? "+" : "") + n; }
    chip("Energy " + signed(r.energy));
    chip("Mood " + signed(r.mood));
    chip("Rhythm " + signed(r.rhythm));
    chip("Output +" + r.output);
    chip("Goodwill +" + r.goodwill);
    var lines = $("debrief-lines");
    lines.textContent = "";
    (r.lines || []).forEach(function (t) { lines.appendChild(el("p", null, t)); });
    var mean = $("debrief-meanwhile");
    mean.hidden = !(r.meanwhile && r.meanwhile.length);
    mean.textContent = "";
    (r.meanwhile || []).forEach(function (t) { mean.appendChild(el("p", null, t)); });
    if (was) { card.focus({ preventScroll: true }); card.scrollIntoView({ block: "nearest" }); A.sound(r.stars === 3 ? "success" : "confirm"); }
  }

  function closeDebrief() {
    held = null;
    $("debrief-card").hidden = true;
    $("plan-panel").focus({ preventScroll: true });
    $("plan-panel").scrollIntoView({ block: "start" });
  }
  A.forgetDebrief = function () { held = null; };

  // ---- the ring: press a block to pick it up, drag it round; press empty ring to add the chosen block there ----------------------
  function minutesAt(event) {
    var box = $("ring-holder").querySelector("svg").getBoundingClientRect();
    var x = event.clientX - box.left - box.width / 2, y = event.clientY - box.top - box.height / 2;
    var turn = (Math.atan2(y, x) + Math.PI / 2) / (2 * Math.PI);
    var radius = Math.sqrt(x * x + y * y) / (box.width / 340);
    return { minutes: Math.round(((turn + 1) % 1) * 96) % 96 * 15, radius: radius };
  }

  // One drag surface for the ring and the Desktop strip: `locate` turns a pointer into a time (and whatever says it is on the track).
  A.dragSurface = function (holder, locate, onEmpty) {
    holder.addEventListener("pointerdown", function (event) {
      if (event.button > 0) return;
      var group = event.target.closest ? event.target.closest(".us-block") : null;
      if (!A.view || A.view.pending) return;
      var at = locate(event);
      if (group) {
        var i = Number(group.getAttribute("data-i"));
        if (i < 0) return;
        var block = A.view.blocks.filter(function (b) { return b.i === i; })[0];
        if (!block) return;
        drag = { i: i, offset: (at.minutes - block.start + 1440) % 1440, start: block.start, moved: false, g: ++gesture };
        A.selected = i;
        holder.setPointerCapture(event.pointerId);
        A.send({ action: "open" });
      } else if (onEmpty) {
        onEmpty(at, event);
      }
    });
    holder.addEventListener("pointermove", function (event) {
      if (!drag) return;
      var start = (locate(event).minutes - drag.offset + 1440) % 1440;
      if (start === drag.start) return;
      var result = A.send({ action: "move", i: drag.i, start: start, g: drag.g });
      if (result && result.ok) drag.start = start;
      else A.showToast("");
    });
    function drop() { drag = null; }
    holder.addEventListener("pointerup", drop);
    holder.addEventListener("pointercancel", drop);
  };

  function wireRing() {
    A.dragSurface($("ring-holder"), minutesAt, function (at) {
      if (A.isPhone && A.isPhone()) return;          // on a phone a tap opens the block picker instead (app-phone-ring.js)
      if (at.radius > 109 && at.radius < 148) A.send({ action: "add", kind: chosen, start: at.minutes });
    });
  }
  A.chosenKind = function () { return chosen; };
  A.ringAt = minutesAt;

  A.wirePlan = function () {
    var startSelect = $("add-start");
    var auto = el("option", null, "First free gap");
    auto.value = "";
    startSelect.appendChild(auto);
    for (var m = 0; m < 1440; m += 15) {
      var o = el("option", null, clock(m));
      o.value = String(m);
      startSelect.appendChild(o);
    }
    $("add-button").addEventListener("click", function () {
      var request = { action: "add", kind: chosen };
      if (startSelect.value !== "") request.start = Number(startSelect.value);
      A.send(request);
    });
    $("run-button").addEventListener("click", function () { A.selected = null; A.send({ action: "run" }); });
    $("clear-button").addEventListener("click", function () {
      A.askThen("undersleep-clear", "Take every block off today's ring?", "Clear it", function () { A.selected = null; A.send({ action: "clear_plan" }); });
    });
    $("save-template-button").addEventListener("click", function () { A.send({ action: "save_template" }); A.showToast(A.view.message); });
    $("debrief-close").addEventListener("click", closeDebrief);
    wireRing();
    document.addEventListener("keydown", function (event) {
      if (event.key === "r" && !event.ctrlKey && !event.metaKey && !event.altKey && !/INPUT|SELECT|TEXTAREA/.test(event.target.tagName) && A.engine) {
        $("run-button").click();
      }
    });
  };
  A.renderers.push(renderWho, renderPalette, renderList, renderDay, renderRhythm, renderPending, renderDebrief);
})();
