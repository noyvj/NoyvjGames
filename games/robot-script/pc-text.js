/* Robot Script, R4-RSPC-5 (Desktop page): the same list as numbered lines you can type in. The engine reads the text (load_text) and says
   which line it cannot; nothing changes until the whole text can be read. Ctrl+Enter (Cmd+Enter) applies it and runs; leaving the box
   applies it too. Glue only; it talks to the page through events. */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT !== "pc") return;
  var KEY = "robot-script:text-view";
  var $ = function (id) { return document.getElementById(id); };
  var button = $("text-view-button"), box = $("text-view"), area = $("text-program"), gutter = $("text-gutter");
  if (!button || !area) return;
  var on = false, dirty = false, room = null, latest = "";
  try { on = localStorage.getItem(KEY) === "1"; } catch (e) { /* the list it is */ }

  function send(request, edit) {
    var detail = { request: request, edit: edit };
    document.dispatchEvent(new CustomEvent("robotScriptSend", { detail: detail }));
    return detail.result;
  }
  function numbers() {
    var n = area.value.split("\n").length, out = [];
    for (var i = 1; i <= n; i++) out.push(i);
    gutter.textContent = out.join("\n");
    gutter.scrollTop = area.scrollTop;
  }
  function message(text) { $("text-message").textContent = text; }
  function show() {
    button.setAttribute("aria-pressed", String(on));
    button.textContent = on ? "List view" : "Text view";
    box.hidden = !on;
    $("program").hidden = on;
    $("palette").hidden = on;
  }
  function refill() {
    if (dirty) return;
    if (area.value !== latest) area.value = latest;
    numbers();
  }
  // True when the list now says what the box says.
  function apply() {
    if (!dirty) return true;
    var result = send({ action: "load_text", text: area.value }, true);
    if (!result) return false;
    if (!result.ok) {
      message(result.message);
      area.setAttribute("aria-invalid", "true");
      return false;
    }
    dirty = false;
    area.removeAttribute("aria-invalid");
    message("Applied: " + result.program.size + (result.program.size === 1 ? " step." : " steps."));
    latest = result.program.text;
    refill();
    return true;
  }

  area.addEventListener("input", function () { dirty = true; message(""); numbers(); });
  area.addEventListener("scroll", function () { gutter.scrollTop = area.scrollTop; });
  area.addEventListener("change", apply);
  area.addEventListener("keydown", function (e) {
    if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
      e.preventDefault();
      dirty = true;                       // run exactly what is in the box, from the start
      if (apply()) $("run-button").click();
    } else if (e.key === "F10") {
      apply();                            // then the debugger takes this step
    } else if (e.key === "Escape") {
      e.__pcMenuOpened = true;
      area.blur();
    }
  });
  $("text-apply-button").addEventListener("click", function () { apply(); });
  button.addEventListener("click", function () {
    if (on && !apply()) return;           // stay until the text can be read
    on = !on;
    try { localStorage.setItem(KEY, on ? "1" : "0"); } catch (e) { /* this visit only */ }
    show();
    refill();
    if (on) area.focus();
  });
  document.addEventListener("robotScriptRendered", function (e) {
    var view = e.detail;
    if (view.room.id !== room) { room = view.room.id; dirty = false; message(""); area.removeAttribute("aria-invalid"); }
    latest = view.program.text;
    refill();
  });
  button.hidden = false;
  show();
})();
