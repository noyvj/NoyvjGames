/* Undersleep, phone layout: a soft thump when a block you place or move lands on a good hour. Uses the browser's vibration where
   it has one, plus a small nudge of the ring unless motion is reduced. Not on Hard, where the blocks give no hints. Glue only. */
(function () {
  "use strict";

  var A = window.UndersleepApp;
  var $ = A.$;
  var KEY = "undersleep-thump";
  var GOOD = 70;                  // the engine's "bright hour" / "lovely for sleeping"
  var box = $("thump-checkbox");

  box.checked = A.lsGet(KEY) !== "false";
  box.addEventListener("change", function () { A.lsSet(KEY, String(box.checked)); });
  $("display-reset-button").addEventListener("click", function () { box.checked = true; A.lsSet(KEY, "true"); });

  function thump() {
    try { if (navigator.vibrate) navigator.vibrate(18); } catch (e) { /* not allowed here: the nudge still shows */ }
    var ring = $("ring-holder");
    ring.classList.remove("thump");
    void ring.offsetWidth;           // restart the little animation
    ring.classList.add("thump");
  }
  function rowOf(view, i) { return view.blocks.filter(function (b) { return b.i === i; })[0]; }

  A.afterSend.push(function (request, result, previous) {
    if (!box.checked || !A.isPhone() || !previous || !result.ok) return;
    var adding = request.action === "add";
    if (!adding && request.action !== "move" && request.action !== "nudge" && request.action !== "resize") return;
    var i = adding ? Math.max.apply(null, result.blocks.map(function (b) { return b.i; })) : request.i;
    var now = rowOf(result, i), was = adding ? null : rowOf(previous, i);
    if (now && now.fit >= GOOD && !(was && was.fit >= GOOD)) thump();
  });
})();
