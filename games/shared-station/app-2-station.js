/* Shared Station, part 2: the station picture and its camera, the room card, the stats, the three nearest lights, the suggestion ladder and the visit
   banner. Glue only. */
(function () {
  "use strict";

  var A = window.SharedStationApp;
  var $ = A.$, el = A.el, changed = A.changed, setText = A.setText;
  var camera = null, glide = 0;

  function visiting() { return Boolean(A.view.visit); }
  function roomById(id) { return A.view.rooms.filter(function (r) { return r.id === id; })[0]; }
  function shownRing() { return A.view.ring === null ? roomById(A.view.selected).ring : A.view.ring; }

  function reducedMotion() { return document.documentElement.getAttribute("data-reduced-motion") === "true"; }

  function moveCamera(svg, target) {
    cancelAnimationFrame(glide);
    var from = camera || target;
    if (reducedMotion() || from.join() === target.join()) {
      camera = target.slice();
      svg.setAttribute("viewBox", camera.join(" "));
      return;
    }
    svg.setAttribute("viewBox", from.join(" "));
    var start = null;
    function frame(now) {
      if (start === null) start = now;
      var t = Math.min(1, (now - start) / 280);
      var k = t * t * (3 - 2 * t);
      camera = from.map(function (v, i) { return v + (target[i] - v) * k; });
      var current = document.querySelector("#station-holder svg");
      if (current) current.setAttribute("viewBox", camera.join(" "));
      if (t < 1) glide = requestAnimationFrame(frame);
      else camera = target.slice();
    }
    glide = requestAnimationFrame(frame);
  }

  function renderStation() {
    var v = A.view, holder = $("station-holder");
    if (holder.dataset.sig !== v.svg) {
      holder.dataset.sig = v.svg;
      holder.innerHTML = v.svg;      // drawn by render.py from the deed table only, never from typed text
    }
    var svg = holder.querySelector("svg");
    svg.classList.toggle("overview", v.ring === null);
    Array.prototype.forEach.call(svg.querySelectorAll(".ss-module"), function (m) { m.classList.toggle("shown", v.ring === Number(m.getAttribute("data-ring"))); });
    moveCamera(svg, v.camera);
    var percent = v.visit ? Math.floor(100 * v.visit.lit / v.totals.total) : v.totals.percent;
    setText($("percent-text"), percent + "% of the station lit");
    $("percent-fill").style.width = percent + "%";
    setText($("station-heading"), v.visit ? v.visit.title : "Lantern Ring");
  }

  function renderRings() {
    var v = A.view, row = $("ring-row");
    if (changed(row, v.rings.map(function (r) { return r.count; }).join() + "|" + v.ring)) {
      var all = el("button", "ring-btn", "All rings");
      all.type = "button";
      all.setAttribute("data-ring", "all");
      all.setAttribute("aria-pressed", String(v.ring === null));
      row.appendChild(all);
      v.rings.forEach(function (ring, i) {
        var b = el("button", "ring-btn" + (ring.count === ring.total ? " complete" : ""));
        b.type = "button";
        b.setAttribute("data-ring", String(i));
        b.setAttribute("aria-pressed", String(v.ring === i));
        b.setAttribute("aria-label", ring.name + ", " + ring.count + " of " + ring.total + " lit");
        b.appendChild(el("span", "ring-short", ring.short));
        b.appendChild(el("span", "ring-count", ring.count + "/" + ring.total + (ring.count === ring.total ? " ✓" : "")));
        row.appendChild(b);
      });
    }
    var rooms = $("room-row");
    var mine = v.rooms.filter(function (r) { return r.ring === shownRing(); });
    var focused = document.activeElement && rooms.contains(document.activeElement) ? document.activeElement.getAttribute("data-room") : null;
    if (changed(rooms, mine.map(function (r) { return r.id + r.lit + r.fresh + (r.id === v.selected); }).join())) {
      mine.forEach(function (r) {
        var b = el("button", "room-btn " + (r.lit ? "lit" : "dark") + (r.id === v.selected ? " current" : ""));
        b.type = "button";
        b.setAttribute("data-room", r.id);
        b.setAttribute("aria-pressed", String(r.id === v.selected));
        b.setAttribute("aria-label", "Room " + r.number + ", " + r.room + ", " + (r.lit ? "lit" : "dark") + (r.fresh ? ", new" : ""));
        b.appendChild(el("span", "room-num", String(r.number)));
        b.appendChild(el("span", "room-mark", r.fresh ? "✦ new" : r.lit ? "☀ lit" : "○ dark"));
        rooms.appendChild(b);
      });
      if (focused) { var again = rooms.querySelector('[data-room="' + focused + '"]'); if (again) again.focus(); }
    }
  }

  function renderRoom() {
    var v = A.view, r = roomById(v.selected);
    setText($("room-kicker"), "Room " + r.number + " · " + v.rings[r.ring].name);
    setText($("room-title"), r.room);
    setText($("room-state"), r.lit ? "☀ Lit" : visiting() ? "○ Dark in this station" : "○ Dark");
    $("room-card").className = "room-card " + (r.lit ? "lit" : "dark");
    var deed = r.deed || "";
    if (deed && !visiting() && !r.lit && r.need > 1) deed += " (" + r.have + " of " + r.need + " so far)";
    setText($("room-deed"), deed);
    $("room-plaque").hidden = !r.plaque;
    setText($("room-plaque"), r.plaque ? "“" + r.plaque + "”" : "");
    var note = !visiting() && !r.lit && r.account ? r.game_name + " keeps its save online: sign in on the hub, or press Save inside it, so this room can see it." : "";
    $("room-note").hidden = !note;
    setText($("room-note"), note);
    var link = $("room-link");
    link.hidden = !r.href;
    if (r.href) { link.href = r.href; setText(link, "Open " + r.game_name); }
  }

  function renderStats() {
    var v = A.view, t = v.totals;
    setText($("stat-lit"), t.lit + "/" + t.total);
    setText($("stat-rings"), t.rings + "/" + v.rings.length);
    setText($("stat-visits"), String(t.visits));
    setText($("stat-waves"), String(t.waves));
    ["stats", "goals", "hint-box", "next-panel", "scan-row"].forEach(function (id) { $(id).hidden = visiting(); });
  }

  function renderArrivals() {
    var v = A.view, list = $("arrivals-list");
    $("arrivals").hidden = visiting() || !v.fresh.length;
    if (!changed(list, v.fresh.map(function (f) { return f.id; }).join())) return;
    v.fresh.forEach(function (f) {
      var li = el("li");
      var b = el("button", null, f.number + " " + f.room);
      b.type = "button";
      b.setAttribute("data-room", f.id);
      li.appendChild(b);
      list.appendChild(li);
    });
  }

  function lightRow(r) {
    var li = el("li");
    var b = el("button", "light-btn");
    b.type = "button";
    b.setAttribute("data-room", r.id);
    b.appendChild(el("strong", null, r.game_name + ": " + r.have + " of " + r.need));
    b.appendChild(el("span", "light-room", "Room " + r.number + ", " + r.room));
    var bar = el("span", "bar");
    bar.setAttribute("aria-hidden", "true");
    var fill = el("span", "bar-fill");
    fill.style.width = Math.round(100 * r.have / r.need) + "%";
    bar.appendChild(fill);
    b.appendChild(bar);
    li.appendChild(b);
    return li;
  }

  function renderLights() {
    var v = A.view;
    [["goals-list", v.goals], ["next-list", v.next.slice(v.goals.length)]].forEach(function (pair) {
      var list = $(pair[0]);
      if (!changed(list, "l" + pair[1].map(function (r) { return r.id + r.have; }).join())) return;
      pair[1].forEach(function (r) { list.appendChild(lightRow(r)); });
      if (!pair[1].length) list.appendChild(el("li", "note", v.totals.lit === v.totals.total ? "Every room is lit. The whole station is warm." : "Nothing more to list."));
    });
  }

  function renderHints() {
    var v = A.view, h = v.hint, btn = $("hint-button");
    if (!h) {
      btn.hidden = true;
      setText($("hint-about"), v.visit ? "" : "Every room is lit.");
      ["hint-nudge", "hint-hint", "hint-answer", "hint-note", "hint-link"].forEach(function (id) { $(id).hidden = true; });
      return;
    }
    setText($("hint-about"), "For room " + h.number + ". Pick another dark room to ask about that one instead. Three small steps, one press each, only when you ask.");
    btn.hidden = h.rung >= v.hint_top;
    setText(btn, h.rung === 0 ? "Would you like a suggestion?" : (h.rung === 1 ? "Another step: which deed" : "Show where to start"));
    $("hint-nudge").hidden = !h.nudge;
    setText($("hint-nudge"), h.nudge ? "Nudge: " + h.nudge : "");
    $("hint-hint").hidden = !h.hint;
    setText($("hint-hint"), h.hint ? "Hint: " + h.hint + (h.progress ? " (" + h.progress + ")" : "") : "");
    $("hint-answer").hidden = !h.answer;
    setText($("hint-answer"), h.answer ? "Answer: " + h.answer : "");
    $("hint-note").hidden = !h.note;
    setText($("hint-note"), h.note);
    var link = $("hint-link");
    link.hidden = !h.href;
    if (h.href) { link.href = h.href; setText(link, "Go to " + h.game_name); }
  }

  function renderVisit() {
    var v = A.view, banner = $("visit-banner");
    banner.hidden = !v.visit;
    if (!v.visit) return;
    setText($("visit-title"), "Visiting " + v.visit.title);
    setText($("visit-note"), "As of " + v.visit.date + ": " + v.visit.lit + " of " + v.totals.total + " rooms lit. " +
      (v.visit.kind === "crew" ? "This is an invented sample crew." : "Read-only and unverified: it shows what the card says."));
    var select = $("wave-select");
    if (!select.options.length) v.waves.forEach(function (text, i) { var o = el("option", null, text); o.value = String(i + 1); select.appendChild(o); });
    $("reply-output").hidden = !v.visit.reply;
    if (v.visit.reply) $("reply-link").value = A.linkFor("wave", v.visit.reply);
  }

  A.linkFor = function (kind, code) {
    return location.origin + location.pathname.replace(/[^/]*$/, "index.html") + "#" + kind + "=" + code;
  };

  function toRoomCard() {
    var reduced = reducedMotion();
    $("station-panel").scrollIntoView({ behavior: reduced ? "auto" : "smooth", block: "start" });
  }

  A.wireStation = function () {
    $("station-holder").addEventListener("click", function (e) {
      var room = e.target.closest("[data-room]"), module = e.target.closest("[data-ring]");
      // Zoomed out the rooms are small, so a tap anywhere in a ring goes to that ring first.
      if (A.view.ring === null) { if (module) A.send({ action: "ring", ring: Number(module.getAttribute("data-ring")) }); return; }
      if (room) A.send({ action: "select", room: room.getAttribute("data-room") });
      else A.send({ action: "ring", ring: null });
    });
    $("ring-row").addEventListener("click", function (e) {
      var b = e.target.closest("[data-ring]");
      if (!b) return;
      var ring = b.getAttribute("data-ring");
      A.send({ action: "ring", ring: ring === "all" ? null : Number(ring) });
      var again = $("ring-row").querySelector('[data-ring="' + ring + '"]');
      if (again) again.focus();
    });
    $("room-row").addEventListener("click", function (e) {
      var b = e.target.closest("[data-room]");
      if (b) A.send({ action: "select", room: b.getAttribute("data-room") });
    });
    $("prev-button").addEventListener("click", function () { A.send({ action: "step", by: -1 }); });
    $("next-button").addEventListener("click", function () { A.send({ action: "step", by: 1 }); });
    ["goals-list", "next-list", "arrivals-list"].forEach(function (id) {
      $(id).addEventListener("click", function (e) {
        var b = e.target.closest("[data-room]");
        if (!b) return;
        A.send({ action: "select", room: b.getAttribute("data-room") });
        toRoomCard();
        $("station-panel").focus({ preventScroll: true });
      });
    });
    $("seen-button").addEventListener("click", function () { A.send({ action: "seen" }); $("station-panel").focus({ preventScroll: true }); });
    $("hint-button").addEventListener("click", function () {
      A.send({ action: "hint" });
      if ($("hint-button").hidden) $("hint-box").focus();
    });
    $("scan-button").addEventListener("click", function () { A.scan(false); });
    document.addEventListener("keydown", function (e) {
      if (!A.engine || !A.view || e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.target.closest && e.target.closest("input, select, textarea, [role=dialog]:not([hidden]), [role=alertdialog]:not([hidden])")) return;
      if (document.querySelector("#opening-screen, .tutorial-overlay")) return;
      var ring = A.view.ring === null ? roomById(A.view.selected).ring : A.view.ring;
      if (e.key === "ArrowLeft" || e.key === "ArrowRight") A.send({ action: "step", by: e.key === "ArrowLeft" ? -1 : 1 });
      else if (e.key === "[" || e.key === "]") A.send({ action: "ring", ring: (ring + (e.key === "[" ? 5 : 1)) % 6 });
      else if (e.key === "0") A.send({ action: "ring", ring: null });
      else if ((e.key === "h" || e.key === "H") && !visiting()) A.send({ action: "hint" });
      else return;
      e.preventDefault();
    });
  };
  A.renderers.push(renderStation, renderRings, renderRoom, renderStats, renderArrivals, renderLights, renderHints, renderVisit);
})();
