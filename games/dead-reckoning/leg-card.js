/* Dead Reckoning, R4-DEMO-1 (phone layout): a leg editor at the bottom of the screen with two large wheels for speed and time, so a leg is
   a thumb spin. A wheel can be spun, tapped, or moved with the arrow keys; heading has its own box and two turn buttons. It edits the same
   plan as the leg cards (set_leg and add_leg), and the engine still forces every value onto the chart's grid. Loaded after app.js. */
(function () {
  "use strict";
  var app = window.DeadReckoningApp;
  if (window.NOYVJ_LAYOUT === "pc") return;
  var PHONE = window.matchMedia("(max-width: 640px), (orientation: landscape) and (max-height: 500px)");
  var ITEM = 44;                 // the height of one wheel line, as in extras.css
  var $ = function (id) { return document.getElementById(id); };
  var card = $("leg-card"), button = $("leg-card-button");
  var open = false;
  var next = { heading: 90, speed: null, hours: 1 };     // the leg being set up while the plan is still empty
  // R4-DEMO-8: the card floats over the chart; drag its bar (or press the arrows button) to slide it to the top or the bottom.
  var POS_KEY = "dead-reckoning:leg-card-at";
  var atStart = false;         // true: the top of a portrait screen, the left of a landscape one
  try { atStart = localStorage.getItem(POS_KEY) === "start"; } catch (e) { /* the bottom it is */ }

  function steps(lo, hi, step) {
    var out = [];
    for (var v = lo; v <= hi + 1e-9; v += step) out.push(Math.round(v * 10) / 10);
    return out;
  }

  // The leg the card works on: the selected one, never a leg already sailed; -1 when there is none to edit.
  function index(view) {
    var sailed = view.sailed || 0;
    if (view.legs.length <= sailed) return -1;
    return Math.max(sailed, Math.min(app.selected(), view.legs.length - 1));
  }

  function change(field, value) {
    var view = app.view();
    var i = index(view);
    if (i < 0) { next[field] = value; return; }
    if (view.legs[i][field] === value) return;
    var request = { action: "set_leg", i: i };
    request[field] = value;
    app.send(request);
  }

  function makeWheel(el, field) {
    var values = [], at = -1, timer = null, touching = false;
    function paint() {
      Array.prototype.forEach.call(el.children, function (c, k) { c.classList.toggle("on", k === at); });
      var v = values[at];
      el.setAttribute("aria-valuenow", String(v));
      el.setAttribute("aria-valuetext", field === "speed" ? (v === 0 ? "at anchor" : v + " knots") : v + " hours");
    }
    function pick(k) {
      k = Math.max(0, Math.min(values.length - 1, k));
      var changed = k !== at;
      at = k;
      paint();
      el.scrollTop = k * ITEM;
      if (changed) change(field, values[k]);
    }
    function settle() {
      if (card.hidden) return;
      if (touching) { timer = setTimeout(settle, 120); return; }
      var k = Math.round(el.scrollTop / ITEM);
      if (k !== at && k >= 0 && k < values.length) { at = k; paint(); change(field, values[k]); }
    }
    el.addEventListener("scroll", function () { clearTimeout(timer); timer = setTimeout(settle, 140); });
    el.addEventListener("touchstart", function () { touching = true; }, { passive: true });
    ["touchend", "touchcancel"].forEach(function (t) { el.addEventListener(t, function () { touching = false; }, { passive: true }); });
    el.addEventListener("click", function (e) {
      var item = e.target.closest(".wheel-item");
      if (item) pick(Number(item.dataset.k));
    });
    el.addEventListener("keydown", function (e) {
      var moves = { ArrowUp: 1, ArrowDown: -1, PageUp: 4, PageDown: -4, Home: -values.length, End: values.length };
      if (!moves[e.key]) return;
      e.preventDefault();
      e.stopPropagation();
      pick(at + moves[e.key]);
    });
    return function show(list, value) {
      if (list.join() !== values.join()) {
        values = list;
        el.textContent = "";
        list.forEach(function (v, k) {
          var item = document.createElement("div");
          item.className = "wheel-item";
          item.dataset.k = k;
          item.setAttribute("aria-hidden", "true");
          item.textContent = field === "speed" && v === 0 ? "anchor" : String(v);
          el.appendChild(item);
        });
        el.setAttribute("aria-valuemin", String(list[0]));
        el.setAttribute("aria-valuemax", String(list[list.length - 1]));
      }
      var best = 0;
      list.forEach(function (v, k) { if (Math.abs(v - value) < Math.abs(list[best] - value)) best = k; });
      at = best;
      paint();
      if (!touching && Math.round(el.scrollTop / ITEM) !== best) el.scrollTop = best * ITEM;
    };
  }

  var speedWheel = makeWheel($("wheel-speed"), "speed");
  var hoursWheel = makeWheel($("wheel-hours"), "hours");

  function land() { return window.matchMedia("(orientation: landscape)").matches; }
  function position() {
    card.classList.toggle("at-start", atStart);
    var to = land() ? (atStart ? "right" : "left") : (atStart ? "bottom" : "top");
    $("leg-card-move").setAttribute("aria-label", "Move the leg editor to the " + to);
  }
  function moveTo(start) {
    atStart = start;
    document.documentElement.classList.toggle("leg-card-at-start", atStart);
    try { localStorage.setItem(POS_KEY, start ? "start" : "end"); } catch (e) { /* this visit only */ }
    position();
  }
  function wireDrag() {
    var bar = card.querySelector(".leg-card-bar");
    var from = null;
    bar.addEventListener("pointerdown", function (e) {
      if (e.target.closest("button") || !e.isPrimary) return;
      from = { x: e.clientX, y: e.clientY, id: e.pointerId };
      try { bar.setPointerCapture(e.pointerId); } catch (x) { /* the drag still works inside the bar */ }
    });
    bar.addEventListener("pointermove", function (e) {
      if (!from || e.pointerId !== from.id) return;
      var dx = land() ? e.clientX - from.x : 0, dy = land() ? 0 : e.clientY - from.y;
      card.style.transform = "translate(" + dx + "px, " + dy + "px)";
    });
    ["pointerup", "pointercancel"].forEach(function (type) {
      bar.addEventListener(type, function (e) {
        if (!from || e.pointerId !== from.id) return;
        var moved = land() ? e.clientX - from.x : e.clientY - from.y;
        card.style.transform = "";
        from = null;
        if (type === "pointerup" && Math.abs(moved) > 40) moveTo(moved < 0 ? !land() : land());
      });
    });
    $("leg-card-move").addEventListener("click", function () { moveTo(!atStart); });
  }

  function place() {
    position();
    var dock = $("sail-dock");
    var docked = dock && dock.classList.contains("mobile-docked") && dock.offsetHeight;
    card.style.setProperty("--leg-card-bottom", (50 + (docked ? dock.offsetHeight : 0)) + "px");
  }

  function render(view) {
    if (!view) return;
    var wasHidden = card.hidden;
    var usable = PHONE.matches && view.phase === "plan";
    button.hidden = !usable;
    button.setAttribute("aria-expanded", String(open && usable));
    card.hidden = !(open && usable);
    document.documentElement.classList.toggle("leg-card-open", open && usable);
    document.documentElement.classList.toggle("leg-card-at-start", atStart);
    if (wasHidden !== card.hidden && window.DeadReckoningView) window.DeadReckoningView.apply();     // the chart may have changed size
    if (card.hidden) return;
    place();
    var limits = view.limits;
    var lo = limits.speeds[0], hi = limits.speeds[1];
    if (next.speed === null || next.speed > hi || (next.speed && next.speed < lo)) next.speed = Math.round((lo + hi)) / 2;
    var i = index(view);
    var leg = i < 0 ? next : view.legs[i];
    $("leg-card-title").textContent = i < 0 ? "New leg" : "Leg " + (i + 1) + " of " + view.legs.length;
    $("leg-card-prev").disabled = i <= (view.sailed || 0);
    $("leg-card-next").disabled = i < 0 || i >= view.legs.length - 1;
    if (document.activeElement !== $("leg-card-heading")) $("leg-card-heading").value = leg.heading;
    speedWheel([0].concat(steps(lo, hi, 0.5)), leg.speed);
    hoursWheel(steps(0.5, limits.max_hours, 0.5), leg.hours);
    $("leg-card-add").textContent = i < 0 ? "Add this leg" : "Add another leg";
    $("leg-card-add").disabled = view.legs.length >= limits.max_legs;
  }

  function set(value) {
    open = value;
    render(app.view());
  }
  function turn(delta) {
    var view = app.view(), i = index(view);
    var from = i < 0 ? next.heading : view.legs[i].heading;
    change("heading", (from + delta + 360) % 360);
    render(app.view());
  }

  wireDrag();
  button.addEventListener("click", function () { set(!open); });
  $("leg-card-close").addEventListener("click", function () { set(false); button.focus(); });
  $("leg-card-prev").addEventListener("click", function () { app.select(index(app.view()) - 1); });
  $("leg-card-next").addEventListener("click", function () { app.select(index(app.view()) + 1); });
  $("leg-card-less").addEventListener("click", function () { turn(-5); });
  $("leg-card-more").addEventListener("click", function () { turn(5); });
  $("leg-card-heading").addEventListener("change", function () {
    var v = parseInt(this.value, 10);
    if (isFinite(v)) change("heading", ((v % 360) + 360) % 360);
    render(app.view());
  });
  $("leg-card-add").addEventListener("click", function () {
    var view = app.view();
    var empty = index(view) < 0;
    app.select(view.legs.length);
    app.send(empty ? { action: "add_leg", heading: next.heading, speed: next.speed, hours: next.hours } : { action: "add_leg" });
    app.select(app.view().legs.length - 1);
  });
  card.addEventListener("keydown", function (e) {
    if (e.key === "Escape") { e.stopPropagation(); set(false); button.focus(); }
  });
  window.addEventListener("resize", function () { render(app.view()); });
  app.onRender(render);
  window.DeadReckoningLegCard = { open: function () { set(true); }, close: function () { set(false); }, isOpen: function () { return open; }, render: function () { render(app.view()); } };
})();
