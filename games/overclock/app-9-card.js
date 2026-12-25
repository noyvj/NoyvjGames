/* Overclock, part 9: the hover card (Desktop). Pointing at, or tabbing to, a module on the ring or an enemy intent shows what it would do now. The answer is
   the engine's (look.py, through A.peek); this file only draws it. Escape hides the card. Glue only. */
(function () {
  "use strict";

  var A = window.OverclockApp;
  var $ = A.$, el = A.el;
  var PC = window.NOYVJ_LAYOUT === "pc";
  var anchorKey = null;              // the data-key of what the card is about, so a redraw can show it again

  // Fill a box with an answer {title, lines, note}. Also used by the phone sheet and the previews.
  A.fillCard = function (box, data) {
    box.textContent = "";
    box.appendChild(el("strong", "card-title", data.title));
    var list = el("ul", "card-lines");
    data.lines.forEach(function (line) { list.appendChild(el("li", null, line)); });
    box.appendChild(list);
    if (data.note) box.appendChild(el("p", "note", data.note));
  };

  A.hideCard = function () {
    anchorKey = null;
    $("hover-card").hidden = true;
  };

  A.showCard = function (anchor, data) {
    var box = $("hover-card");
    if (!anchor || !data) { A.hideCard(); return; }
    anchorKey = anchor.getAttribute("data-key");
    A.fillCard(box, data);
    box.hidden = false;
    var at = anchor.getBoundingClientRect();
    var w = box.offsetWidth, h = box.offsetHeight;
    var left = at.right + 8 + w <= window.innerWidth ? at.right + 8 : at.left - w - 8;
    var top = Math.min(at.top, window.innerHeight - h - 8);
    box.style.left = Math.max(8, left) + "px";
    box.style.top = Math.max(8, top) + "px";
  };

  // What the card says about an element, or null when it is not one of ours.
  A.cardFor = function (node) {
    var k = node.getAttribute("data-intent");
    if (k !== null) return A.peek({ about: "intent", k: Number(k), overclock: A.ui.overclock });
    var i = node.getAttribute("data-slot");
    if (i !== null) return A.peek({ about: "slot", i: Number(i) });
    return null;
  };

  function target(node) { return node && node.closest ? node.closest("[data-intent], #ring [data-slot]") : null; }

  function open(node) {
    var t = A.dragging ? null : target(node);
    if (t) A.showCard(t, A.cardFor(t));
  }

  if (PC) {
    document.addEventListener("pointerover", function (e) { if (e.pointerType === "mouse") open(e.target); });
    document.addEventListener("pointerout", function (e) {
      var from = target(e.target);
      if (from && from !== target(e.relatedTarget)) A.hideCard();
    });
    document.addEventListener("focusin", function (e) { if (e.target.matches(":focus-visible")) open(e.target); });
    document.addEventListener("focusout", function (e) { if (target(e.target)) A.hideCard(); });
    document.addEventListener("click", function (e) { if (target(e.target)) open(document.activeElement); });
    // Escape puts the card away first; the Desktop menu does not also open for that press.
    document.addEventListener("keydown", function (e) {
      if (e.key !== "Escape" || $("hover-card").hidden) return;
      A.hideCard();
      e.__pcMenuOpened = true;
      e.preventDefault();
    }, true);
    // A redraw (a swap, a turn) keeps an open card true: it is asked again, or put away if its subject has gone.
    A.renderers.push(function () {
      if (anchorKey === null) return;
      var again = document.querySelector('[data-key="' + anchorKey + '"]');
      if (again && again.getClientRects().length) A.showCard(again, A.cardFor(again));
      else A.hideCard();
    });
  }
})();
