/* Logic Gates, Desktop page only (R4-LGPC-8): the timing diagram window for sequence levels. Every switch, chip output and lamp
   gets a trace of its 0 and 1 over the level's scripted steps, like a logic analyser. The engine runs the script from power-on;
   a step number shows that step on the board. High is a line along the top with a 1, low a line along the bottom with a 0. */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT !== "pc") return;
  var asked = false;

  function $(id) { return document.getElementById(id); }
  function page() { return window.LogicGatesPage; }
  function cell(tag, text, className) {
    var node = document.createElement(tag);
    if (text) node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  function trace(row, step) {
    var tr = cell("tr", null, "lg-trace lg-trace-" + row.kind);
    var head = cell("th", row.name);
    head.scope = "row";
    tr.appendChild(head);
    row.bits.forEach(function (bit, i) {
      var classes = (bit ? "hi" : "lo") + (i && row.bits[i - 1] !== bit ? " edge" : "") + (i === step ? " now" : "");
      tr.appendChild(cell("td", String(bit), classes));
    });
    return tr;
  }

  function draw(v) {
    var holder = $("timing-table");
    holder.textContent = "";
    var t = v.timing;
    if (!t) {
      $("timing-note").textContent = v.level.kind === "seq" ? "Working out the steps..." : "This level has no steps: its lamps only depend on the switches as they are now. Open a Memory level to see signals change over time.";
      return;
    }
    $("timing-note").textContent = "The script from power-on, " + t.steps + " steps. Press a step number to show it on the board.";
    var table = cell("table", null, "lg-timing");
    var caption = cell("caption", "Each signal's value at every step", "sr-only");
    table.appendChild(caption);
    var head = cell("tr");
    head.appendChild(cell("th", "Step"));
    for (var i = 0; i < t.steps; i++) {
      var th = cell("th", null, i === v.probe.step ? "now" : "");
      var b = cell("button", String(i + 1));
      b.type = "button";
      b.id = "timing-step-" + i;
      b.setAttribute("aria-label", "Show step " + (i + 1) + " on the board");
      if (i === v.probe.step) b.setAttribute("aria-current", "step");
      b.addEventListener("click", function (step) { return function () { page().send({ action: "script", step: step }); $("timing-step-" + step).focus(); }; }(i));
      th.appendChild(b);
      head.appendChild(th);
    }
    table.appendChild(head);
    var switches = t.rows.filter(function (r) { return r.kind === "switch"; }), lamps = t.rows.filter(function (r) { return r.kind === "lamp"; });
    switches.concat(t.wires, lamps).forEach(function (row) { table.appendChild(trace(row, v.probe.step)); });
    holder.appendChild(table);
  }

  function isOpen() { return !$("timing-panel").hidden; }
  // The engine only works the diagram out while the window is open.
  function sync() {
    var on = isOpen();
    $("timing-toggle-button").setAttribute("aria-expanded", String(on));
    if (on === asked || !page().view()) return;
    asked = on;
    page().send({ action: "timing", on: on });
  }

  $("timing-toggle-button").hidden = false;
  $("timing-toggle-button").addEventListener("click", function () {
    $("timing-panel").hidden = isOpen();
    sync();
  });
  new MutationObserver(sync).observe($("timing-panel"), { attributes: true, attributeFilter: ["hidden"] });
  document.addEventListener("lg:view", function (e) { if (isOpen()) draw(e.detail.view); });
  window.LogicGatesKeys.add("timing", "Timing diagram", ["t"], function () {
    if (page().view().level.kind !== "seq" && !isOpen()) return false;
    $("timing-panel").hidden = isOpen();
    sync();
  });
})();
