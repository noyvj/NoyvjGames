/* Slingshot, part 2 of 4: the mission head, the flight chart and time slider, the close-ups, the burn editor, the results card and the chart keys. Glue only; every rule is in the engine. */
(function () {
  "use strict";

  var A = window.SlingshotApp;
  var $ = A.$,
      C = A.C,
      R_MAX = A.R_MAX,
      setText = A.setText,
      el = A.el,
      svgEl = A.svgEl,
      fmtKm = A.fmtKm,
      fmtKmps = A.fmtKmps,
      reducedMotion = A.reducedMotion,
      prevMissionId = A.prevMissionId,
      send = A.send;

  // ---- the mission -------------------------------------------------------------------------------------
  function renderMission() {
    var m = A.view.mission;
    setText($("mission-kicker"), "Chapter " + m.chapter + ", " + m.chapter_name + " - mission " + m.number + " of " + m.of + " - to " + m.dest);
    setText($("mission-heading-main"), m.name + (m.done ? " (done)" : ""));
    setText($("mission-brief"), m.brief);
    setText($("mission-goal"), m.goal_text);
    setText($("mission-note"), "Desk: " + m.note);
    var used = A.view.flight.fuel;
    var planned = A.view.plan.fuel;
    var over = used > m.budget + 1e-9;
    var text = "Fuel: this plan spends " + used.toFixed(3) + " of " + m.budget.toFixed(2) + " km/s" +
      (over ? " (over the budget by " + (used - m.budget).toFixed(3) + ")" : "") + "." + (m.best !== null ? " Best so far on this mission: " + m.best.toFixed(3) + " km/s." : "");
    if (planned > used + 1e-9) text += " " + (planned - used).toFixed(3) + " km/s of the plan is never used because the flight ends first.";
    setText($("fuel-text"), text);
    var fill = $("fuel-fill");
    fill.style.width = Math.min(100, 100 * used / m.budget) + "%";
    fill.classList.toggle("over", over);
    $("mission-panel").classList.toggle("done", m.done);
    $("prev-mission-button").disabled = prevMissionId() === null;
  }

  // ---- the chart ---------------------------------------------------------------------------------------
  function chartScale() {
    var f = A.view.flight;
    var ext = f.extent;
    var p = f.path;
    var maxr = 0;
    for (var i = 0; i < p.x.length; i++) maxr = Math.max(maxr, Math.hypot(p.x[i], p.y[i]));
    f.bodies.forEach(function (b) { if (b.a <= ext * 1.02) maxr = Math.max(maxr, b.a); });
    return R_MAX / Math.max(ext, maxr * 1.06);
  }
  function px(x, s) { return C + x * s; }
  function py(y, s) { return C - y * s; }
  function sampleIndexFor(time) {
    var t = A.view.flight.path.t;
    if (!t.length) return 0;
    if (time === Infinity || time >= t[t.length - 1]) return t.length - 1;
    var lo = 0, hi = t.length - 1;
    while (lo < hi) { var mid = (lo + hi) >> 1; if (t[mid] < time) lo = mid + 1; else hi = mid; }
    return lo;
  }
  function bodyGlyph(parent, x, y, r, cls) {
    var pts = [];
    for (var i = 0; i < 6; i++) { var a = Math.PI / 3 * i + Math.PI / 6; pts.push((x + r * Math.cos(a)).toFixed(1) + "," + (y + r * Math.sin(a)).toFixed(1)); }
    svgEl("polygon", { points: pts.join(" "), "class": cls }, parent);
    svgEl("polygon", { points: [x.toFixed(1) + "," + (y - r).toFixed(1), (x + r * 0.87).toFixed(1) + "," + (y - r * 0.5).toFixed(1), x.toFixed(1) + "," + y.toFixed(1)].join(" "), "class": "c-facet" }, parent);
  }

  function drawChart() {
    var f = A.view.flight;
    var p = f.path;
    var svg = $("chart");
    var s = chartScale();
    svg.textContent = "";
    svg.setAttribute("viewBox", "0 0 1000 1000");
    svg.setAttribute("preserveAspectRatio", "xMidYMid meet");
    svgEl("rect", { x: 0, y: 0, width: 1000, height: 1000, "class": "c-bg" }, svg);
    for (var g = 1; g <= 3; g++) svgEl("circle", { cx: C, cy: C, r: R_MAX * g / 3, "class": "c-grid" }, svg);
    svgEl("line", { x1: 40, y1: C, x2: 960, y2: C, "class": "c-grid" }, svg);
    svgEl("line", { x1: C, y1: 40, x2: C, y2: 960, "class": "c-grid" }, svg);
    var idx = Math.min(A.scrubIdx, Math.max(0, p.x.length - 1));
    // orbit rings of the bodies that move
    f.bodies.forEach(function (b) {
      if (b.a * s <= 480) svgEl("circle", { cx: C, cy: C, r: (b.a * s).toFixed(1), "class": "c-orbit" }, svg);
    });
    // the goal ring for a "get this close to the centre" goal
    var goal = A.view.mission.goal;
    if (goal && goal.kind === "reach") {
      var gr = goal.radius * s;
      if (gr > 6 && gr < 700) {
        svgEl("circle", { cx: C, cy: C, r: gr.toFixed(1), "class": "c-goalring" }, svg);
        svgEl("text", { x: C + gr * 0.7071 + 8, y: C - gr * 0.7071 - 6, "class": "c-label c-goaltext" }, svg).textContent = "goal";
      }
    }
    // the central body
    var cen = f.central;
    bodyGlyph(svg, C, C, cen.id === "sun" ? 30 : 22, "c-central");
    svgEl("text", { x: C, y: C + (cen.id === "sun" ? 52 : 44), "class": "c-label c-names c-central-label", "text-anchor": "middle" }, svg).textContent = cen.label;
    // the path: solid up to the slider, dashed after it
    if (p.x.length > 1) {
      var done = [], rest = [];
      for (var i = 0; i < p.x.length; i++) {
        var pt = px(p.x[i], s).toFixed(1) + "," + py(p.y[i], s).toFixed(1);
        if (i <= idx) done.push(pt);
        if (i >= idx) rest.push(pt);
      }
      if (rest.length > 1) svgEl("polyline", { points: rest.join(" "), "class": "c-path-rest" }, svg);
      if (done.length > 1) {
        svgEl("polyline", { points: done.join(" "), "class": "c-path-glow" }, svg);
        svgEl("polyline", { points: done.join(" "), "class": "c-path" }, svg);
      }
    }
    // start marker
    if (p.x.length) {
      var sx = px(p.x[0], s), sy = py(p.y[0], s);
      svgEl("circle", { cx: sx, cy: sy, r: 7, "class": "c-start" }, svg);
      svgEl("text", { x: sx + 11, y: sy + 28, "class": "c-label c-names" }, svg).textContent = "start";
    }
    // the suggestion ladder's ghosts: the whole suggested path (dotted) and the first burn (dashed diamond), only after the player pressed for them
    var hint = A.view.hint;
    if (hint && hint.plan && hint.plan.x.length > 1) {
      var gp = [];
      for (var gi = 0; gi < hint.plan.x.length; gi++) gp.push(px(hint.plan.x[gi], s).toFixed(1) + "," + py(hint.plan.y[gi], s).toFixed(1));
      svgEl("polyline", { points: gp.join(" "), "class": "c-ghost-path" }, svg);
    }
    if (hint && hint.ghost) {
      var gx = px(hint.ghost.x, s), gy = py(hint.ghost.y, s);
      svgEl("polygon", { points: [gx + "," + (gy - 16), (gx + 16) + "," + gy, gx + "," + (gy + 16), (gx - 16) + "," + gy].join(" "), "class": "c-ghost-burn" }, svg);
      svgEl("text", { x: gx + 20, y: gy - 14, "class": "c-label c-ghost-text" }, svg).textContent = "hint: first burn";
    }
    // burns
    f.burns.forEach(function (b) {
      var bx = px(b.x, s), by = py(b.y, s);
      svgEl("polygon", { points: [bx + "," + (by - 14), (bx + 14) + "," + by, bx + "," + (by + 14), (bx - 14) + "," + by].join(" "), "class": "c-burn" }, svg);
      svgEl("text", { x: bx, y: by + 5, "class": "c-burn-n", "text-anchor": "middle" }, svg).textContent = String(b.i + 1);
    });
    // the bodies at the slider's time
    f.bodies.forEach(function (b) {
      var bx = px(b.x[idx], s), by = py(b.y[idx], s);
      if (b.soi !== null && b.soi * s >= 6) svgEl("circle", { cx: bx, cy: by, r: (b.soi * s).toFixed(1), "class": "c-soi" }, svg);
      if (b.target) svgEl("circle", { cx: bx, cy: by, r: 22, "class": "c-target" }, svg);
      bodyGlyph(svg, bx, by, 11, "c-body" + (b.target ? " target" : ""));
      svgEl("text", { x: bx + 16, y: by - 14, "class": "c-label c-names" }, svg).textContent = b.label + (b.target ? " (goal)" : "");
    });
    // the probe
    if (p.x.length) {
      var wx = px(p.x[idx], s), wy = py(p.y[idx], s);
      svgEl("circle", { cx: wx, cy: wy, r: 15, "class": "c-probe-ring" }, svg);
      svgEl("circle", { cx: wx, cy: wy, r: 6, "class": "c-probe" }, svg);
      svgEl("text", { x: wx + 20, y: wy + 30, "class": "c-label c-probe-label" }, svg).textContent = A.view.mission.probe;
    }
    svg.setAttribute("aria-label", "Flight chart centred on " + cen.label + ". " + A.view.flight.verdict);
  }

  function readoutText() {
    var f = A.view.flight;
    var p = f.path;
    var i = Math.min(A.scrubIdx, p.x.length - 1);
    if (i < 0) return "";
    var u = f.unit;
    var tv = p.t[i];
    var parts = [capitalise(u.name.replace(/s$/, "")) + " " + (u.digits ? tv.toFixed(u.digits).replace(/\.?0+$/, "") : Math.round(tv))];
    var r = Math.hypot(p.x[i], p.y[i]);
    if (f.central.id === "sun") parts.push((r / 149597870.7).toFixed(2) + " AU from the Sun");
    else parts.push(fmtKm(r) + " from " + f.central.label);
    parts.push(p.speed[i].toFixed(2) + " km/s");
    var tb = f.bodies.filter(function (b) { return b.target; })[0];
    if (tb && p.target_dist[i] !== null) parts.push(fmtKm(p.target_dist[i]) + " from " + tb.label);
    if (p.frame[i]) parts.push("inside the sphere of influence of " + capitalise(p.frame[i]));
    return parts.join("; ") + ".";
  }
  function capitalise(s) { return s.charAt(0).toUpperCase() + s.slice(1); }

  function renderScrub() {
    var p = A.view.flight.path;
    var slider = $("scrub");
    slider.max = String(Math.max(0, p.x.length - 1));
    A.scrubIdx = sampleIndexFor(A.scrubTime);
    slider.value = String(A.scrubIdx);
    var text = readoutText();
    setText($("scrub-readout"), text);
    slider.setAttribute("aria-valuetext", text);
  }

  function setScrubIdx(i, counted) {
    var p = A.view.flight.path;
    A.scrubIdx = Math.max(0, Math.min(p.x.length - 1, i));
    A.scrubTime = p.t[A.scrubIdx];
    $("scrub").value = String(A.scrubIdx);
    drawChart();
    var text = readoutText();
    setText($("scrub-readout"), text);
    $("scrub").setAttribute("aria-valuetext", text);
    if (counted) countScrub();
  }
  function countScrub() {
    A.pendingScrubs = Math.min(40, A.pendingScrubs + 1);
    clearTimeout(A.scrubTimer);
    A.scrubTimer = setTimeout(function () {
      if (A.pendingScrubs && A.engine) { var n = A.pendingScrubs; A.pendingScrubs = 0; send({ action: "scrub", n: n }, true); }
    }, 900);
  }
  function stopPlay() { if (A.playTimer) { clearInterval(A.playTimer); A.playTimer = null; } $("scrub-play-button").textContent = "Play the flight"; }
  function playFlight() {
    stopPlay();
    var n = A.view.flight.path.x.length;
    if (n < 2) return;
    if (reducedMotion()) { setScrubIdx(n - 1, false); return; }
    var i = 0;
    var stepBy = Math.max(1, Math.ceil(n / 140));
    setScrubIdx(0, false);
    $("scrub-play-button").textContent = "Stop";
    A.playTimer = setInterval(function () {
      i += stepBy;
      if (i >= n - 1) { setScrubIdx(n - 1, false); stopPlay(); return; }
      setScrubIdx(i, false);
    }, 28);
  }

  // ---- the close-up of each pass -------------------------------------------------------------------------
  function renderCloseups() {
    var box = $("closeup-box");
    var arcs = A.view.flight.arcs;
    var sig = JSON.stringify(arcs.map(function (a) { return [a.body, a.k, a.pts.length, a.pts[0], a.pts[a.pts.length - 1]]; }));
    box.hidden = arcs.length === 0;
    if (box.dataset.sig === sig) return;
    box.dataset.sig = sig;
    var holder = $("closeup");
    holder.textContent = "";
    arcs.forEach(function (a) {
      var wrap = el("div", "closeup-item");
      var near = true;
      var svg = svgEl("svg", { viewBox: "0 0 400 400", "class": "closeup-svg", role: "img", "aria-label": "Close-up of the pass of " + a.label }, wrap);
      var cap = el("p", "note", "");
      var btn = el("button", null, "Show the whole sphere of influence");
      btn.type = "button";
      function draw() {
        svg.textContent = "";
        var maxr = 0, minr = Infinity;
        a.pts.forEach(function (q) { var r = Math.hypot(q[0], q[1]); maxr = Math.max(maxr, r); minr = Math.min(minr, r); });
        var ext = near ? Math.max(minr * 4, a.radius * 3) : Math.max(maxr, a.soi) * 1.05;
        var k = 170 / ext;
        svgEl("rect", { x: 0, y: 0, width: 400, height: 400, "class": "c-bg" }, svg);
        svgEl("circle", { cx: 200, cy: 200, r: Math.max(4, a.radius * k), "class": "c-central" }, svg);
        if (a.soi * k < 190) svgEl("circle", { cx: 200, cy: 200, r: a.soi * k, "class": "c-soi" }, svg);
        var pts = a.pts.map(function (q) { return (200 + q[0] * k).toFixed(1) + "," + (200 - q[1] * k).toFixed(1); }).join(" ");
        svgEl("polyline", { points: pts, "class": "c-path" }, svg);
        var best = a.pts[0], bestR = Infinity;
        a.pts.forEach(function (q) { var r = Math.hypot(q[0], q[1]); if (r < bestR) { bestR = r; best = q; } });
        svgEl("circle", { cx: 200 + best[0] * k, cy: 200 - best[1] * k, r: 8, "class": "c-start" }, svg);
        svgEl("text", { x: 12, y: 24, "class": "c-label c-names" }, svg).textContent = a.label + (near ? ": close view, " + fmtKm(ext) + " across" : ": whole sphere of influence");
        setText(cap, "Closest approach marked with a ring. Body drawn to size; the path runs in from the edge and out again" + (a.captured ? " into an orbit round it" : "") + (a.impact ? " and hits the surface" : "") + ".");
        btn.textContent = near ? "Show the whole sphere of influence" : "Zoom to the closest approach";
      }
      btn.addEventListener("click", function () { near = !near; draw(); });
      draw();
      wrap.appendChild(cap);
      wrap.appendChild(btn);
      holder.appendChild(wrap);
    });
  }

  // ---- the plan editor ---------------------------------------------------------------------------------------
  var AT_OPTIONS = [["time", "at the time below"], ["peri", "at the nearest point of the path, after the time below"], ["apo", "at the farthest point of the path, after the time below"]];
  function activeField() {
    var a = document.activeElement;
    if (a && a.dataset && a.dataset.field && a.closest && a.closest(".burn-card")) return { i: a.closest(".burn-card").getAttribute("data-i"), field: a.dataset.field };
    if (a && a.id && a.id.indexOf("pass-input-") === 0) return { pass: a.id };
    return null;
  }
  function restoreField(f) {
    if (!f) return;
    var node = null;
    if (f.pass) node = document.getElementById(f.pass);
    else {
      var card = document.querySelector('.burn-card[data-i="' + f.i + '"]');
      if (card) node = card.querySelector('[data-field="' + f.field + '"]');
    }
    if (node) node.focus({ preventScroll: true });
  }
  function numberOr(node, fallback) { var v = parseFloat(node.value); return isNaN(v) ? fallback : v; }

  function burnCard(b) {
    var m = A.view.mission;
    var card = el("div", "burn-card");
    card.setAttribute("data-i", b.i);
    var head = el("div", "burn-head");
    head.appendChild(el("strong", null, "Burn " + (b.i + 1)));
    var del = el("button", null, "Remove");
    del.type = "button";
    del.setAttribute("aria-label", "Remove burn " + (b.i + 1));
    del.addEventListener("click", function () { send({ action: "burn_del", i: b.i }); });
    head.appendChild(del);
    card.appendChild(head);
    var fields = el("div", "burn-fields");
    // when
    var lab1 = el("label", null, "Happens ");
    var sel = el("select");
    sel.setAttribute("data-field", "at");
    AT_OPTIONS.forEach(function (o) { var op = el("option", null, o[1]); op.value = o[0]; if (o[0] === b.at) op.selected = true; sel.appendChild(op); });
    sel.addEventListener("change", function () { send({ action: "burn_set", i: b.i, at: sel.value }); });
    lab1.appendChild(sel);
    fields.appendChild(lab1);
    var lab2 = el("label", null, "Time (" + m.unit + ") ");
    var t = el("input");
    t.type = "number"; t.step = String(m.step_value); t.min = "0"; t.max = String(m.steps * m.step_value);
    t.value = m.digits ? Number(b.t_value).toFixed(m.digits) : String(Math.round(b.t_value));
    t.setAttribute("data-field", "t");
    t.addEventListener("change", function () { send({ action: "burn_set", i: b.i, t: Math.round(numberOr(t, 0) / m.step_value) }); });
    lab2.appendChild(t);
    fields.appendChild(lab2);
    var lab3 = el("label", null, "Direction (degrees) ");
    var h = el("input");
    h.type = "number"; h.step = "0.1"; h.min = "-180"; h.max = "180"; h.value = Number(b.head).toFixed(1);
    h.setAttribute("data-field", "head");
    h.addEventListener("change", function () { send({ action: "burn_set", i: b.i, head: numberOr(h, 0) }); });
    lab3.appendChild(h);
    fields.appendChild(lab3);
    var quick = el("div", "quick-dir");
    quick.setAttribute("role", "group");
    quick.setAttribute("aria-label", "Set the direction of burn " + (b.i + 1));
    [["Ahead", 0], ["Back", 180], ["Left", 90], ["Right", -90]].forEach(function (q) {
      var qb = el("button", null, q[0]);
      qb.type = "button";
      qb.addEventListener("click", function () { send({ action: "burn_set", i: b.i, head: q[1] }); });
      quick.appendChild(qb);
    });
    fields.appendChild(quick);
    var lab4 = el("label", null, "Strength (km/s) ");
    var dv = el("input");
    dv.type = "number"; dv.step = "0.001"; dv.min = "0"; dv.max = "20"; dv.value = Number(b.dv).toFixed(3);
    dv.setAttribute("data-field", "dv");
    dv.addEventListener("change", function () { send({ action: "burn_set", i: b.i, dv: Math.max(0, numberOr(dv, 0)) }); });
    lab4.appendChild(dv);
    fields.appendChild(lab4);
    card.appendChild(fields);
    card.appendChild(el("p", "note burn-words", "Direction: " + b.words + "."));
    return card;
  }

  function passRow(slot) {
    var row = el("div", "pass-row");
    var lab = el("label", null, "Closest-approach burn at " + slot.label + " (km/s, negative slows down) ");
    var inp = el("input");
    inp.type = "number"; inp.step = "0.001"; inp.min = "-20"; inp.max = "20"; inp.value = Number(slot.dv).toFixed(3);
    inp.id = "pass-input-" + slot.body;
    inp.addEventListener("change", function () { send({ action: "pass_set", body: slot.body, dv: numberOr(inp, 0) }); });
    lab.appendChild(inp);
    row.appendChild(lab);
    return row;
  }

  function renderPlan() {
    var plan = A.view.plan;
    var m = A.view.mission;
    var sig = m.id + "|" + JSON.stringify(plan.burns) + "|" + JSON.stringify(plan.pass);
    var undo = $("undo-button"), redo = $("redo-button"), clear = $("clear-button");
    undo.disabled = !A.view.can_undo;
    redo.disabled = !A.view.can_redo;
    clear.disabled = !A.view.can_clear;
    $("add-burn-button").disabled = plan.burns.length >= plan.max_burns;
    $("add-burn-here-button").disabled = plan.burns.length >= plan.max_burns;
    $("fly-button").disabled = false;
    if (sig === A.planSig) return;
    A.planSig = sig;
    var focus = activeField();
    var list = $("burn-list");
    list.textContent = "";
    if (!plan.burns.length) list.appendChild(el("p", "note empty-plan", "No burns yet. Add one, or press Burn here on the chart."));
    plan.burns.forEach(function (b) { list.appendChild(burnCard(b)); });
    var main = $("pass-list"), more = $("pass-list-more");
    main.textContent = ""; more.textContent = "";
    var extra = 0;
    plan.pass.forEach(function (slot) {
      if (slot.primary) main.appendChild(passRow(slot));
      else { more.appendChild(passRow(slot)); extra++; }
    });
    $("more-pass-box").hidden = extra === 0;
    restoreField(focus);
  }

  // ---- results -----------------------------------------------------------------------------------------------
  var TITLES = { success: "Goal met", over_budget: "Goal met, but over the fuel budget", crash: "Wren hits something", miss: "Not there yet" };
  function renderResults() {
    var f = A.view.flight;
    var empty = A.view.plan.burns.length === 0 && !A.view.plan.pass.some(function (s) { return s.dv; });
    setText($("result-title"), empty ? "No plan yet" : TITLES[f.outcome]);
    $("result-card").setAttribute("data-outcome", empty ? "none" : f.outcome);
    setText($("result-verdict"), empty ? "With no burns Wren just keeps going round. Add a burn to see where it goes." : f.verdict);
    var det = $("result-details");
    det.textContent = "";
    if (!empty) f.details.forEach(function (line) { det.appendChild(el("li", null, line)); });
    var burns = $("result-burns");
    burns.textContent = "";
    if (!empty) f.burn_text.forEach(function (line) { burns.appendChild(el("li", null, line)); });
    var words = $("chart-text-body");
    words.textContent = "";
    f.words.forEach(function (line) { words.appendChild(el("p", null, line)); });
    var card = $("done-card");
    var just = A.view.just;
    card.hidden = !just;
    if (just) {
      setText($("done-title"), (just.first ? "Mission done: " : "Reached again: ") + A.view.mission.name);
      setText($("done-text"), "Fuel used " + fmtKmps(just.fuel) + " of " + A.view.mission.budget.toFixed(2) + " km/s" + (just.saved > 0 ? ", " + fmtKmps(just.saved) + " (" + just.saved_pct + " percent) saved." : "."));
    }
  }

  function addBurn(atSlider) {
    var m = A.view.mission;
    var k = 0;
    if (atSlider) {
      var path = A.view.flight.path;
      k = path.k[Math.min(A.scrubIdx, path.k.length - 1)] || 0;
    }
    stopPlay();
    send({ action: "burn_add", t: k, head: 0, dv: m.budget > 3 ? 0.5 : 0.1, at: "time" });
    if (A.view.added !== null && A.view.added !== undefined) {
      var card = document.querySelector('.burn-card[data-i="' + A.view.added + '"]');
      var field = card && card.querySelector('[data-field="dv"]');
      if (field) field.focus({ preventScroll: false });
    }
  }
  function flyPlan() {
    stopPlay();
    var before = A.view.tally.flights;
    var reply = send({ action: "fly" });
    if (reply && reply.tally.flights > before) {
      A.scrubTime = Infinity;
      playFlight();
      $("result-card").scrollIntoView && $("result-card").scrollIntoView({ block: "nearest" });
    }
  }

  function onChartKey(e) {
    if (!A.view) return;
    var mod = e.ctrlKey || e.metaKey;
    var n = A.view.flight.path.x.length;
    if (mod && (e.key === "z" || e.key === "Z")) { e.preventDefault(); send({ action: e.shiftKey ? "redo" : "undo" }); return; }
    if (mod && (e.key === "y" || e.key === "Y")) { e.preventDefault(); send({ action: "redo" }); return; }
    if (mod || e.altKey) return;
    var handled = true;
    switch (e.key) {
      case "ArrowLeft": case "ArrowDown": stopPlay(); setScrubIdx(A.scrubIdx - 1, true); break;
      case "ArrowRight": case "ArrowUp": stopPlay(); setScrubIdx(A.scrubIdx + 1, true); break;
      case "PageUp": stopPlay(); setScrubIdx(A.scrubIdx + 10, true); break;
      case "PageDown": stopPlay(); setScrubIdx(A.scrubIdx - 10, true); break;
      case "Home": stopPlay(); setScrubIdx(0, true); break;
      case "End": stopPlay(); setScrubIdx(n - 1, true); break;
      case "b": case "B": addBurn(true); break;
      case "f": case "F": flyPlan(); break;
      default: handled = false;
    }
    if (handled) e.preventDefault();
  }

  // what the later parts use
  A.renderMission = renderMission;
  A.chartScale = chartScale;
  A.px = px;
  A.py = py;
  A.sampleIndexFor = sampleIndexFor;
  A.bodyGlyph = bodyGlyph;
  A.drawChart = drawChart;
  A.readoutText = readoutText;
  A.capitalise = capitalise;
  A.renderScrub = renderScrub;
  A.setScrubIdx = setScrubIdx;
  A.countScrub = countScrub;
  A.stopPlay = stopPlay;
  A.playFlight = playFlight;
  A.renderCloseups = renderCloseups;
  A.activeField = activeField;
  A.restoreField = restoreField;
  A.numberOr = numberOr;
  A.burnCard = burnCard;
  A.passRow = passRow;
  A.renderPlan = renderPlan;
  A.renderResults = renderResults;
  A.addBurn = addBurn;
  A.flyPlan = flyPlan;
  A.onChartKey = onChartKey;
})();
