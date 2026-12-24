/* Chronicle, extra part 22: the Bookmarks tab. Long-press any card on a phone (or press B on a focused card) to save it;
 * the list names the set each one came from, a revision list built while playing. */
(function () {
  "use strict";

  var A = window.ChronicleApp;
  var $ = A.$, el = A.el, clear = A.clear, act = A.act, kit = A.kit, announce = A.announce, showToast = A.showToast,
      onLongPress = A.onLongPress;
  var CARDS = ".card[data-card], .slot, .web-card, .myth-card, .lane-card, .tile.found, .passage";

  function pins() { return (A.view && A.view.pins) || []; }

  // the engine id a card on the page stands for
  function cardId(node) {
    if (!A.view) return null;
    var fk = node.getAttribute("data-fk") || "";
    if (node.hasAttribute("data-card")) return node.getAttribute("data-card");
    if (node.hasAttribute("data-wcard")) return node.getAttribute("data-wcard");
    if (node.hasAttribute("data-claim")) return node.getAttribute("data-claim");
    if (node.hasAttribute("data-event")) return node.getAttribute("data-event");
    if (node.hasAttribute("data-slot")) return A.view.puzzle.slots[parseInt(node.getAttribute("data-slot"), 10)].card;
    if (fk.indexOf("tile-") === 0) return fk.slice(5);
    if (node.classList.contains("passage") && A.view.account && A.view.account.passages) {
      var i = Array.prototype.indexOf.call(node.parentNode.children, node);
      var p = A.view.account.passages[i];
      return p ? A.view.account.account + "/" + p.id : null;
    }
    return null;
  }

  function toggle(id, setId) {
    if (!id) return;
    var req = { action: "pin", id: id };
    if (setId) req.set = setId;
    var had = pins().some(function (p) { return p.id === id && p.set === (setId || A.view.set.id); });
    var res = act(req);
    if (!res) return;
    var said = res.ok ? (had ? "Bookmark removed." : "Bookmarked.") : res.error;
    showToast(said);
    announce(said);
  }

  function draw() {
    // a long press must reach the card, so the phone layout does not use the browser's drag
    if (kit.isPhone()) Array.prototype.forEach.call(document.querySelectorAll("#slots .slot, #tray .card"), function (n) { n.draggable = false; });
    Array.prototype.forEach.call(document.querySelectorAll(CARDS), function (n) {
      var id = cardId(n);
      n.classList.toggle("bookmarked", pins().some(function (p) { return p.id === id && p.set === A.view.set.id; }));
    });
    $("pins-toggle-button").textContent = "Bookmarks (" + pins().length + ")";
    if ($("pins-panel").hidden) return;
    var list = clear($("pins-list"));
    if (!pins().length) list.appendChild(el("li", "note", "No bookmarks yet. Long-press a card, or press B on it."));
    pins().forEach(function (p) {
      var li = el("li");
      li.appendChild(el("strong", null, p.title));
      li.appendChild(el("span", "source-meta", [p.kind, p.date_label, "from " + p.set_title].filter(Boolean).join(" \u00b7 ")));
      var del = el("button", "small-btn", "Remove");
      del.type = "button";
      del.setAttribute("data-fk", "pin-" + p.set + "-" + p.id);
      del.setAttribute("aria-label", "Remove bookmark: " + p.title.slice(0, 60));
      del.addEventListener("click", function () { toggle(p.id, p.set); });
      li.appendChild(del);
      list.appendChild(li);
    });
  }

  $("pins-toggle-button").addEventListener("click", function () {
    var panel = $("pins-panel");
    panel.hidden = !panel.hidden;
    $("pins-toggle-button").setAttribute("aria-expanded", String(!panel.hidden));
    if (!panel.hidden && !A.engineReady) A.startEngine();
    draw();
  });
  onLongPress(CARDS, function (node) { toggle(cardId(node)); });
  document.addEventListener("keydown", function (ev) {
    if (ev.ctrlKey || ev.metaKey || ev.altKey || (ev.key !== "b" && ev.key !== "B")) return;
    var node = ev.target.closest ? ev.target.closest(CARDS) : null;
    if (!node) return;
    ev.preventDefault();
    toggle(cardId(node));
  });
  A.hooks.push(function () { if (A.view) draw(); });
})();
