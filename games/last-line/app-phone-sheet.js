/* Last Line, phone layout: the garden fills the width and the build panel is a sheet at the bottom. It peeks (a row of plinths) and opens on a
   tap: a tap near a plinth is enough, no need to hit the small stone itself. The sheet holds the same chips and build panel as the page, moved
   there, so there is one set of buttons. */
(function () {
  "use strict";

  var A = window.LastLineApp;
  if (A.isPc) return;
  var $ = A.$, setText = A.setText;
  var sheet = $("pad-sheet"), view = $("board-view"), toggle = $("sheet-toggle-button"), detail = $("pad-detail"), chipRow = $("pad-chips");
  var homes = [detail, chipRow].map(function (node) { return { node: node, parent: node.parentNode, next: node.nextElementSibling }; });
  var query = window.matchMedia("(max-width: 640px)");
  var REACH = 26;                                    // screen pixels from a plinth's middle that still count as tapping it

  function place() {
    if (query.matches) {
      if (detail.parentNode !== $("sheet-body")) {
        $("sheet-chips").appendChild(chipRow);
        $("sheet-body").appendChild(detail);
      }
    } else if (detail.parentNode !== homes[0].parent) {
      homes.forEach(function (h) { h.parent.insertBefore(h.node, h.next && h.next.parentNode === h.parent ? h.next : null); });
    }
    sheet.hidden = !query.matches || Boolean(A.replay);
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
    setText($("sheet-title"), pad ? "Plinth " + pad.letter + (pad.high ? " (raised: longer reach)" : "") : "Tap a plinth");
  }

  function setOpen(on) {
    sheet.classList.toggle("expanded", on);
    toggle.setAttribute("aria-expanded", String(on));
    setText(toggle, on ? "\u25bc Close" : "\u25b2 Open");
  }
  // Keep the chosen plinth in sight above the sheet.
  function reveal() {
    var node = $("board").querySelector('[data-cell="' + A.selected + '"]');
    if (!node) return;
    var over = node.getBoundingClientRect().bottom + 12 - sheet.getBoundingClientRect().top;
    if (over > 0) window.scrollBy(0, over);
  }
  A.sheet = {
    open: function () {
      if (!query.matches || A.replay || A.selected === null) return;
      title();
      setOpen(true);
      var chip = chipRow.querySelector('[data-cell="' + A.selected + '"]');
      if (chip) chipRow.scrollLeft = chip.offsetLeft - chipRow.clientWidth / 2;
      reveal();
    },
    close: function () { setOpen(false); }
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
  toggle.addEventListener("click", function () {
    setOpen(!sheet.classList.contains("expanded"));
    title();
  });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && sheet.classList.contains("expanded")) A.sheet.close(); });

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
    sheet.hidden = !query.matches || Boolean(A.replay) || Boolean(A.view.run.over);
    if (sheet.hidden || A.selected === null) A.sheet.close();
    title();
  });
})();
