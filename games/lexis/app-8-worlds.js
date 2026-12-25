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
  // ---- machine world (R4-PX-1) -----------------------------------------------------------------
  var program = [], job = "";

  roomViews.machine = function (room, body, call, result) {
    function signOf(i) { return A.roomSign([room.shapes[i]], "sign " + (i + 1)); }
    function programRow(list) {
      var row = roomEl("span", "room-message");
      if (!list.length) row.textContent = "empty";
      list.forEach(function (i) { row.appendChild(signOf(i)); });
      return row;
    }
    function refresh(key) { call("", {}, key); }

    var records = roomEl("details", "room-card");
    records.open = true;
    records.appendChild(roomEl("summary", "", "Recorded runs (store and spare start at 0)"));
    room.records.forEach(function (rec, n) {
      var line = roomEl("p", "tally-line");
      line.appendChild(roomEl("strong", "", "Run " + (n + 1)));
      line.appendChild(programRow(rec.program));
      line.appendChild(roomEl("span", "", "strip: " + rec.strip.join(", ") + " · ends with store " + rec.store + ", spare " + rec.spare));
      records.appendChild(line);
    });
    body.appendChild(records);

    var bench = roomEl("section", "room-card");
    bench.appendChild(roomEl("h4", "", "Your program (up to " + room.max + " signs)"));
    bench.appendChild(programRow(program));
    var pad = roomEl("div", "token-buttons");
    pad.setAttribute("role", "group");
    pad.setAttribute("aria-label", "Signs to add");
    room.shapes.forEach(function (_d, i) {
      var add = roomButton("", "machine-sign" + i, function () {
        if (program.length < room.max) program.push(i);
        refresh("machine-sign" + i);
      });
      add.appendChild(signOf(i));
      add.setAttribute("aria-label", "Add sign " + (i + 1));
      pad.appendChild(add);
    });
    bench.appendChild(pad);
    var row = roomEl("div", "builder");
    row.appendChild(roomButton("Back one", "machine-back", function () { program.pop(); refresh(); }));
    row.appendChild(roomButton("Clear", "machine-clear", function () { program.length = 0; refresh(); }));
    row.appendChild(roomButton("Run", "machine-run", function () { call("run", { program: program, job: job }); }));
    bench.appendChild(row);
    var status = roomEl("p", "station-text", result && result.program ? "Strip: " + (result.strip.join(", ") || "nothing") +
      ". Store " + result.store + ", spare " + result.spare + "." + (result.early ? " Stopped: it ran too long." : "") +
      (result.met ? " Job done." : "") : "Press Run to try it.");
    status.setAttribute("role", "status");
    bench.appendChild(status);
    body.appendChild(bench);

    room.jobs.forEach(function (j, n) {
      var card = roomEl("section", "room-card" + (j.done ? " room-card-done" : ""));
      var pick = roomButton((j.done ? "✔ " : "") + "Job " + (n + 1) + ": " + j.text, "machine-job" + n, function () {
        job = job === j.id ? "" : j.id;
        refresh("machine-job" + n);
      });
      pick.setAttribute("aria-pressed", String(job === j.id));
      card.appendChild(pick);
      body.appendChild(card);
    });
    body.appendChild(roomEl("p", "note", "Press a job to aim at it, then Run."));
    if (room.meanings) {
      var key = roomEl("ul", "rooms-list");
      room.meanings.forEach(function (text, i) {
        var item = roomEl("li", "");
        item.appendChild(signOf(i));
        item.appendChild(roomEl("span", "", text));
        key.appendChild(item);
      });
      body.appendChild(key);
    }
  };
  // ---- listening post (R4-PX-6) ----------------------------------------------------------------
  var at = 0, playing = null;          // which line is shown; the play interval, if running
  function stop() { if (playing) { clearInterval(playing); playing = null; } }

  roomViews.listen = function (room, body, call) {
    var lines = room.lines;
    if (!lines.length) {
      stop();
      body.appendChild(roomEl("p", "note", "Nothing to play yet. Receive transmissions on a world you have made contact with."));
      return;
    }
    at = ((at % lines.length) + lines.length) % lines.length;
    var line = lines[at];
    var card = roomEl("section", "room-card listen-card");
    card.appendChild(roomEl("h4", "", line.planet + " · message " + (at + 1) + " of " + lines.length + (line.heard ? " · heard" : "")));
    card.appendChild(A.roomMessage(line.words));
    var text = roomEl("p", "station-text", line.text);
    text.setAttribute("aria-live", "polite");
    card.appendChild(text);
    body.appendChild(card);
    function show(step) {
      at += step;
      var next = lines[((at % lines.length) + lines.length) % lines.length];
      call("heard", { line: next.id });
    }
    var row = roomEl("div", "builder");
    row.appendChild(roomButton("Previous", "listen-prev", function () { stop(); show(-1); }));
    row.appendChild(roomButton(playing ? "Pause" : "Play quietly", "listen-play", function () {
      if (playing) { stop(); call("", {}); return; }
      playing = setInterval(function () {
        // Stops by itself when the post is left or the panel shut.
        if (body.dataset.room !== "listen" || body.closest("[hidden]") || !body.isConnected) { stop(); return; }
        show(1);
      }, 6000);
      call("heard", { line: line.id });
    }));
    row.appendChild(roomButton("Next", "listen-next", function () { stop(); show(1); }));
    if (!line.heard) row.appendChild(roomButton("Mark heard", "listen-mark", function () { call("heard", { line: line.id }); }));
    body.appendChild(row);
  };
  // ---- silent courier (R4-PX-8) ----------------------------------------------------------------
  roomViews.courier = function (room, body, call) {
    room.visits.forEach(function (visit) {
      var card = roomEl("section", "room-card" + (visit.new ? "" : " room-card-done"));
      card.appendChild(roomButton(visit.label + (visit.new ? "" : " (seen)"), "courier-" + visit.id, function () {
        call("visit", { visit: visit.id });
      }));
      visit.replies.slice().reverse().forEach(function (reply) {
        var line = roomEl("p", "tally-line");
        line.appendChild(A.roomMessage(reply.words));
        line.appendChild(roomEl("span", "note", reply.move));
        card.appendChild(line);
      });
      body.appendChild(card);
    });
    body.appendChild(roomEl("p", "note", "It learns new answers as you make contact with planets 2 and 3."));
  };
  // ---- the broken guardian (R4-PX-2) -----------------------------------------------------------
  roomViews.guardian = function (room, body, call, result) {
    var places = roomEl("div", "token-buttons");
    places.setAttribute("role", "group");
    places.setAttribute("aria-label", "Places to look");
    room.places.forEach(function (place) {
      places.appendChild(roomButton((place.found ? "✔ " : "") + place.place, "guardian-" + place.id, function () {
        call("look", { place: place.id });
      }));
    });
    body.appendChild(places);
    if (result && result.found) {
      var status = roomEl("p", "note", "A piece of the log turns up. It takes its place by date.");
      status.setAttribute("role", "status");
      body.appendChild(status);
    }
    room.log.forEach(function (piece) {
      var card = roomEl("article", "room-card room-card-done log-entry");
      card.appendChild(roomEl("h4", "", "Day " + piece.day + " · " + piece.place));
      card.appendChild(roomEl("p", "log-aside", piece.seen));
      card.appendChild(roomEl("p", "guardian-entry", piece.entry));
      body.appendChild(card);
    });
    if (room.ending) body.appendChild(roomEl("p", "station-text", room.ending));
  };
  // ---- postcard mural (R4-PX-23) ---------------------------------------------------------------
  // The picture is drawn once from shapes; tiles not yet earned are covered by a blank postcard back.
  function picture(svg) {
    function add(tag, attrs) { svg.appendChild(roomSvg(tag, attrs)); }
    for (var s = 0; s < 46; s++) add("circle", { cx: (s * 67 + 13) % 300, cy: (s * 41 + 9) % 250, r: s % 5 === 0 ? 2 : 1, "class": "mural-fill" });
    [[48, 62, 26], [128, 36, 16], [232, 58, 34], [262, 172, 20], [56, 196, 30]].forEach(function (p, i) {
      add("circle", { cx: p[0], cy: p[1], r: p[2] });
      for (var k = 0; k < i; k++) add("path", { d: "M" + (p[0] - p[2] + 4) + " " + (p[1] - p[2] / 2 + k * p[2] / 4) + " q " + (p[2] - 4) + " 8 " + (2 * p[2] - 8) + " 0" });
    });
    add("ellipse", { cx: 232, cy: 58, rx: 52, ry: 11 });
    add("path", { d: "M118 132 L196 118 L176 134 L196 152 Z M118 132 L176 134 M150 126 L142 104 L166 122" });
    add("path", { d: "M48 90 C60 150 90 140 118 132 M196 140 C250 140 250 200 190 214 C150 226 110 200 86 196", "stroke-dasharray": "4 4" });
    add("path", { d: "M0 236 C60 214 120 246 180 228 C230 214 270 236 300 226" });
  }

  roomViews.mural = function (room, body) {
    var svg = roomSvg("svg", { viewBox: "0 0 300 250", "class": "mural", role: "img",
      "aria-label": "Mural: " + room.open.length + " of " + room.width * room.height + " tiles showing a chart of the voyage, the ship and five worlds" });
    picture(svg);
    var w = 300 / room.width, h = 250 / room.height;
    for (var i = 0; i < room.width * room.height; i++) {
      if (room.open.indexOf(i) !== -1) continue;
      var x = (i % room.width) * w, y = Math.floor(i / room.width) * h;
      svg.appendChild(roomSvg("rect", { x: x, y: y, width: w, height: h, "class": "mural-back" }));
      svg.appendChild(roomSvg("path", { d: "M" + (x + 8) + " " + (y + h / 2) + " h" + (w - 16), "class": "mural-line" }));
    }
    body.appendChild(svg);
    var last = room.cards[room.cards.length - 1];
    body.appendChild(roomEl("p", "station-text", last ? "Postcard " + last.number + " came from a message " + last.planet + " understood."
      : "No postcards yet. Send a world something it can read."));
  };
  // ---- unpack the crate (R4-PX-24) -------------------------------------------------------------
  var placed = {};          // what has been put where, per crate, kept through redraws

  roomViews.crate = function (room, body, call, result) {
    if (result) said[result.crate] = result.right + " of " + result.total + " spots are right.";
    room.crates.forEach(function (crate, index) {
      var card = roomEl("section", "room-card" + (crate.done ? " room-card-done" : ""));
      card.appendChild(roomEl("h4", "", (crate.done ? "✔ " : "") + "Crate " + (index + 1)));
      var mine = placed[crate.id] = placed[crate.id] || crate.spots.map(function () { return ["", 1]; });
      crate.spots.forEach(function (spot, n) {
        var line = roomEl("div", "tally-line");
        line.appendChild(roomEl("strong", "", spot.name));
        line.appendChild(A.roomMessage(spot.label));
        if (crate.done) line.appendChild(roomEl("span", "", spot.holds));
        else {
          var pick = roomEl("select", "tally-input crate-thing");
          pick.setAttribute("aria-label", spot.name + ": what goes here");
          pick.dataset.key = crate.id + "-thing" + n;
          [""].concat(room.things).forEach(function (thing) {
            var option = roomEl("option", "", thing || "nothing");
            option.value = thing;
            pick.appendChild(option);
          });
          pick.value = mine[n][0];
          pick.addEventListener("change", function () { mine[n][0] = pick.value; });
          line.appendChild(pick);
          if (crate.counted) {
            var count = roomEl("input", "tally-input");
            count.type = "number";
            count.min = "1";
            count.max = "7";
            count.value = mine[n][1];
            count.dataset.key = crate.id + "-count" + n;
            count.setAttribute("aria-label", spot.name + ": how many");
            count.addEventListener("input", function () { mine[n][1] = Number(count.value); });
            line.appendChild(count);
          }
        }
        card.appendChild(line);
      });
      if (!crate.done) {
        card.appendChild(roomButton("Check the crate", crate.id + "-check", function () { call("place", { crate: crate.id, placed: mine }); }));
        card.appendChild(roomEl("p", "note", said[crate.id] || "Choose what belongs at each spot."));
      }
      body.appendChild(card);
    });
    body.appendChild(roomEl("p", "note", "Four more crates arrive after contact with planet 3."));
  };
  // ---- sketch page (R4-PX-29) ------------------------------------------------------------------
  // Two passes with a small, fixed wobble look like a pencil. The same page always draws the same.
  function pencil(strokes, seed) {
    var svg = roomSvg("svg", { viewBox: "0 0 100 100", "class": "sketch", "aria-hidden": "true" });
    function shake() { seed = (seed * 75 + 74) % 65537; return (seed % 21) / 10 - 1; }
    [0, 1].forEach(function () {
      strokes.forEach(function (points) {
        var d = points.map(function (p, i) { return (i ? "L" : "M") + (p[0] + shake()).toFixed(1) + " " + (p[1] + shake()).toFixed(1); }).join(" ");
        svg.appendChild(roomSvg("path", { d: d }));
      });
    });
    return svg;
  }

  roomViews.sketches = function (room, body) {
    var page = roomEl("ul", "shelf sketch-page");
    room.people.forEach(function (person, i) {
      var item = roomEl("li", person.strokes ? "specimen" : "specimen specimen-empty");
      if (person.strokes) item.appendChild(pencil(person.strokes, 11 + i * 97));
      item.appendChild(roomEl("strong", "", person.name));
      item.appendChild(roomEl("span", "note", person.note));
      page.appendChild(item);
    });
    body.appendChild(page);
  };
})();
