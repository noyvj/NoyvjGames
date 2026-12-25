/* Logic Gates, Desktop page only (R4-LGPC-9): drop a circuit text file anywhere on the page to load it into the sandbox. The
   Sandbox window has the same as a file button, and saves the board you are looking at as such a file to keep or share.
   Replacing a sandbox board that has something on it is asked first; Undo and Restore bring the old one back. */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT !== "pc") return;
  var LIMIT = 8000;

  function $(id) { return document.getElementById(id); }
  function page() { return window.LogicGatesPage; }
  function say(text) {
    $("sandbox-file-status").textContent = text;
    var toast = $("toast");
    toast.textContent = text;
  }

  function put(text) {
    var result = page().send({ action: "load_circuit", text: text });
    if (!result) return;
    if (result.level.sandbox && !/could not|needs chips|more than|no circuit|not a circuit/.test(result.note)) say("Circuit loaded into the sandbox.");
    else say(result.note || "That file could not be loaded.");
  }
  function load(text) {
    var v = page().view();
    if (!v) return;
    // only the open board is known here, so ask whenever the sandbox might hold something
    var busy = v.level.sandbox ? v.board.count > 0 || v.board.wires > 0 : true;
    if (!busy || !window.ConfirmDialog) return put(text);
    window.ConfirmDialog.ask({ id: "logic-gates-load", message: "Put this circuit on the sandbox board? What is there now can be brought back with Undo.", confirmLabel: "Load it", onConfirm: function () { put(text); } });
  }
  function read(file) {
    if (!file) return;
    if (file.size > LIMIT) return say("That file is too big to be a circuit.");
    file.text().then(load, function () { say("That file could not be opened."); });
  }

  function hasFile(e) { return e.dataTransfer && Array.prototype.indexOf.call(e.dataTransfer.types, "Files") !== -1; }
  document.addEventListener("dragover", function (e) {
    if (!hasFile(e)) return;
    e.preventDefault();
    e.dataTransfer.dropEffect = "copy";
  });
  document.addEventListener("drop", function (e) {
    if (!hasFile(e)) return;
    e.preventDefault();
    read(e.dataTransfer.files[0]);
  });

  $("sandbox-file-tools").hidden = false;
  $("sandbox-file-input").addEventListener("change", function () {
    read(this.files[0]);
    this.value = "";
  });
  $("sandbox-file-save").addEventListener("click", function () {
    var v = page().view();
    if (!v) return;
    if (!v.board.count && !v.board.wires) return say("The board is empty, so there is nothing to save.");
    var text = "# Logic Gates circuit: " + v.level.name + ". Drop this file on the Desktop page to load it into the sandbox.\n" + v.circuit_text;
    var link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([text], { type: "text/plain" }));
    link.download = "circuit-" + v.level.id + ".txt";
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(link.href);
    say("Saved " + link.download + ".");
  });
})();
