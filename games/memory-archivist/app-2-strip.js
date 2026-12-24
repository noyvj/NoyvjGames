/* Memory Archivist, part 2: the strip, the loose scraps, the notes and the choosing of memories. Picking up, dragging and keys all send the same requests
   to the engine. Glue only. */
(function () {
  "use strict";

  var A = window.MemoryArchivistApp;
  var $ = A.$, el = A.el, setText = A.setText;

  A.picked = null;           // the scrap "picked up" (its number), waiting for a slot
  A.shownBank = null;        // which bank's memory row is shown; null follows the current memory

  function chipList(scrap) {
    var box = el("p", "chips");
    if (scrap.corrupted) {
      var lost = el("span", "chip kind-corrupt", "\u25a7 corrupted");
      box.appendChild(lost);
      return box;
    }
    scrap.chips.forEach(function (c) {
      var chip = el("span", "chip kind-" + c.kind);
      var glyph = el("span", "chip-glyph", c.glyph);
      glyph.setAttribute("aria-hidden", "true");
      chip.appendChild(glyph);
      chip.appendChild(document.createTextNode(" " + c.text));
      box.appendChild(chip);
    });
    return box;
  }

  function button(label, act, key, name) {
    var b = el("button", "mini", label);
    b.type = "button";
    b.setAttribute("data-act", act);
    if (key !== undefined) b.setAttribute("data-key", key);
    if (name) b.setAttribute("aria-label", name);
    return b;
  }

  function short(text) { return text.length > 40 ? text.slice(0, 38) + "\u2026" : text; }

  function scrapNode(scrap, where, slot, locked, number) {
    var node = el("div", "scrap" + (scrap.corrupted ? " corrupt" : "") + (A.picked === scrap.key ? " picked" : ""));
    node.setAttribute("data-scrap", scrap.key);
    node.setAttribute("data-where", where);
    if (where === "strip") node.setAttribute("data-slot", slot);
    node.tabIndex = 0;
    node.draggable = !locked;
    node.setAttribute("role", "group");
    node.setAttribute("aria-label", (where === "strip" ? "Slot " + (slot + 1) + ": " : "Loose scrap " + number + ": ") + short(scrap.text));
    node.appendChild(el("p", "scrap-text", scrap.text));
    node.appendChild(chipList(scrap));
    if (locked) return node;
    var row = el("div", "scrap-buttons");
    if (where === "strip") {
      row.appendChild(button("\u25b2", "up", scrap.key, "Move up: " + short(scrap.text)));
      row.appendChild(button("\u25bc", "down", scrap.key, "Move down: " + short(scrap.text)));
      row.appendChild(button("Take out", "lift", scrap.key));
    } else {
      row.appendChild(button("Add to strip", "add", scrap.key));
    }
    if (scrap.corrupted) row.appendChild(button("Clean", "clean", scrap.key));
    node.appendChild(row);
    return node;
  }

  function remembered() {
    var at = document.activeElement;
    var box = at && at.closest ? at.closest("[data-scrap]") : null;
    if (!box) return null;
    return { scrap: box.getAttribute("data-scrap"), act: at === box ? null : at.getAttribute("data-act") };
  }

  function refocus(mark) {
    if (!mark) return;
    var box = document.querySelector('#work [data-scrap="' + mark.scrap + '"]');
    if (!box) return;
    var target = mark.act ? box.querySelector('[data-act="' + mark.act + '"]') : null;
    (target || box).focus({ preventScroll: true });
  }

  function renderWork() {
    var m = A.view.memory;
    var mark = remembered();
    var sig = [m.id, A.picked, +m.restored, m.slots.map(function (s) { return s ? s.key + "." + +s.corrupted : "-"; }).join(),
               m.tray.map(function (s) { return s.key + "." + +s.corrupted; }).join()].join("|");
    var strip = $("strip"), tray = $("tray");
    if (strip.dataset.sig === sig) return;
    strip.dataset.sig = sig;
    strip.textContent = "";
    tray.textContent = "";
    var ghost = m.hint.ghost;
    m.slots.forEach(function (scrap, i) {
      var li = el("li", "slot" + (scrap ? " filled" : " empty"));
      li.setAttribute("data-drop", i);
      li.appendChild(el("span", "slot-number", String(i + 1)));
      if (scrap) li.appendChild(scrapNode(scrap, "strip", i, m.restored));
      else {
        var open = el("button", "slot-button", ghost && ghost.slot === i ? "Slot " + (i + 1) + ": the hint goes here" : "Slot " + (i + 1) + ": empty");
        open.type = "button";
        open.setAttribute("data-act", "slot");
        open.setAttribute("data-slot", i);
        li.appendChild(open);
      }
      if (ghost && ghost.slot === i) li.classList.add("suggested");
      strip.appendChild(li);
    });
    m.tray.forEach(function (scrap, i) {
      var li = el("li", "tray-item" + (ghost && ghost.key === scrap.key ? " suggested" : ""));
      li.appendChild(scrapNode(scrap, "tray", null, false, i + 1));
      tray.appendChild(li);
    });
    if (!m.tray.length) tray.appendChild(el("li", "note", "Every scrap is on the strip."));
    refocus(mark);
  }

  function renderHead() {
    var m = A.view.memory;
    setText($("memory-kicker"), "Bank " + m.bank + ", " + m.bank_name + " \u00b7 memory " + m.number + " of 8 \u00b7 station day " + m.day);
    setText($("memory-title"), m.title);
    var status = A.view.message;
    if (!status) status = m.restored ? "Restored. It is in the Archive." : (A.picked === null ? "Put the scraps in the order they happened." : "Picked up. Press a slot to set it down.");
    setText($("status"), status);
    $("status").classList.toggle("refused", !A.view.ok);
    $("playback").hidden = !m.restored;
    setText($("playback-text"), m.text);
    setText($("playback-aside"), m.aside ? "HALCY: \u201c" + m.aside + "\u201d" : "");
    $("read-button").hidden = m.read;
    var list = $("tracks-list");
    if (A.changed(list, m.id)) {
      if (!m.tracks.length) list.appendChild(el("li", null, "Nothing but the time of day."));
      m.tracks.forEach(function (t) { list.appendChild(el("li", null, t)); });
    }
    var clashes = $("clash-list");
    if (A.changed(clashes, m.id + m.clashes.join("|"))) m.clashes.forEach(function (t) { clashes.appendChild(el("li", null, t)); });
    $("check-button").setAttribute("aria-disabled", String(m.restored));
    setText($("scatter-button"), m.restored ? "Scatter it again" : "Scatter the strip");
    $("clean-all-button").hidden = !(A.view.difficulty === "easy" && m.corrupted && !m.restored);
    setText($("tally"), "Placed " + A.view.totals.placed + " \u00b7 checks " + A.view.totals.checks + " \u00b7 cleans " + A.view.totals.cleans +
      " \u00b7 clean runs " + A.view.totals.clean);
  }

  function renderChooser() {
    var banks = A.view.banks, m = A.view.memory;
    var bank = banks[(A.shownBank === null ? m.bank : A.shownBank) - 1];
    var tabs = $("bank-tabs");
    if (A.changed(tabs, banks.map(function (b) { return b.done + (b.open ? "o" : "x"); }).join() + bank.number)) {
      banks.forEach(function (b) {
        var t = el("button", "bank-tab" + (b.number === bank.number ? " on" : "") + (b.open ? "" : " closed"), b.name + " " + b.done + "/" + b.total);
        t.type = "button";
        t.setAttribute("data-bank", b.number);
        t.setAttribute("aria-pressed", String(b.number === bank.number));
        tabs.appendChild(t);
      });
    }
    var row = $("memory-row");
    if (A.changed(row, bank.number + bank.need + bank.memories.map(function (x) { return +x.restored + "" + +x.current + +x.clean; }).join())) {
      if (bank.need) row.appendChild(el("p", "note", bank.need));
      bank.memories.forEach(function (x) {
        var b = el("button", "memory-btn" + (x.restored ? " restored" : "") + (x.current ? " on" : ""), (x.restored ? "\u2713 " : "") + x.number);
        b.type = "button";
        b.setAttribute("data-memory", x.id);
        b.setAttribute("aria-label", "Memory " + x.number + ": " + x.title + (x.restored ? ", restored" : "") + (x.current ? ", open now" : ""));
        b.disabled = !x.open;
        row.appendChild(b);
      });
    }
    setText($("bank-intro"), bank.intro);
  }

  /* Send a request that may move scraps; say so with a cue when a memory is restored. */
  A.go = function (request) {
    var was = A.view && A.view.memory.restored ? A.view.memory.id : null;
    if (request.action !== "clean" && request.action !== "hint") A.picked = null;
    var reply = A.send(request);
    if (!reply) return reply;
    if (request.action === "memory" || request.action === "step" || request.action === "next") { A.shownBank = null; A.send({ action: "open" }); A.view.message = reply.message; A.view.ok = reply.ok; A.render(); }
    else if (reply.memory.restored && was !== reply.memory.id) {
      A.sound("success");
      document.dispatchEvent(new CustomEvent("noyvj-level-complete"));
    }
    return reply;
  };

  A.toMemory = function () {
    var panel = $("memory-panel");
    panel.scrollIntoView({ block: "start", behavior: A.reducedMotion() ? "auto" : "smooth" });
    panel.focus({ preventScroll: true });
  };

  function pick(key) {
    A.picked = A.picked === key ? null : key;
    A.view.message = "";
    A.view.ok = true;
    A.render();
    if (A.picked !== null) A.announce("Picked up. Choose a slot.");
  }

  function slotOf(key) { return A.view.memory.slots.map(function (s) { return s ? s.key : null; }).indexOf(key); }

  A.act = function (act, key) {
    if (act === "add") return A.go({ action: "add", scrap: key });
    if (act === "clean") return A.go({ action: "clean", scrap: key });
    if (act === "lift") return A.go({ action: "lift", slot: slotOf(key) });
    if (act === "up") return A.go({ action: "move", slot: slotOf(key), by: -1 });
    if (act === "down") return A.go({ action: "move", slot: slotOf(key), by: 1 });
    return null;
  };

  A.wireStrip = function () {
    var work = $("work");
    work.addEventListener("click", function (e) {
      var b = e.target.closest("[data-act]");
      var box = e.target.closest("[data-scrap]");
      if (A.view.memory.restored) return;
      if (b && b.getAttribute("data-act") === "slot") {
        if (A.picked === null) { A.view.message = "Pick up a loose scrap first, or press its Add to strip button."; A.view.ok = false; A.render(); return; }
        A.go({ action: "place", scrap: A.picked, slot: Number(b.getAttribute("data-slot")) });
        return;
      }
      if (b) { A.act(b.getAttribute("data-act"), Number(b.getAttribute("data-key"))); return; }
      if (!box) return;
      var key = Number(box.getAttribute("data-scrap"));
      if (A.picked !== null && A.picked !== key && box.getAttribute("data-where") === "strip") {
        A.go({ action: "place", scrap: A.picked, slot: Number(box.getAttribute("data-slot")) });
      } else pick(key);
    });
    work.addEventListener("keydown", function (e) {
      var box = e.target.closest("[data-scrap]");
      if (!box || e.target !== box || e.ctrlKey || e.metaKey || e.altKey || A.view.memory.restored) return;
      var key = Number(box.getAttribute("data-scrap"));
      var strip = box.getAttribute("data-where") === "strip";
      var act = null;
      if (e.key === "ArrowUp" && strip) act = "up";
      else if (e.key === "ArrowDown" && strip) act = "down";
      else if ((e.key === "Delete" || e.key === "Backspace") && strip) act = "lift";
      else if ((e.key === "Enter" || e.key === " ") && !strip) act = "add";
      else if (e.key === "c" || e.key === "C") act = "clean";
      else if ((e.key === "Enter" || e.key === " ") && strip) { e.preventDefault(); pick(key); return; }
      if (!act) return;
      e.preventDefault();
      A.act(act, key);
    });
    work.addEventListener("dragstart", function (e) {
      var box = e.target.closest ? e.target.closest("[data-scrap]") : null;
      if (!box || A.view.memory.restored) return;
      e.dataTransfer.setData("text/plain", box.getAttribute("data-scrap"));
      e.dataTransfer.effectAllowed = "move";
    });
    work.addEventListener("dragover", function (e) { if (e.target.closest("[data-drop], .tray-col")) e.preventDefault(); });
    work.addEventListener("drop", function (e) {
      var raw = e.dataTransfer.getData("text/plain");
      if (!/^\d+$/.test(raw)) return;
      var slot = e.target.closest("[data-drop]");
      if (slot) { e.preventDefault(); A.go({ action: "place", scrap: Number(raw), slot: Number(slot.getAttribute("data-drop")) }); }
      else if (e.target.closest(".tray-col") && slotOf(Number(raw)) !== -1) { e.preventDefault(); A.go({ action: "lift", slot: slotOf(Number(raw)) }); }
    });
    $("check-button").addEventListener("click", function () { A.go({ action: "check" }); });
    $("scatter-button").addEventListener("click", function () { A.go({ action: "scatter" }); });
    $("clean-all-button").addEventListener("click", function () { A.go({ action: "clean_all" }); });
    $("read-button").addEventListener("click", function () { A.go({ action: "read", id: A.view.memory.id }); });
    $("next-button").addEventListener("click", function () { A.go({ action: "next" }); });
    $("prev-button").addEventListener("click", function () { A.go({ action: "step", by: -1 }); });
    $("forward-button").addEventListener("click", function () { A.go({ action: "step", by: 1 }); });
    $("bank-tabs").addEventListener("click", function (e) {
      var t = e.target.closest("[data-bank]");
      if (!t) return;
      A.shownBank = Number(t.getAttribute("data-bank"));
      A.render();
    });
    $("memory-row").addEventListener("click", function (e) {
      var b = e.target.closest("[data-memory]");
      if (b) A.go({ action: "memory", id: b.getAttribute("data-memory") });
    });
    document.addEventListener("keydown", function (e) {
      if (!A.engine || !A.view || e.ctrlKey || e.metaKey || e.altKey || e.defaultPrevented) return;
      if (e.target.closest && e.target.closest("input, textarea, select")) return;
      if (document.querySelector("[role='dialog']:not([hidden]), .tutorial-overlay:not([hidden])")) return;
      var k = e.key.toLowerCase();
      if (/^[1-9]$/.test(k)) {
        var scrap = A.view.memory.tray[Number(k) - 1];
        if (scrap && !A.view.memory.restored) A.go({ action: "add", scrap: scrap.key });
      } else if (k === "k") A.go({ action: "check" });
      else if (k === "h") A.go({ action: "hint" });
      else if (k === "n") A.go({ action: "next" });
      else if (k === "[") A.go({ action: "step", by: -1 });
      else if (k === "]") A.go({ action: "step", by: 1 });
      else return;
      e.preventDefault();
    });
  };
  A.renderers.push(renderHead, renderWork, renderChooser);
})();
