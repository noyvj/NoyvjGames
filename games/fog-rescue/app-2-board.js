/* Fog Rescue, part 2: the wood. The drawing comes from render.py; this file lays the lantern buttons and the labelled figures over it, walks the
   figures along the tiles the engine says they walked, and draws the chapter and wood pickers. Glue only. */
(function () {
  "use strict";

  var A = window.FogRescueApp;
  var $ = A.$, el = A.el, changed = A.changed, setText = A.setText;
  var shownWood = null;          // the wood the figures on the board belong to
  var figures = {};              // creature key -> element
  A.shownChapter = null;         // the chapter whose woods are listed (the current wood's until another tab is pressed)

  function pct(v, of) { return (100 * v / of) + "%"; }

  // Where a figure sits inside its tile: (x, y, width) as shares of the tile. Several on one tile share it.
  function spot(index, count) {
    if (count === 1) return [0.5, 0.68, 0.6];
    var cols = count > 4 ? 3 : 2;
    var rows = Math.ceil(count / cols);
    return [(index % cols + 0.5) / cols, rows === 1 ? 0.68 : 0.34 + 0.44 * Math.floor(index / cols), count > 4 ? 0.34 : 0.46];
  }

  function place(node, w, h, col, row, at) {
    node.style.left = pct(col + at[0], w);
    node.style.top = pct(row + at[1], h);
    node.style.width = pct(at[2], w);
  }

  function renderArt() {
    var wood = A.view.wood;
    var board = $("board");
    board.style.setProperty("--cols", wood.w);
    board.style.aspectRatio = wood.w + " / " + wood.h;
    board.style.setProperty("--ratio", wood.w / wood.h);
    var art = $("board-art");
    var sig = wood.id + ":" + wood.lanterns.map(function (l) { return l.flame ? 1 : 0; }).join("");
    if (art.dataset.sig !== sig) { art.dataset.sig = sig; art.innerHTML = wood.svg; }       // drawn by render.py from the game's own data
  }

  function renderCreatures() {
    var wood = A.view.wood, layer = $("board-creatures");
    if (shownWood !== wood.id) { layer.textContent = ""; figures = {}; shownWood = wood.id; }
    var tiles = {};
    wood.creatures.forEach(function (c) { var k = c.col + "," + c.row; (tiles[k] = tiles[k] || []).push(c.key); });
    wood.creatures.forEach(function (c) {
      var mates = tiles[c.col + "," + c.row], at = spot(mates.indexOf(c.key), mates.length);
      var node = figures[c.key], old = null;
      if (!node) {
        node = figures[c.key] = el("div", "figure kind-" + c.kind);
        node.innerHTML = A.view.icons[c.kind];
        node.appendChild(el("span", "figure-name"));
        layer.appendChild(node);
      } else {
        old = { left: node.style.left, top: node.style.top };
      }
      node.classList.toggle("home", c.home);
      node.setAttribute("data-creature", c.name);
      setText(node.querySelector(".figure-name"), c.name);
      place(node, wood.w, wood.h, c.col, c.row, at);
      if (old && c.trail.length && !A.reducedMotion() && node.animate) {
        var frames = [old].concat(c.trail.slice(0, -1).map(function (p) { return { left: pct(p[0] + 0.5, wood.w), top: pct(p[1] + 0.68, wood.h) }; }));
        frames.push({ left: node.style.left, top: node.style.top });
        node.animate(frames, { duration: Math.min(1100, 170 * (frames.length - 1) + 130), easing: "ease-in-out" });
      }
    });
  }

  function showPreview(lamp) {
    var ghosts = $("board-ghosts"), wood = A.view.wood;
    ghosts.textContent = "";
    var text = lamp && lamp.preview ? "Lantern " + (lamp.n + 1) + ": " + lamp.preview : "";
    setText($("preview"), text);
    if (!lamp) return;
    lamp.ghosts.forEach(function (g) {
      var node = el("div", "figure ghost kind-" + g.kind);
      node.innerHTML = A.view.icons[g.kind];
      place(node, wood.w, wood.h, g.col, g.row, spot(0, 1));
      ghosts.appendChild(node);
    });
  }

  function lampLabel(lamp) {
    var parts = ["Lantern " + (lamp.n + 1) + " at " + lamp.cell];
    if (lamp.cabin) parts.push("on the cabin porch");
    if (lamp.flame) parts.push("your flame is here");
    else if (lamp.reach) parts.push("in reach, press to light it");
    else parts.push("out of reach");
    return parts.join(", ") + (lamp.preview ? ". " + lamp.preview : ".");
  }

  function renderLamps() {
    var wood = A.view.wood, layer = $("board-lamps");
    if (changed(layer, wood.id)) {
      wood.lanterns.forEach(function (lamp) {
        var b = el("button", "lamp");
        b.type = "button";
        b.setAttribute("data-lamp", lamp.n);
        b.setAttribute("data-testid", "fog-rescue-lamp-" + (lamp.n + 1));
        var glyph = el("span", "lamp-glyph");
        glyph.setAttribute("aria-hidden", "true");
        glyph.appendChild(el("span", "lamp-number", String(lamp.n + 1)));
        glyph.appendChild(el("span", "lamp-order"));
        b.appendChild(glyph);
        b.style.left = pct(lamp.col, wood.w);
        b.style.top = pct(lamp.row, wood.h);
        b.style.width = pct(1, wood.w);
        b.style.height = pct(1, wood.h);
        layer.appendChild(b);
      });
    }
    var occupied = {};
    wood.creatures.forEach(function (c) { occupied[c.col + "," + c.row] = true; });
    var hint = wood.hint;
    wood.lanterns.forEach(function (lamp) {
      var b = layer.children[lamp.n];
      b.className = "lamp" + (lamp.flame ? " flame" : "") + (lamp.reach ? " reach" : "") + (lamp.cabin ? " porch" : "") +
        (occupied[lamp.col + "," + lamp.row] ? " shared" : "") + (hint.ghost === lamp.n ? " suggested" : "");
      b.setAttribute("aria-disabled", String(!lamp.reach));
      b.setAttribute("aria-label", lampLabel(lamp));
      var steps = [];
      hint.route.forEach(function (n, i) { if (n === lamp.n) steps.push(i + 1); });
      setText(b.querySelector(".lamp-order"), steps.length ? "step " + steps.join(",") : (hint.ghost === lamp.n ? "next" : ""));
    });
    var active = document.activeElement;
    var lamp = active && active.hasAttribute && active.hasAttribute("data-lamp") ? wood.lanterns[Number(active.getAttribute("data-lamp"))] : null;
    showPreview(lamp);
  }

  function renderWords() {
    var wood = A.view.wood, t = A.view.totals;
    setText($("wood-kicker"), "Chapter " + wood.chapter + ", " + wood.chapter_name + " · wood " + wood.number + " of 8");
    setText($("wood-title"), wood.name);
    setText($("wood-intro"), wood.intro);
    setText($("wood-line"), "Lanterns lit: " + wood.used + " · fewest possible: " + wood.par + " · your flame jumps " + wood.reach +
      " steps · a light is seen " + wood.glow + " steps away" + (wood.cleared ? " · cleared" + (wood.tag ? " with a flame mark" : "") : ""));
    var list = $("lost-list");
    if (changed(list, wood.creatures.map(function (c) { return c.name + c.cell + c.home; }).join())) {
      wood.creatures.forEach(function (c) {
        list.appendChild(el("li", c.home ? "home" : "", c.name + ": " + (c.home ? "home ✓" : "lost at " + c.cell)));
      });
    }
    $("home-card").hidden = !wood.home;
    setText($("home-note"), wood.home ? "Lit " + wood.used + " lanterns: " + wood.walk.join(", ") + ". Shortest way known: " + wood.par + "." : "");
    setText($("status"), A.lastAction === "open" ? "" : A.view.message);
    $("status").classList.toggle("refused", !A.view.ok);
    setText($("tally"), "Tonight's tally: " + t.lit + " lanterns lit, " + t.backs + " step backs, " + t.restores + " restores.");
    $("back-button").setAttribute("aria-disabled", String(!wood.used));
    $("restore-button").setAttribute("aria-disabled", String(!wood.used));
    var legend = $("legend-list");
    if (changed(legend, wood.id)) {
      wood.kinds.forEach(function (k) {
        var li = el("li");
        var mark = el("span", "legend-icon kind-" + k.kind);
        mark.innerHTML = A.view.icons[k.kind];
        li.appendChild(mark);
        li.appendChild(el("span", null, k.label + ". " + k.rule));
        legend.appendChild(li);
      });
    }
  }

  function renderPickers() {
    var wood = A.view.wood;
    if (A.shownChapter === null || A.pickedFor !== wood.id) { A.shownChapter = wood.chapter; A.pickedFor = wood.id; }
    var tabs = $("chapter-tabs");
    if (changed(tabs, "c" + A.shownChapter + A.view.chapters.map(function (c) { return c.done + (c.open ? "o" : "x"); }).join())) {
      A.view.chapters.forEach(function (c) {
        var b = el("button", "chapter-tab" + (c.number === A.shownChapter ? " on" : "") + (c.open ? "" : " closed"),
          c.number + ". " + c.name + " (" + c.done + "/" + c.total + ")" + (c.open ? "" : " 🔒"));
        b.type = "button";
        b.setAttribute("data-chapter", c.number);
        b.setAttribute("aria-pressed", String(c.number === A.shownChapter));
        tabs.appendChild(b);
      });
    }
    var chapter = A.view.chapters[A.shownChapter - 1];
    var row = $("wood-row");
    if (changed(row, "w" + A.shownChapter + chapter.open + chapter.woods.map(function (w) { return "" + +w.cleared + +w.tag + +w.current + +w.open; }).join())) {
      if (!chapter.open) row.appendChild(el("p", "note", chapter.need));
      chapter.woods.forEach(function (w) {
        if (!w.open) return;
        var b = el("button", "wood-btn" + (w.current ? " on" : "") + (w.cleared ? " cleared" : ""), w.number + (w.tag ? " ★" : w.cleared ? " ✓" : ""));
        b.type = "button";
        b.setAttribute("data-wood", w.id);
        b.setAttribute("aria-label", "Wood " + w.number + ": " + w.name + (w.cleared ? ", cleared" : "") + (w.tag ? ", flame mark" : ""));
        if (w.current) b.setAttribute("aria-current", "true");
        row.appendChild(b);
      });
    }
  }

  A.light = function (n) {
    var lamp = A.view && A.view.wood.lanterns[n];
    if (!lamp) return;
    var reply = A.send({ action: "light", n: n });
    if (reply && reply.ok) A.sound(reply.wood.home ? "success" : "place");
  };
  A.toWood = function () { $("wood-panel").focus({ preventScroll: true }); $("wood-panel").scrollIntoView({ block: "nearest" }); };
  A.go = function (request) {
    var reply = A.send(request);
    if (reply && reply.ok && (request.action === "wood" || request.action === "next" || request.action === "step")) A.shownChapter = null;
    if (reply) A.render();
    return reply;
  };

  A.wireBoard = function () {
    var lamps = $("board-lamps");
    lamps.addEventListener("click", function (e) {
      var b = e.target.closest("[data-lamp]");
      if (b) A.light(Number(b.getAttribute("data-lamp")));
    });
    function preview(e) {
      var b = e.target.closest && e.target.closest("[data-lamp]");
      if (b && A.view) showPreview(A.view.wood.lanterns[Number(b.getAttribute("data-lamp"))]);
    }
    lamps.addEventListener("mouseover", preview);
    lamps.addEventListener("focusin", preview);
    lamps.addEventListener("mouseleave", function () { showPreview(null); });
    $("back-button").addEventListener("click", function () { A.go({ action: "back" }); });
    $("restore-button").addEventListener("click", function () { A.go({ action: "restore" }); });
    $("check-button").addEventListener("click", function () { A.go({ action: "check" }); });
    $("next-button").addEventListener("click", function () { A.go({ action: "next" }); });
    $("prev-button").addEventListener("click", function () { A.go({ action: "step", by: -1 }); });
    $("forward-button").addEventListener("click", function () { A.go({ action: "step", by: 1 }); });
    $("chapter-tabs").addEventListener("click", function (e) {
      var b = e.target.closest("[data-chapter]");
      if (!b) return;
      A.shownChapter = Number(b.getAttribute("data-chapter"));
      renderPickers();
      var again = $("chapter-tabs").querySelector('[data-chapter="' + A.shownChapter + '"]');
      if (again) again.focus();
    });
    $("wood-row").addEventListener("click", function (e) {
      var b = e.target.closest("[data-wood]");
      if (!b) return;
      var id = b.getAttribute("data-wood");
      A.go({ action: "wood", id: id });
      var again = $("wood-row").querySelector('[data-wood="' + id + '"]');
      if (again) again.focus();
    });
    document.addEventListener("keydown", function (e) {
      if (!A.view || e.ctrlKey || e.metaKey || e.altKey) return;
      var t = e.target;
      if (t && t.matches && t.matches("input, textarea, select, [contenteditable]")) return;
      if (document.querySelector('[role="dialog"]:not([hidden])')) return;
      var key = e.key.toLowerCase();
      if (/^[0-9]$/.test(key)) A.light(key === "0" ? 9 : Number(key) - 1);
      else if (key === "b" || key === "backspace") A.go({ action: "back" });
      else if (key === "r") A.go({ action: "restore" });
      else if (key === "c") A.go({ action: "check" });
      else if (key === "h") $("hint-button").click();
      else if (key === "n") A.go({ action: "next" });
      else if (key === "[") A.go({ action: "step", by: -1 });
      else if (key === "]") A.go({ action: "step", by: 1 });
      else return;
      e.preventDefault();
    });
  };
  A.renderers.push(renderArt, renderPickers, renderCreatures, renderLamps, renderWords);
})();
