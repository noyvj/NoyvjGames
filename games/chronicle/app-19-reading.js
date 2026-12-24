/* Chronicle, extra part 19: reading mode: larger text and a plain background for claims, sources and passages. A choice
 * of this device, like the other display settings, so it never goes into the save. */
(function () {
  "use strict";

  var A = window.ChronicleApp;
  var $ = A.$, kit = A.kit, announce = A.announce;

  function on() { return !!kit.recall("reading-mode", false); }

  function apply() {
    var reading = on();
    document.documentElement.setAttribute("data-reading", String(reading));
    $("reading-checkbox").checked = reading;
    $("reading-toggle-button").setAttribute("aria-pressed", String(reading));
  }

  function set(value) {
    kit.remember("reading-mode", !!value);
    apply();
    announce(value ? "Reading mode on." : "Reading mode off.");
  }

  $("reading-checkbox").addEventListener("change", function (ev) { set(ev.target.checked); });
  $("reading-toggle-button").addEventListener("click", function () { set(!on()); });
  apply();
})();
