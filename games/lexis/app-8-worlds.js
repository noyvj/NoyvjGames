/* Lexis, part 8: the side worlds (spectrum world and the others), drawn into the Side rooms panel. */
(function () {
  "use strict";

  var A = window.LexisApp;
  var roomEl = A.roomEl, roomButton = A.roomButton, roomSvg = A.roomSvg, roomViews = A.roomViews;
  var said = {};

  // ---- spectrum world (R4-PX-15) ---------------------------------------------------------------
  // Lines are drawn on a 400 to 720 nm ruler, and always listed as numbers too, so colour is never needed.
  function ruler(lines, label) {
    var box = roomSvg("svg", { viewBox: "0 0 320 34", "class": "spectrum", role: "img", "aria-label": label + ": " + lines.join(", ") + " nanometres" });
    box.appendChild(roomSvg("path", { d: "M0 24 H320", "class": "spectrum-axis" }));
    [400, 500, 600, 700].forEach(function (nm) {
      box.appendChild(roomSvg("path", { d: "M" + (nm - 400) + " 22 v4", "class": "spectrum-axis" }));
      var text = roomSvg("text", { x: nm - 400, y: 33 });
      text.textContent = nm;
      box.appendChild(text);
    });
    lines.forEach(function (nm) { box.appendChild(roomSvg("path", { d: "M" + (nm - 400) + " 2 V22", "class": "spectrum-line" })); });
    return box;
  }

  var named = {};       // elements ticked per signal

  roomViews.spectrum = function (room, body, call, result) {
    if (result) said[result.signal] = result.missing || result.wrong
      ? result.right + " of your picks are sending, " + result.wrong + " are not, and " + result.missing + " are still unnamed."
      : "That is the whole signal.";
    var card = roomEl("details", "room-card");
    card.open = true;
    card.appendChild(roomEl("summary", "", "Reference card: lines of six elements"));
    room.card.forEach(function (element) {
      card.appendChild(roomEl("p", "spectrum-name", element.name + " (" + element.id + "): " + element.lines.join(", ")));
      card.appendChild(ruler(element.lines, element.name));
    });
    card.appendChild(roomEl("p", "note", room.source));
    body.appendChild(card);
    room.signals.forEach(function (signal, index) {
      var part = roomEl("section", "room-card" + (signal.done ? " room-card-done" : ""));
      part.appendChild(roomEl("h4", "", (signal.done ? "✔ " : "") + "Signal " + (index + 1) + (signal.moving ? " (from a moving sender)" : "")));
      part.appendChild(roomEl("p", "spectrum-name", signal.lines.join(", ") + " nm"));
      part.appendChild(ruler(signal.lines, "Signal " + (index + 1)));
      if (signal.moving) part.appendChild(roomEl("p", "note", "A moving sender shifts every line by the same amount, up to 6 nm either way."));
      if (signal.done) {
        part.appendChild(roomEl("p", "station-text", "Sent by " + signal.answer.join(" and ") + (signal.shift ? ", shifted " + signal.shift + " nm." : ".")));
      } else {
        var picks = named[signal.id] = named[signal.id] || {};
        var row = roomEl("div", "token-buttons");
        row.setAttribute("role", "group");
        row.setAttribute("aria-label", "Elements in signal " + (index + 1));
        room.card.forEach(function (element) {
          var pick = roomButton(element.name, signal.id + "-" + element.id, function () {
            picks[element.id] = !picks[element.id];
            pick.setAttribute("aria-pressed", String(picks[element.id]));
          });
          pick.setAttribute("aria-pressed", String(Boolean(picks[element.id])));
          row.appendChild(pick);
        });
        part.appendChild(row);
        part.appendChild(roomButton("Check", signal.id + "-check", function () {
          call("name", { signal: signal.id, elements: Object.keys(picks).filter(function (k) { return picks[k]; }) });
        }));
        part.appendChild(roomEl("p", "note", said[signal.id] || "Each element named shows at least two of its lines."));
      }
      body.appendChild(part);
    });
  };
})();
