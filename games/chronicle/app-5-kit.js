/* Chronicle, extra part 5: small shared helpers for the Desktop layout (a wide window with a mouse) and the phone
 * layout (narrow or touch): media checks, a file download, saved page choices. Browser glue only. */
(function () {
  "use strict";

  var A = window.ChronicleApp;
  var lsGet = A.lsGet, lsSet = A.lsSet, jsonParse = A.jsonParse;

  var PC_QUERY = "(min-width: 900px) and (pointer: fine)";
  var PHONE_QUERY = "(max-width: 640px), (pointer: coarse)";
  function matches(q) { return !!(window.matchMedia && window.matchMedia(q).matches); }
  function isPC() { return matches(PC_QUERY); }
  function isPhone() { return matches(PHONE_QUERY); }

  function mark() {
    document.documentElement.setAttribute("data-layout", isPC() ? "pc" : (isPhone() ? "phone" : "plain"));
  }
  mark();
  window.addEventListener("resize", function () { mark(); A.afterRender(); });

  // page-only choices (lane order, card positions); never part of the save
  function remember(key, value) { lsSet("chronicle-" + key, JSON.stringify(value)); }
  function recall(key, fallback) {
    var v = jsonParse(lsGet("chronicle-" + key) || "null");
    return v === null || v === undefined ? fallback : v;
  }

  function download(name, text, type) {
    var a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([text], { type: type || "text/plain" }));
    a.download = name;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000);
  }

  // what the other parts use (see the File map in CLAUDE.md)
  A.kit = { isPC: isPC, isPhone: isPhone, remember: remember, recall: recall, download: download };
})();
