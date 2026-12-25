/* Undersleep, phone layout: a "now" marker on the ring, moved with one finger (or the slider), that reads the wave at any hour.
   It is not the real time: it starts at the hour the character wakes. Glue only; the wave values are the engine's. */
(function () {
  "use strict";

  var A = window.UndersleepApp;
  var $ = A.$, setText = A.setText;
  var holder = $("ring-holder"), slider = $("now-slider");
  var quarter = null;            // 0-95, the quarter hour being read
  var dragging = false;
  var NS = "http://www.w3.org/2000/svg";

  function point(q, radius) {
    var angle = 2 * Math.PI * q / 96 - Math.PI / 2;
    return [170 + radius * Math.cos(angle), 170 + radius * Math.sin(angle)];
  }
  function shape(tag, attrs) {
    var node = document.createElementNS(NS, tag);
    Object.keys(attrs).forEach(function (k) { node.setAttribute(k, attrs[k]); });
    return node;
  }
  function words(value) { return value >= 70 ? "a bright hour" : value >= 45 ? "a fair hour" : "a low patch"; }

  function draw() {
    var svg = holder.querySelector("svg");
    if (!svg || !A.view) return;
    var old = svg.querySelector(".us-now");
    if (old) old.remove();
    if (!A.isPhone()) return;
    if (quarter === null) quarter = A.view.wake / 15;
    var value = A.view.curve[quarter];
    var on = point(quarter, 56 + 48 * value / 100), out = point(quarter, 108);
    var group = shape("g", { "class": "us-now" });
    group.appendChild(shape("line", { x1: 170, y1: 170, x2: out[0], y2: out[1], "class": "us-now-hand" }));
    group.appendChild(shape("circle", { cx: on[0], cy: on[1], r: 24, "class": "us-now-hit" }));
    group.appendChild(shape("circle", { cx: on[0], cy: on[1], r: 9, "class": "us-now-knob" }));
    svg.appendChild(group);
    slider.value = String(quarter);
    var time = A.hhmm(quarter * 15);
    var text = A.level() === "hard" ? time + ": read the height of the wave." : time + ": brightness " + value + " of 100, " + words(value) + ".";
    setText($("now-words"), text);
    slider.setAttribute("aria-valuetext", text);
  }
  function set(q) {
    quarter = ((q % 96) + 96) % 96;
    draw();
  }
  A.renderers.push(draw);
  slider.addEventListener("input", function () { set(Number(slider.value)); });
  holder.addEventListener("pointerdown", function (event) {
    if (!event.target.closest(".us-now")) return;
    dragging = true;
    holder.setPointerCapture(event.pointerId);
  });
  holder.addEventListener("pointermove", function (event) { if (dragging) set(A.ringAt(event).minutes / 15); });
  holder.addEventListener("pointerup", function () { dragging = false; });
  holder.addEventListener("pointercancel", function () { dragging = false; });
})();
