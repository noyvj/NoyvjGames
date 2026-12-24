/* Chronicle, extra part 20: a double-tap on a card's text shows it very large; another double-tap goes back.
 * Keyboard: Z on a focused card, then Z or Escape. */
(function () {
  "use strict";

  var A = window.ChronicleApp;
  var $ = A.$, kit = A.kit, announce = A.announce, render = A.render;
  var ZOOMABLE = ".card[data-card], .slot.filled, .slot.right, .slot.wrong, .web-card, .myth-card .myth-text, .passage, .lane-card, .claim > p";
  var TWICE_MS = 400;
  var lastKey = null, lastTime = 0, opener = null, closedAt = -TWICE_MS;

  // the words of a card, without its number and state labels
  function words(node) {
    var part = node.querySelector(".slot-card, .web-title, .lane-title, .passage-text");
    var date = node.querySelector(".lane-date");
    return (date ? date.textContent + ". " : "") + (part || node).textContent;
  }

  function zoom(text, key) {
    var dlg = $("zoom-dialog");
    opener = key;
    $("zoom-text").textContent = text;
    if (dlg.showModal) dlg.showModal(); else dlg.setAttribute("open", "");
    $("zoom-close-button").focus();
    announce(text);
  }

  function close() {
    var dlg = $("zoom-dialog");
    if (!dlg.open) return;
    closedAt = performance.now();
    dlg.close();
    var again = opener && document.querySelector('[data-fk="' + opener + '"]');
    if (again) again.focus();
  }

  // the two taps still do what a tap does (the second undoes the first), then the text is shown large
  document.addEventListener("click", function (ev) {
    if (!kit.isPhone() || $("zoom-dialog").open) return;
    var node = ev.target.closest ? ev.target.closest(ZOOMABLE) : null;
    if (!node) { lastKey = null; return; }          // a tap somewhere else breaks the pair
    if (performance.now() - closedAt < TWICE_MS) return;
    var text = words(node);
    var key = node.getAttribute("data-fk") || text;
    var now = performance.now();
    if (key === lastKey && now - lastTime < TWICE_MS) {
      lastKey = null;
      setTimeout(function () {
        if (A.selected || A.webPick) { A.selected = null; A.webPick = null; render(); }
        zoom(text, node.getAttribute("data-fk"));
      }, 0);
      return;
    }
    lastKey = key;
    lastTime = now;
  }, true);

  var backTime = -TWICE_MS;
  $("zoom-dialog").addEventListener("click", function (ev) {
    if (ev.target === $("zoom-close-button")) return;
    var now = performance.now();
    if (now - backTime < TWICE_MS) { backTime = -TWICE_MS; close(); } else backTime = now;
  });
  $("zoom-close-button").addEventListener("click", close);
  document.addEventListener("keydown", function (ev) {
    if (ev.ctrlKey || ev.metaKey || ev.altKey || (ev.key !== "z" && ev.key !== "Z")) return;
    if ($("zoom-dialog").open) { ev.preventDefault(); close(); return; }
    var node = ev.target.closest ? ev.target.closest(ZOOMABLE + ", .myth-card") : null;
    if (!node) return;
    ev.preventDefault();
    zoom(words(node.querySelector(".myth-text") || node), node.getAttribute("data-fk"));
  });
})();
