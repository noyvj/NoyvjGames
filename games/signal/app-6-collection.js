/* Signal, part 6 (loads before app.js): the collector's panels. The engine works everything out from the ledger of finished
   puzzles (signal_ledger.py); this part only draws what {action: "collection"} answers. */
(function () {
  "use strict";

  var A = window.SignalPage;
  var $ = A.$, el = A.el, send = A.send, startEngine = A.startEngine;

  var PANELS = ["album-panel"];       // panels that need the collection while they are open
  var latest = null;

  // A small drawing for each page: dots on a 4x4 grid, as (row, column).
  var DIAGRAMS = {
    row_pair: [[1, 0], [1, 3]], column_pair: [[0, 2], [3, 2]], diagonal_pair: [[0, 0], [2, 2]],
    knight_pair: [[1, 1], [2, 3]], far_pair: [[0, 0], [3, 3]], line: [[2, 0], [2, 1], [2, 3]],
    right_triangle: [[0, 0], [3, 0], [3, 3]], isosceles: [[0, 1], [3, 0], [3, 2]], wide_triangle: [[1, 0], [2, 1], [2, 3]],
    rectangle: [[0, 0], [0, 3], [2, 0], [2, 3]], slanted_box: [[0, 1], [0, 3], [3, 0], [3, 2]],
    line_plus_one: [[2, 0], [2, 1], [2, 2], [0, 3]]
  };

  function diagram(id, met) {
    var box = el("span", "album-diagram" + (met ? "" : " album-diagram--unmet"));
    box.setAttribute("aria-hidden", "true");
    var dots = {};
    (DIAGRAMS[id] || []).forEach(function (p) { dots[p[0] * 4 + p[1]] = true; });
    for (var i = 0; i < 16; i++) box.appendChild(el("span", dots[i] ? "on" : "", dots[i] && met ? "◆" : (dots[i] ? "◇" : "·")));
    return box;
  }

  function boards(n) { return n === 1 ? "1 board" : n + " boards"; }

  function renderAlbum(album) {
    $("album-summary").textContent = album.found + " of " + album.total + " pages filed.";
    var list = $("album-pages");
    list.innerHTML = "";
    album.pages.forEach(function (page) {
      var item = el("li", "album-page" + (page.count ? " album-page--found" : ""));
      item.setAttribute("data-page", page.id);
      item.appendChild(diagram(page.id, page.count > 0));
      var words = el("div");
      words.appendChild(el("strong", "", page.name));
      words.appendChild(el("p", "panel-note", page.about));
      words.appendChild(el("p", "album-count", page.count ? "Filed: seen on " + boards(page.count) : "Not met yet"));
      item.appendChild(words);
      list.appendChild(item);
    });
  }

  // The goals ride on the view, so they also paint from the cached board before the engine is warm.
  function renderGoals() {
    var goals = A.view && A.view.goals;
    $("goals-panel").hidden = !goals;
    if (!goals) return;
    var list = $("goals-list");
    list.innerHTML = "";
    goals.forEach(function (goal) {
      var item = el("li", "goal" + (goal.done ? " goal--done" : ""));
      item.setAttribute("data-goal", goal.id);
      item.appendChild(el("strong", "", (goal.done ? "✔ " : "○ ") + goal.name));
      item.appendChild(el("span", "goal-count", goal.done ? "Done" : goal.have + " of " + goal.need));
      var bar = el("progress");
      bar.max = goal.need;
      bar.value = goal.have;
      bar.setAttribute("aria-label", goal.name + ": " + goal.have + " of " + goal.need);
      item.appendChild(bar);
      item.appendChild(el("p", "panel-note", goal.how + (goal.note && !goal.done ? " " + goal.note : "")));
      list.appendChild(item);
    });
  }

  function anyOpen() { return PANELS.some(function (id) { return !$(id).hidden; }); }

  function refresh() {
    if (!A.engineReady) return;
    latest = send({ action: "collection" }).collection;
    if (latest) draw(latest);
  }

  function draw(collection) {
    if (collection.album) renderAlbum(collection.album);
  }

  // Called by applyResponse after every engine answer (app-3-engine.js).
  function collectionNote(resp) {
    if (resp.dirty || anyOpen()) refresh();
  }

  function wireToggle(buttonId, panelId) {
    var button = $(buttonId), panel = $(panelId);
    button.addEventListener("click", function () {
      panel.hidden = !panel.hidden;
      button.setAttribute("aria-expanded", String(!panel.hidden));
      if (!panel.hidden) { startEngine(); refresh(); }
    });
  }

  wireToggle("album-toggle-button", "album-panel");

  // what the other parts use (see the File map in CLAUDE.md)
  A.collectionNote = collectionNote; A.refreshCollection = refresh; A.renderGoals = renderGoals;
  renderGoals();
})();
