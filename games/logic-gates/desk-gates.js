/* Logic Gates, Desktop page only (R4-LGPC-7): A, O, N and X put an AND, OR, NOT or XOR gate where the mouse is. N is also
   "next level": it means NOT while the mouse is over the board, and next level otherwise. Shift+N is always NOT. Also U (undo).
   A gate you have not earned yet is ignored. The keys can be changed in Settings, Controls. */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT !== "pc") return;
  var keys = window.LogicGatesKeys;

  function page() { return window.LogicGatesPage; }
  function view() { return page() ? page().view() : null; }
  function mouse() { return window.LogicGatesBoard.pointer(); }

  function add(type) {
    var v = view();
    if (!v || keys.dialogOpen() || !v.palette.some(function (p) { return p.type === type; })) return false;
    var at = mouse(), spot = at && window.LogicGatesBoard.toBoard(at.x, at.y);     // read before the board is redrawn
    var before = v.board.chips.length;
    page().send({ action: "add", type: type });
    var chips = view().board.chips;
    if (spot && chips.length > before) window.LogicGatesSelect.placeAt(chips[chips.length - 1].id, spot.x - 50, spot.y - 12);
  }

  keys.add("gate-and", "Add an AND gate", ["a"], function () { return add("and"); });
  keys.add("gate-or", "Add an OR gate", ["o"], function () { return add("or"); });
  keys.add("gate-not", "Add a NOT gate (mouse over the board)", ["n"], function () { return mouse() ? add("not") : false; });
  keys.add("gate-not-always", "Add a NOT gate", ["shift+n"], function () { return add("not"); });
  keys.add("gate-xor", "Add an XOR gate", ["x"], function () { return add("xor"); });
  keys.add("undo", "Undo", ["u"], function () {
    var v = view();
    if (!v) return false;
    if (v.can_undo) page().send({ action: "undo" });
  });
  keys.add("next-level", "Next level", ["n"], function () {
    if (!view()) return false;
    if (page().nextLevel()) page().send({ action: "next" });
  });
})();
