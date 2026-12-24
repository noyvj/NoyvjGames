/* Last Line, phone layout: a tap near a plinth is enough (no need to hit the small stone itself), and it opens a sheet at the bottom with the
   tower choices. The sheet holds the same build panel as the page, moved there, so there is one set of buttons. */
(function () {
  "use strict";

  var A = window.LastLineApp;
  if (A.isPc) return;
  var $ = A.$, setText = A.setText;
  var sheet = $("pad-sheet"), view = $("board-view"), detail = $("pad-detail"), home = detail.parentNode, after = detail.nextSibling;
  var query = window.matchMedia("(max-width: 640px)");
  var REACH = 26;                                    // screen pixels from a plinth's middle that still count as tapping it

  function place() {
    if (query.matches && detail.parentNode !== $("sheet-body")) $("sheet-body").appendChild(detail);
    else if (!query.matches && detail.parentNode !== home) { home.insertBefore(detail, after); sheet.hidden = true; }
  }
  if (query.addEventListener) query.addEventListener("change", place);
  else query.addListener(place);
  place();

  function nearestPad(x, y) {
    var best = null, bestD = REACH * REACH;
    Array.prototype.forEach.call($("board").querySelectorAll("button[data-cell]"), function (b) {
      var r = b.getBoundingClientRect(), dx = r.left + r.width / 2 - x, dy = r.top + r.height / 2 - y, d = dx * dx + dy * dy;
      if (d <= bestD) { best = Number(b.getAttribute("data-cell")); bestD = d; }
    });
    return best;
  }
  A.nearestPad = nearestPad;

  function title() {
    var pad = A.padAt(A.selected);
    setText($("sheet-title"), pad ? "Plinth " + pad.letter + (pad.high ? " (raised: longer reach)" : "") : "Plinth");
  }
  A.sheet = {
    open: function () {
      if (!query.matches || A.replay || A.selected === null) return;
      title();
      sheet.hidden = false;
    },
    close: function () { sheet.hidden = true; }
  };

  view.addEventListener("click", function (e) {
    if (!query.matches || A.replay || (e.clientX === 0 && e.clientY === 0 && !e.target.closest("button[data-cell]"))) return;
    if (e.target.closest("#minimap")) return;
    var pad = e.target.closest("button[data-cell]");
    if (pad) { A.sheet.open(); return; }                // the board has already selected it
    var cell = nearestPad(e.clientX, e.clientY);
    if (cell === null) { A.sheet.close(); return; }
    A.select(cell);
    A.sheet.open();
  });
  $("pad-chips").addEventListener("click", function (e) { if (e.target.closest("button[data-cell]")) A.sheet.open(); });
  $("sheet-close-button").addEventListener("click", A.sheet.close);
  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && !sheet.hidden) A.sheet.close(); });

  // Recent towers as chips above the choices: one tap builds that one again on the chosen plinth (refunded in full if sold before the wave).
  function chips() {
    var holder = $("quick-chips"), pad = A.padAt(A.selected);
    var list = A.recent().map(function (k) { return A.view.shop.filter(function (s) { return s.id === k; })[0]; }).filter(Boolean);
    holder.textContent = "";
    holder.hidden = !list.length || !pad || Boolean(pad.tower);
    if (holder.hidden) return;
    list.forEach(function (s) {
      var b = A.button("quick-chip", s.name + " · " + s.cost, function () { A.send({ action: "build", pad: A.selected, kind: s.id }); });
      b.disabled = s.cost > A.view.run.gold || Boolean(A.replay);
      b.setAttribute("aria-label", "Build " + s.name + " again, " + s.cost + " gold");
      b.setAttribute("data-testid", "last-line-quick-" + s.id);
      holder.appendChild(b);
    });
  }

  A.renderers.push(function () {
    chips();
    if (A.replay || A.selected === null || A.view.run.over) A.sheet.close();
    else title();
  });
})();
