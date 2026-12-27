/* R4-TEPC-10, Desktop layout only: save files kept in this browser, listed like a PC load menu with a chart
   thumbnail, profit and automation slots. They are separate from the Save menu's account slots and save codes. */
(function () {
  "use strict";
  var ui = window.TradeUI;
  var toolbar = document.querySelector(".game-toolbar");
  if (window.NOYVJ_LAYOUT !== "pc" || !ui || !toolbar) return;
  var SLOTS = 6;

  // Made before pc-shell.js runs, so it moves into the Menu (pc-config.json lists it under Records).
  var openButton = document.createElement("button");
  openButton.id = "te-save-files-button";
  openButton.type = "button";
  openButton.className = "secondary";
  openButton.textContent = "💾 Save files";
  toolbar.appendChild(openButton);

  var win = ui.el("div", "te-files", "section");
  win.setAttribute("role", "dialog");
  win.setAttribute("aria-label", "Save files");
  win.hidden = true;
  document.body.appendChild(win);

  function files() { // an entry without a saved game in it (a damaged or hand-edited store) counts as empty
    var all = ui.get("save-files", {}), good = {};
    Object.keys(all).forEach(function (n) {
      if (all[n] && typeof all[n] === "object" && all[n].state && typeof all[n].state === "object") good[n] = all[n];
    });
    return good;
  }
  function currentState() {
    var getState = window.pyodide && window.pyodide.globals.get("get_state");
    if (!getState) return null;
    var proxy = getState();
    var plain = proxy.toJs({ dict_converter: Object.fromEntries });
    proxy.destroy();
    getState.destroy();
    return JSON.parse(JSON.stringify(plain, function (k, v) { return v === undefined ? null : v; }));
  }
  function thumbnail() {
    var source = document.getElementById("map-canvas");
    try {
      var small = document.createElement("canvas");
      small.width = 160;
      small.height = 100;
      var ctx = small.getContext("2d");
      ctx.fillStyle = "#0b0d18";
      ctx.fillRect(0, 0, 160, 100);
      var scale = Math.min(160 / source.width, 100 / source.height);
      ctx.drawImage(source, (160 - source.width * scale) / 2, (100 - source.height * scale) / 2, source.width * scale, source.height * scale);
      return small.toDataURL("image/jpeg", 0.7);
    } catch (e) { return ""; }
  }
  function row(n, file) {
    var name = "Save file " + n;
    if (!file) {
      return "<li class='te-file'><span class='te-file-thumb'></span><span class='te-file-text'><strong>" + name + "</strong><br>Empty</span>" +
        "<span class='te-file-actions'>" + ui.button("Save here", "fileSave", { n: n }) + "</span></li>";
    }
    return "<li class='te-file'><img class='te-file-thumb' alt='Chart when " + name + " was saved' src='" + ui.esc(file.thumb) + "'>" +
      "<span class='te-file-text'><strong>" + name + "</strong> <small>" + ui.esc(new Date(file.at).toLocaleString()) + "</small><br>Profit " +
      ui.esc(file.profit) + " credits · Automation slots " + ui.esc(file.used) + "/" + ui.esc(file.max) + "</span><span class='te-file-actions'>" +
      ui.button("Load", "fileLoad", { n: n }) + ui.button("Overwrite", "fileSave", { n: n }) + ui.button("Delete", "fileDelete", { n: n }) + "</span></li>";
  }
  function draw() {
    var all = files();
    var rows = "";
    for (var n = 1; n <= SLOTS; n++) rows += row(n, all[n]);
    win.innerHTML = "<div class='te-files-head'><h2>Save files</h2>" + ui.button("Close", "filesClose", {}) + "</div>" +
      "<p class='map-caption'>Kept in this browser only. Account saves and save codes stay in the Save menu.</p><ul>" + rows + "</ul>";
  }
  function open() {
    draw();
    win.hidden = false;
    win.querySelector("[data-te-act]").focus();
  }
  function close() {
    if (win.hidden) return false;
    win.hidden = true;
    return true;
  }
  function confirmThen(message, label, run) {
    if (!window.ConfirmDialog) { run(); return; }
    window.ConfirmDialog.ask({ id: "trade-empire-save-files", message: message, confirmLabel: label, allowSkip: false, onConfirm: run });
  }
  function write(n) {
    var state = currentState();
    if (!state) return;
    var all = files();
    var ships = Object.keys(state.ships).map(function (id) { return state.ships[id]; });
    all[n] = {
      at: Date.now(), state: state, thumb: thumbnail(), profit: state.total_profit,
      used: ships.filter(function (s) { return s.automated; }).length, max: ui.snap ? ui.snap.slotsMax : 2
    };
    ui.set("save-files", all);
    ui.say(files()[n] && files()[n].at === all[n].at ? "Saved to file " + n : "Could not save: this browser's storage is full or blocked");
    draw();
  }
  ui.actions.fileSave = function (data) {
    if (!files()[data.n]) { write(data.n); return; }
    confirmThen("Overwrite save file " + data.n + " with the game you are playing now?", "Overwrite", function () { write(data.n); });
  };
  ui.actions.fileLoad = function (data) {
    var file = files()[data.n];
    if (!file) return;
    confirmThen("Load save file " + data.n + "? It replaces the game you are playing now.", "Load it", function () {
      var widget = window.NoyvjSaveWidget;
      if (widget && widget.snapshotNow) widget.snapshotNow("load"); // the old game stays restorable
      var load = window.pyodide.globals.get("load_state");
      var loaded = load(window.pyodide.toPy(file.state));
      load.destroy();
      ui.refresh();
      close();
      ui.say(loaded ? "Loaded save file " + data.n : "Save file " + data.n + " could not be read; nothing changed");
    });
  };
  ui.actions.fileDelete = function (data) {
    confirmThen("Delete save file " + data.n + "? This cannot be undone.", "Delete", function () {
      var all = files();
      delete all[data.n];
      ui.set("save-files", all);
      draw();
    });
  };
  ui.actions.filesClose = close;
  openButton.addEventListener("click", open);
  ui.escape.unshift(function () { // first: a question on screen is what Escape answers
    var confirm = document.querySelector("#confirm-dialog-overlay:not([hidden]) #confirm-dialog-cancel");
    if (confirm) { confirm.click(); return true; }
    return close();
  });
})();
