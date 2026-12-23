/* Zero-G Shift, part 2 of 5: the bay (the SVG the engine draws), the slide animation, swipe, keys and the thrust pad. Glue only: the page turns a
   swipe or a key into a "thrust" request and draws what comes back; where the thrust goes is the engine's answer. */
(function () {
  "use strict";

  var A = window.ZeroGShiftApp;
  var $ = A.$, setText = A.setText, plural = A.plural, send = A.send;
  var SWIPE_PIXELS = 24;
  var KEY_DIRS = { ArrowUp: "U", ArrowDown: "D", ArrowLeft: "L", ArrowRight: "R", w: "U", W: "U", s: "D", S: "D", a: "L", A: "L", d: "R", D: "R" };
  var DIR_WORDS = { U: "up", D: "down", L: "left", R: "right" };
  var bayId = null;               // the bay the page is currently drawn for
  var press = null;               // a swipe in progress: {id, x, y}
  var lastSvg = "";

  function animationOn() {
    var root = document.documentElement;
    return root.getAttribute("data-animate") !== "off" && root.getAttribute("data-reduced-motion") !== "true";
  }

  // The engine has already moved everything; this only draws the glide from the old cell to the new one (a CSS transition on the piece).
  function glide(svg, b, move) {
    var jobs = [];
    var cell = function (xy) { return xy[1] * b.w + xy[0]; };
    var player = svg.querySelector(".zg-player");
    if (player && (move.player[0][0] !== move.player[1][0] || move.player[0][1] !== move.player[1][1])) jobs.push([player, move.player]);
    if (move.push) {
      var crate = svg.querySelector('.zg-crate[data-cell="' + cell(move.push[1]) + '"]');
      if (crate) jobs.push([crate, move.push]);
    }
    var cells = 0;
    jobs.forEach(function (j) { cells = Math.max(cells, Math.abs(j[1][0][0] - j[1][1][0]) + Math.abs(j[1][0][1] - j[1][1][1])); });
    var ms = Math.min(420, 70 + cells * 45);
    var at = function (xy) { return "translate(" + (b.pad + xy[0] * b.cell) + "px, " + (b.pad + xy[1] * b.cell) + "px)"; };
    jobs.forEach(function (j) { j[0].style.transition = "none"; j[0].style.transform = at(j[1][0]); });
    void svg.getBoundingClientRect();
    jobs.forEach(function (j) { j[0].style.transition = "transform " + ms + "ms cubic-bezier(0.2, 0.7, 0.3, 1)"; j[0].style.transform = at(j[1][1]); });
  }

  function renderBay() {
    var v = A.view, b = v.bay;
    var holder = $("bay-holder");
    if (bayId !== b.id) {
      bayId = b.id;
      lastSvg = "";
      A.announce("Bay " + b.name + ", deck " + b.deck + " of " + v.decks.length + ", " + plural(b.crates, "crate", "crates") + ". Par is " + b.par + " moves.");
    }
    var changed = lastSvg !== b.svg;
    if (changed) {
      holder.innerHTML = b.svg;
      lastSvg = b.svg;
      var svg = holder.querySelector("svg");
      if (svg && A.lastAction === "thrust" && v.ok && v.move && animationOn()) glide(svg, b, v.move);
    }
    holder.setAttribute("aria-label", "Bay " + b.name + ", " + b.w + " columns by " + b.h + " rows. Swipe, or use the arrow keys or the thrust buttons.");
    setText($("bay-message"), v.message);
    setText($("bay-deck"), "Deck " + b.deck + ", " + b.deck_name + " - bay " + b.number + " of " + b.of);
    setText($("bay-heading"), b.name);
    setText($("bay-new"), b.deck_new);
    $("bay-new").hidden = !b.deck_new;
    setText($("bay-status"), b.docked + " of " + plural(b.crates, "crate", "crates") + " docked - " + plural(b.moves, "move", "moves") + " (par " + b.par + ")" +
      (b.best !== null ? " - best " + b.best : ""));
    var words = $("bay-words-list");
    var sig = b.words.join("|");
    if (words.dataset.sig !== sig) {
      words.dataset.sig = sig;
      words.textContent = "";
      b.words.forEach(function (t) { words.appendChild(A.el("li", null, t)); });
    }
    var clear = b.clear_now;
    Array.prototype.forEach.call(document.querySelectorAll(".thrust-btn"), function (btn) { btn.disabled = clear; });
    $("back-button").disabled = !b.can_back;
    $("back-button").textContent = b.undo_restart ? "Step back (brings your attempt back)" : "Step back";
    $("restart-button").disabled = !b.can_restart;
    $("next-button").disabled = !b.next;
    $("next-button").textContent = b.next ? "Next bay" : "Every bay is clear";
    $("next-button").classList.toggle("primary", clear && Boolean(b.next));
  }

  function renderVerdict() {
    var v = A.view.verdict;
    var card = $("verdict-card");
    if (!v) { card.hidden = true; return; }
    card.hidden = false;
    card.className = "verdict-card " + (v.kind === "again" ? "again" : "cleared");
    var title = v.kind === "cleared" ? "Bay clear" : v.kind === "improved" ? "Cleared in fewer moves" : "Clear again";
    setText($("verdict-title"), title + " - " + plural(v.moves, "move", "moves"));
    var words = { par: "Par medal", close: "Par + 3 medal", done: "Done medal" };
    var tail = v.moves <= v.par ? "That is par, the fewest this bay takes: Par medal." : "This clear: " + words[v.medal_now] + ". Par is " + v.par + ". Try again for fewer if you like; nothing is lost.";
    if (v.kind === "again") tail = "Your best so far is " + v.best + ". " + tail;
    setText($("verdict-text"), tail);
    setText($("verdict-line"), v.line || "");
  }

  function thrust(d) {
    if (!A.view || A.view.bay.clear_now) return;
    send({ action: "thrust", d: d });
  }

  function onKey(e) {
    if (e.ctrlKey || e.metaKey || e.altKey || !A.view) return;
    var t = e.target;
    if (t && (/^(INPUT|SELECT|TEXTAREA)$/.test(t.tagName) || t.isContentEditable)) return;
    if (document.querySelector("[role='dialog']:not([hidden]), [aria-modal='true']:not([hidden])")) return;
    var key = e.key;
    if (KEY_DIRS[key]) { e.preventDefault(); thrust(KEY_DIRS[key]); return; }
    if (key === "z" || key === "Z" || key === "b" || key === "B" || key === "Backspace") {
      if (key === "Backspace" && t && t.tagName === "BUTTON") return;
      e.preventDefault();
      if (A.view.bay.can_back) send({ action: "back" });
    } else if (key === "r" || key === "R") {
      e.preventDefault();
      if (A.view.bay.can_restart) send({ action: "restart" });
    } else if (key === "c" || key === "C") {
      e.preventDefault();
      send({ action: "check" });
    }
  }

  function onPointerDown(e) {
    if (e.pointerType === "mouse" && e.button !== 0) return;
    press = { id: e.pointerId, x: e.clientX, y: e.clientY };
    try { $("bay-holder").setPointerCapture(e.pointerId); } catch (err) { /* not every browser captures */ }
  }
  function onPointerUp(e) {
    var p = press;
    press = null;
    if (!p || p.id !== e.pointerId) return;
    var dx = e.clientX - p.x, dy = e.clientY - p.y;
    if (Math.max(Math.abs(dx), Math.abs(dy)) < SWIPE_PIXELS) return;
    thrust(Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? "R" : "L") : (dy > 0 ? "D" : "U"));
  }

  A.thrust = thrust;
  A.DIR_WORDS = DIR_WORDS;
  A.wireBay = function () {
    var holder = $("bay-holder");
    holder.addEventListener("pointerdown", onPointerDown);
    holder.addEventListener("pointerup", onPointerUp);
    holder.addEventListener("pointercancel", function () { press = null; });
    document.addEventListener("keydown", onKey);
    Array.prototype.forEach.call(document.querySelectorAll(".thrust-btn"), function (btn) {
      btn.addEventListener("click", function () { thrust(btn.getAttribute("data-d")); });
    });
    $("back-button").addEventListener("click", function () { send({ action: "back" }); });
    $("restart-button").addEventListener("click", function () { send({ action: "restart" }); });
    $("check-button").addEventListener("click", function () { send({ action: "check" }); });
    $("next-button").addEventListener("click", function () { send({ action: "next" }); });
  };
  A.forgetBay = function () { bayId = null; lastSvg = ""; };
  A.renderers.push(renderBay, renderVerdict);
})();
