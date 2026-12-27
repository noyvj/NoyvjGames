/* Airlock Sorter, part 2: the airlock itself: the rule card, the parcel, the three doors, the keys and the countdown. Glue only: the page counts the
   clock down because the engine never reads one; what a parcel is and where it should go is the engine's answer. */
(function () {
  "use strict";

  var A = window.AirlockSorterApp;
  var $ = A.$, el = A.el, setText = A.setText, changed = A.changed, send = A.send;

  var clock = A.clock = { key: "", total: 0, left: 0, last: 0, paused: false };

  function dock() { return A.view ? A.view.dock : null; }
  function reducedMotion() { return document.documentElement.getAttribute("data-reduced-motion") === "true"; }
  function fx(name) { return document.documentElement.getAttribute("data-fx-" + name) !== "off" && !reducedMotion(); }
  function replay(node, cls) { node.classList.remove(cls); void node.offsetWidth; node.classList.add(cls); }

  A.parcelWords = function () {
    var d = dock();
    if (!d || !d.active) return "";
    if (d.parcel) return "Parcel " + d.number + " of " + d.total + ": " + d.parcel.words + ".";
    return d.waiting === "ready" ? "Press Space to start the clock." : "Press Space for the next parcel.";
  };

  // ---- anything that covers the airlock stops the clock; only the player starts it again ----
  function covered() {
    if (document.hidden) return true;
    if (document.getElementById("opening-screen")) return true;
    var nodes = document.querySelectorAll("#tutorial-overlay, #confirm-dialog-overlay, .save-widget-chooser, #kb-shortcuts-panel," +
      " #patches-panel, #achievements-panel, #changelog-panel, #settings-panel, #info-page-panel");
    for (var i = 0; i < nodes.length; i++) {
      if (!nodes[i].hidden && nodes[i].getClientRects().length) return true;
    }
    return false;
  }
  A.covered = covered;

  function setPaused(on) {
    if (clock.paused === on) return;
    clock.paused = on;
    renderControls();
  }

  function drawClock() {
    var d = dock();
    var on = clock.total > 0;
    var left = Math.max(0, clock.left);
    var shown = reducedMotion() ? Math.ceil(left / 1000) * 1000 : left;
    // The row is always there, so the doors never move under a finger.
    $("clock").classList.toggle("off", !on);
    $("clock-fill").style.width = on ? Math.round(100 * shown / clock.total) + "%" : "0%";
    var words = "";
    if (on) words = clock.paused ? "Paused" : (reducedMotion() ? Math.ceil(left / 1000) : (left / 1000).toFixed(1)) + " s";
    else if (d && d.active && !d.waiting) words = d.hint.rung ? "Stopped" : "No clock";
    setText($("clock-text"), words);
    $("clock").classList.toggle("low", on && left < 2000);
  }

  function tick() {
    if (!clock.total) return;
    var now = performance.now();
    var passed = Math.min(400, now - clock.last);     // a throttled or sleeping tab never eats the clock
    clock.last = now;
    if (clock.paused) return;
    if (covered()) { setPaused(true); return; }
    clock.left -= passed;
    drawClock();
    if (clock.left <= 0) {
      var d = dock();
      clock.total = 0;
      send({ action: "timeout", parcel: d.index });
    }
  }

  // A new parcel gets a new clock; a redraw of the same one keeps what is left of it.
  function setClock() {
    var d = dock();
    var limit = d && d.active ? d.limit_ms : 0;
    var key = limit ? [d.shift.id, d.index, limit].join("|") : "";
    if (key !== clock.key) {
      clock.key = key;
      clock.total = clock.left = limit;
      clock.last = performance.now();
      clock.paused = Boolean(limit) && covered();
    }
    drawClock();
  }

  // ---- drawing ----
  function renderCard(list, rows) {
    if (!changed(list, rows.map(function (r) { return r.words + r.lit; }).join("|"))) return;
    rows.forEach(function (row) {
      var li = el("li", row.lit ? "lit" : "");
      li.appendChild(el("span", "card-words", row.words));
      if (row.lit) li.appendChild(el("span", "card-mark", " ◀ this line"));
      list.appendChild(li);
    });
  }

  function buildBins() {
    var box = $("bins");
    if (!changed(box, "bins")) return;
    A.view.bins.forEach(function (b, i) {
      var btn = el("button", "bin bin-" + b.id);
      btn.type = "button";
      btn.setAttribute("data-bin", b.id);
      btn.setAttribute("data-testid", "airlock-sorter-bin-" + b.id);
      btn.setAttribute("aria-label", b.word + " (" + b.note + ")");
      btn.setAttribute("aria-keyshortcuts", ["ArrowLeft 1 A", "ArrowDown 2 S", "ArrowRight 3 D"][i]);
      btn.appendChild(el("span", "bin-arrow", b.arrow));
      btn.appendChild(el("span", "bin-word", b.word));
      btn.appendChild(el("span", "bin-note", b.note));
      box.appendChild(btn);
    });
  }

  function renderControls() {
    var d = dock();
    if (!d || !d.active) return;
    var go = $("go-button");
    var label = d.waiting === "ready" ? "Start the clock" : d.waiting === "miss" ? "Next parcel" : clock.paused ? "Resume" : "";
    go.hidden = !label;
    setText(go, label);
    var stop = Boolean(label);
    $("bins").querySelectorAll("button").forEach(function (btn) {
      btn.setAttribute("aria-disabled", String(stop));
      btn.classList.toggle("suggested", btn.getAttribute("data-bin") === d.hint.bin);
    });
    $("hint-button").hidden = !d.hint.can_ask;
    setText($("hint-button"), d.hint.rung ? "Which door?" : "Suggestion?");
    $("pause-button").hidden = !clock.total || clock.paused;
    drawClock();
  }

  function renderRun() {
    var d = dock();
    var active = Boolean(d && d.active);
    var summary = A.view.summary;
    $("dock-run").hidden = !active;
    $("dock-idle").hidden = active || Boolean(summary);
    $("dock-summary").hidden = active || !summary;
    var head = active ? d.shift : summary ? summary.shift : null;
    setText($("dock-heading"), head ? "Shift " + head.number + ": " + head.title : "The airlock");
    buildBins();
    setClock();
    if (!active) return;
    setText($("run-count"), "Parcel " + d.number + " of " + d.total + " · " + d.right + " sent right · " + d.missed + " in the net");
    renderCard($("card"), d.card);
    var parcel = $("parcel");
    parcel.hidden = !d.parcel;
    $("parcel-wait").hidden = Boolean(d.parcel);
    setText($("parcel-wait"), d.waiting === "ready" ? d.shift.note + " The first parcel waits behind the hatch until you start." :
      "The clock waits while you read the card.");
    if (d.parcel) {
      var key = d.shift.id + "|" + d.index;
      if (parcel.dataset.key !== key) {
        parcel.dataset.key = key;
        $("parcel-art").innerHTML = d.parcel.art;   // engine-built SVG, no user text
        var tags = $("parcel-tags");
        tags.textContent = "";
        d.parcel.tags.forEach(function (t, i) { tags.appendChild(el("li", null, i === 1 && d.parcel.glyph ? d.parcel.glyph + " " + t : t)); });
        if (fx("slide")) replay(parcel, "arrive");
      }
    } else {
      parcel.dataset.key = "";
    }
    var hint = $("hint-text");
    hint.hidden = !d.hint.text;
    setText(hint, d.hint.text);
    renderControls();
  }

  // What the last send did: shown under the doors until the next one.
  function renderFeedback() {
    var box = $("feedback");
    var v = A.view;
    var f = v.feedback;
    if (!f) {
      var keep = A.lastAction === "hint" || A.lastAction === "speed" || (v.dock.active && v.dock.waiting === "miss");
      if (!keep) { setText(box, ""); box.className = "feedback"; }
      return;
    }
    box.className = "feedback " + (f.right ? "right" : "wrong");
    setText(box, (f.right ? "✓ " : "✗ ") + f.text + (f.right ? "" : " It was: " + f.parcel + "."));
    var door = $("bins").querySelector('[data-bin="' + f.bin + '"]');
    if (door && fx("glow")) replay(door, "flash");
    if (!f.right && fx("shake")) replay($("dock-panel"), "shake");
    A.sound(v.finished ? "level_complete" : f.right ? "tap" : "soft_error");
    if (v.finished) document.dispatchEvent(new CustomEvent("noyvj-level-complete"));
  }

  function renderSummary() {
    var s = A.view.summary;
    if (!s || A.view.dock.active) return;
    var art = $("summary-art");
    if (art.dataset.sig !== s.shift.id + s.title + s.art.length) {
      art.dataset.sig = s.shift.id + s.title + s.art.length;
      art.innerHTML = s.art;   // engine-built SVG
      if (fx("pop")) replay(art, "pop");
    }
    setText($("summary-title"), s.title);
    var notes = $("summary-notes");
    notes.textContent = "";
    s.notes.forEach(function (n) { notes.appendChild(el("li", null, n)); });
    $("summary-misses-box").hidden = !s.misses.length;
    var list = $("summary-misses");
    list.textContent = "";
    s.misses.forEach(function (m) {
      var li = el("li");
      li.appendChild(el("strong", null, m.words + ". "));
      li.appendChild(document.createTextNode((m.chosen ? "You sent it to the " + m.chosen + ". " : "The clock ran out. ") + "Line " + m.line + ": " + m.rule + "."));
      list.appendChild(li);
    });
    var next = $("summary-next-button");
    setText(next, "Shift " + s.offer.number + ": " + s.offer.title);
    next.setAttribute("data-shift", s.offer.id);
    $("summary-again-button").setAttribute("data-shift", s.shift.id);
  }

  function renderIdle() {
    if (A.view.dock.active) return;
    var offer = A.view.dock.offer;
    setText($("idle-text"), "Next up: shift " + offer.number + ", " + offer.title + " (" + offer.watch + "). " + offer.note);
    var btn = $("idle-start-button");
    btn.hidden = false;
    setText(btn, "Start shift " + offer.number);
    btn.setAttribute("data-shift", offer.id);
  }

  // ---- playing ----
  function focusDock() { $("dock-panel").focus({ preventScroll: true }); }
  function showDock() {
    if (window.NOYVJ_LAYOUT !== "pc") $("dock-panel").scrollIntoView({ block: "start" });
    var go = $("go-button");
    if (!go.hidden && !$("dock-run").hidden) go.focus({ preventScroll: true });
    else focusDock();
  }

  A.startShift = function (id) {
    var d = dock();
    function begin() {
      clock.key = "";
      var result = send({ action: "start", shift: id });
      if (result && result.ok) showDock();
    }
    if (d && d.active && d.index > 0 && d.shift.id !== id) {
      A.askThen("airlock-sorter-switch", "Put away shift " + d.shift.number + " half way and start another? Sorted parcels still count.",
        "Start the other shift", begin);
    } else if (d && d.active && d.shift.id === id) {
      showDock();
    } else {
      begin();
    }
  };

  function sendTo(bin) {
    var d = dock();
    if (!d || !d.active || d.waiting || clock.paused || !d.parcel) return;
    send({ action: "sort", bin: bin, parcel: d.index });
    var after = dock();
    if (after.active && after.waiting) $("go-button").focus({ preventScroll: true });
    else if (!after.active) $("summary-next-button").focus({ preventScroll: true });
  }

  function goOn() {
    var d = dock();
    if (!d || !d.active) return;
    if (d.waiting) {
      clock.key = "";
      send({ action: "next" });
    } else {
      clock.paused = false;
      clock.last = performance.now();
      renderControls();
    }
    focusDock();
  }

  function onKey(e) {
    var d = dock();
    if (!d || !d.active || e.ctrlKey || e.metaKey || e.altKey || covered()) return;
    var tag = e.target && e.target.tagName;
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
    var key = e.key.length === 1 ? e.key.toLowerCase() : e.key;
    var bin = { ArrowLeft: "stores", "1": "stores", a: "stores", ArrowDown: "lab", "2": "lab", s: "lab",
      ArrowRight: "airlock", "3": "airlock", d: "airlock" }[key];
    if (bin) {
      e.preventDefault();
      if (!e.repeat) sendTo(bin);                  // a held key sends one parcel, never a run of them
    } else if (key === " " || key === "Enter") {
      if (tag === "BUTTON" || tag === "A" || tag === "SUMMARY") return;     // the control does its own thing
      e.preventDefault();
      if (!e.repeat && (d.waiting || clock.paused)) goOn();
    } else if (key === "p" && !e.repeat) {
      if (clock.paused) goOn();
      else if (clock.total) setPaused(true);
    } else if (key === "h" && !e.repeat && !d.waiting && !clock.paused && d.hint.can_ask) {
      send({ action: "hint" });
    }
  }

  A.wireDock = function () {
    $("bins").addEventListener("click", function (e) {
      var btn = e.target.closest("[data-bin]");
      if (btn) sendTo(btn.getAttribute("data-bin"));
    });
    $("go-button").addEventListener("click", goOn);
    $("pause-button").addEventListener("click", function () { setPaused(true); $("go-button").focus({ preventScroll: true }); });
    $("hint-button").addEventListener("click", function () {
      var d = dock();
      if (d && d.active && !d.waiting && !clock.paused) send({ action: "hint" });
      focusDock();
    });
    $("leave-button").addEventListener("click", function () {
      var d = dock();
      function leave() { send({ action: "leave" }); }
      if (d && d.active && d.index > 0) A.askThen("airlock-sorter-leave", "Put this shift away? Sorted parcels still count; the patch waits.", "Leave the shift", leave);
      else leave();
    });
    ["idle-start-button", "summary-next-button", "summary-again-button"].forEach(function (id) {
      $(id).addEventListener("click", function () { A.startShift($(id).getAttribute("data-shift")); });
    });
    $("summary-close-button").addEventListener("click", function () { send({ action: "leave" }); focusDock(); });
    document.addEventListener("keydown", onKey);
    document.addEventListener("visibilitychange", function () { if (document.hidden && clock.total) setPaused(true); });
    setInterval(tick, 100);      // the only timer: it counts down the view's limit_ms
  };

  A.renderers.push(renderRun, renderFeedback, renderSummary, renderIdle);
})();
