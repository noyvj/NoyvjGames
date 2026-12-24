/* Anomaly Catalogue, part 3: the tally, the three goals, the floors, the notes for this room, the hint ladder, the Field Catalogue and the difficulty choice.
   Glue only. */
(function () {
  "use strict";

  var A = window.AnomalyCatalogueApp;
  var $ = A.$, el = A.el, changed = A.changed, setText = A.setText;
  var DIFF_GAME = "anomaly-catalogue";
  var DIFF_TEXT = {
    easy: "Three kinds to choose from instead of seven, and the room says which half still has something.",
    normal: "All seven kinds, and the room says how many are filed out of how many.",
    hard: "The room does not say how many it holds, and the hints have no answer step."
  };

  function renderStats() {
    var t = A.view.totals;
    setText($("stat-rooms"), t.surveyed + "/" + t.rooms);
    setText($("stat-entries"), t.entries + "/" + t.entries_total);
    setText($("stat-kinds"), t.kinds + "/" + t.kinds_total);
    setText($("stat-floors"), t.floors_done + "/" + t.floors_total);
    setText($("tally-line"), "Taps " + t.taps + " · Frame flips " + t.compares + " · Looks closer " + t.lens + ". Each floor opens when 3 rooms below are surveyed.");
    setText($("catalogue-toggle-button"), "Field Catalogue (" + t.entries + "/" + t.entries_total + ")");
  }

  function renderGoals() {
    var list = $("goals-list");
    if (!changed(list, "g" + A.view.goals.map(function (g) { return g.id + g.have; }).join(","))) return;
    if (!A.view.goals.length) { list.appendChild(el("li", null, "Every goal is done. The catalogue is complete.")); return; }
    A.view.goals.forEach(function (g) {
      var li = el("li");
      li.appendChild(el("strong", null, g.label + ": "));
      li.appendChild(document.createTextNode(g.description + " "));
      var bar = el("span", "bar");
      bar.setAttribute("aria-hidden", "true");
      var fill = el("span", "bar-fill");
      fill.style.width = Math.round(100 * g.have / g.need) + "%";
      bar.appendChild(fill);
      li.appendChild(bar);
      li.appendChild(el("span", "goal-count", " " + g.have + "/" + g.need));
      list.appendChild(li);
    });
  }

  function renderFloors() {
    var holder = $("floors");
    var had = holder.contains(document.activeElement) && document.activeElement.getAttribute("data-room");
    if (!changed(holder, JSON.stringify(A.view.floors))) return;
    A.view.floors.forEach(function (f) {
      var box = el("div", "floor" + (f.open ? "" : " shut"));
      box.appendChild(el("h3", null, "Floor " + f.number + ": " + f.name + " (" + f.done + "/" + f.rooms.length + ")"));
      if (!f.open) box.appendChild(el("p", "note", f.why));
      var row = el("div", "rooms");
      f.rooms.forEach(function (r) {
        var b = el("button", "room-btn" + (r.surveyed ? " surveyed" : "") + (r.current ? " current" : ""));
        b.type = "button";
        b.disabled = !f.open;
        b.setAttribute("data-room", r.id);
        if (r.current) b.setAttribute("aria-current", "true");
        var state = !f.open ? "Shut" : r.surveyed ? "✓ Surveyed" : r.found ? r.found + " filed" : "Not surveyed";
        b.setAttribute("aria-label", "Room " + r.number + ", " + r.name + ", " + state);
        b.appendChild(el("span", "room-name", r.number + ". " + r.name));
        b.appendChild(el("span", "room-state", state));
        row.appendChild(b);
      });
      box.appendChild(row);
      holder.appendChild(box);
    });
    if (had) { var again = holder.querySelector('[data-room="' + had + '"]'); if (again) again.focus({ preventScroll: true }); }
  }

  function renderNotes() {
    var list = $("notes-list");
    var notes = A.view.room.notes;
    if (!changed(list, A.view.room.id + notes.length)) return;
    if (!notes.length) { list.appendChild(el("li", "note", "Nothing filed here yet.")); return; }
    notes.forEach(function (n) {
      var li = el("li");
      li.appendChild(el("strong", null, "No. " + n.number + " · " + n.kind_name + ": " + n.name + ". "));
      li.appendChild(document.createTextNode(n.note));
      list.appendChild(li);
    });
  }

  function renderHints() {
    var h = A.view.room.hint;
    var btn = $("hint-button");
    btn.hidden = h.rung >= h.cap || A.view.room.surveyed;
    setText(btn, h.rung === 0 ? "Would you like a suggestion?" : (h.rung === 1 ? "Another hint: name the kind" : "Show the answer"));
    $("hint-nudge").hidden = !h.nudge;
    setText($("hint-nudge"), h.nudge ? "Nudge: " + h.nudge : "");
    $("hint-hint").hidden = !h.hint;
    setText($("hint-hint"), h.hint ? "Hint: " + h.hint : "");
    $("hint-answer").hidden = !h.answer;
    setText($("hint-answer"), h.answer ? "Answer: " + h.answer : "");
  }

  // ---- the Field Catalogue ------------------------------------------------------------------------------------------------------------------------
  var openGroups = {};         // kind -> the player's open or closed choice in this visit

  function entryNode(entry) {
    var li = el("li", "entry" + (entry.found ? " found" : ""));
    var art = el("div", "thumb");
    if (entry.found) art.innerHTML = entry.thumb;        // drawn by scene.py, never from typed text
    else art.appendChild(el("span", "unknown", "?"));
    li.appendChild(art);
    var body = el("div", "entry-body");
    body.appendChild(el("h4", null, "No. " + entry.number + (entry.found ? ": " + entry.name : ": not yet filed")));
    if (entry.found) {
      body.appendChild(el("p", "note", entry.note));
      body.appendChild(el("p", "note", "Found in room " + entry.room_number + ", " + entry.room + "."));
      if (entry.seen) body.appendChild(el("p", "note seen", entry.seen));
    }
    li.appendChild(body);
    return li;
  }

  function renderCatalogue() {
    var groups = A.view.catalogue;
    if (!groups) return;
    var t = A.view.totals;
    setText($("catalogue-summary"), t.entries + " of " + t.entries_total + " pages filled.");
    var holder = $("catalogue-groups");
    if (!changed(holder, groups.map(function (g) { return g.entries.map(function (e) { return e.found ? "1" : "0"; }).join(""); }).join(";"))) return;
    groups.forEach(function (group) {
      var box = el("details", "group");
      box.setAttribute("data-group", group.kind);
      box.open = openGroups[group.kind] !== undefined ? openGroups[group.kind] : group.found > 0;
      box.appendChild(el("summary", null, group.name + " (" + group.found + "/" + group.total + ")"));
      box.addEventListener("toggle", function () { openGroups[group.kind] = box.open; });
      box.appendChild(el("p", "note", "This kind means " + group.meaning + "."));
      var list = el("ul", "entries");
      group.entries.forEach(function (entry) { list.appendChild(entryNode(entry)); });
      box.appendChild(list);
      holder.appendChild(box);
    });
  }

  // ---- difficulty (shared/difficulty.js): the page keeps the choice, the engine applies it and is never told to save it ----------------------------
  A.sendDifficulty = function () {
    if (!window.NoyvjDifficulty) return A.send({ action: "open" });
    return A.send({ action: "difficulty", level: window.NoyvjDifficulty.get(DIFF_GAME) });
  };

  A.wirePanels = function () {
    if (window.NoyvjDifficulty) {
      window.NoyvjDifficulty.mount("#difficulty-slot", { game: DIFF_GAME, collapsible: true, descriptions: DIFF_TEXT });
      window.NoyvjDifficulty.onChange(function (d) { if (d.game === DIFF_GAME && A.engine) A.sendDifficulty(); });
    }
    $("floors").addEventListener("click", function (e) {
      var b = e.target.closest("[data-room]");
      if (!b || b.disabled) return;
      A.send({ action: "room", id: b.getAttribute("data-room") });
      // Classic only: on the Desktop layout the room is always on screen.
      if (document.documentElement.getAttribute("data-layout") !== "pc") $("room-panel").scrollIntoView({ block: "start" });
      $("room-panel").focus({ preventScroll: true });
    });
    $("hint-button").addEventListener("click", function () {
      var reply = A.send({ action: "hint" });
      // Read the newest step aloud, not just "Hint opened".
      if (reply && reply.ok) A.announce(reply.room.hint.answer || reply.room.hint.hint || reply.room.hint.nudge);
      if ($("hint-button").hidden && document.activeElement === document.body) $("hint-box").focus();
    });
    $("catalogue-toggle-button").addEventListener("click", function () {
      $("catalogue-panel").hidden = !$("catalogue-panel").hidden;
      $("catalogue-toggle-button").setAttribute("aria-expanded", String(!$("catalogue-panel").hidden));
      if (!$("catalogue-panel").hidden) A.send({ action: "catalogue" });
    });
    // The Desktop page opens windows by unhiding panels, so watch the panel too.
    if (window.MutationObserver) new MutationObserver(function () {
      if (!$("catalogue-panel").hidden && A.engine && A.view && !A.view.catalogue) A.send({ action: "catalogue" });
    }).observe($("catalogue-panel"), { attributes: true, attributeFilter: ["hidden"] });
  };
  A.renderers.push(renderStats, renderGoals, renderFloors, renderNotes, renderHints, renderCatalogue);
})();
