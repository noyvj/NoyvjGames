/* Chronicle, extra part 8: the cause web as a free canvas in the Desktop layout. Drag cards to arrange them, drag the
 * round handle onto another card to draw a thread (cause first), scroll or drag the background to pan. Picking two
 * cards by click or number key still works, and Shift with the arrow keys moves a focused card. */
(function () {
  "use strict";

  var A = window.ChronicleApp;
  var $ = A.$, el = A.el, kit = A.kit, act = A.act, announce = A.announce, currentMode = A.currentMode,
      renderWeb = A.renderWeb;
  var W = 190, H = 112, AREA_W = 1500, AREA_H = 700;
  var NS = "http://www.w3.org/2000/svg";
  var suppressClick = false;

  function web() { return A.view && A.view.web && !A.view.web.locked ? A.view.web : null; }
  function on() { return kit.isPC() && currentMode() === "web" && !!web() && !kit.recall("web-list", false); }
  function key() { return "web-pos:" + A.view.set.id + ":" + web().id; }

  function positions() {
    var saved = kit.recall(key(), {});
    var out = {};
    web().cards.forEach(function (c, i) {
      var p = saved[c.id];
      out[c.id] = Array.isArray(p) ? clamp(p[0], p[1]) : [20 + i * (W + 30), i % 2 ? 220 : 50];
    });
    return out;
  }
  function clamp(x, y) { return [Math.max(0, Math.min(AREA_W - W, Number(x) || 0)), Math.max(0, Math.min(AREA_H - H, Number(y) || 0))]; }
  function store(id, x, y) { var p = positions(); p[id] = clamp(x, y); kit.remember(key(), p); return p[id]; }

  function item(id) {
    var b = document.querySelector('#web-cards .web-card[data-wcard="' + id + '"]');
    return b ? b.parentNode : null;
  }

  function svgNode(tag, attrs, parent) {
    var n = document.createElementNS(NS, tag);
    Object.keys(attrs).forEach(function (k) { n.setAttribute(k, attrs[k]); });
    parent.appendChild(n);
    return n;
  }

  // where the line from one card's middle to another's leaves the second card's box
  function edge(from, to) {
    var dx = from[0] - to[0], dy = from[1] - to[1];
    var k = Math.min(1, Math.min(dx ? (W / 2 + 4) / Math.abs(dx) : 1, dy ? (H / 2 + 4) / Math.abs(dy) : 1));
    return [to[0] + dx * k, to[1] + dy * k];
  }

  function drawThreads(svg) {
    while (svg.firstChild) svg.removeChild(svg.firstChild);
    var defs = svgNode("defs", {}, svg);
    var mk = svgNode("marker", { id: "canvas-arrow", viewBox: "0 0 10 10", refX: "8", refY: "5", markerWidth: "7", markerHeight: "7", orient: "auto" }, defs);
    svgNode("path", { d: "M0 0 L10 5 L0 10 z", "class": "arrow-fill" }, mk);
    var pos = positions(), w = web();
    var mid = function (id) { return [pos[id][0] + W / 2, pos[id][1] + H / 2]; };
    var done = w.status === "playing" ? w.found : ((w.result && w.result.threads) || w.found);
    done.map(function (t) { return [t.from, t.to, t.strength]; })
      .concat((w.tries || []).map(function (t) { return [t.from, t.to, "tried"]; }))
      .forEach(function (t) {
        if (!pos[t[0]] || !pos[t[1]]) return;
        var a = edge(mid(t[1]), mid(t[0])), b = edge(mid(t[0]), mid(t[1]));
        svgNode("line", { x1: a[0], y1: a[1], x2: b[0], y2: b[1], "class": "thread-line " + t[2], "marker-end": "url(#canvas-arrow)", "data-from": t[0], "data-to": t[1] }, svg);
      });
  }

  function place(li, p) { li.style.left = p[0] + "px"; li.style.top = p[1] + "px"; }

  function lay() {
    var list = $("web-cards"), toggle = $("web-view-button");
    toggle.hidden = !(kit.isPC() && web());
    toggle.textContent = kit.recall("web-list", false) ? "Canvas view" : "List view";
    var active = on();
    list.classList.toggle("web-canvas", active);
    $("web-board").classList.toggle("canvas-on", active);
    if (!active) return;
    var old = list.querySelector("svg.canvas-threads");
    if (old) old.remove();
    var li0 = el("li", "canvas-layer");
    li0.setAttribute("role", "presentation");
    li0.setAttribute("aria-hidden", "true");
    var svg = document.createElementNS(NS, "svg");
    svg.setAttribute("class", "canvas-threads");
    svg.setAttribute("width", AREA_W);
    svg.setAttribute("height", AREA_H);
    li0.appendChild(svg);
    var previous = list.querySelector(".canvas-layer");
    if (previous) previous.remove();
    list.appendChild(li0);
    var pos = positions();
    web().cards.forEach(function (c) {
      var li = item(c.id);
      if (!li) return;
      place(li, pos[c.id]);
      if (web().status !== "playing" || li.querySelector(".thread-handle")) return;
      var h = el("span", "thread-handle", "\u21e2");
      h.setAttribute("data-handle", c.id);
      h.setAttribute("title", "Drag onto the moment this one led to");
      h.setAttribute("aria-hidden", "true");            // the keyboard path is Enter on two cards
      li.appendChild(h);
    });
    drawThreads(svg);
  }

  function point(ev) {
    var list = $("web-cards"), r = list.getBoundingClientRect();
    return [ev.clientX - r.left + list.scrollLeft, ev.clientY - r.top + list.scrollTop];
  }

  $("web-cards").addEventListener("pointerdown", function (ev) {
    if (!on() || ev.button !== 0) return;
    var list = $("web-cards");
    var handle = ev.target.closest(".thread-handle");
    var card = ev.target.closest(".web-card");
    var from = handle && handle.getAttribute("data-handle");
    var id = card && card.getAttribute("data-wcard");
    var start = point(ev), sx = ev.clientX, sy = ev.clientY;
    var scroll = [list.scrollLeft, list.scrollTop];
    var origin = id ? positions()[id] : null;
    var line = null, moved = false;
    if (from) {
      var p = positions()[from];
      line = svgNode("line", { x1: p[0] + W / 2, y1: p[1] + H / 2, x2: start[0], y2: start[1], "class": "thread-line drawing" }, list.querySelector("svg.canvas-threads"));
      ev.preventDefault();
    }
    function onMove(e) {
      if (!moved && Math.abs(e.clientX - sx) + Math.abs(e.clientY - sy) < 6) return;
      moved = true;
      if (from) { var at = point(e); line.setAttribute("x2", at[0]); line.setAttribute("y2", at[1]); }
      else if (id) { place(item(id), store(id, origin[0] + e.clientX - sx, origin[1] + e.clientY - sy)); drawThreads(list.querySelector("svg.canvas-threads")); }
      else { list.scrollLeft = scroll[0] - (e.clientX - sx); list.scrollTop = scroll[1] - (e.clientY - sy); }
    }
    function onUp(e) {
      document.removeEventListener("pointermove", onMove);
      document.removeEventListener("pointerup", onUp);
      if (moved && id) { suppressClick = true; setTimeout(function () { suppressClick = false; }, 0); }
      if (!from) return;
      line.remove();
      var under = document.elementFromPoint(e.clientX, e.clientY);
      var li = under && under.closest ? under.closest(".web-item") : null;
      var target = li && li.querySelector(".web-card");
      var to = target && target.getAttribute("data-wcard");
      if (!to || to === from) { announce("No thread drawn."); return; }
      A.webPick = null;
      var resp = act({ action: "web_link", from: from, to: to });
      if (resp && resp.ok) announce(A.view.web.message);
    }
    document.addEventListener("pointermove", onMove);
    document.addEventListener("pointerup", onUp);
  });
  // a drag that ends on the card it started on must not also pick the card up
  $("web-cards").addEventListener("click", function (ev) { if (suppressClick) { ev.stopPropagation(); suppressClick = false; } }, true);
  $("web-cards").addEventListener("keydown", function (ev) {
    var card = ev.target.closest(".web-card");
    var step = { ArrowLeft: [-24, 0], ArrowRight: [24, 0], ArrowUp: [0, -24], ArrowDown: [0, 24] }[ev.key];
    if (!on() || !card || !ev.shiftKey || !step) return;
    ev.preventDefault();
    var id = card.getAttribute("data-wcard"), p = positions()[id];
    place(item(id), store(id, p[0] + step[0], p[1] + step[1]));
    drawThreads($("web-cards").querySelector("svg.canvas-threads"));
    card.scrollIntoView({ block: "nearest", inline: "nearest" });
  });
  $("web-view-button").addEventListener("click", function () {
    kit.remember("web-list", !kit.recall("web-list", false));
    renderWeb();
    A.afterRender();
  });
  A.hooks.push(lay);
})();
