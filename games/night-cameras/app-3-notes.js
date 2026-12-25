/* Night Cameras, part 3: the who-was-where notes and the answer. The grid shows one row per walker and one column per frame; the picker under it sets the
   marks of one square. Glue only: the engine keeps the marks and says which ones the footage disagrees with. */
(function () {
  "use strict";

  var A = window.NightCamerasApp;
  var $ = A.$, el = A.el, button = A.button, changed = A.changed, setText = A.setText, send = A.send;
  var OUTLINE_KEY = "night-cameras-outline";
  var MARKS = ["Blank", "Seen", "Not there", "Maybe"];
  var picked = null;          // {who, t}
  var drafts = {};            // case id -> [{cause, k}] not yet given

  A.outlineOn = function () { return A.lsGet(OUTLINE_KEY) !== "false"; };
  A.setOutline = function (on) { A.lsSet(OUTLINE_KEY, String(on)); if (A.view) A.render(); };

  function marksFor(who, t) {
    var out = [];
    A.view.rooms.forEach(function (r) {
      var mark = A.view.marks[who + "|" + t + "|" + r.id];
      if (mark) out.push({ room: r, mark: mark, against: A.outlineOn() && Boolean(A.view.against[who + "|" + t + "|" + r.id]) });
    });
    return out;
  }

  function cellText(list) {
    var seen = list.filter(function (m) { return m.mark === 1; });
    if (seen.length) return seen.map(function (m) { return m.room.code; }).join(" ");
    var maybe = list.filter(function (m) { return m.mark === 3; });
    if (maybe.length) return "?" + maybe.map(function (m) { return m.room.code; }).join(" ");
    var no = list.filter(function (m) { return m.mark === 2; });
    return no.length ? "✕" + no.length : "·";
  }

  function roomName(id) {
    var found = A.view.rooms.filter(function (r) { return r.id === id; })[0];
    return found ? found.name : id;
  }

  function renderGrid() {
    var v = A.view, holder = $("notes-scroll");
    var route = v.hint.route || {};
    var sig = JSON.stringify([v.case.id, v.marks, v.against, v.frame, picked, route, A.outlineOn()]);
    if (!changed(holder, sig)) return;
    var table = el("table", "notes-table");
    var head = el("tr");
    head.appendChild(el("th", "who-col", "Who"));
    v.times.forEach(function (time, i) {
      var th = el("th", i + 1 === v.frame ? "now" : "", time);
      th.scope = "col";
      head.appendChild(th);
    });
    table.appendChild(head);
    v.walkers.forEach(function (w) {
      var tr = el("tr");
      var th = el("th", "who-col", w.name);
      th.scope = "row";
      tr.appendChild(th);
      v.times.forEach(function (time, i) {
        var t = i + 1, list = marksFor(w.id, t), suggested = route[w.id + "|" + t];
        var bad = list.some(function (m) { return m.against; });
        var td = el("td", i + 1 === v.frame ? "now" : "");
        var cls = "note-cell";
        if (bad) cls += " against";
        if (list.some(function (m) { return m.mark === 1; })) cls += " seen";
        if (picked && picked.who === w.id && picked.t === t) cls += " picked";
        var b = button(cls, (bad ? "! " : "") + cellText(list), function () { picked = { who: w.id, t: t }; A.render(); });
        b.setAttribute("data-focus", "cell-" + w.id + "-" + t);
        b.setAttribute("data-testid", "night-cameras-cell-" + w.id + "-" + t);
        b.setAttribute("aria-label", w.name + " at " + time + ": " + (list.length ? list.map(function (m) {
          return MARKS[m.mark] + " " + m.room.name;
        }).join(", ") : "no notes") + (bad ? ", disagrees with the footage" : "") + (suggested ? ", suggested: " + roomName(suggested) : ""));
        if (suggested) b.appendChild(el("span", "suggested", "▸" + v.rooms.filter(function (r) { return r.id === suggested; })[0].code));
        td.appendChild(b);
        tr.appendChild(td);
      });
      table.appendChild(tr);
    });
    holder.appendChild(table);
  }

  function renderPicker() {
    var v = A.view, holder = $("cell-picker");
    if (picked && !v.walkers.some(function (w) { return w.id === picked.who; })) picked = null;
    if (!changed(holder, JSON.stringify([v.case.id, picked, v.marks]))) return;
    if (!picked) { holder.appendChild(el("p", "note", "Pick a square above to mark where someone was.")); return; }
    var walker = v.walkers.filter(function (w) { return w.id === picked.who; })[0];
    holder.appendChild(el("p", "strong", walker.name + " at " + v.times[picked.t - 1] + ". Press a room: seen, not there, maybe, blank."));
    var rooms = el("div", "room-marks");
    v.rooms.forEach(function (r) {
      var mark = v.marks[picked.who + "|" + picked.t + "|" + r.id] || 0;
      var b = button("room-mark mark-" + mark, "", function () { send({ action: "mark", who: picked.who, t: picked.t, room: r.id }); });
      b.appendChild(el("span", "room-mark-name", r.name));
      b.appendChild(el("span", "room-mark-state", ["", "✓ Seen", "✕ Not there", "? Maybe"][mark]));
      b.setAttribute("data-focus", "room-" + r.id);
      b.setAttribute("data-testid", "night-cameras-room-" + r.id);
      rooms.appendChild(b);
    });
    holder.appendChild(rooms);
  }

  function renderAgainst() {
    var list = $("against-list");
    var lines = [];
    if (A.outlineOn()) {
      Object.keys(A.view.against).forEach(function (k) { if (lines.indexOf(A.view.against[k]) === -1) lines.push(A.view.against[k]); });
    }
    if (!changed(list, "a" + lines.join("|"))) return;
    lines.slice(0, 6).forEach(function (line) { list.appendChild(el("li", null, "! " + line)); });
  }

  function choose(label, options, value, onChange, testid) {
    var wrap = el("label", "pick");
    wrap.appendChild(el("span", null, label));
    var select = el("select");
    select.setAttribute("data-testid", testid);
    options.forEach(function (o) {
      var opt = el("option", null, o[1]);
      opt.value = o[0];
      select.appendChild(opt);
    });
    select.value = value;
    select.addEventListener("change", function () { onChange(select.value); });
    wrap.appendChild(select);
    return wrap;
  }

  function draft() {
    var id = A.view.case.id;
    if (!drafts[id]) {
      drafts[id] = [];
      for (var i = 0; i < A.view.event_count; i += 1) drafts[id].push({ cause: "", k: "" });
    }
    return drafts[id];
  }

  function renderAnswer() {
    var v = A.view, holder = $("answer-rows"), mine = draft();
    if (changed(holder, JSON.stringify([v.case.id, mine]))) {
      var causes = [["", "Choose who"]].concat(v.causes.map(function (c) { return [c.id, c.name]; }));
      var times = [["", "Choose when"]].concat(v.times.map(function (t, i) { return [String(i + 1), t]; }));
      mine.forEach(function (row, i) {
        var box = el("fieldset", "answer-row");
        box.appendChild(el("legend", null, "The " + v.case.events[i].thing));
        box.appendChild(choose("Who", causes, row.cause, function (value) { row.cause = value; }, "night-cameras-who-" + (i + 1)));
        box.appendChild(choose("First changed at", times, row.k, function (value) { row.k = value; }, "night-cameras-when-" + (i + 1)));
        holder.appendChild(box);
      });
    }
    var done = Boolean(v.result);
    $("answer-button").hidden = done;
    holder.hidden = done;
    setText($("feedback"), v.feedback || "");
    $("result-card").hidden = !done;
    if (done) {
      var r = v.result;
      setText($("result-title"), "✓ Case closed · " + r.seal + " seal" + (r.seal !== r.best ? " (best: " + r.best + ")" : ""));
      var notes = $("result-notes");
      if (changed(notes, v.case.id + r.seal)) {
        r.notes.forEach(function (n) {
          var box = el("div", "result-note");
          box.appendChild(el("p", "strong", n.who + ", " + n.time + ", the " + n.thing));
          box.appendChild(el("p", null, n.why));
          box.appendChild(el("p", "remark", n.remark));
          notes.appendChild(box);
        });
      }
    }
  }

  A.wireNotes = function () {
    $("clear-notes-button").addEventListener("click", function () {
      A.askThen("night-cameras-clear", "Clear every note of this case?", "Clear them", function () { send({ action: "clear_notes" }); });
    });
    $("answer-button").addEventListener("click", function () {
      var reply = send({ action: "answer", picks: draft().map(function (row) { return { cause: row.cause, k: row.k ? Number(row.k) : 0 }; }) });
      if (reply && reply.result) {
        A.sound("level");
        $("again-button").focus({ preventScroll: true });
      }
    });
    $("again-button").addEventListener("click", function () {
      delete drafts[A.view.case.id];
      picked = null;
      send({ action: "fresh" });
    });
    $("fill-button").addEventListener("click", function () {
      drafts[A.view.case.id] = A.view.hint.fill.map(function (f) { return { cause: f.cause, k: String(f.k) }; });
      A.render();
      $("answer-rows").querySelector("select").focus();
      A.announce("The answer is filled in. Press Give this answer when you are ready.");
    });
  };
  A.forgetDrafts = function () { drafts = {}; picked = null; };
  A.renderers.push(renderGrid, renderPicker, renderAgainst, renderAnswer);
})();
