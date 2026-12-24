/* Glitch Hunter, part 2: the room itself. It shows the engine's picture, the stamp and the rule card, and turns arrows, keys and taps into moves. */
(function () {
  "use strict";

  var A = window.GlitchHunterApp;
  var $ = A.$, el = A.el, setText = A.setText;
  var IDS = [];
  for (var n = 1; n <= 36; n++) IDS.push("r" + (n < 10 ? "0" : "") + n);

  function move(dir) {
    var out = A.send({ action: "move", dir: dir });
    if (!out) return;
    if (out.stamp.some(function (s) { return s.new; })) {
      A.sound("bell");
      document.dispatchEvent(new CustomEvent("noyvj-level-complete"));
    } else if (!out.ok) {
      A.sound("click_low");
    }
  }
  function goto(step) {
    if (!A.view) return;
    var i = IDS.indexOf(A.view.room.id);
    A.send({ action: "room", id: IDS[(i + step + IDS.length) % IDS.length] });
  }
  A.goto = goto;

  function renderRoom() {
    var v = A.view, r = v.room;
    setText($("room-kicker"), "Chapter " + (r.chapter + 1) + ": " + r.chapter_name);
    setText($("room-title"), "Room " + r.number + ". " + r.name);
    setText($("status"), v.message || "Read the rule card, then try to break one.");
    var board = $("board");
    board.innerHTML = r.svg;                   // drawn by render.py, never from typed text
    board.style.setProperty("--w", r.width);
    setText($("room-describe"), r.describe);
    var line = r.hands;
    if (!r.has_keys) line = "";
    if (r.meter !== null) line += (line ? " · " : "") + "Coin meter: " + r.meter;
    setText($("hands-line"), line);
    $("hands-line").hidden = !line;
    $("grab-button").hidden = !r.has_keys;
    setText($("move-line"), r.moves ? "This attempt, " + r.moves + " move" + (r.moves === 1 ? "" : "s") + ": " + r.path + "." : "A fresh room.");
    $("poke-button").setAttribute("aria-pressed", String(v.poke));
    setText($("poke-button"), "Free Poke: " + (v.poke ? "on" : "off"));

    var stamp = $("stamp"), shown = v.stamp.length > 0;
    stamp.hidden = !shown;
    var note = $("stamp-note");
    if (shown) {
      setText($("stamp-name"), v.stamp.map(function (s) { return s.name + (s.new ? " (new)" : ""); }).join(", "));
      var notes = v.stamp.map(function (s) { return s.note; }).filter(Boolean).join(" ");
      setText(note, notes);
      note.hidden = !notes;
      if (A.lastAction === "move" || A.lastAction === "play") {
        stamp.classList.remove("slam"); void stamp.offsetWidth; stamp.classList.add("slam");
        board.classList.remove("shudder"); void board.offsetWidth; board.classList.add("shudder");
      }
    } else {
      note.hidden = true;
    }

    var rules = $("rules-list");
    if (A.changed(rules, r.id + r.rules.map(function (x) { return x.event + x.broken + x.thin; }).join(","))) {
      r.rules.forEach(function (rule) {
        var li = el("li", rule.broken ? "broken" : "");
        li.appendChild(el("span", "rule-text", rule.text));
        if (rule.broken) li.appendChild(el("span", "rule-mark", " Broken here, logged."));
        else if (rule.thin) li.appendChild(el("span", "rule-mark", " This one looks thin."));
        rules.appendChild(li);
      });
    }

    $("left-card").hidden = !r.ended;
    if (r.ended) {
      setText($("left-title"), r.signed_off ? "✓ Checked: no glitch here." : r.clean ? "You left cleanly." : "You left, after breaking it.");
      $("signoff-button").hidden = !r.can_signoff;
    }
  }

  var KEYS = { ArrowUp: "U", ArrowDown: "D", ArrowLeft: "L", ArrowRight: "R", w: "U", s: "D", a: "L", d: "R", W: "U", S: "D", A: "L", D: "R" };

  function busyElsewhere(target) {
    if (document.querySelector("[role='dialog']:not([hidden]), #tutorial-overlay:not([hidden]), #opening-screen:not([hidden])")) return true;
    if (!target || !target.tagName) return false;
    if (/^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName) || target.isContentEditable) return true;
    return Boolean(target.closest && target.closest("#log-panel, #achievements-panel, #settings-panel, #info-page-panel, #changelog-panel, .clip"));
  }

  A.wireBoard = function () {
    Array.prototype.forEach.call(document.querySelectorAll("[data-dir]"), function (b) {
      b.addEventListener("click", function () { move(b.getAttribute("data-dir")); });
    });
    $("reset-button").addEventListener("click", function () { A.send({ action: "reset" }); });
    $("poke-button").addEventListener("click", function () { A.send({ action: "poke", on: !A.view.poke }); });
    $("signoff-button").addEventListener("click", function () { A.send({ action: "signoff" }); });
    $("left-next-button").addEventListener("click", function () { goto(1); });
    $("prev-button").addEventListener("click", function () { goto(-1); });
    $("forward-button").addEventListener("click", function () { goto(1); });
    // Tap or click a square next to you to step there; tap your own square to grab.
    $("board").addEventListener("click", function (event) {
      var svg = $("board").querySelector("svg");
      if (!svg || !A.view) return;
      var box = svg.getBoundingClientRect(), r = A.view.room;
      var col = Math.floor((event.clientX - box.left) / box.width * r.width), row = Math.floor((event.clientY - box.top) / box.height * r.height);
      var dx = col - r.you % r.width, dy = row - Math.floor(r.you / r.width);
      // round the edge: a tap on the far side of a gap means one step off this side
      if (Math.abs(dx) === r.width - 1) dx = dx > 0 ? -1 : 1;
      if (Math.abs(dy) === r.height - 1) dy = dy > 0 ? -1 : 1;
      if (dx === 0 && dy === 0 && r.has_keys) move("G");
      else if (Math.abs(dx) + Math.abs(dy) === 1) move(dx === 1 ? "R" : dx === -1 ? "L" : dy === 1 ? "D" : "U");
    });
    document.addEventListener("keydown", function (event) {
      if (event.ctrlKey || event.metaKey || event.altKey || !A.view || busyElsewhere(event.target)) return;
      var onButton = event.target && event.target.tagName === "BUTTON";
      var dir = KEYS[event.key];
      if (dir) { event.preventDefault(); move(dir); }
      else if (event.key === "g" || event.key === "G" || (event.key === " " && !onButton)) { event.preventDefault(); move("G"); }
      else if (event.key === "r" || event.key === "R") { event.preventDefault(); A.send({ action: "reset" }); }
      else if (event.key === "[") goto(-1);
      else if (event.key === "]") goto(1);
    });
  };
  A.renderers.push(renderRoom);
})();
