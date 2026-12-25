/* Signal, part 6 (loads before app.js): the collector's panels. The engine works everything out from the ledger of finished
   puzzles (signal_ledger.py); this part only draws what {action: "collection"} answers. */
(function () {
  "use strict";

  var A = window.SignalPage;
  var $ = A.$, el = A.el, send = A.send, startEngine = A.startEngine;

  var PANELS = ["album-panel", "distress-panel"];       // panels that need the collection while they are open
  var sector = null;                  // the sector being looked at (null = the newest open one)
  var SVG_NS = "http://www.w3.org/2000/svg";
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

  function svg(tag, attrs, text) {
    var node = document.createElementNS(SVG_NS, tag);
    Object.keys(attrs).forEach(function (k) { node.setAttribute(k, attrs[k]); });
    if (text) node.textContent = text;
    return node;
  }

  // Found probes are filled diamonds with their name; unfound ones are dashed rings with a question mark.
  function renderMap(data) {
    var map = $("sector-map"), list = $("probe-list");
    var here = data.sectors[sector];
    map.innerHTML = "";
    list.innerHTML = "";
    map.setAttribute("aria-label", "Sector map of " + here.name + ": " + here.found + " of " + here.size + " probes found");
    var picture = svg("svg", { viewBox: "0 0 100 92", "aria-hidden": "true", focusable: "false" });
    [20, 34, 48].forEach(function (r) { picture.appendChild(svg("circle", { cx: 50, cy: 46, r: r, "class": "map-ring" })); });
    here.probes.forEach(function (probe) {
      if (probe.found) {
        picture.appendChild(svg("path", { d: "M" + probe.x + " " + (probe.y - 4) + "l4 4 -4 4 -4 -4z", "class": "map-probe" }));
        picture.appendChild(svg("text", { x: probe.x, y: probe.y + 10, "class": "map-name" }, probe.name));
      } else {
        picture.appendChild(svg("circle", { cx: probe.x, cy: probe.y, r: 4, "class": "map-call" }));
        picture.appendChild(svg("text", { x: probe.x, y: probe.y + 2, "class": "map-name" }, "?"));
      }
    });
    map.appendChild(picture);
    here.probes.forEach(function (probe) {
      list.appendChild(el("li", probe.found ? "probe probe--found" : "probe", probe.found ? "◆ " + probe.name + ": " + probe.line : "? A call still waiting"));
    });
  }

  function renderDistress(data) {
    var open = data.sectors.filter(function (s) { return s.open; }).length;
    $("distress-summary").textContent = data.found + " of " + data.total + " probes found.";
    var row = $("sector-buttons");
    row.innerHTML = "";
    if (sector === null || !data.sectors[sector] || !data.sectors[sector].open) sector = open - 1;
    data.sectors.forEach(function (s, i) {
      var button = el("button", "secondary", (s.found === s.size ? "✔ " : "") + (i + 1) + ". " + (s.open ? s.name + " (" + s.found + "/" + s.size + ")" : "not reached"));
      button.type = "button";
      button.disabled = !s.open;
      button.setAttribute("aria-pressed", String(i === sector));
      button.addEventListener("click", function () { sector = i; renderDistress(data); row.children[i].focus(); });
      row.appendChild(button);
    });
    renderMap(data);
  }

  // Under a won result: which call that solve answered.
  function renderLine(data) {
    var line = $("distress-line");
    var won = A.view && A.view.result && A.view.result.won;
    line.hidden = !(won && data.latest);
    if (!line.hidden) line.textContent = "Distress calls: " + data.found + " of " + data.total + " probes found, latest " + data.latest.name + " in " + data.latest.sector + ".";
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
    if (collection.distress) { renderDistress(collection.distress); renderLine(collection.distress); }
  }

  // Called by applyResponse after every engine answer (app-3-engine.js).
  function collectionNote(resp) {
    if (resp.dirty || anyOpen() || (A.view && A.view.result)) refresh();
    else $("distress-line").hidden = true;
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
  wireToggle("distress-toggle-button", "distress-panel");

  // what the other parts use (see the File map in CLAUDE.md)
  A.collectionNote = collectionNote; A.refreshCollection = refresh; A.renderGoals = renderGoals;
  renderGoals();
})();
