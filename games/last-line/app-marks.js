/* Last Line: marks drawn over the board (range rings, covered cells) and the Desktop hover card on a plinth. Every figure is the engine's. */
(function () {
  "use strict";

  var A = window.LastLineApp;
  var $ = A.$, el = A.el;
  var SVG = "http://www.w3.org/2000/svg";

  // One <g> per feature, emptied on every call, so features never wipe each other's marks.
  A.marks = function (key) {
    var layer = $("mark-layer");
    var g = layer.querySelector('[data-marks="' + key + '"]');
    if (!g) {
      g = document.createElementNS(SVG, "g");
      g.setAttribute("data-marks", key);
      layer.appendChild(g);
    }
    g.textContent = "";
    return g;
  };
  A.svg = function (parent, tag, attrs, text) {
    var node = document.createElementNS(SVG, tag);
    Object.keys(attrs).forEach(function (k) { node.setAttribute(k, attrs[k]); });
    if (text !== undefined) node.textContent = text;
    parent.appendChild(node);
    return node;
  };
  A.padAt = function (cell) {
    return A.view ? A.view.pads.filter(function (p) { return p.cell === cell; })[0] || null : null;
  };
  A.drawRing = function (g, pad, reach, cells) {
    var size = A.view.board.size;
    (cells || []).forEach(function (c) {
      A.svg(g, "rect", { x: c % size + 0.08, y: Math.floor(c / size) + 0.08, width: 0.84, height: 0.84, class: "mark-cell" });
    });
    A.svg(g, "circle", { cx: pad.x + 0.5, cy: pad.y + 0.5, r: reach, class: "mark-ring" });
  };

  // ---- the hover card (Desktop) ----------------------------------------------------------------------------------
  var hovered = null, anchor = null;

  A.hideCard = function () {
    hovered = null;
    $("hover-card").hidden = true;
    A.marks("hover");
  };

  function placeCard(card) {
    var r = anchor.getBoundingClientRect();
    var left = r.right + 10, top = r.top - 8;
    if (left + card.offsetWidth > window.innerWidth - 6) left = r.left - card.offsetWidth - 10;
    card.style.left = Math.max(6, left) + "px";
    card.style.top = Math.max(6, Math.min(top, window.innerHeight - card.offsetHeight - 6)) + "px";
  }

  function showCard(cell, node) {
    var pad = A.padAt(cell);
    if (!pad || A.replay || A.view.run.over) { A.hideCard(); return; }
    hovered = cell;
    anchor = node;
    var card = $("hover-card");
    card.textContent = "";
    var shown = pad.tower ? pad.tower.id : (A.armed || "thorn");
    card.appendChild(el("strong", null, "Plinth " + pad.letter + (pad.high ? " (raised)" : "")));
    var kinds = pad.tower ? [pad.tower.id] : A.view.shop.map(function (s) { return s.id; });
    kinds.forEach(function (kind) {
      var look = A.peek(cell, kind);
      if (!look) return;
      var text = look.name + (pad.tower ? " level " + look.level : "") + ": covers " + A.plural(look.cells.length, "route step") + ", " +
        A.plural(look.hits, "hit") + " alone";
      card.appendChild(el("span", "card-line" + (kind === shown ? " shown" : ""), text));
    });
    card.appendChild(el("span", "card-note", "Hits are on the coming wave, with no other tower helping."));
    card.hidden = false;
    var ring = A.peek(cell, shown);
    var g = A.marks("hover");
    if (ring) A.drawRing(g, pad, ring.reach, ring.cells);
    placeCard(card);
  }
  A.showCard = showCard;

  function padNode(e) { return e.target.closest ? e.target.closest("button[data-cell]") : null; }
  function wireHover(holder) {
    ["mouseover", "focusin"].forEach(function (name) {
      holder.addEventListener(name, function (e) {
        var b = padNode(e);
        if (b) showCard(Number(b.getAttribute("data-cell")), b);
      });
    });
    ["mouseout", "focusout"].forEach(function (name) {
      holder.addEventListener(name, function (e) {
        var b = padNode(e);
        if (b && !(e.relatedTarget && b.contains(e.relatedTarget))) A.hideCard();
      });
    });
  }

  if (A.isPc) {
    wireHover($("board"));
    wireHover($("pad-chips"));
    A.renderers.push(function () {
      if (hovered !== null && anchor && document.contains(anchor)) showCard(hovered, anchor);
      else if (hovered !== null) A.hideCard();
    });
  }
})();
