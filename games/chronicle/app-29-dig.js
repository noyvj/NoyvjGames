/* Chronicle, extra part 29: the dig site. Low-poly squares of soil, one layer for each century, drawn in code. Browser
 * glue only. */
(function () {
  "use strict";

  var A = window.ChronicleApp;
  var $ = A.$, el = A.el, clear = A.clear, act = A.act, announce = A.announce, panel = A.panel, button = A.button;

  var SOIL = [["#7a5a3c", "#5d432c"], ["#6a4c44", "#503832"], ["#4c4a55", "#39373f"], ["#3f5156", "#2f3d41"]];
  var FINDS = [
    '<polygon points="24,12 34,18 34,30 24,36 14,30 14,18" fill="#e8c46a"/><polygon points="24,12 34,18 24,24" fill="#b98f3c"/>',
    '<polygon points="17,14 31,14 28,19 36,28 30,38 18,38 12,28 20,19" fill="#c9744c"/><polygon points="28,19 36,28 30,38 24,28" fill="#a4562f"/>',
    '<polygon points="14,12 34,14 32,38 13,35" fill="#d8d0ba"/><path d="M18 20h11M18 26h11M18 32h8" stroke="#6c6550" stroke-width="2"/>',
    '<polygon points="24,10 36,24 24,38 12,24" fill="#7fc3d0"/><polygon points="24,10 36,24 24,24" fill="#4c879a"/>',
  ];

  function art(layer, tile) {
    var soil = SOIL[layer % SOIL.length];
    var body = tile.dug
      ? '<polygon points="4,4 44,4 44,44 4,44" fill="#15110e"/><polygon points="4,4 44,4 36,12 12,12" fill="' + soil[1] + '"/>'
      : '<polygon points="4,4 44,4 26,22" fill="' + soil[0] + '"/><polygon points="44,4 44,44 26,22" fill="' + soil[1] + '"/>' +
        '<polygon points="44,44 4,44 26,22" fill="' + soil[1] + '"/><polygon points="4,44 4,4 26,22" fill="' + soil[0] + '"/>';
    if (tile.artefact) body += FINDS[tile.artefact.shape];
    var n = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    n.setAttribute("viewBox", "0 0 48 48");
    n.setAttribute("aria-hidden", "true");
    n.innerHTML = body;
    return n;
  }

  function words(a) {
    return a.title ? a.title + ", " + a.date_label : "An unlabelled artefact. Find its moment in a puzzle to label it.";
  }

  panel("dig-toggle-button", "dig-panel", function () {
    var d = A.view.dig, box = clear($("dig-body"));
    box.appendChild(el("p", "checklist-total", "Artefacts dug up: " + d.found + " of " + d.total + "."));
    d.layers.forEach(function (layer, depth) {
      var part = el("section", "dig-layer");
      part.appendChild(el("h3", null, layer.label + ": " + layer.found + " of " + layer.total));
      if (!layer.open) { part.appendChild(el("p", "note", "Buried. Dig up everything in the layer above first.")); box.appendChild(part); return; }
      var grid = el("div", "dig-grid");
      layer.tiles.forEach(function (tile) {
        var b = button("", "dig-" + layer.century + "-" + tile.n, function () {
          if (tile.dug) { $("dig-said").textContent = tile.artefact ? words(tile.artefact) : "Only soil here."; return; }
          var res = act({ action: "dig", century: layer.century, tile: tile.n });
          if (!res || !res.ok) return;
          var now = res.view.dig.layers[depth].tiles[tile.n];
          $("dig-said").textContent = now.artefact ? words(now.artefact) : "Only soil here.";
          announce($("dig-said").textContent);
        }, "dig-tile");
        b.setAttribute("aria-label", "Square " + (tile.n + 1) + ": " + (!tile.dug ? "soil, not dug" : (tile.artefact ? words(tile.artefact) : "dug, empty")));
        b.appendChild(art(depth, tile));
        grid.appendChild(b);
      });
      part.appendChild(grid);
      box.appendChild(part);
    });
  });
})();
