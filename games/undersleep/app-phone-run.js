/* Undersleep, phone layout: Run the day is the wide button at the bottom and takes two presses, the second on a tick, so a stray
   thumb does not end the day. Any other action puts it back. Nothing times out. Glue only. */
(function () {
  "use strict";

  var A = window.UndersleepApp;
  var $ = A.$;
  var run = $("run-button"), cancel = $("run-cancel"), clear = $("clear-button");
  var plain = run.textContent;
  var armedAt = 0;

  function disarm() {
    if (!armedAt) return;
    armedAt = 0;
    run.textContent = plain;
    run.classList.remove("armed");
    cancel.hidden = true;
    clear.hidden = false;
  }
  function arm() {
    armedAt = Date.now();
    run.textContent = "\u2713 Yes, run the day";
    run.classList.add("armed");
    cancel.hidden = false;
    clear.hidden = true;
    A.announce("Press again to run the day, or Not yet.");
  }
  // On the document in the capture phase, so the first press never reaches the button's own handler (the "r" key presses it too).
  document.addEventListener("click", function (event) {
    if (!A.isPhone() || !event.target.closest || event.target.closest("#run-button") !== run) return;
    if (run.getAttribute("aria-disabled") === "true") return;
    if (armedAt && Date.now() - armedAt > 350) return disarm();      // the tick: let it through (a double tap is not a yes)
    event.stopImmediatePropagation();
    event.preventDefault();
    if (!armedAt) arm();
  }, true);
  cancel.addEventListener("click", function () { disarm(); run.focus(); });
  document.addEventListener("keydown", function (event) { if (event.key === "Escape") disarm(); });
  A.afterSend.push(function (request) { if (request.action !== "open") disarm(); });
  A.renderers.push(function () { if (!A.isPhone()) disarm(); });
})();
