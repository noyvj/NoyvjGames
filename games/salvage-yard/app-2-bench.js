/* Salvage Yard, part 2: the bench: the slots, the drawing, the pile, the tray, the repair sheet, the finished card, and the keys. Glue only: whether a part
   belongs or may go in is always the engine's answer. */
(function () {
  "use strict";

  var A = window.SalvageYardApp;
  var $ = A.$, el = A.el, setText = A.setText, changed = A.changed, send = A.send, button = A.button;

  function reducedMotion() { return document.documentElement.getAttribute("data-reduced-motion") === "true"; }
  function fx(name) { return document.documentElement.getAttribute("data-fx-" + name) !== "off" && !reducedMotion(); }
  function replay(node, cls) { node.classList.remove(cls); void node.offsetWidth; node.classList.add(cls); }
  function bench() { return A.view ? A.view.bench : null; }
  // The Desktop frame never scrolls as a whole (only its panels do), so only the Classic page is scrolled to what matters.
  function reveal(node, block) {
    if (document.documentElement.getAttribute("data-layout") === "pc" && window.innerWidth >= 960) return;
    node.scrollIntoView({ block: block });
  }

  function partCard(art, name, words) {
    var card = el("li", "part-card");
    if (art) card.appendChild(A.art("span", "part-art", art));
    var text = el("span", "part-words");
    text.appendChild(el("span", "part-name", name));
    text.appendChild(el("span", "part-desc", words));
    card.appendChild(text);
    return card;
  }

  function renderPile(b) {
    var list = $("pile-list");
    var left = b.pile.filter(function (p) { return !p.sorted; });
    if (!changed(list, b.id + "|" + left.map(function (p) { return p.index + p.label; }).join(","))) return;
    left.forEach(function (p) {
      var card = partCard(p.art, p.label, p.words);
      card.setAttribute("data-item", p.index);
      var actions = el("span", "part-actions");
      [["keep", "Tray"], ["scrap", "Scrap"]].forEach(function (choice) {
        var btn = button("sort-button sort-" + choice[0], choice[1], "salvage-yard-" + choice[0] + "-" + p.index);
        btn.setAttribute("data-to", choice[0]);
        btn.setAttribute("aria-label", (choice[0] === "keep" ? "Keep in the tray: " : "Scrap: ") + p.label + ", " + p.words);
        btn.setAttribute("aria-keyshortcuts", choice[0] === "keep" ? "K" : "S");
        actions.appendChild(btn);
      });
      card.appendChild(actions);
      list.appendChild(card);
    });
  }

  function renderTray(b) {
    var list = $("tray-list");
    var before = list.dataset.job === b.id ? (list.dataset.parts || "").split(",") : null;
    var now = b.tray.map(function (p) { return p.part; });
    if (!changed(list, b.id + "|" + b.tray.map(function (p) { return p.part + p.ready; }).join(","))) return;
    list.dataset.job = b.id;
    list.dataset.parts = now.join(",");
    b.tray.forEach(function (p) {
      var li = el("li");
      var btn = button("tray-part", undefined, "salvage-yard-fit-" + p.part);
      btn.setAttribute("data-part", p.part);
      btn.setAttribute("aria-label", "Fit " + p.name + ", " + p.words + (p.ready ? ", can go in now" : ""));
      btn.appendChild(A.art("span", "part-art", p.art));
      var text = el("span", "part-words");
      text.appendChild(el("span", "part-name", p.name));
      text.appendChild(el("span", "part-desc", p.words));
      if (p.ready) text.appendChild(el("span", "part-ready", "✓ can go in now"));
      btn.appendChild(text);
      li.appendChild(btn);
      if (before && before.indexOf(p.part) === -1 && fx("slide")) li.classList.add("arrive");
      list.appendChild(li);
    });
  }

  function renderPapers(b) {
    var sheet = $("sheet-list");
    if (changed(sheet, b.id + b.sheet.map(function (l) { return l.done; }).join(""))) {
      b.sheet.forEach(function (line) {
        var li = el("li", line.done ? "done" : "");
        li.appendChild(el("span", null, line.text));
        if (line.done) li.appendChild(el("span", "done-mark", " ✓ done"));
        sheet.appendChild(li);
      });
    }
  }

  function renderSlots(b) {
    var list = $("slot-list");
    if (!changed(list, b.id + b.slots.map(function (s) { return (s.found ? "1" : "0") + (s.art ? "a" : "w"); }).join(""))) return;
    b.slots.forEach(function (slot) {
      var card = partCard(slot.art, slot.name, slot.words);
      card.classList.add("slot-card");
      if (slot.found) {
        card.classList.add("found");
        card.querySelector(".part-words").appendChild(el("span", "part-ready", "✓ found"));
      }
      list.appendChild(card);
    });
  }

  var shownJob = "", shownPhase = "";

  function renderRun(b) {
    setText($("run-title"), b.title + " · " + b.kind + " · " + b.owner);
    setText($("run-phase"), b.phase === "sort" ? "Step 1 of 2: sort the pile (" + b.left_to_sort + " left)."
      : "Step 2 of 2: fit the parts (" + b.fitted.length + " of " + b.slots.length + " in).");
    var drawing = $("drawing");
    if (drawing.dataset.sig !== b.drawing) { drawing.dataset.sig = b.drawing; drawing.innerHTML = b.drawing; }   // engine-built SVG
    $("sort-box").hidden = b.phase !== "sort";
    $("tray-box").hidden = b.phase !== "fit";
    $("slot-box").hidden = b.phase !== "sort";
    drawing.hidden = b.phase !== "fit";
    if (b.id !== shownJob) {
      $("sheet-box").open = true;
      setText($("feedback"), "");
      $("feedback").className = "feedback";
      shownJob = b.id;
    }
    renderSlots(b);
    renderPile(b);
    renderTray(b);
    renderPapers(b);
    $("hint-text").hidden = !b.hint;
    setText($("hint-text"), b.hint);
    setText($("hint-button"), b.hint_word);
    $("undo-button").hidden = b.phase !== "fit";
    $("undo-button").setAttribute("aria-disabled", String(!b.can_undo));
  }

  function renderDone(done) {
    var art = $("done-art");
    if (art.dataset.sig !== done.id + done.notes.join()) {
      art.dataset.sig = done.id + done.notes.join();
      art.innerHTML = done.art;   // engine-built SVG
    }
    setText($("done-title"), done.title + " is whole again.");
    var notes = $("done-notes");
    if (changed(notes, done.id + done.notes.join())) done.notes.forEach(function (n) { notes.appendChild(el("li", null, n)); });
    $("done-log").hidden = !done.log;
    setText($("done-log-text"), done.log);
    setText($("done-log-owner"), done.log ? "From " + done.owner : "");
    $("done-next-button").setAttribute("data-job", done.next);
  }

  function renderBench() {
    var b = bench(), done = A.view.done;
    $("bench-idle").hidden = Boolean(b || done);
    $("bench-run").hidden = !b;
    $("bench-done").hidden = !done;
    var next = A.view.stats.next_job;
    var offer = null;
    A.view.board.forEach(function (c) { c.jobs.forEach(function (j) { if (j.id === next) offer = j; }); });
    $("idle-start-button").hidden = !offer;
    if (offer) {
      setText($("idle-start-button"), "Start: " + offer.title);
      $("idle-start-button").setAttribute("data-job", offer.id);
    }
    if (b) renderRun(b);
    else shownJob = "";
    if (done) renderDone(done);
  }

  // ---- what each reply sounds and looks like -------------------------------------------------------------------------
  function react() {
    var v = A.view;
    if (A.lastAction === "open") return;
    var moved = ["sort", "fit", "hint", "unfit", "restart"].indexOf(A.lastAction) !== -1;
    if (moved && v.bench) {
      var line = $("feedback");
      setText(line, v.message);
      line.className = "feedback " + (v.ok ? "right" : "wrong");
      // "Suggestion?" sits under the whole bench and its answer above it: bring the answer to the player.
      if (A.lastAction === "hint") line.scrollIntoView({ block: "nearest" });
    }
    if (v.refused) {
      if (fx("wobble")) replay($("bench-run").querySelector(".work-left"), "wobble");
      A.sound("error");
    } else if (v.restored) {
      A.sound("success");
    } else if (v.ok && moved) {
      A.sound("click");
    }
  }

  // ---- acting, and keeping the focus somewhere sensible ---------------------------------------------------------------
  function act(request, after) {
    var result = send(request);
    if (result && after) after(result);
    return result;
  }

  function focusFirst(selectors) {
    for (var i = 0; i < selectors.length; i++) {
      var node = document.querySelector(selectors[i]);
      if (node && node.getClientRects().length) { node.focus({ preventScroll: true }); return; }
    }
  }

  function afterMove(position, to) {
    return function (result) {
      if (result.done) { focusFirst(["#done-title"]); reveal($("done-title"), "center"); return; }
      if (!result.bench) return;
      if (result.bench.phase === "sort") {
        var cards = document.querySelectorAll("#pile-list [data-item]");
        var card = cards[Math.min(position, cards.length - 1)];
        if (card) card.querySelector('[data-to="' + to + '"]').focus({ preventScroll: true });
      } else {
        var parts = document.querySelectorAll("#tray-list button");
        if (parts.length) parts[Math.min(position, parts.length - 1)].focus({ preventScroll: true });
      }
    };
  }

  function indexOfCard(card) { return Array.prototype.indexOf.call(card.parentNode.children, card); }

  function sortFrom(btn, keyboard) {
    var card = btn.closest("[data-item]");
    var to = btn.getAttribute("data-to");
    act({ action: "sort", item: Number(card.getAttribute("data-item")), to: to }, keyboard ? afterMove(indexOfCard(card), to) : null);
  }

  A.startJob = function (id) {
    var b = bench();
    var begin = function () {
      act({ action: "start", job: id }, function (result) {
        if (!result.ok) return;
        reveal($("bench-panel"), "start");
        $("bench-panel").focus({ preventScroll: true });
      });
    };
    if (b && b.id !== id && (b.left_to_sort < b.pile.length)) {
      A.askThen("salvage-yard-swap", "Put away " + b.title + "? Its half-built parts go back in the pile. Your shelf and stars are kept.", "Put it away", begin);
    } else if (b && b.id === id) {
      reveal($("bench-panel"), "start");
      $("bench-panel").focus({ preventScroll: true });
    } else begin();
  };

  function step(list, from, delta) {
    var buttons = Array.prototype.slice.call(list.querySelectorAll(from.matches("[data-to]") ? '[data-to="' + from.getAttribute("data-to") + '"]' : "button"));
    var at = buttons.indexOf(from) + delta;
    if (at >= 0 && at < buttons.length) buttons[at].focus();
  }

  function onKey(e) {
    if (e.ctrlKey || e.metaKey || e.altKey || !A.engine || !bench()) return;
    var target = e.target;
    if (target && /^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName)) return;
    var key = e.key.toLowerCase();
    var list = target && target.closest ? target.closest("#pile-list, #tray-list") : null;
    if (list && /^arrow/.test(key)) {
      var card = target.closest("[data-item]");
      if (card && (key === "arrowleft" || key === "arrowright")) {
        e.preventDefault();
        card.querySelector('[data-to="' + (key === "arrowleft" ? "keep" : "scrap") + '"]').focus();
      } else {
        e.preventDefault();
        step(list, target, key === "arrowup" || key === "arrowleft" ? -1 : 1);
      }
      return;
    }
    if (e.repeat) return;
    if ((key === "k" || key === "s") && list && list.id === "pile-list") {
      e.preventDefault();
      var to = key === "k" ? "keep" : "scrap";
      sortFrom(target.closest("[data-item]").querySelector('[data-to="' + to + '"]'), true);
    } else if (key === "u" && bench().phase === "fit") {
      e.preventDefault();
      act({ action: "unfit" });
    } else if (key === "h") {
      e.preventDefault();
      act({ action: "hint" });
    }
  }

  A.wireBench = function () {
    $("pile-list").addEventListener("click", function (e) {
      var btn = e.target.closest("[data-to]");
      if (btn) sortFrom(btn, e.detail === 0);
    });
    $("tray-list").addEventListener("click", function (e) {
      var btn = e.target.closest("[data-part]");
      if (!btn) return;
      var position = indexOfCard(btn.parentNode);
      var keyboard = e.detail === 0;
      var after = afterMove(position, "keep");
      act({ action: "fit", part: btn.getAttribute("data-part") }, function (result) { if (keyboard || result.done) after(result); });
    });
    $("hint-button").addEventListener("click", function () { act({ action: "hint" }, function (r) { if (r.done) afterMove(0, "keep")(r); }); });
    $("undo-button").addEventListener("click", function () { act({ action: "unfit" }); });
    $("restart-button").addEventListener("click", function () { act({ action: "restart" }); });
    $("leave-button").addEventListener("click", function () { act({ action: "leave" }); });
    $("idle-start-button").addEventListener("click", function () { A.startJob($("idle-start-button").getAttribute("data-job")); });
    $("done-next-button").addEventListener("click", function () { A.startJob($("done-next-button").getAttribute("data-job")); });
    $("done-close-button").addEventListener("click", function () { act({ action: "leave" }); });
    document.addEventListener("keydown", onKey);
  };
  A.renderers.push(renderBench, react);
})();
