/* Chronicle, extra part 6: "Timeline so far". Every moment the player has found, on one scale: lanes in the Desktop
 * layout (the set's own moments in the middle, one lane per other place above and below, reorderable). */
(function () {
  "use strict";

  var A = window.ChronicleApp;
  var $ = A.$, clear = A.clear, el = A.el, kit = A.kit, announce = A.announce, send = A.send;
  var data = null;
  var SET_LANE = "set";

  function load() {
    if (!A.engineReady || !A.view || A.view.empty) return null;
    var resp = send({ action: "lanes" });
    return resp && resp.ok ? resp.lanes : null;
  }

  // the region lanes in the player's own order; a lane found later goes to the end
  function laneOrder() {
    var saved = kit.recall("lane-order:" + data.set, []);
    var order = saved.filter(function (n) { return data.lanes.indexOf(n) >= 0; });
    data.lanes.forEach(function (n) { if (order.indexOf(n) < 0) order.push(n); });
    return order;
  }

  function move(name, toIndex) {
    var order = laneOrder();
    var from = order.indexOf(name);
    if (from < 0 || toIndex < 0 || toIndex >= order.length || toIndex === from) return;
    order.splice(from, 1);
    order.splice(toIndex, 0, name);
    kit.remember("lane-order:" + data.set, order);
    draw();
    announce(name + " lane moved to place " + (toIndex + 1) + " of " + order.length + ".");
    var again = document.querySelector('#lanes-body [data-lane-name="' + name + '"] .lane-label button');
    if (again) again.focus();
  }

  function card(row) {
    var c = el("div", "lane-card");
    c.setAttribute("tabindex", "0");
    c.setAttribute("data-event", row.id);
    c.appendChild(el("span", "lane-date", row.date_label));
    c.appendChild(el("span", "lane-title", row.title));
    return c;
  }

  function lane(name, index, count) {
    var rows = el("div", "lane" + (name === SET_LANE ? " lane-main" : ""));
    rows.setAttribute("data-lane-name", name);
    rows.style.gridTemplateColumns = "9rem repeat(" + data.rows.length + ", 9rem)";
    var head = el("div", "lane-label");
    var label = name === SET_LANE ? data.title : name;
    head.appendChild(el("strong", null, label));
    if (name !== SET_LANE) {
      head.draggable = true;
      head.addEventListener("dragstart", function (ev) { ev.dataTransfer.setData("text/lane", name); ev.dataTransfer.effectAllowed = "move"; });
      [["\u25B2", "Move " + name + " lane up", -1], ["\u25BC", "Move " + name + " lane down", 1]].forEach(function (b) {
        var btn = el("button", "small-btn", b[0]);
        btn.type = "button";
        btn.setAttribute("aria-label", b[1]);
        if (index + b[2] < 0 || index + b[2] >= count) btn.setAttribute("aria-disabled", "true");
        btn.addEventListener("click", function () { move(name, index + b[2]); });
        head.appendChild(btn);
      });
      rows.addEventListener("dragover", function (ev) { if (ev.dataTransfer.types.indexOf("text/lane") >= 0) ev.preventDefault(); });
      rows.addEventListener("drop", function (ev) {
        var moved = ev.dataTransfer.getData("text/lane");
        if (!moved) return;
        ev.preventDefault();
        move(moved, index);
      });
    }
    rows.appendChild(head);
    data.rows.forEach(function (r, i) {
      if (r.lane !== name) return;
      var c = card(r);
      c.style.gridColumn = String(i + 2);
      rows.appendChild(c);
    });
    return rows;
  }

  function drawLanes(box) {
    var order = laneOrder();
    var above = Math.ceil(order.length / 2);
    var wrap = el("div", "lanes");
    wrap.setAttribute("tabindex", "0");
    wrap.setAttribute("aria-label", "Lanes, earliest on the left. Scroll sideways for later moments.");
    order.slice(0, above).forEach(function (n, i) { wrap.appendChild(lane(n, i, order.length)); });
    wrap.appendChild(lane(SET_LANE, 0, 0));
    order.slice(above).forEach(function (n, i) { wrap.appendChild(lane(n, above + i, order.length)); });
    box.appendChild(wrap);
  }

  function century(year) { var c = Math.floor(Math.abs(year) / 100) * 100; return c + "s" + (year < 0 ? " BCE" : ""); }

  // the phone: one column to scroll down through time, with a thin ruler of centuries at the edge
  function drawColumn(box) {
    var wrap = el("div", "scroll-time");
    var list = el("ol", "time-column");
    list.setAttribute("tabindex", "0");
    list.setAttribute("aria-label", "Found moments, earliest first");
    var marks = [];                  // [century label, the first row of it]
    data.rows.forEach(function (r) {
      var li = el("li", r.lane === SET_LANE ? "main" : "else");
      var label = century(r.year);
      if (!marks.length || marks[marks.length - 1][0] !== label) { marks.push([label, li]); li.appendChild(el("h3", "century", label)); }
      var c = card(r);
      if (r.lane !== SET_LANE) c.appendChild(el("span", "note", "Elsewhere: " + r.lane));
      li.appendChild(c);
      list.appendChild(li);
    });
    var ruler = el("div", "ruler");
    var thumb = el("div", "ruler-thumb");
    thumb.setAttribute("role", "slider");
    thumb.setAttribute("tabindex", "0");
    thumb.setAttribute("aria-label", "Century");
    thumb.setAttribute("aria-orientation", "vertical");
    thumb.setAttribute("aria-valuemin", "1");
    thumb.setAttribute("aria-valuemax", String(marks.length));
    marks.forEach(function (m, i) {
      var b = el("button", "ruler-mark", String(parseInt(m[0], 10) / 100));
      b.type = "button";
      b.setAttribute("aria-label", "Jump to the " + m[0]);
      b.style.top = (i + 0.5) * 100 / marks.length + "%";
      b.addEventListener("click", function () { jump(i); });
      ruler.appendChild(b);
    });
    ruler.appendChild(thumb);
    var at = 0;
    function show(i) {
      at = Math.max(0, Math.min(marks.length - 1, i));
      thumb.style.top = (at + 0.5) * 100 / marks.length + "%";
      thumb.textContent = marks[at][0];
      thumb.setAttribute("aria-valuenow", String(at + 1));
      thumb.setAttribute("aria-valuetext", marks[at][0]);
    }
    function jump(i) {
      show(i);
      list.scrollTop = marks[at][1].offsetTop;      // the column is the offset parent
    }
    function fromPointer(ev) {
      var r = ruler.getBoundingClientRect();
      jump(Math.floor((ev.clientY - r.top) / r.height * marks.length));
    }
    var dragging = false;
    ruler.addEventListener("pointerdown", function (ev) {
      dragging = true;
      try { ruler.setPointerCapture(ev.pointerId); } catch (e) { /* ok */ }
      fromPointer(ev);
    });
    ruler.addEventListener("pointermove", function (ev) { if (dragging) fromPointer(ev); });
    ruler.addEventListener("pointerup", function () { dragging = false; });
    ruler.addEventListener("pointercancel", function () { dragging = false; });
    thumb.addEventListener("keydown", function (ev) {
      var i = { ArrowUp: at - 1, ArrowLeft: at - 1, ArrowDown: at + 1, ArrowRight: at + 1, Home: 0, End: marks.length - 1 }[ev.key];
      if (i === undefined) return;
      ev.preventDefault();
      ev.stopPropagation();
      jump(i);
    });
    list.addEventListener("scroll", function () {
      if (dragging) return;
      var i = 0;
      marks.forEach(function (m, n) { if (m[1].offsetTop <= list.scrollTop + 4) i = n; });
      // near the end the last centuries cannot reach the top, so keep the one that was jumped to
      var end = list.scrollTop + list.clientHeight >= list.scrollHeight - 2;
      if (!(end && at > i)) show(i);
    });
    wrap.appendChild(list);
    wrap.appendChild(ruler);
    box.appendChild(wrap);
    show(0);
  }

  function draw() {
    var panel = $("lanes-panel");
    if (panel.hidden) return;
    data = load();
    var box = clear($("lanes-body"));
    if (!data) { box.appendChild(el("p", "note", "The archive is still warming up.")); return; }
    if (!data.rows.length) { box.appendChild(el("p", "note", "Nothing here yet. Moments appear as you place them correctly.")); return; }
    var column = kit.isPhone();
    box.appendChild(el("p", "note", data.rows.length + " of " + data.total + " moments found, earliest first. " + (column ? "Drag the ruler at the edge to jump between centuries." : "Lanes share one order, so moments further right happened later.")));
    if (column) drawColumn(box);
    else drawLanes(box);
  }

  $("lanes-toggle-button").addEventListener("click", function () {
    var panel = $("lanes-panel");
    panel.hidden = !panel.hidden;
    $("lanes-toggle-button").setAttribute("aria-expanded", String(!panel.hidden));
    if (!panel.hidden) { if (!A.engineReady) A.startEngine(); draw(); }
  });
  A.hooks.push(draw);

  // what the other parts use (see the File map in CLAUDE.md)
  A.timeline = { load: load, draw: draw };
})();
