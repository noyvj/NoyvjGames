/* Robot Script, R4-RSPC-9 (Desktop page): two versions of a list, side by side on the same room, with a diff of the steps they take.
   The engine runs both (compare) without recording anything; this draws each path on a copy of the room and lines the two step lists up.
   Glue only; it talks to the page through events. */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT !== "pc") return;
  var TILE = 48, NS = "http://www.w3.org/2000/svg", ROWS = 200;
  var $ = function (id) { return document.getElementById(id); };
  var panel = $("compare-panel"), button = $("compare-toggle-button");
  if (!panel || !button) return;
  var view = null, room = null;
  button.hidden = false;

  function el(tag, text, cls) {
    var n = document.createElement(tag);
    if (text !== undefined) n.textContent = text;
    if (cls) n.className = cls;
    return n;
  }
  function current(id) { if (view) $(id).value = view.program.text; }

  // A copy of the room with the path drawn and the robot where it ended up.
  function picture(holder, steps, tag) {
    holder.textContent = "";
    var source = document.querySelector("#room-holder svg");
    if (!source || !steps) return;
    var svg = source.cloneNode(true);
    svg.setAttribute("aria-label", "Path of version " + tag);
    Array.prototype.forEach.call(svg.querySelectorAll(".rs-visited"), function (n) { n.remove(); });
    var robot = svg.querySelector(".rs-robot");
    var start = view.room.start;
    var last = steps.length ? steps[steps.length - 1] : { x: start[0] + 1, y: start[1] + 1, facing: ["north", "east", "south", "west"][start[2]] };
    if (robot) robot.style.transform = "translate(" + ((last.x - 1) * TILE + TILE / 2) + "px," + ((last.y - 1) * TILE + TILE / 2) + "px) rotate(" + ["north", "east", "south", "west"].indexOf(last.facing) * 90 + "deg)";
    var points = [[start[0], start[1]]];
    steps.forEach(function (s) { points.push(s.to); });
    var line = document.createElementNS(NS, "polyline");
    line.setAttribute("class", "rs-path");
    line.setAttribute("points", points.map(function (p) { return (p[0] * TILE + TILE / 2) + "," + (p[1] * TILE + TILE / 2); }).join(" "));
    svg.appendChild(line);
    Array.prototype.forEach.call(svg.querySelectorAll("[id]"), function (n) { n.removeAttribute("id"); });
    holder.appendChild(svg);
  }

  function words(s) { return s.name + " → column " + s.x + ", row " + s.y + ", facing " + s.facing; }
  function same(a, b) { return a.name === b.name && a.x === b.x && a.y === b.y && a.facing === b.facing; }

  // Line the two step lists up by their longest common run of identical steps.
  function align(a, b) {
    var n = a.length, m = b.length, table = [];
    for (var i = 0; i <= n; i++) table.push(new Array(m + 1).fill(0));
    for (i = n - 1; i >= 0; i--) {
      for (var j = m - 1; j >= 0; j--) table[i][j] = same(a[i], b[j]) ? table[i + 1][j + 1] + 1 : Math.max(table[i + 1][j], table[i][j + 1]);
    }
    var rows = [], x = 0, y = 0;
    var left = [], right = [];
    function flush() {                     // unmatched steps of the two sides sit beside each other
      for (var k = 0; k < Math.max(left.length, right.length); k++) rows.push({ a: left[k] || null, b: right[k] || null, same: false });
      left = []; right = [];
    }
    while (x < n || y < m) {
      if (x < n && y < m && same(a[x], b[y])) { flush(); rows.push({ a: a[x], b: b[y], same: true }); x++; y++; }
      else if (y >= m || (x < n && table[x + 1][y] >= table[x][y + 1])) left.push(a[x++]);
      else right.push(b[y++]);
    }
    flush();
    return rows;
  }

  function diff(a, b) {
    var holder = $("compare-diff");
    holder.textContent = "";
    var rows = align(a.slice(0, ROWS), b.slice(0, ROWS));
    var table = el("table");
    table.appendChild(el("caption", "Steps, lined up"));
    var head = el("tr");
    ["#", "Version A", "Version B", "Compared"].forEach(function (t) { var th = el("th", t); th.scope = "col"; head.appendChild(th); });
    table.appendChild(head);
    rows.forEach(function (r, i) {
      var tr = el("tr", undefined, r.same ? "" : "differs");
      tr.appendChild(el("td", String(i + 1)));
      tr.appendChild(el("td", r.a ? words(r.a) : "—"));
      tr.appendChild(el("td", r.b ? words(r.b) : "—"));
      tr.appendChild(el("td", r.same ? "= same" : r.a && r.b ? "≠ differs" : r.a ? "only A" : "only B"));
      table.appendChild(tr);
    });
    holder.appendChild(table);
    return rows.filter(function (r) { return !r.same; }).length;
  }

  function side(result, tag, id) {
    if (result.error) {
      $(id + "-result").textContent = "Version " + tag + " cannot run: " + result.error;
      $(id + "-room").textContent = "";
      return false;
    }
    var ending = result.status === "cleared" ? "clears the room" : result.status === "short" ? "leaves the room unfinished" : "stops early";
    $(id + "-result").textContent = "Version " + tag + " " + ending + ": " + result.size + " in the list, " + result.steps.length + " actions. " + (result.status === "cleared" ? "" : result.message);
    picture($(id + "-room"), result.steps, tag);
    return true;
  }

  function compare() {
    var detail = { request: { action: "compare", a: $("compare-a").value, b: $("compare-b").value }, edit: false };
    document.dispatchEvent(new CustomEvent("robotScriptSend", { detail: detail }));
    if (!detail.result) return;
    var sides = detail.result.compare;
    var ok = [side(sides[0], "A", "compare-a"), side(sides[1], "B", "compare-b")];
    var summary = $("compare-summary");
    $("compare-diff").textContent = "";
    if (!ok[0] || !ok[1]) { summary.textContent = "Fix the version that cannot run, then compare again."; return; }
    var count = diff(sides[0].steps, sides[1].steps);
    summary.textContent = count ? count + (count === 1 ? " row differs." : " rows differ.") : "Both versions take exactly the same steps.";
  }

  function clearResults() {
    ["compare-a-room", "compare-b-room", "compare-a-result", "compare-b-result", "compare-summary", "compare-diff"].forEach(function (id) { $(id).textContent = ""; });
  }
  button.addEventListener("click", function () {
    panel.hidden = !panel.hidden;
    button.setAttribute("aria-expanded", String(!panel.hidden));
    if (!panel.hidden && !$("compare-a").value) current("compare-a");
  });
  $("compare-a-current").addEventListener("click", function () { current("compare-a"); });
  $("compare-b-current").addEventListener("click", function () { current("compare-b"); });
  $("compare-run-button").addEventListener("click", compare);
  document.addEventListener("robotScriptRendered", function (e) {
    view = e.detail;
    if (view.room.id !== room) {
      room = view.room.id;
      $("compare-a").value = "";
      $("compare-b").value = "";
      clearResults();
    }
  });
})();
