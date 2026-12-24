/* Space Museum, part 2: the room picture, its brief checklist, the slots, and picking up and setting down (tap, keyboard or mouse drag). Glue only. */
(function () {
  "use strict";

  var A = window.SpaceMuseumApp;
  var $ = A.$, el = A.el, changed = A.changed, setText = A.setText;

  function slotOf(slot) {
    var slots = A.view.room.slots;
    for (var i = 0; i < slots.length; i++) if (slots[i].slot === slot) return slots[i];
    return null;
  }

  /* A slot was chosen: set the held object there, or pick up what is there. */
  A.useSlot = function (slot) {
    var there = slotOf(slot);
    if (!there) return;
    var held = A.selected;
    if (held && held !== there.object) {
      A.selected = "";
      A.send({ action: "place", object: held, slot: slot });
    } else {
      A.selected = held ? "" : there.object;
      A.render();
      var obj = A.objectById(A.selected);
      A.announce(obj ? obj.name + " picked up. Choose a place for it, or press Delete to send it back." : (held ? "Put down." : there.name + " is empty."));
    }
    focusSlot(slot);
  };

  A.removeObject = function (id) {
    if (!id) return;
    A.selected = "";
    A.send({ action: "remove", object: id });
  };

  A.placeSelected = function () {
    var free = A.view.room.slots.filter(function (s) { return !s.object; })[0];
    if (free && A.selected) A.useSlot(free.slot);
  };

  function focusSlot(slot) {
    var node = $("room-holder").querySelector('[data-slot="' + slot + '"]');
    if (node) node.focus({ preventScroll: true });
  }

  function renderTabs() {
    var holder = $("room-tabs");
    var v = A.view;
    var sig = v.room.id + v.rooms.map(function (r) { return (r.lit ? "1" : "0") + r.done; }).join("");
    var focused = document.activeElement && document.activeElement.getAttribute && document.activeElement.getAttribute("data-room");
    if (!changed(holder, sig)) return;
    v.rooms.forEach(function (room) {
      var b = A.button("", "room-tab" + (room.lit ? " lit" : "") + (room.id === v.room.id ? " current" : ""));
      b.setAttribute("data-room", room.id);
      b.setAttribute("aria-pressed", String(room.id === v.room.id));
      b.appendChild(el("span", "room-tab-name", room.name));
      b.appendChild(el("span", "room-tab-state", (room.lit ? "Lamp lit" : "Dark") + " " + room.done + "/3"));
      holder.appendChild(b);
    });
    if (focused) { var again = holder.querySelector('[data-room="' + focused + '"]'); if (again) again.focus({ preventScroll: true }); }
  }

  function renderJobs() {
    var list = $("jobs-list");
    var jobs = A.view.room.jobs;
    var counts = A.view.difficulty !== "hard";
    var sig = JSON.stringify([jobs, counts]);
    if (!changed(list, sig)) return;
    jobs.forEach(function (job) {
      var li = el("li", "job" + (job.done ? " done" : ""));
      li.setAttribute("data-job", job.id);
      var head = el("p", "job-head");
      head.appendChild(el("span", "job-title", (job.done ? "✓ " : "○ ") + job.title + (job.done ? (job.now ? ": met" : ": met before") : "")));
      head.appendChild(el("span", "job-text", job.text));
      li.appendChild(head);
      var parts = el("ul", "job-parts");
      job.parts.forEach(function (part) {
        var row = el("li", part.met ? "part met" : "part");
        row.textContent = (part.met ? "✓ " : "· ") + part.text + (counts && !part.met && part.need > 1 ? " (" + part.have + " of " + part.need + ")" : "") +
          (part.met ? "" : ": not yet");
        parts.appendChild(row);
      });
      li.appendChild(parts);
      if (job.note) li.appendChild(el("p", "job-note", job.note));
      list.appendChild(li);
    });
  }

  function renderSlots() {
    var holder = $("room-holder");
    var svg = A.view.room.svg;
    if (holder.dataset.sig !== svg) {
      var active = document.activeElement;
      var had = active && holder.contains(active) ? active.getAttribute("data-slot") : null;
      holder.dataset.sig = svg;
      holder.innerHTML = svg;                  // drawn by render.py
      if (had) focusSlot(had);
    }
    holder.querySelectorAll("[data-slot]").forEach(function (node) {
      var slot = slotOf(node.getAttribute("data-slot"));
      var picked = Boolean(slot && slot.object && slot.object === A.selected);
      node.classList.toggle("picked", picked);
      node.classList.toggle("target", Boolean(A.selected) && !picked);
    });
    var list = $("slot-list");
    list.textContent = "";
    A.view.room.slots.forEach(function (slot) {
      var obj = slot.object ? A.objectById(slot.object) : null;
      var li = el("li");
      li.appendChild(el("span", "slot-name", slot.slot + ". " + slot.name + ": "));
      li.appendChild(document.createTextNode(obj ? obj.name + " (" + obj.theme + ", " + obj.size + ", " + obj.source + ")" : "empty"));
      list.appendChild(li);
    });
  }

  function renderRoom() {
    var room = A.view.room;
    setText($("room-wing"), room.wing);
    setText($("room-title"), room.name);
    setText($("room-blurb"), room.blurb);
    setText($("room-lamp"), room.lit ? "Lamp lit." : "The lamp is dark. Meet the brief to light it.");
    $("room-panel").classList.toggle("lit", room.lit);
  }

  // ---- mouse and pen drag (touch uses tap, then tap) ----
  var drag = null;
  function dragStart(e, id) {
    if (!id || e.pointerType === "touch" || e.button !== 0) return;
    drag = { id: id, x: e.clientX, y: e.clientY, chip: null };
  }
  function dragMove(e) {
    if (!drag) return;
    if (!drag.chip) {
      if (Math.abs(e.clientX - drag.x) + Math.abs(e.clientY - drag.y) < 8) return;
      var obj = A.objectById(drag.id);
      drag.chip = el("div", "drag-chip", obj ? obj.name : "");
      document.body.appendChild(drag.chip);
    }
    drag.chip.style.left = e.clientX + 12 + "px";
    drag.chip.style.top = e.clientY + 12 + "px";
  }
  function dragEnd(e) {
    if (!drag) return;
    var held = drag;
    drag = null;
    if (!held.chip) return;                   // never moved: the click handler does the work
    held.chip.remove();
    A.suppressClick = true;
    setTimeout(function () { A.suppressClick = false; }, 0);
    var over = document.elementFromPoint(e.clientX, e.clientY);
    var slot = over && over.closest ? over.closest("[data-slot]") : null;
    if (slot) { A.selected = held.id; A.useSlot(slot.getAttribute("data-slot")); }
    else if (over && over.closest && over.closest("#tray-panel")) A.removeObject(held.id);
  }
  A.dragStart = dragStart;

  A.wireRoom = function () {
    var holder = $("room-holder");
    holder.addEventListener("click", function (e) {
      var node = e.target.closest("[data-slot]");
      if (node && !A.suppressClick) A.useSlot(node.getAttribute("data-slot"));
    });
    holder.addEventListener("pointerdown", function (e) {
      var node = e.target.closest("[data-slot]");
      if (node) { var s = slotOf(node.getAttribute("data-slot")); if (s && s.object) dragStart(e, s.object); }
    });
    holder.addEventListener("keydown", function (e) {
      var node = e.target.closest("[data-slot]");
      if (!node) return;
      var slot = node.getAttribute("data-slot");
      if (e.key === "Enter" || e.key === " ") A.useSlot(slot);
      else if (e.key === "Delete" || e.key === "Backspace") { var s = slotOf(slot); if (s && s.object) { A.removeObject(s.object); focusSlot(slot); } }
      else return;
      e.preventDefault();
      e.stopPropagation();
    });
    $("room-tabs").addEventListener("click", function (e) {
      var b = e.target.closest("[data-room]");
      if (b) A.send({ action: "room", id: b.getAttribute("data-room") });
    });
    $("prev-button").addEventListener("click", function () { A.send({ action: "step", by: -1 }); });
    $("next-button").addEventListener("click", function () { A.send({ action: "step", by: 1 }); });
    document.addEventListener("pointermove", dragMove);
    document.addEventListener("pointerup", dragEnd);
    document.addEventListener("pointercancel", function () { if (drag && drag.chip) drag.chip.remove(); drag = null; });
  };

  A.renderers.push(renderTabs, renderRoom, renderJobs, renderSlots);
})();
