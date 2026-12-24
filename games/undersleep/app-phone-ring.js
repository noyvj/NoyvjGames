/* Undersleep, phone layout: big grips on the ring's blocks, and a sheet of blocks that opens when you tap an empty part of the ring.
   Glue only. The Desktop page never uses this. */
(function () {
  "use strict";

  var A = window.UndersleepApp;
  var $ = A.$, el = A.el, setText = A.setText;
  var narrow = window.matchMedia("(max-width: 640px)");

  A.isPhone = function () { return window.NOYVJ_LAYOUT !== "pc" && narrow.matches; };
  function mark() {
    document.documentElement.setAttribute("data-phone", A.isPhone() ? "true" : "false");
    if (A.view) A.render();
  }
  mark();
  if (narrow.addEventListener) narrow.addEventListener("change", mark);
  else if (narrow.addListener) narrow.addListener(mark);

  function pad(n) { return (n < 10 ? "0" : "") + n; }
  A.hhmm = function (m) { return pad(Math.floor(m / 60)) + ":" + pad(m % 60); };

  // ---- the block picker sheet ------------------------------------------------------------------------------------------------
  var sheet = $("picker-sheet");
  var at = null;               // the time that was tapped, or null for the first free gap
  var opener = null;

  function close() {
    if (sheet.hidden) return;
    sheet.hidden = true;
    if (opener && opener.focus) opener.focus({ preventScroll: true });
  }
  A.openPicker = function (minutes, from) {
    if (!A.view || A.view.pending) return;
    at = minutes;
    opener = from || $("picker-button");
    var box = $("picker-kinds");
    box.textContent = "";
    A.view.palette.forEach(function (p) {
      var b = A.button("", "", "pk-" + p.kind, function () {
        var request = { action: "add", kind: p.kind };
        if (at !== null) request.start = at;
        close();
        A.send(request);
      });
      b.appendChild(el("span", "ico", p.icon));
      b.appendChild(el("span", null, p.label));
      b.setAttribute("data-kind", p.kind);
      box.appendChild(b);
    });
    setText($("picker-title"), at === null ? "Add a block" : "Add a block at " + A.hhmm(at));
    sheet.hidden = false;
    sheet.classList.toggle("no-scroll", sheet.scrollHeight <= sheet.clientHeight);
    box.querySelector("button").focus({ preventScroll: true });
  };
  A.closePicker = close;
  $("picker-button").addEventListener("click", function () { A.openPicker(null); });
  $("picker-close").addEventListener("click", close);
  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && !sheet.hidden) close(); });

  // ---- a swipe down closes it. A swipe only opens or closes the sheet; nothing is placed by it. ----------------------------------
  var SWIPE = 50;
  var from = null;
  sheet.addEventListener("pointerdown", function (event) {
    // the header always; the rest only when the sheet is not scrolling, so a scroll is never mistaken for a swipe
    var inHead = event.target.closest(".sheet-head") && !event.target.closest("button");
    from = inHead || sheet.scrollHeight <= sheet.clientHeight ? { x: event.clientX, y: event.clientY } : null;
    sheet.classList.toggle("no-scroll", sheet.scrollHeight <= sheet.clientHeight);
  });
  sheet.addEventListener("pointerup", function (event) {
    if (!from) return;
    var down = event.clientY - from.y;
    if (down > SWIPE && down > Math.abs(event.clientX - from.x)) close();
    from = null;
  });
  sheet.addEventListener("pointercancel", function () { from = null; });

  // ---- a tap on an empty arc ------------------------------------------------------------------------------------------------
  var holder = $("ring-holder");
  var press = null;
  holder.addEventListener("pointerdown", function (event) {
    press = null;
    if (!A.isPhone() || !A.view || event.target.closest(".us-block, .us-now")) return;
    press = { x: event.clientX, y: event.clientY, where: A.ringAt(event) };
  });
  holder.addEventListener("pointerup", function (event) {
    if (!press) return;
    var start = press;
    press = null;
    var across = event.clientX - start.x, down = event.clientY - start.y;
    var tapped = Math.abs(across) < 10 && Math.abs(down) < 10;
    if (tapped && start.where.radius > 104 && start.where.radius < 156) A.openPicker(start.where.minutes);
    else if (down < -SWIPE && Math.abs(down) > Math.abs(across)) A.openPicker(null);       // swipe up from the ring
  });
  holder.addEventListener("pointercancel", function () { press = null; });
  // The tap that opened the sheet also fires a click where the finger was; keep it from pressing something in the sheet.
  holder.addEventListener("touchend", function (event) { if (!sheet.hidden) event.preventDefault(); }, { passive: false });
})();
