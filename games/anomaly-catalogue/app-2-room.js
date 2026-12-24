/* Anomaly Catalogue, part 2: the two frames, the crosshair, Look closer, the filing note and the list view. Glue only: a tap is sent to the engine in drawing
   units (360 by 270) and the engine says whether anything is there. */
(function () {
  "use strict";

  var A = window.AnomalyCatalogueApp;
  var $ = A.$, el = A.el, setText = A.setText;
  var SIDE_KEY = "anomaly-catalogue-side";
  var W = 360, H = 270;
  var showing = "now";          // which frame is on screen when flipping
  var side = null;              // both frames at once
  var lensMode = false;
  var lens = null;              // {box, frame} while a magnified view is open
  var cursor = { x: W / 2, y: H / 2 };
  var roomShown = "";
  var noteShown = "";

  function sideDefault() {
    var stored = A.lsGet(SIDE_KEY);
    if (stored === "true" || stored === "false") return stored === "true";
    return window.innerWidth >= 900;
  }

  function svgOf(body, box, label) {
    var view = box ? box.join(" ") : "0 0 " + W + " " + H;
    return '<svg class="room-svg" viewBox="' + view + '" aria-hidden="true" focusable="false">' + body + '<g class="cursor"></g></svg>' + (label || "");
  }

  function drawCursor(frame) {
    var g = frame.querySelector(".cursor");
    if (!g) return;
    var on = document.activeElement === frame && frame.matches(":focus-visible");
    g.innerHTML = on ? '<g stroke="#ffd666" stroke-width="2.5" fill="none"><circle cx="' + cursor.x + '" cy="' + cursor.y + '" r="12"/><path d="M' +
      (cursor.x - 20) + " " + cursor.y + "h16M" + (cursor.x + 4) + " " + cursor.y + "h16M" + cursor.x + " " + (cursor.y - 20) + "v16M" + cursor.x + " " +
      (cursor.y + 4) + 'v16"/></g>' : "";
  }

  function paintFrame(key) {
    var frame = document.querySelector('#frames .frame[data-frame="' + key + '"]');
    var body = A.view.room.frames[key];
    if (frame.dataset.body !== body) {
      frame.dataset.body = body;
      frame.innerHTML = svgOf(body);
    }
    drawCursor(frame);
  }

  function layoutFrames() {
    $("figure-last").hidden = !side && showing !== "last";
    $("figure-now").hidden = !side && showing !== "now";
    $("frames").classList.toggle("both", Boolean(side));
    $("compare-button").hidden = Boolean(side);
    setText($("compare-button"), showing === "now" ? "Show Last Survey" : "Show Now");
    $("side-button").setAttribute("aria-pressed", String(Boolean(side)));
    $("lens-button").setAttribute("aria-pressed", String(lensMode));
  }

  function renderRoom() {
    var room = A.view.room;
    if (room.id !== roomShown) {
      roomShown = room.id;
      showing = "now";
      lens = null;
      cursor = { x: W / 2, y: H / 2 };
    }
    setText($("room-kicker"), "Floor " + room.floor + ", " + room.floor_name);
    setText($("room-title"), "Room " + room.number + ": " + room.name);
    setText($("left-line"), room.left);
    $("left-line").classList.toggle("done", room.surveyed);
    setText($("status"), A.view.message);
    if (side === null) side = sideDefault();
    paintFrame("last");
    paintFrame("now");
    layoutFrames();
    renderLens();
    renderNote();
    renderList("last");
    renderList("now");
  }

  function renderLens() {
    var card = $("lens-card");
    if (A.view.lens) {
      lens = { box: A.view.lens, frame: A.lensFrame || "now" };
      delete A.view.lens;          // taken once, so closing the lens stays closed
    }
    card.hidden = !lens;
    if (!lens) return;
    var sig = lens.frame + lens.box.join() + A.view.room.frames[lens.frame];
    var view = $("lens-view");
    if (view.dataset.body !== sig) {
      view.dataset.body = sig;
      view.setAttribute("data-frame", lens.frame);
      view.innerHTML = svgOf(A.view.room.frames[lens.frame], lens.box);
    }
    setText($("lens-frame-name"), "(" + (lens.frame === "now" ? "Now" : "Last Survey") + ")");
  }

  function renderNote() {
    var pending = A.view.room.pending;
    var card = $("file-card");
    card.hidden = !pending;
    if (!pending) { noteShown = ""; return; }
    setText($("file-note"), pending.note);
    var holder = $("kind-buttons");
    if (A.changed(holder, pending.id + pending.kinds.map(function (k) { return k.id; }).join())) {
      pending.kinds.forEach(function (kind, i) {
        var b = el("button", "kind-btn");
        b.type = "button";
        b.setAttribute("data-kind", kind.id);
        b.appendChild(el("strong", null, (i + 1) + ". " + kind.name));
        b.appendChild(el("span", "kind-meaning", kind.meaning));
        holder.appendChild(b);
      });
    }
    setText($("file-answer-line"), A.view.ok || A.lastAction !== "file" ? "What kind is it? A wrong kind costs nothing." : "Not that, try another.");
    if (noteShown !== pending.id) {
      noteShown = pending.id;
      var first = holder.querySelector("button");
      if (first) {
        if (document.documentElement.getAttribute("data-layout") !== "pc") card.scrollIntoView({ block: "nearest" });
        first.focus({ preventScroll: true });
      }
    }
  }

  function renderList(key) {
    var list = $("list-" + key);
    var rows = A.view.room.lists[key];
    var had = list.contains(document.activeElement) && document.activeElement.getAttribute("data-key");
    if (!A.changed(list, A.view.room.id + JSON.stringify(rows))) return;
    rows.forEach(function (row) {
      var li = el("li");
      var b = el("button", "list-item" + (row.filed ? " filed" : ""), (row.filed ? "✓ Filed. " : "") + row.text);
      b.type = "button";
      b.setAttribute("data-key", row.key);
      b.setAttribute("data-frame", key);
      li.appendChild(b);
      list.appendChild(li);
    });
    if (had) { var again = list.querySelector('[data-key="' + had + '"]'); if (again) again.focus({ preventScroll: true }); }
  }

  // ---- taps -----------------------------------------------------------------------------------------------------------------------------------------
  function toRoom(svg, e) {
    var pt = svg.createSVGPoint();
    pt.x = e.clientX;
    pt.y = e.clientY;
    var p = pt.matrixTransform(svg.getScreenCTM().inverse());
    return { x: Math.round(Math.max(0, Math.min(W, p.x)) * 10) / 10, y: Math.round(Math.max(0, Math.min(H, p.y)) * 10) / 10 };
  }

  function lookCloser(frameKey, at) {
    A.lensFrame = frameKey;
    A.send({ action: "lens", x: at.x, y: at.y });
    if (lens && document.documentElement.getAttribute("data-layout") !== "pc") $("lens-card").scrollIntoView({ block: "nearest" });
  }

  function tapAt(at) {
    var before = A.view.totals.entries;
    A.send({ action: "tap", x: at.x, y: at.y });
    return before;
  }

  function flip() {
    if (side) return;
    showing = showing === "now" ? "last" : "now";
    A.send({ action: "compare" });
    A.announce("Showing " + (showing === "now" ? "Now" : "Last Survey"));
  }

  function fileAs(kind) {
    var surveyed = A.view.room.surveyed;
    var reply = A.send({ action: "file", kind: kind });
    if (!reply || !reply.ok) return;
    if (reply.room.surveyed && !surveyed) A.sound("level_complete");
    var back = lens ? $("lens-view") : document.querySelector('#frames .frame[data-frame="' + (side ? "now" : showing) + '"]');
    if (back) back.focus({ preventScroll: true });
  }

  function closeNote() { A.send({ action: "close" }); }

  function step(delta) {
    var rooms = [];
    A.view.floors.forEach(function (f) { if (f.open) rooms = rooms.concat(f.rooms); });
    var at = rooms.map(function (r) { return r.id; }).indexOf(A.view.room.id);
    var next = rooms[(at + delta + rooms.length) % rooms.length];
    if (next) A.send({ action: "room", id: next.id });
  }

  function wireFrame(frame) {
    var hold = null, held = false, start = null;
    function cancel() { if (hold) clearTimeout(hold); hold = null; }
    frame.addEventListener("pointerdown", function (e) {
      held = false;
      start = { x: e.clientX, y: e.clientY };
      var svg = frame.querySelector("svg");
      if (!svg || frame.id === "lens-view") return;
      var at = toRoom(svg, e);
      cancel();
      // Holding still on a spot opens the lens there, the same as the Look closer button.
      hold = setTimeout(function () { held = true; lookCloser(frame.getAttribute("data-frame"), at); }, 550);
    });
    frame.addEventListener("pointermove", function (e) {
      if (start && Math.abs(e.clientX - start.x) + Math.abs(e.clientY - start.y) > 10) cancel();
    });
    ["pointerup", "pointercancel", "pointerleave"].forEach(function (name) { frame.addEventListener(name, cancel); });
    frame.addEventListener("contextmenu", function (e) { if (held) e.preventDefault(); });
    frame.addEventListener("click", function (e) {
      var svg = frame.querySelector("svg");
      if (!svg || held) { held = false; return; }
      var at = toRoom(svg, e);
      cursor = { x: at.x, y: at.y };
      if (lensMode && frame.id !== "lens-view") lookCloser(frame.getAttribute("data-frame"), at);
      else tapAt(at);
    });
    frame.addEventListener("keydown", function (e) {
      var moves = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };
      var key = frame.getAttribute("data-frame");
      if (moves[e.key]) {
        var far = e.shiftKey ? 36 : 12;
        cursor.x = Math.max(6, Math.min(W - 6, cursor.x + moves[e.key][0] * far));
        cursor.y = Math.max(6, Math.min(H - 6, cursor.y + moves[e.key][1] * far));
        drawCursor(frame);
        e.preventDefault();
      } else if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        if (lensMode && frame.id !== "lens-view") lookCloser(key, cursor); else tapAt(cursor);
      } else if (e.key === "l" || e.key === "L") {
        e.preventDefault();
        lookCloser(key, cursor);
      }
    });
    frame.addEventListener("focus", function () { drawCursor(frame); });
    frame.addEventListener("blur", function () { drawCursor(frame); });
  }

  A.wireRoom = function () {
    Array.prototype.forEach.call(document.querySelectorAll("#room-panel .frame"), wireFrame);
    $("compare-button").addEventListener("click", flip);
    $("side-button").addEventListener("click", function () {
      side = !side;
      A.lsSet(SIDE_KEY, String(side));
      layoutFrames();
    });
    $("lens-button").addEventListener("click", function () {
      lensMode = !lensMode;
      if (!lensMode) lens = null;
      layoutFrames();
      if (A.view) renderLens();
      A.announce(lensMode ? "Look closer is on. Choose a spot in a frame." : "Look closer is off.");
    });
    $("lens-close-button").addEventListener("click", function () {
      lens = null;
      lensMode = false;
      layoutFrames();
      renderLens();
      $("lens-button").focus();
    });
    $("kind-buttons").addEventListener("click", function (e) {
      var b = e.target.closest("[data-kind]");
      if (b) fileAs(b.getAttribute("data-kind"));
    });
    $("file-close-button").addEventListener("click", closeNote);
    $("list-view").addEventListener("click", function (e) {
      var b = e.target.closest("[data-key]");
      if (b) A.send({ action: "spot", key: b.getAttribute("data-key"), frame: b.getAttribute("data-frame") });
    });
    $("prev-button").addEventListener("click", function () { step(-1); });
    $("forward-button").addEventListener("click", function () { step(1); });
    $("next-button").addEventListener("click", function () { A.send({ action: "next" }); });
    document.addEventListener("keydown", function (e) {
      if (!A.view || e.ctrlKey || e.metaKey || e.altKey) return;
      var tag = (e.target && e.target.tagName) || "";
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      if (document.querySelector("[role='alertdialog']:not([hidden]), #opening-screen, #tutorial-overlay")) return;
      var pending = A.view.room.pending;
      var n = Number(e.key);
      if (pending && n >= 1 && n <= pending.kinds.length) { e.preventDefault(); fileAs(pending.kinds[n - 1].id); return; }
      if (e.key === "Escape" && pending) { closeNote(); return; }
      if (e.key === "Escape" && lens) { $("lens-close-button").click(); return; }
      if (e.key === "c" || e.key === "C") flip();
      else if (e.key === "[") step(-1);
      else if (e.key === "]") step(1);
    });
  };
  A.renderers.push(renderRoom);
})();
