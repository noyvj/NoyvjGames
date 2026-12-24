/* Lexis, part 7: the puzzle side rooms (each registers one drawing function in A.roomViews). */
(function () {
  "use strict";

  var A = window.LexisApp;
  var roomEl = A.roomEl, roomButton = A.roomButton, roomSvg = A.roomSvg, roomViews = A.roomViews;
  var said = {};          // the last answer to a Check, by level, so it survives the redraw

  // ---- tally crates (R4-PX-16) -----------------------------------------------------------------
  function strokes(groups) {
    var row = roomEl("span", "tally-row");
    row.setAttribute("role", "img");
    row.setAttribute("aria-label", groups.map(function (n) { return n ? "a group of " + n + " strokes" : "an empty group"; }).join(", "));
    groups.forEach(function (n) {
      var width = n ? n * 5 + 4 : 16;
      var box = roomSvg("svg", { viewBox: "0 0 " + width + " 20", width: width, height: 20, "aria-hidden": "true", "class": "tally-group" });
      if (!n) box.appendChild(roomSvg("circle", { cx: 8, cy: 10, r: 4 }));
      for (var i = 0; i < n; i++) box.appendChild(roomSvg("path", { d: "M" + (i * 5 + 4) + " 3 L" + (i * 5 + 4) + " 17" }));
      row.appendChild(box);
    });
    return row;
  }

  roomViews.bases = function (room, body, call, result) {
    if (result) said[result.level] = result.right + " of " + result.total + " readings are right.";
    room.levels.forEach(function (level, index) {
      var card = roomEl("section", "room-card" + (level.done ? " room-card-done" : ""));
      card.appendChild(roomEl("h4", "", (level.done ? "✔ " : "") + "Crate " + (index + 1)));
      level.samples.forEach(function (sample) {
        var line = roomEl("p", "tally-line");
        line.appendChild(strokes(sample.groups));
        line.appendChild(roomEl("span", "", "holds " + sample.amount));
        card.appendChild(line);
      });
      var inputs = level.targets.map(function (groups, t) {
        var line = roomEl("p", "tally-line");
        line.appendChild(strokes(groups));
        if (level.done) {
          line.appendChild(roomEl("span", "", "holds " + level.solved[t]));
          card.appendChild(line);
          return null;
        }
        var input = roomEl("input", "tally-input");
        input.type = "number";
        input.min = "0";
        input.inputMode = "numeric";
        input.setAttribute("aria-label", "Crate " + (index + 1) + ", unlabelled crate " + (t + 1));
        input.dataset.key = level.id + "-in" + t;
        input.value = (said[level.id + ":typed"] || [])[t] || "";
        input.addEventListener("input", function () { (said[level.id + ":typed"] = said[level.id + ":typed"] || [])[t] = input.value; });
        line.appendChild(input);
        card.appendChild(line);
        return input;
      });
      if (level.done) card.appendChild(roomEl("p", "note", level.rule));
      else {
        card.appendChild(roomButton("Check", level.id + "-check", function () {
          call("check", { level: level.id, answers: inputs.map(function (i) { return i.value === "" ? null : Number(i.value); }) });
        }));
        card.appendChild(roomEl("p", "note", said[level.id] || ""));
      }
      body.appendChild(card);
    });
  };
})();
