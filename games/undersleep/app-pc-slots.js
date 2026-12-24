/* Undersleep, Desktop layout only: three kept games in this browser, shown as a character menu. Glue only. */
(function () {
  "use strict";

  if (window.NOYVJ_LAYOUT !== "pc") return;
  var A = window.UndersleepApp;
  var $ = A.$, el = A.el;
  var panel = $("slots-panel");
  var NUMBERS = [1, 2, 3];
  function key(n) { return "undersleep:slot-" + n; }
  function read(n) {
    try { return JSON.parse(A.lsGet(key(n)) || "null"); } catch (e) { return null; }
  }

  A.wirePanelToggle("slots-toggle-button", "slots-panel");
  new MutationObserver(function () { if (!panel.hidden && A.engine) draw(); }).observe(panel, { attributes: true, attributeFilter: ["hidden"] });

  function store(n) {
    function go() {
      A.lsSet(key(n), A.stateText());
      A.showToast("Kept in slot " + n + ".");
      A.announce("Kept in slot " + n + ".");
      draw();
    }
    if (read(n)) A.askThen("undersleep-slot-save", "Slot " + n + " already holds a game. Write over it?", "Write over it", go);
    else go();
  }
  function load(n) {
    A.askThen("undersleep-slot-load", "Load slot " + n + "? It replaces the game in play (a copy of that one is put aside in this browser).",
      "Load it", function () {
        A.loadStateText(A.lsGet(key(n)));
        A.showToast("Slot " + n + " loaded.");
        panel.hidden = true;
        $("slots-toggle-button").setAttribute("aria-expanded", "false");
      });
  }
  function erase(n) {
    A.askThen("undersleep-slot-erase", "Empty slot " + n + "? The game kept there is erased for good.", "Empty it", function () {
      try { localStorage.removeItem(key(n)); } catch (e) { /* nothing kept */ }
      draw();
    });
  }

  function draw() {
    var result = A.send({ action: "slot_cards", states: NUMBERS.map(read) });
    if (!result || !result.slot_cards) return;
    var box = $("slot-cards");
    var active = document.activeElement;
    var focused = active && box.contains(active) ? active.getAttribute("data-key") : null;
    box.textContent = "";
    result.slot_cards.forEach(function (card, index) {
      var n = index + 1;
      var node = el("div", "slot-card" + (card ? " owned" : ""));
      node.appendChild(el("strong", null, "Slot " + n));
      if (card) {
        node.appendChild(el("span", "note", card.mode + ", " + card.days + (card.days === 1 ? " day lived" : " days lived")));
        var cast = el("div", "slot-cast");
        card.cast.forEach(function (c) {
          var who = el("div", "slot-who");
          var face = el("span", "slot-face");
          face.innerHTML = c.portrait;
          who.appendChild(face);
          who.appendChild(el("span", "strong", c.name));
          who.appendChild(el("span", "note", "Day " + (c.days + 1) + ", rhythm " + c.rhythm));
          cast.appendChild(who);
        });
        node.appendChild(cast);
      } else {
        node.appendChild(el("span", "note", "Empty"));
      }
      var row = el("div", "nav-row");
      row.appendChild(A.button("", "Keep this game here", "ss-" + n, function () { store(n); }));
      if (card) {
        row.appendChild(A.button("primary", "Load", "sl-" + n, function () { load(n); }));
        row.appendChild(A.button("", "Empty", "sx-" + n, function () { erase(n); }));
      }
      node.appendChild(row);
      box.appendChild(node);
    });
    if (focused) {
      var again = box.querySelector('[data-key="' + focused + '"]');
      if (again) again.focus();
    }
  }
})();
