/* Robot Script, Desktop page.
   R4-RSPC-2: a step debugger. F10 runs one instruction (the same as Step), the current line is marked in the list, and a side panel
   says where the robot is and what it holds.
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

  document.addEventListener("robotScriptFrame", function (e) {
    run = e.detail;
    paint();
  });
  $("debug-step-button").addEventListener("click", function () { $("step-button").click(); });
  $("debug-restart-button").addEventListener("click", function () { $("rewind-button").click(); });
  document.addEventListener("keydown", function (e) {
    if (e.key !== "F10" || e.shiftKey || e.ctrlKey || e.metaKey || e.altKey) return;
    if (document.querySelector("dialog[open], .confirm-dialog, [role='dialog']:not([hidden])")) return;
    e.preventDefault();              // the browser's own menu key
    $("step-button").click();
  });
  paint();
})();
