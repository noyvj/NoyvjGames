/* Robot Script, Desktop page.
   R4-RSPC-2: a step debugger. F10 runs one instruction (the same as Step), the current line is marked in the list, and a side panel
   says where the robot is and what it holds.
   R4-RSPC-4: a card beside a step (pointer over it, or keyboard focus inside it) lists the tiles that step visited in the last run,
   and outlines them in the room.
   It only listens: the page says which frame is showing (robotScriptFrame). Glue only. */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT !== "pc") return;
  var TILE = 48, NS = "http://www.w3.org/2000/svg";
  var FACING = ["north", "east", "south", "west"];
  var $ = function (id) { return document.getElementById(id); };
  var panel = $("debug-panel"), program = $("program");
  if (!panel || !program) return;
  var run = null;            // {trace, i} of the run on screen
  var card = null, cardFor = "";
  panel.hidden = false;

  function place(f) { return "column " + (f[0] + 1) + ", row " + (f[1] + 1); }
  function lineName(address) {
    var node = program.querySelector('.node[data-a="' + address + '"] .node-label');
    var parts = address.split("/");
    var where = parts[0] === "main" ? "Main" : "routine " + parts[0];
    return (node ? node.textContent : "an instruction") + " (step " + (Number(parts[parts.length - 1]) + 1) + (parts.length > 2 ? " inside a block" : "") + " of " + where + ")";
  }
  function bits(n) { var c = 0; while (n) { c += n & 1; n >>= 1; } return c; }
  function set(id, text) { if ($(id).textContent !== text) $(id).textContent = text; }

  function paint() {
    if (!run) {
      set("debug-position", "not running");
      set("debug-holding", "nothing");
      set("debug-line", "press F10 to run one instruction");
      set("debug-room", "");
      $("debug-restart-button").disabled = true;
      return;
    }
    var f = run.trace.frames[run.i];
    set("debug-position", place(f) + ", facing " + FACING[f[2]]);
    set("debug-holding", f[3] >= 0 ? "a part" : "nothing");
    set("debug-line", run.i === 0 ? "at the start (step 0 of " + run.trace.actions + ")" : "did " + lineName(f[7]) + ", action " + run.i + " of " + run.trace.actions);
    var parts = document.querySelectorAll("#room-holder .rs-part").length;
    var lamps = document.querySelectorAll("#room-holder .rs-switch").length;
    var words = [];
    if (parts) words.push(bits(f[4]) + " of " + parts + " parts still lying");
    if (lamps) words.push(bits(f[6]) + " of " + lamps + " switches lit");
    set("debug-room", words.join(", ") || "nothing to carry or light here");
    $("debug-restart-button").disabled = run.i === 0;
  }

  // ---- the hover card -----------------------------------------------------------------------------------
  // The frames a step made: its own, those of anything inside a block, and for a call those of the routine it calls.
  function visits(address, call) {
    var out = [];
    if (!run) return out;
    run.trace.frames.forEach(function (f, k) {
      if (!k) return;
      var at = f[7];
      if (at === address || at.indexOf(address + "/") === 0 || (call && at.indexOf(call + "/") === 0)) out.push({ frame: f, from: run.trace.frames[k - 1] });
    });
    return out;
  }
  function outline(tiles) {
    var svg = document.querySelector("#room-holder svg");
    if (!svg) return;
    Array.prototype.forEach.call(svg.querySelectorAll(".rs-visited"), function (n) { n.remove(); });
    tiles.forEach(function (t) {
      var r = document.createElementNS(NS, "rect");
      r.setAttribute("class", "rs-visited");
      r.setAttribute("x", t[0] * TILE + 4);
      r.setAttribute("y", t[1] * TILE + 4);
      r.setAttribute("width", TILE - 8);
      r.setAttribute("height", TILE - 8);
      svg.appendChild(r);
    });
  }
  function hide() {
    if (card) { card.remove(); card = null; }
    cardFor = "";
    outline([]);
  }
  function show(node) {
    var address = node.dataset.a;
    if (address === cardFor) return;
    hide();
    var label = node.querySelector(".node-label");
    var called = label && /^Call (A|B)$/.exec(label.textContent);
    var list = visits(address, called && called[1]);
    var tiles = [], counts = {};
    list.forEach(function (v) {
      [v.from, v.frame].forEach(function (f, k) {
        var key = f[0] + "," + f[1];
        if (!(key in counts)) { counts[key] = 0; tiles.push([f[0], f[1]]); }
        if (k === 1) counts[key] += 1;
      });
    });
    cardFor = address;
    card = document.createElement("div");
    card.className = "visit-card";
    card.id = "visit-card";
    card.setAttribute("role", "tooltip");
    var title = document.createElement("strong");
    title.textContent = lineName(address);
    var body = document.createElement("p");
    if (!run) body.textContent = "No run yet: press Run or F10 and the tiles this step visits are listed here.";
    else if (!list.length) body.textContent = "The last run never reached this step.";
    else body.textContent = "Last run: " + list.length + (list.length === 1 ? " action" : " actions") + " on " + tiles.map(function (t) { return place(t); }).join("; ") + ".";
    card.appendChild(title);
    card.appendChild(body);
    document.body.appendChild(card);
    var box = node.getBoundingClientRect();
    card.style.left = Math.max(8, box.left - card.offsetWidth - 10) + "px";
    card.style.top = Math.max(8, Math.min(box.top, window.innerHeight - card.offsetHeight - 8)) + "px";
    outline(tiles);
  }
  function nodeOf(target) { return target && target.closest ? target.closest("#program .node[data-a]") : null; }
  program.addEventListener("mouseover", function (e) { var n = nodeOf(e.target); if (n && !document.body.classList.contains("rs-dragging")) show(n); else hide(); });
  program.addEventListener("mouseleave", hide);
  program.addEventListener("focusin", function (e) { var n = nodeOf(e.target); if (n) show(n); else hide(); });
  program.addEventListener("focusout", function (e) { if (!program.contains(e.relatedTarget)) hide(); });
  program.addEventListener("pointerdown", hide);
  new MutationObserver(hide).observe(program, { childList: true });

  document.addEventListener("robotScriptFrame", function (e) {
    run = e.detail;
    hide();
    paint();
  });
  $("debug-step-button").addEventListener("click", function () { $("step-button").click(); });
  $("debug-restart-button").addEventListener("click", function () { $("rewind-button").click(); });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && card) hide();
    if (e.key !== "F10" || e.shiftKey || e.ctrlKey || e.metaKey || e.altKey) return;
    if (document.querySelector("dialog[open], .confirm-dialog, [role='dialog']:not([hidden])")) return;
    e.preventDefault();              // the browser's own menu key
    $("step-button").click();
  });
  paint();
})();
