/* Chronicle, extra part 34: hand the friends' badges panel the ids of the sets finished here (R4-CLP-9), and warm the
 * engine when that panel is opened. badges.js does the rest; this part makes no network call. */
(function () {
  "use strict";

  var A = window.ChronicleApp;
  var $ = A.$, startEngine = A.startEngine;

  A.hooks.push(function () {
    var sets = A.view && A.view.sets;
    if (!sets) return;
    $("badges-panel").setAttribute("data-finished", sets.filter(function (s) { return s.total > 0 && s.found >= s.total; })
      .map(function (s) { return s.id; }).join(" "));
  });
  $("badges-toggle-button").addEventListener("click", function () { if (!A.engineReady) startEngine(); });
})();
