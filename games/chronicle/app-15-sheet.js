/* Chronicle, extra part 15: the bottom sheet, and the phone timeline: a vertical run through time where tapping an
 * empty place offers the unplaced cards in a tray at the bottom. */
(function () {
  "use strict";

  var A = window.ChronicleApp;
  var $ = A.$, el = A.el, clear = A.clear, kit = A.kit, placeCard = A.placeCard, announce = A.announce;
  var opener = null;

  // build(body) fills the sheet; it may return the element to focus
  function openSheet(title, build) {
    var dlg = $("sheet-dialog");
    if (!dlg.open) opener = document.activeElement;
    $("sheet-title").textContent = title;
    var focus = build(clear($("sheet-body")));
    if (!dlg.open) { if (dlg.showModal) dlg.showModal(); else dlg.setAttribute("open", ""); }
    (focus || $("sheet-close-button")).focus();
  }
  function closeSheet() { var dlg = $("sheet-dialog"); if (dlg.open) dlg.close(); }

  $("sheet-close-button").addEventListener("click", closeSheet);
  $("sheet-dialog").addEventListener("click", function (ev) { if (ev.target === $("sheet-dialog")) closeSheet(); });
  $("sheet-dialog").addEventListener("close", function () {
    if (!opener) return;
    var fk = opener.getAttribute && opener.getAttribute("data-fk");
    var again = fk ? document.querySelector('[data-fk="' + fk + '"]') : opener;
    if (again && document.body.contains(again)) again.focus();
    opener = null;
  });

  function tray(index) {
    var p = A.view.puzzle;
    openSheet("Place " + (index + 1) + " of " + p.size + (index === 0 ? ", the earliest" : (index === p.size - 1 ? ", the latest" : "")), function (body) {
      if (!p.tray.length) { body.appendChild(el("p", "note", "Every card is placed. Tap a placed card to move it.")); return null; }
      var list = el("div", "sheet-list");
      p.tray.forEach(function (id) {
        var b = el("button", "card", p.cards[id].title);
        b.type = "button";
        b.setAttribute("data-sheet-card", id);
        b.addEventListener("click", function () { closeSheet(); placeCard(id, index); });
        list.appendChild(b);
      });
      body.appendChild(list);
      return list.firstChild;
    });
    announce("Choose a card for place " + (index + 1) + ".");
  }

  // before the page's own slot handler: an empty place with no card picked up opens the tray
  $("slots").addEventListener("click", function (ev) {
    var b = ev.target.closest(".slot");
    if (!b || !kit.isPhone() || A.selected || !A.view || A.view.puzzle.status !== "playing") return;
    var index = parseInt(b.getAttribute("data-slot"), 10);
    if (A.view.puzzle.slots[index].card) return;
    ev.stopPropagation();
    tray(index);
  }, true);

  // what the other parts use (see the File map in CLAUDE.md)
  A.openSheet = openSheet; A.closeSheet = closeSheet;
})();
