/* Loop Listener: draws the loop, the snatches and the key card. Glue only: whether snatches agree is the engine's answer (loop.py). */
(function () {
  "use strict";
  var chosen = null, lastLevel = null;
  var NAMES = { "0": "dot", "1": "bar", "2": "diamond", "?": "static" };

  /* One pulse drawn as a shape, so no colour is ever needed. */
  function pulse(api, p, parent) {
    var s = api.svg("svg", { viewBox: "0 0 24 24", "class": "pulse p" + (p === "?" ? "x" : p), "aria-hidden": "true", focusable: "false" }, parent);
    if (p === "0") api.svg("circle", { cx: 12, cy: 12, r: 5 }, s);
    else if (p === "1") api.svg("rect", { x: 2, y: 9, width: 20, height: 6, rx: 3 }, s);
    else if (p === "2") api.svg("path", { d: "M12 3 L20 12 L12 21 L4 12 Z" }, s);
    else api.svg("text", { x: 12, y: 18, "class": "q" }, s).textContent = "?";
    return s;
  }

  function pulses(api, text) {
    var row = api.el("span", "pulses");
    text.split("").forEach(function (p) { pulse(api, p, row); });
    return row;
  }

  function choose(api, id) {
    chosen = chosen === id ? null : id;
    api.redraw();
    api.announce(chosen === null ? "Snatch put down." : "Snatch " + (id + 1) + " chosen. Now tap the slot where it begins.");
  }

  function press(board, api, slot) {
    if (chosen === null) { api.toast("Choose a snatch first."); api.announce("Choose a snatch first."); return; }
    var id = chosen;
    chosen = null;
    var done = api.move({ do: "place", snatch: id, at: slot });
    if (!done || !done.ok) { chosen = id; api.redraw(); if (done) api.announce(done.message); }
  }

  function draw(holder, view, api) {
    var board = view.board, marks = board.marks || {};
    if (view.level.id !== lastLevel) { lastLevel = view.level.id; chosen = null; }
    var cols = 6, rows = Math.ceil(board.size / cols), k = board.group;
    var shown = {};
    if (chosen !== null && board.snatches[chosen].at !== null) {
      for (var i = 0; i < board.snatches[chosen].pulses.length; i++) shown[(board.snatches[chosen].at + i) % board.size] = true;
    }
    var holderRing = api.el("div", "ring");
    var box = api.grid(holderRing, rows, cols, function (r, c) {
      var slot = r * cols + c;
      if (slot >= board.size) return { cls: "outside", disabled: true };
      var p = board.ring[slot];
      return { cls: "slot " + (Math.floor(slot / k) % 2 ? "odd" : "even") + (marks.slot === slot ? " mark" : "") + (shown[slot] ? " shown" : ""),
        label: "Slot " + (slot + 1) + ", " + (p ? NAMES[p] : "not heard") + (marks.slot === slot ? ", suggested" : "") };
    }, function (r, c) { press(board, api, r * cols + c); }, "The loop, " + board.size + " slots");
    Array.prototype.forEach.call(box.children, function (b, slot) {
      if (slot >= board.size) return;
      b.appendChild(api.el("span", "slot-number", String(slot + 1)));
      if (board.ring[slot]) pulse(api, board.ring[slot], b);
    });
    holder.appendChild(holderRing);

    var read = api.el("p", "reading");
    read.appendChild(api.el("span", "reading-label", "The loop reads "));
    read.appendChild(api.el("strong", null, board.letters.join(" ")));
    holder.appendChild(read);

    var tray = api.el("div", "tray snatches");
    tray.setAttribute("role", "group");
    tray.setAttribute("aria-label", "Snatches heard");
    board.snatches.forEach(function (s) {
      var row = api.el("div", "snatch" + (marks.snatch === s.id ? " mark" : ""));
      var b = api.el("button", "snatch-button" + (s.at !== null ? " used" : ""));
      b.type = "button";
      b.dataset.key = "snatch-" + s.id;
      b.dataset.snatch = s.id;
      b.disabled = s.fixed;
      b.setAttribute("aria-pressed", String(chosen === s.id));
      var where = s.fixed ? "call sign, fixed at slot 1" : s.at === null ? "not placed" : "at slot " + (s.at + 1);
      b.setAttribute("aria-label", "Snatch " + (s.id + 1) + ": " + s.words + ", " + where);
      b.appendChild(api.el("span", "snatch-name", (s.id + 1) + (s.fixed ? " · call sign" : "")));
      b.appendChild(pulses(api, s.pulses));
      b.appendChild(api.el("span", "snatch-where", where));
      b.addEventListener("click", function () { choose(api, s.id); });
      row.appendChild(b);
      if (!s.fixed && s.at !== null) {
        var off = api.el("button", "lift", "Take off");
        off.type = "button";
        off.dataset.key = "lift-" + s.id;
        off.dataset.lift = s.id;
        off.setAttribute("aria-label", "Take snatch " + (s.id + 1) + " off the loop");
        off.addEventListener("click", function () { chosen = s.id; api.move({ do: "lift", snatch: s.id }); });
        row.appendChild(off);
      }
      tray.appendChild(row);
    });
    holder.appendChild(tray);

    holder.appendChild(api.el("h3", null, "Key card"));
    var key = api.el("ul", "key-card");
    board.key.forEach(function (entry) {
      var li = api.el("li");
      li.setAttribute("aria-label", entry.words + " means " + entry.letter);
      li.appendChild(pulses(api, entry.group));
      li.appendChild(api.el("strong", null, entry.letter));
      key.appendChild(li);
    });
    holder.appendChild(key);
  }

  window.NoyvjObservatory.start({
    slug: "observatory-decode",
    modules: ["loop.py", "levels.py", "rules.py"],
    words: { done: "Heard.", locked: "Not yet heard" },
    draw: draw,
    key: function (event, api) {
      var n = Number(event.key), view = api.view();
      if (!n || n < 2 || !view.board.snatches[n - 1]) return false;
      choose(api, n - 1);
      return true;
    },
    tutorial: [
      { title: "A looping signal", text: "Lay the snatches round the loop until they agree, then read the message. Nothing is timed. Skip any time." },
      { selector: "#board", title: "Place a snatch", text: "Tap a snatch, then tap the slot where it begins. It runs on round the loop." },
      { selector: "#board", title: "The key card", text: "The loop is cut into groups. The key card says which letter each group means." },
      { selector: "#undo-button", title: "Free to change", text: "Undo, Clear and Take off cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one snatch and its slot, then every slot. Only when you ask." },
      { title: "Begin", text: "The call sign is already in place. Your work is saved as you go." }
    ]
  });
})();
