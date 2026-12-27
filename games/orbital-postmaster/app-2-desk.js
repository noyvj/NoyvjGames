/* Orbital Postmaster, part 2: the sorting desk: the map, the plan, the replay, the delivered card and the keys. Glue only: what happens at a stop,
   why a parcel was left and whether a round is delivered are always the engine's answers. */
(function () {
  "use strict";

  var A = window.OrbitalPostmasterApp;
  var $ = A.$, el = A.el, setText = A.setText, changed = A.changed, send = A.send, button = A.button;
  var replay = null;          // {data, at, timer} while a replay is on the desk

  function fx(name) {
    var root = document.documentElement;
    return root.getAttribute("data-fx-" + name) !== "off" && root.getAttribute("data-reduced-motion") !== "true";
  }
  function again(node, cls) { node.classList.remove(cls); void node.offsetWidth; node.classList.add(cls); }
  function desk() { return A.view ? A.view.desk : null; }
  // The Desktop frame never scrolls as a whole (only its panels do), so only the Classic page is scrolled to what matters.
  function reveal(node, block) {
    if (document.documentElement.getAttribute("data-layout") === "pc" && window.innerWidth >= 960) return;
    node.scrollIntoView({ block: block });
  }
  function letters(list) { return list.map(function (p) { return p.letter; }).join(", "); }
  function topFirst(list) { return list.length ? letters(list.slice().reverse()) : "empty"; }
  function tagWord(tag) { return tag === "loud" ? "♪ loud" : tag === "cold" ? "❄ cold" : ""; }

  // ---- the plan ----
  function renderParcels(d) {
    var list = $("parcel-list");
    if (!changed(list, d.id)) return;
    d.parcels.forEach(function (p) {
      var li = el("li", "parcel");
      li.appendChild(el("strong", "letter", p.letter));
      li.appendChild(document.createTextNode(" " + p.name + ": " + p.from + " → " + p.to));
      if (p.tag) li.appendChild(el("span", "tag tag-" + p.tag, " " + tagWord(p.tag)));
      list.appendChild(li);
    });
  }

  function renderStops(d) {
    var list = $("stop-list");
    if (!changed(list, d.id + A.view.difficulty + JSON.stringify(d.stops))) return;
    d.stops.forEach(function (s) {
      var li = el("li", "stop");
      var head = el("p", "stop-head");
      head.appendChild(el("strong", null, (s.index ? "Stop " + s.index : "Start") + ": " + s.name));
      head.appendChild(document.createTextNode(" (" + s.kind_name + ")"));
      li.appendChild(head);
      var facts = [];
      if (s.index) facts.push("cost " + s.cost);
      if (s.hop !== undefined && s.index) facts.push("hop " + s.hop);
      if (s.fuel !== undefined) facts.push("fuel " + s.fuel + " of " + d.tank);
      if (s.hold) facts.push("chute, top first: " + (s.hold.length ? s.hold.slice().reverse().join(", ") : "empty"));
      if (facts.length) li.appendChild(el("p", "note stop-facts", facts.join(" · ")));
      (s.events || []).forEach(function (t) { li.appendChild(el("p", "note stop-event", t)); });
      if (s.problem) li.appendChild(el("p", "stop-problem", "✕ " + s.problem));
      if (s.chips.length) {
        var chips = el("div", "chips");
        s.chips.forEach(function (c) {
          var btn = button("chip", (c.on ? "✔ " + c.order + ". " : "+ ") + "Load " + c.letter + " " + c.name,
            "orbital-postmaster-load-" + s.index + "-" + c.id);
          btn.setAttribute("aria-pressed", String(c.on));
          btn.setAttribute("data-stop", s.index);
          btn.setAttribute("data-parcel", c.id);
          chips.appendChild(btn);
        });
        li.appendChild(chips);
      }
      if (s.index < d.stops.length - 1) {
        var cut = button("cut", "Keep up to here", "orbital-postmaster-cut-" + s.index);
        cut.setAttribute("data-keep", s.index);
        li.appendChild(cut);
      }
      list.appendChild(li);
    });
  }

  function renderNext(d) {
    var bar = $("next-bar");
    if (!changed(bar, d.id + d.stops.length + d.stops[d.stops.length - 1].station)) return;
    d.next.forEach(function (n, i) {
      var btn = button("next", undefined, "orbital-postmaster-go-" + n.id);
      btn.setAttribute("data-station", n.id);
      btn.appendChild(el("span", "key-hint", String(i + 1)));
      btn.appendChild(document.createTextNode(" Fly to " + n.name + " (" + n.cost + " fuel)"));
      bar.appendChild(btn);
    });
    if (!d.next.length) bar.appendChild(el("p", "note", "The plan is as long as it can be."));
  }

  function renderRules(d) {
    var list = $("rule-list");
    if (!changed(list, d.id)) return;
    d.stations.forEach(function (s) {
      var li = el("li");
      li.appendChild(A.art("span", "rule-mark", s.mark));
      var words = el("span");
      words.appendChild(el("strong", null, s.name + " "));
      words.appendChild(document.createTextNode("(" + s.kind_name + "): " + s.rule));
      li.appendChild(words);
      list.appendChild(li);
    });
  }

  function renderRun(d) {
    setText($("run-title"), d.sector + " · " + d.title);
    setText($("run-status"), "Tank " + d.tank + " · chute holds " + d.cap + " · fewest fuel there is: " + d.par + " · your plan's lanes: " + d.lane_fuel);
    renderParcels(d);
    var map = $("map");
    if (changed(map, d.map)) map.innerHTML = d.map;           // engine-built SVG only
    setText($("feedback"), A.view.message);
    renderNext(d);
    renderStops(d);
    renderRules(d);
    var hint = $("hint-text");
    if (A.lastAction === "hint") { hint.hidden = false; setText(hint, A.view.message); }
    else if (A.lastAction !== "difficulty") hint.hidden = true;
    $("undo-button").disabled = d.stops.length < 2;
  }

  // ---- the replay ----
  function stopPlaying() {
    if (replay && replay.timer) { clearInterval(replay.timer); replay.timer = null; }
    setText($("replay-play-button"), "Play");
  }

  function showFrame(n) {
    var data = replay.data;
    replay.at = Math.max(0, Math.min(data.frames.length - 1, n));
    var f = data.frames[replay.at];
    var tug = $("replay-map").querySelector("#tug");
    if (tug) tug.style.transform = "translate(" + f.pos[0] + "px, " + f.pos[1] + "px)";
    var trail = $("replay-map").querySelector(".route-done");
    if (trail) trail.setAttribute("points", data.route.slice(0, replay.at + 1).map(function (p) { return p.join(","); }).join(" "));
    setText($("replay-where"), (f.index ? "Stop " + f.index : "Start") + ": " + f.name + " · fuel " + f.fuel + " of " + f.tank +
      " · " + f.left + " parcel" + (f.left === 1 ? "" : "s") + " still to deliver");
    setText($("replay-hold"), "Chute, top first: " + topFirst(f.hold));
    var list = $("replay-events");
    list.textContent = "";
    (f.events.length ? f.events : ["Nothing happens here."]).forEach(function (t) { list.appendChild(el("li", null, t)); });
    var last = replay.at === data.frames.length - 1;
    var box = $("replay-report");
    box.hidden = !last;
    $("replay-step-button").disabled = last;
    $("replay-skip-button").disabled = last;
    $("replay-back-button").disabled = replay.at === 0;
    if (last) stopPlaying();
    var reroute = $("reroute-button");
    // A failed hop is re-routed from the stop before it; any other stop can be the new end of the plan.
    var keep = f.failed ? Math.max(0, f.index - 1) : f.index;
    reroute.hidden = data.success;
    reroute.setAttribute("data-keep", keep);
    setText(reroute, keep ? "Re-route from stop " + keep : "Re-route from the start");
    setText($("replay-close-button"), data.success ? "See the postmark" : "Keep the whole plan and edit");
  }

  A.startReplay = function (data) {
    stopPlaying();
    replay = { data: data, at: 0, timer: null };
    var map = $("replay-map");
    map.innerHTML = data.map;                                   // engine-built SVG only
    var svg = map.querySelector("svg");
    var trail = document.createElementNS("http://www.w3.org/2000/svg", "polyline");
    trail.setAttribute("class", "route-done");
    svg.insertBefore(trail, svg.querySelector(".cost"));
    setText($("replay-title"), "Flying: " + data.title);
    setText($("report-title"), data.success ? "Everything delivered." : "Not everything arrived.");
    var list = $("report-list");
    list.textContent = "";
    var lines = data.success ? [data.spent + " fuel used."] : (data.fail ? [data.fail.text] : []).concat(data.left);
    lines.forEach(function (t) { list.appendChild(el("li", null, t)); });
    A.render();
    showFrame(0);
    reveal($("desk-panel"), "start");
    $("replay-title").focus({ preventScroll: true });
    A.sound("tap");
  };

  A.closeReplay = function () {
    if (!replay) return;
    stopPlaying();
    var success = replay.data.success;
    replay = null;
    A.render();
    if (success) { $("done-title").focus({ preventScroll: true }); A.sound("success"); }
    else $("desk-panel").focus({ preventScroll: true });
  };

  function step(by) {
    if (!replay) return;
    var before = replay.at;
    showFrame(replay.at + by);
    var f = replay.data.frames[replay.at];
    if (by > 0 && replay.at !== before && f.failed) {
      if (fx("wobble")) again($("replay-map"), "wobble");
      A.sound("soft_error");
    }
  }

  function togglePlay() {
    if (!replay) return;
    if (replay.timer) { stopPlaying(); return; }
    if (replay.at === replay.data.frames.length - 1) showFrame(0);
    replay.timer = setInterval(function () { step(1); }, 900);   // cosmetic only: the run is already decided
    setText($("replay-play-button"), "Pause");
  }

  // ---- the delivered card ----
  function renderDone(done) {
    var card = $("desk-done");
    if (!changed($("done-notes"), done.id + done.notes.join())) return;
    setText($("done-title"), "Delivered: " + done.title);
    done.notes.forEach(function (t) { $("done-notes").appendChild(el("li", null, t)); });
    var mark = $("done-postmark");
    mark.innerHTML = done.postmark;                             // engine-built SVG only
    if (done.postmark && done.first && fx("stamp")) again(mark, "stamp");
    var met = $("done-met");
    met.textContent = "";
    done.new.forEach(function (s) {
      var li = el("li", "station-card");
      li.appendChild(A.art("div", "station-art", s.mark));
      li.appendChild(el("p", "entry-name", "Met " + s.name));
      met.appendChild(li);
    });
    card.hidden = false;
  }

  function renderDesk() {
    var d = desk(), done = A.view.done;
    $("desk-idle").hidden = Boolean(d || done || replay);
    $("desk-run").hidden = !d || Boolean(replay);
    $("desk-replay").hidden = !replay;
    $("desk-done").hidden = !done || Boolean(replay) || Boolean(d);
    var start = $("idle-start-button");
    var next = A.view.stats.next_round;
    start.hidden = false;
    var title = "";
    A.view.board.forEach(function (s) { s.rounds.forEach(function (r) { if (r.id === next) title = r.title; }); });
    setText(start, "Start: " + title);
    start.setAttribute("data-round", next);
    $("done-next-button").setAttribute("data-round", next);
    if (done) renderDone(done);
    else changed($("done-notes"), "");
    if (d) renderRun(d);
  }

  A.startRound = function (rid) {
    var d = desk();
    var go = function () {
      A.closeReplay();
      send({ action: "start", round: rid });
      reveal($("desk-panel"), "start");
      $("desk-panel").focus({ preventScroll: true });
    };
    if (d && d.id !== rid && d.stops.length > 1) {
      A.askThen("orbital-postmaster-swap", "There is a plan on the desk. Put it away and start another? The plan will be lost, nothing else.", "Start the other round", go);
    } else go();
  };

  function goTo(station) {
    var d = desk();
    if (!d || replay) return;
    if (!d.next.some(function (n) { return n.id === station; })) {
      if (fx("wobble")) again($("map"), "wobble");
      setText($("feedback"), "No lane from your last stop to there.");
      return;
    }
    send({ action: "go", station: station });
    A.sound("tap");
  }

  // The confirm dialog and the tutorial stay in the page, hidden, after their first use: only one that is showing takes the keys.
  function covered() {
    return Boolean(document.querySelector("#opening-screen, #confirm-dialog-overlay:not([hidden]), #tutorial-overlay:not([hidden])"));
  }

  function onKey(e) {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName) || covered()) return;
    var key = e.key.toLowerCase();
    if (replay) {
      if (key === "arrowright") { stopPlaying(); step(1); }
      else if (key === "arrowleft") { stopPlaying(); step(-1); }
      else if (key === " " && e.target.tagName !== "BUTTON") togglePlay();
      else return;
      e.preventDefault();
      return;
    }
    var d = desk();
    if (!d) return;
    if (/^[1-9]$/.test(key) && d.next[+key - 1]) goTo(d.next[+key - 1].id);
    else if (key === "l") send({ action: "launch" });
    else if (key === "u" && d.stops.length > 1) send({ action: "undo" });
    else if (key === "h") send({ action: "hint" });
    else return;
    e.preventDefault();
  }

  A.wireDesk = function () {
    // Desktop: under the map the pinned buttons cover what just happened (a suggestion is shown there too), so it is said at the head of the plan.
    if (document.documentElement.getAttribute("data-layout") === "pc" && window.innerWidth >= 960) $("stop-list").parentNode.insertBefore($("feedback"), $("stop-list"));
    $("idle-start-button").addEventListener("click", function () { A.startRound($("idle-start-button").getAttribute("data-round")); });
    $("done-next-button").addEventListener("click", function () { A.startRound($("done-next-button").getAttribute("data-round")); });
    $("done-close-button").addEventListener("click", function () { send({ action: "leave" }); });
    $("map").addEventListener("click", function (e) {
      var station = e.target.closest("[data-station]");
      if (station) goTo(station.getAttribute("data-station"));
    });
    $("next-bar").addEventListener("click", function (e) {
      var btn = e.target.closest("[data-station]");
      if (btn) goTo(btn.getAttribute("data-station"));
    });
    $("stop-list").addEventListener("click", function (e) {
      var chip = e.target.closest("[data-parcel]");
      var cut = e.target.closest("[data-keep]");
      if (chip) {
        var id = chip.getAttribute("data-testid");
        send({ action: "load", stop: +chip.getAttribute("data-stop"), parcel: +chip.getAttribute("data-parcel") });
        var back = $("stop-list").querySelector('[data-testid="' + id + '"]');
        if (back) back.focus({ preventScroll: true });
      } else if (cut) send({ action: "cut", keep: +cut.getAttribute("data-keep") });
    });
    ["launch", "hint", "undo", "restart", "leave"].forEach(function (name) {
      $(name + "-button").addEventListener("click", function () {
        if (name === "restart" && desk() && desk().stops.length > 2) {
          A.askThen("orbital-postmaster-restart", "Empty this plan and start the round again?", "Empty the plan", function () { send({ action: "restart" }); });
        } else send({ action: name });
      });
    });
    $("replay-step-button").addEventListener("click", function () { stopPlaying(); step(1); });
    $("replay-back-button").addEventListener("click", function () { stopPlaying(); step(-1); });
    $("replay-play-button").addEventListener("click", togglePlay);
    $("replay-skip-button").addEventListener("click", function () {
      stopPlaying();
      step(replay.data.frames.length);
      $("report-title").focus({ preventScroll: true });
      reveal($("replay-report"), "nearest");
    });
    $("replay-close-button").addEventListener("click", A.closeReplay);
    $("reroute-button").addEventListener("click", function () {
      var keep = +$("reroute-button").getAttribute("data-keep");
      A.closeReplay();
      send({ action: "cut", keep: keep });
    });
    document.addEventListener("keydown", onKey);
  };
  A.renderers.push(renderDesk);
})();
