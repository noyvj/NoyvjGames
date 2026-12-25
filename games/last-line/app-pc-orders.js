/* Last Line, Desktop: build orders. Keep the towers standing now as an opening and play it again on any garden with Shift+1, 2 or 3. */
(function () {
  "use strict";

  var A = window.LastLineApp;
  if (!A.isPc) return;
  var $ = A.$, el = A.el;
  var SLOTS = ["1", "2", "3"];

  function play(slot) {
    if (A.replay || !A.view.orders[slot]) return;
    A.send({ action: "play_order", slot: slot });
  }
  function keep(slot) {
    var go = function () { A.send({ action: "save_order", slot: slot }); };
    if (A.view.orders[slot]) A.askThen("last-line-order", "Replace build order " + slot + " with the towers standing now?", "Replace it", go, true);
    else go();
  }

  A.renderers.push(function () {
    var list = $("orders-list");
    var v = A.view;
    list.textContent = "";
    SLOTS.forEach(function (slot) {
      var li = el("li", "order-row");
      li.appendChild(el("span", "order-name", slot + ": " + (v.orders[slot] || "empty")));
      var p = A.button(null, "Play", function () { play(slot); });
      p.disabled = !v.orders[slot] || Boolean(v.run.over) || Boolean(A.replay);
      p.setAttribute("aria-label", "Play build order " + slot);
      p.setAttribute("data-testid", "last-line-order-play-" + slot);
      var k = A.button(null, "Keep", function () { keep(slot); });
      k.disabled = !v.run.built || Boolean(v.run.over) || Boolean(A.replay);
      k.setAttribute("aria-label", "Keep the standing towers as build order " + slot);
      k.setAttribute("data-testid", "last-line-order-keep-" + slot);
      li.appendChild(p);
      li.appendChild(k);
      list.appendChild(li);
    });
  });

  document.addEventListener("keydown", function (e) {
    var m = /^Digit([123])$/.exec(e.code || "");
    if (!m || !e.shiftKey || e.repeat || e.defaultPrevented || A.keysBusy(e) || A.replay) return;
    e.preventDefault();
    if (A.view.orders[m[1]]) play(m[1]);
    else A.showToast("Build order " + m[1] + " is empty. Build some towers and press Keep.");
  });
})();
