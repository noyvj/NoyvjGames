/* Lexis, part 9: the rooms played with a friend (no server: a code or a link carries everything). */
(function () {
  "use strict";

  var A = window.LexisApp;
  var roomEl = A.roomEl, roomButton = A.roomButton, roomSvg = A.roomSvg, roomViews = A.roomViews;

  function newCode(prefix) {
    var letters = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789", values = new Uint8Array(5), out = "";
    window.crypto.getRandomValues(values);
    for (var i = 0; i < 5; i++) out += letters[values[i] % letters.length];
    return prefix + "-" + out;
  }
  function pageLink(query) {
    return window.location.href.split("?")[0].split("#")[0].replace(/pc\.html$/, "index.html") + "?" + query + "#play";
  }
  // Puts a text in the room's copy box, selects it and tries the clipboard.
  function hand(box, text) {
    box.value = text;
    box.hidden = false;
    box.focus();
    box.select();
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).catch(function () {});
  }
  function copyBox(label) {
    var box = roomEl("textarea", "room-copy");
    box.readOnly = true;
    box.rows = 2;
    box.hidden = true;
    box.setAttribute("aria-label", label);
    return box;
  }

  // ---- translator pair (R4-PX-11) --------------------------------------------------------------
  var pair = null;          // what this seat may see: the engine's answer to "seat"
  var reply = [[], []];     // the scribe's two signals
  var cursor = 0, typedCode = "", told = "";

  var OUTLINES = { cube: "M5 5 H19 V19 H5 Z", ring: "M12 4 A8 8 0 1 0 12.1 4 Z", spike: "M12 3 L21 20 H3 Z" };
  var FILLS = { plain: "", striped: "M7 12 H17 M7 15 H17 M9 9 H15", dotted: "M9 12 h.1 M12 15 h.1 M15 12 h.1 M12 10 h.1" };
  function thing(item) {
    var span = roomEl("span", "tally-line");
    var picture = roomSvg("svg", { viewBox: "0 0 24 24", "class": "pair-thing", "aria-hidden": "true" });
    picture.appendChild(roomSvg("path", { d: OUTLINES[item.thing] + " " + FILLS[item.look] }));
    span.appendChild(picture);
    span.appendChild(roomEl("span", "", item.look + " " + item.thing));
    return span;
  }

  roomViews.pair = function (room, body, call, result) {
    if (result && result.seat) { pair = result; reply = [[], []]; cursor = 0; told = ""; }
    if (result && result.sent) {
      told = result.right + " of " + result.total + " signals are right.";
      if (pair && result.right === result.total) pair.done = true;
    }
    if (result && result.error) told = result.error;
    function sit(code, seat) { call("seat", { code: code, seat: seat }); }
    function signs(list) {
      return A.roomSign(list.map(function (i) { return room.shapes[i]; }), list.length ? "signs " + list.map(function (i) { return i + 1; }).join(" then ") : "empty signal");
    }

    var start = roomEl("section", "room-card");
    start.appendChild(roomEl("h4", "", "Start or join a job · " + room.solved + " solved"));
    var row = roomEl("div", "builder");
    row.appendChild(roomButton("New job, I watch", "pair-new", function () { sit(newCode("T"), "w"); }));
    var input = roomEl("input", "tally-input");
    input.maxLength = 9;
    input.placeholder = "T-XXXXX";
    input.value = typedCode;
    input.dataset.key = "pair-code";
    input.setAttribute("aria-label", "Job code from your friend");
    input.addEventListener("input", function () { typedCode = input.value; });
    row.appendChild(input);
    row.appendChild(roomButton("I write", "pair-join-s", function () { sit(typedCode, "s"); }));
    row.appendChild(roomButton("I watch", "pair-join-w", function () { sit(typedCode, "w"); }));
    start.appendChild(row);
    body.appendChild(start);
    if (told) {
      var status = roomEl("p", "station-text", told);
      status.setAttribute("role", "status");
      body.appendChild(status);
    }
    if (!pair) return;

    var card = roomEl("section", "room-card" + (pair.done ? " room-card-done" : ""));
    card.appendChild(roomEl("h4", "", (pair.done ? "✔ " : "") + "Job " + pair.code + ": you " + (pair.seat === "w" ? "watch" : "write")));
    card.appendChild(roomEl("p", "note", "Six signs: three name a shape, three say how it looks. A signal is one of each, always in the same order."));
    var box = copyBox("Invite for your friend");
    var other = pair.seat === "w" ? "s" : "w";
    card.appendChild(roomButton("Copy invite", "pair-invite", function () {
      hand(box, "Lexis translator pair, job " + pair.code + ". You " + (other === "w" ? "watch" : "write") + ": " + pageLink("pair=" + pair.code + "&seat=" + other));
    }));
    card.appendChild(box);
    if (pair.seat === "w") {
      card.appendChild(roomEl("p", "", "What arrived. Describe the signs to your friend; they cannot see this."));
      pair.examples.forEach(function (example) {
        var line = roomEl("p", "tally-line");
        line.appendChild(signs(example.signs));
        line.appendChild(thing(example));
        card.appendChild(line);
      });
    } else {
      card.appendChild(roomEl("p", "", "Send these two, in this order. You have seen nothing arrive: ask your friend."));
      pair.wanted.forEach(function (want, w) {
        var line = roomEl("div", "tally-line");
        line.appendChild(thing(want));
        var slot = roomButton("", "pair-slot" + w, function () { cursor = w; reply[w] = []; call("", {}); });
        slot.appendChild(signs(reply[w]));
        if (!reply[w].length) slot.appendChild(roomEl("span", "", "empty"));
        slot.setAttribute("aria-label", "Signal " + (w + 1) + (reply[w].length ? ": signs " + reply[w].map(function (i) { return i + 1; }).join(" then ") : ": empty") + ". Press to clear and fill it.");
        slot.setAttribute("aria-pressed", String(cursor === w));
        line.appendChild(slot);
        card.appendChild(line);
      });
      var pad = roomEl("div", "token-buttons");
      pad.setAttribute("role", "group");
      pad.setAttribute("aria-label", "Signs to add");
      room.shapes.forEach(function (_d, i) {
        var add = roomButton("", "pair-sign" + i, function () {
          if (reply[cursor].length >= 2) reply[cursor] = [];
          reply[cursor].push(i);
          if (reply[cursor].length === 2 && cursor === 0) cursor = 1;
          call("", {}, "pair-sign" + i);
        });
        add.appendChild(signs([i]));
        add.setAttribute("aria-label", "Add sign " + (i + 1));
        pad.appendChild(add);
      });
      card.appendChild(pad);
      card.appendChild(roomButton("Send both", "pair-send", function () { call("send", { code: pair.code, words: reply }); }));
    }
    body.appendChild(card);
  };

  // what the other parts use (see the File map in CLAUDE.md)
  A.newCode = newCode; A.pageLink = pageLink; A.hand = hand; A.copyBox = copyBox;
})();
