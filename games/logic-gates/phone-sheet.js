/* Logic Gates on a phone (R4-LGMO-6): the result as a bottom sheet over the lower part of the screen, so the board stays
   in sight. The table is a copy of the one under "Does it match?"; the first wrong row is outlined and scrolled to, and a
   tap on a row does what it does there (sets the switches, or shows that script step). Nothing is worked out here. */
(function () {
  "use strict";
  function $(id) { return document.getElementById(id); }
  function view() { return window.LogicGatesPage ? window.LogicGatesPage.view() : null; }

  function isOpen() { return !$("lg-sheet").hidden; }
  function toFirstWrong() {
    var body = $("lg-sheet-table"), row = body.querySelector("tr.wrong");
    if (row) {
      row.classList.add("lg-first-wrong");
      body.scrollTop = Math.max(0, row.offsetTop - row.offsetHeight * 2);
    } else body.scrollTop = 0;
  }
  function draw(jump) {
    var v = view(), button = $("lg-sheet-btn");
    if (!v) return;
    var t = v.table;
    button.hidden = !t;
    if (!t) { setOpen(false); return; }
    button.textContent = t.ok ? "Result: all right" : "Result: " + (t.total - t.right) + " wrong";
    if (!isOpen()) return;
    var body = $("lg-sheet-table"), from = body.scrollTop;
    var rows = Array.prototype.slice.call(body.querySelectorAll("tr"));
    var focused = rows.indexOf(document.activeElement && document.activeElement.closest("tr"));
    $("lg-sheet-summary").textContent = $("result-summary").textContent;
    body.textContent = "";
    var table = document.querySelector("#table-holder table");
    if (!table) return;
    body.appendChild(table.cloneNode(true));
    if (jump) toFirstWrong();
    else {
      var row = body.querySelector("tr.wrong");
      if (row) row.classList.add("lg-first-wrong");
      body.scrollTop = from;
    }
    if (focused >= 0) {
      var again = body.querySelectorAll("tr")[focused];
      if (again) (again.querySelector("button") || again).focus({ preventScroll: true });
    }
  }
  function setOpen(open) {
    var sheet = $("lg-sheet"), was = !sheet.hidden;
    if (was === open) return;
    sheet.hidden = !open;
    document.body.classList.toggle("lg-sheet-open", open);
    $("lg-sheet-btn").setAttribute("aria-expanded", String(open));
    if (open) {
      $("board-panel").scrollIntoView({ block: "start" });
      draw(true);
    }
  }
  // the row in the sheet stands for the same row of the real table
  function pass(e) {
    var row = e.target.closest("tr");
    if (!row) return;
    var index = Array.prototype.indexOf.call($("lg-sheet-table").querySelectorAll("tr"), row);
    var real = document.querySelectorAll("#table-holder tr")[index];
    if (!real) return;
    var button = real.querySelector("button");
    if (button) button.click();
    else real.click();
  }

  function init() {
    $("lg-sheet-btn").addEventListener("click", function () { setOpen(!isOpen()); });
    $("lg-sheet-close").addEventListener("click", function () { setOpen(false); $("lg-sheet-btn").focus(); });
    $("lg-sheet-table").addEventListener("click", pass);
    $("lg-sheet-table").addEventListener("keydown", function (e) {
      if ((e.key === "Enter" || e.key === " ") && e.target.tagName !== "BUTTON") { e.preventDefault(); pass(e); }
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && isOpen()) { setOpen(false); $("lg-sheet-btn").focus(); }
    });
    document.addEventListener("lg:view", function (e) { draw(e.detail.previous && e.detail.previous.level.id !== e.detail.view.level.id); });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
