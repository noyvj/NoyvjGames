/* Night Cameras, part 2: the desk (the case sheet, the monitor, who is in view, the frame bar, the camera wall and the floor plan). Glue only. */
(function () {
  "use strict";

  var A = window.NightCamerasApp;
  var $ = A.$, el = A.el, button = A.button, changed = A.changed, setText = A.setText, send = A.send;

  function renderCase() {
    var c = A.view.case;
    setText($("case-kicker"), "Chapter " + c.chapter + ": " + c.chapter_name + " · " + c.area);
    setText($("case-title"), c.name);
    setText($("case-report"), c.report);
    var events = $("sheet-events");
    if (changed(events, c.id)) c.events.forEach(function (e) { events.appendChild(el("li", null, e.words)); });
    setText($("sheet-link"), c.link);
    setText($("sheet-window"), c.window);
    var actors = $("sheet-actors");
    if (changed(actors, c.id)) {
      c.actors.forEach(function (a) {
        var li = el("li", "actor actor-" + a.id);
        var mark = el("span", "actor-icon");
        mark.innerHTML = a.icon;
        li.appendChild(mark);
        var body = el("div");
        body.appendChild(el("strong", null, a.name + ", " + a.role));
        a.lines.forEach(function (line) { body.appendChild(el("p", "note", line)); });
        li.appendChild(body);
        actors.appendChild(li);
      });
    }
  }

  function renderScreen() {
    var s = A.view.screen, screen = $("screen");
    var sig = A.view.case.id + "|" + s.n + "|" + A.view.frame;
    if (changed(screen, sig)) {
      if (!s.n) {
        screen.appendChild(el("p", "screen-empty", "Pick a camera to look through."));
      } else {
        screen.innerHTML = s.shots.join("");
        screen.querySelectorAll(".person").forEach(function (g) {
          g.addEventListener("click", function () { send({ action: "note", who: g.getAttribute("data-who") }); });
        });
      }
      screen.classList.remove("fresh");
      void screen.offsetWidth;
      screen.classList.add("fresh");
    }
    setText($("screen-words"), s.words);
    var view = $("in-view");
    if (changed(view, sig + "|" + Object.keys(A.view.marks).length)) {
      s.people.forEach(function (p) {
        var key = p.who + "|" + A.view.frame + "|" + p.room;
        var noted = A.view.marks[key] === 1;
        var b = button("note-person", (noted ? "✓ Noted: " : "Note: ") + p.name + " in the " + p.room_name, function () {
          send(noted ? { action: "mark", who: p.who, t: A.view.frame, room: p.room, mark: 0 } : { action: "note", who: p.who });
        });
        b.setAttribute("data-focus", "note-" + p.who);
        b.setAttribute("aria-pressed", String(noted));
        view.appendChild(b);
      });
    }
  }

  function renderFrames() {
    var row = $("frame-row");
    if (!row.children.length) {
      A.view.times.forEach(function (time, i) {
        var b = button("frame-button", time, function () { send({ action: "frame", t: i + 1 }); });
        b.setAttribute("data-testid", "night-cameras-frame-" + (i + 1));
        b.setAttribute("aria-label", "Frame " + (i + 1) + ", " + time);
        row.appendChild(b);
      });
    }
    Array.prototype.forEach.call(row.children, function (b, i) { b.setAttribute("aria-pressed", String(i + 1 === A.view.frame)); });
  }

  function renderWall() {
    var wall = $("camera-wall");
    var sig = JSON.stringify([A.view.case.id, A.view.cameras]);
    if (changed(wall, sig)) {
      A.view.cameras.forEach(function (c) {
        var b = button("camera-button" + (c.watched ? " watched" : ""), "", function () { send({ action: "watch", n: c.n }); });
        b.setAttribute("data-testid", "night-cameras-camera-" + c.n);
        b.setAttribute("data-focus", "cam-" + c.n);
        b.setAttribute("data-n", c.n);
        b.appendChild(el("span", "camera-number", (c.watched ? "✓ " : "") + "Cam " + c.n));
        b.appendChild(el("span", "camera-name", c.name));
        if (c.note) b.appendChild(el("span", "camera-note", c.note));
        wall.appendChild(b);
      });
    }
    Array.prototype.forEach.call(wall.children, function (b) { b.setAttribute("aria-pressed", String(Number(b.getAttribute("data-n")) === A.view.cam)); });
  }

  function renderPlan() {
    var holder = $("plan-holder");
    if (changed(holder, A.view.case.id + "|" + A.view.cam)) holder.innerHTML = A.view.plan;
  }

  function renderStatus() {
    var line = $("status");
    setText(line, A.view.message || "");
    line.classList.toggle("refused", A.view.ok === false);
  }

  A.wireDesk = function () {
    $("frame-back-button").addEventListener("click", function () { send({ action: "frame_step", by: -1 }); });
    $("frame-next-button").addEventListener("click", function () { send({ action: "frame_step", by: 1 }); });
    document.addEventListener("keydown", function (event) {
      if (!A.engine || event.ctrlKey || event.metaKey || event.altKey) return;
      var tag = event.target && event.target.tagName;
      if (tag === "INPUT" || tag === "SELECT" || tag === "TEXTAREA") return;
      if (document.querySelector("[role='dialog']:not([hidden]), #confirm-dialog-overlay:not([hidden])")) return;
      var key = event.key;
      if (key >= "1" && key <= "8") send({ action: "watch", n: Number(key) });
      else if (key === "ArrowLeft" || key === "ArrowRight") {
        if (event.target && event.target.closest && event.target.closest("#notes-scroll")) return;
        event.preventDefault();
        send({ action: "frame_step", by: key === "ArrowLeft" ? -1 : 1 });
      } else if (key === "[" || key === "]") send({ action: "step", by: key === "[" ? -1 : 1 });
      else if (key === "n" || key === "N") send({ action: "next" });
      else if (key === "h" || key === "H") send({ action: "hint" });
    });
  };
  A.renderers.push(renderCase, renderScreen, renderFrames, renderWall, renderPlan, renderStatus);
})();
