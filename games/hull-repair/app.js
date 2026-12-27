/* Hull Repair view: glue only. The engine (game.py and its modules) holds every rule; this file draws what handle()
   returns, turns a finger or the keyboard into begin / move / end requests, and forwards what the player does. No game
   logic lives here. */
(function () {
  "use strict";
  var DIFF_GAME = "hull-repair";
  var DIFF_TEXT = {
    easy: "The first hint press opens the nudge and the hint together, and the hint shows twice as much of the starting line.",
    normal: "The game as designed: a nudge, then a hint, then the answer.",
    hard: "No answer step: the nudge and the hint are all the help there is. Boards are restored exactly the same way on every difficulty.",
  };
  var ENGINE_MODULES = ["rules.py", "play.py", "boards_dock.py", "boards_crew.py", "boards_engineering.py", "boards_life.py", "boards_core.py", "boards.py", "progress.py", "render.py", "hints.py", "logbook.py", "achievements.py", "info.py"];
  var STORE_KEY = "hull-repair:state";
  var BACKUP_KEY = "hull-repair:state-backup";
  var GLYPHS = { circle: "●", square: "■", triangle: "▲", diamond: "◆", hexagon: "⬢", pentagon: "⬟", cross: "✚", star: "★" };

  // ---- haptics (optional, respects reduced-motion and effects settings) ----------------------------
  var HR_Haptics = (function () {
    var TICK_MS = 10;
    var CONNECT_MS = [20, 30, 20];
    function canVibrate() {
      return typeof navigator !== "undefined" && "vibrate" in navigator &&
             document.documentElement.getAttribute("data-reduced-motion") !== "true" &&
             document.documentElement.getAttribute("data-effects") !== "off";
    }
    return {
      tick: function (cells) {          // one soft tick for every cell the line moved over, at most six
        if (!canVibrate()) return;
        var pattern = [TICK_MS];
        for (var i = 1; i < Math.min(cells || 1, 6); i++) pattern.push(30, TICK_MS);
        navigator.vibrate(pattern);
      },
      connect: function () { if (canVibrate()) navigator.vibrate(CONNECT_MS); }
    };
  })();

  var $ = function (id) { return document.getElementById(id); };
  var thumbUndo = null;
  var engine = null;
  var view = null;
  var boardId = null;
  var drag = null;          // {last: [x, y], active: bool} while a pointer is down
  var mapZoom = null;       // the station map's zoom and pan (R4-HRPC-1)
  var boardZoom = null;     // pinch zoom on the board (R4-HRMO-3)
  var MAP_HINT = "Point at a room to read its state. Drag to move around a zoomed map.";
  var kbd = { x: 0, y: 0, holding: false, line: "" };

  function lsGet(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function lsSet(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* convenience only */ } }
  function setText(node, text) { if (node.textContent !== text) node.textContent = text; }
  function announce(text) {
    var live = $("announce");
    live.textContent = "";
    setTimeout(function () { live.textContent = text; }, 40);
  }
  function el(tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  }
  function showToast(text) {
    var t = $("toast");
    t.textContent = text;
    t.classList.toggle("on", Boolean(text));
  }
  function plural(n, one, many) { return n + " " + (n === 1 ? one : many); }

  // ---- panels --------------------------------------------------------------------------------------
  function wirePanelToggle(buttonId, panelId) {
    $(buttonId).addEventListener("click", function () {
      $(panelId).hidden = !$(panelId).hidden;
      $(buttonId).setAttribute("aria-expanded", String(!$(panelId).hidden));
    });
  }
  function renderAbout() {
    var about = view.about;
    if (!about || $("pledge-list").dataset.done) return;
    $("pledge-list").dataset.done = "1";
    setText($("info-page-framing"), about.framing);
    setText($("pledge-heading"), about.pledge_heading);
    setText($("how-heading"), about.how_heading);
    about.pledge.forEach(function (line) { $("pledge-list").appendChild(el("li", null, line)); });
    about.how.forEach(function (line) { $("how-list").appendChild(el("li", null, line)); });
  }
  function renderChangelog(entries) {
    var holder = $("changelog-entries");
    holder.textContent = "";
    entries.forEach(function (entry) {
      var row = el("article", "changelog-entry");
      row.appendChild(el("div", "changelog-date", entry.date));
      row.appendChild(el("p", "changelog-text", entry.entry));
      holder.appendChild(row);
    });
    document.querySelector("#changelog-toggle-button .btn-long").textContent = "What's New (" + entries.length + ")";
  }
  function loadChangelog() {
    return fetch("changelog.json").then(function (r) { return r.text(); }).then(function (text) {
      window.CHANGELOG_JSON = text;
      var data = JSON.parse(text);
      var list = Array.isArray(data) ? data : (data && data.changelog) || [];
      renderChangelog(list.slice().sort(function (a, b) { return a.date < b.date ? 1 : -1; }));
    }).catch(function () { renderChangelog([]); });
  }

  // ---- stats ---------------------------------------------------------------------------------------
  function bumpStat(id, value) {
    var node = $(id);
    var next = String(value);
    if (node.textContent === next) return;
    var had = node.dataset.seen === "1";
    node.textContent = next;
    node.dataset.seen = "1";
    if (had) {
      node.classList.remove("bump");
      void node.offsetWidth;
      node.classList.add("bump");
    }
  }
  function renderStats() {
    bumpStat("stat-patched", view.totals.patched + "/" + view.totals.rooms);
    bumpStat("stat-restored", view.totals.restored + "/" + view.totals.rooms);
    bumpStat("stat-laid", view.tally.laid);
    bumpStat("stat-empty", view.board.empty + "/" + view.board.cells);
    bumpStat("stat-erased", view.tally.erased);
    bumpStat("stat-undos", view.tally.undos);
    bumpStat("stat-hints", view.tally.hints);
  }

  // ---- board zoom and pan (LA-13 shared design). Only the SVG's viewBox changes: the engine's markup, the
  // getScreenCTM tap maths and every test that reads the SVG stay as they are. The zoom survives a redraw
  // because apply() runs again after every innerHTML replacement; nothing is saved. One pointer (mouse, or a
  // finger on a zoomed board) pans after 6 px; two fingers pinch through touch events, whose preventDefault
  // stops the browser's own scroll or zoom for that gesture only.
  function makeBoardZoom(holder, opts) {
    var MAX = opts.max || 6;
    var z = 1, cx = null, cy = null, pointers = 0, pinch = null, drag = null, gestured = false;
    function svg() { return holder.querySelector("svg"); }
    function base(s) {
      if (!s.dataset.baseViewBox) s.dataset.baseViewBox = s.getAttribute("viewBox");
      var b = s.dataset.baseViewBox.split(/[\s,]+/).map(Number);
      return { x: b[0], y: b[1], w: b[2], h: b[3] };
    }
    function apply() {
      var s = svg();
      if (!s || !(s.dataset.baseViewBox || s.getAttribute("viewBox"))) return;
      var b = base(s), w = b.w / z, h = b.h / z;
      if (cx === null) { cx = b.x + b.w / 2; cy = b.y + b.h / 2; }
      cx = Math.min(Math.max(cx, b.x + w / 2), b.x + b.w - w / 2);
      cy = Math.min(Math.max(cy, b.y + h / 2), b.y + b.h - h / 2);
      s.setAttribute("viewBox", [cx - w / 2, cy - h / 2, w, h].map(function (v) { return Math.round(v * 1000) / 1000; }).join(" "));
      holder.classList.toggle("zoomed", z > 1.001);
      if (opts.onChange) opts.onChange(z);
    }
    function toUser(clientX, clientY) {
      var s = svg(), m = s && s.getScreenCTM();
      if (!m) return null;
      var p = s.createSVGPoint();
      p.x = clientX;
      p.y = clientY;
      return p.matrixTransform(m.inverse());
    }
    function zoomTo(nz, clientX, clientY) {
      if (!svg()) return;
      nz = Math.min(Math.max(nz, 1), MAX);
      if (cx === null) apply();
      var p = clientX === undefined ? null : toUser(clientX, clientY);
      if (p) { cx = p.x + (cx - p.x) * z / nz; cy = p.y + (cy - p.y) * z / nz; }
      z = nz;
      apply();
    }
    function panBy(dxPx, dyPx) {
      var s = svg(), m = s && s.getScreenCTM();
      if (!m || z <= 1.001) return;
      cx -= dxPx / m.a;
      cy -= dyPx / m.d;
      apply();
    }
    function fit() { z = 1; cx = null; apply(); }
    var swallowClick = false;   // set when a pan or a pinch ends: the click that follows must not also tap the board
    function swallowNextClick() { gestured = false; swallowClick = true; }
    holder.addEventListener("click", function (ev) {
      if (!swallowClick) return;
      swallowClick = false;
      ev.stopImmediatePropagation();
      ev.preventDefault();
    }, true);
    holder.addEventListener("pointerdown", function (e) {
      swallowClick = false;   // a new press: a gesture that ended without a click leaves nothing behind
      if (e.pointerType === "mouse" && e.button !== 0) return;
      pointers += 1;
      drag = pointers === 1 && !(opts.blockPan && opts.blockPan(e)) ? { id: e.pointerId, x: e.clientX, y: e.clientY, moved: false } : null;
    });
    holder.addEventListener("pointermove", function (e) {
      if (!drag || drag.id !== e.pointerId || pinch || z <= 1.001) return;
      var dx = e.clientX - drag.x, dy = e.clientY - drag.y;
      if (!drag.moved && Math.abs(dx) + Math.abs(dy) < 6) return;
      if (!drag.moved) {
        drag.moved = true;
        gestured = true;
        try { holder.setPointerCapture(e.pointerId); } catch (err) { /* synthetic events have no active pointer */ }
      }
      panBy(dx, dy);
      drag.x = e.clientX;
      drag.y = e.clientY;
    });
    function pointerEnd(e) {
      pointers = Math.max(0, pointers - 1);
      if (drag && drag.id === e.pointerId) drag = null;
      if (!pointers && !pinch && gestured) swallowNextClick();
    }
    holder.addEventListener("pointerup", pointerEnd);
    holder.addEventListener("pointercancel", pointerEnd);
    function two(e) {
      var a = e.touches[0], b = e.touches[1];
      return { d: Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY) || 1, m: { x: (a.clientX + b.clientX) / 2, y: (a.clientY + b.clientY) / 2 } };
    }
    holder.addEventListener("touchstart", function (e) {
      if (e.touches.length !== 2) return;
      var t = two(e);
      pinch = { d: t.d, z: z, m: t.m, m0: t.m, on: false };
      drag = null;
      if (opts.onPinchStart) opts.onPinchStart();   // the game drops whatever the first finger had started
    }, { passive: true });
    holder.addEventListener("touchmove", function (e) {
      if (!pinch || e.touches.length !== 2) return;
      e.preventDefault();   // two fingers: no page scroll or browser zoom while they are down
      var t = two(e);
      if (!pinch.on && Math.abs(t.d - pinch.d) < 12 && Math.hypot(t.m.x - pinch.m0.x, t.m.y - pinch.m0.y) < 12) return;   // still a two-finger tap
      pinch.on = true;
      zoomTo(pinch.z * t.d / pinch.d, t.m.x, t.m.y);
      panBy(t.m.x - pinch.m.x, t.m.y - pinch.m.y);
      pinch.m = t.m;
      gestured = true;
    }, { passive: false });
    function touchEnd(e) {
      if (e.touches.length < 2) pinch = null;
      if (!e.touches.length && gestured) swallowNextClick();
    }
    holder.addEventListener("touchend", touchEnd);
    holder.addEventListener("touchcancel", touchEnd);
    holder.addEventListener("wheel", function (e) {
      if (!svg() || (opts.wheelNeedsCtrl && opts.wheelNeedsCtrl() && !e.ctrlKey && !e.metaKey)) return;
      e.preventDefault();
      zoomTo(z * (e.deltaY < 0 ? 1.25 : 0.8), e.clientX, e.clientY);
    }, { passive: false });
    if (!opts.noDblclick) holder.addEventListener("dblclick", function (e) { if (z > 1.001) { e.preventDefault(); fit(); } });
    window.addEventListener("beforeprint", fit);
    function show(node) {   // pan until this shape is in view (keyboard focus, keyboard cursor)
      var s = svg();
      if (!s || !node || z <= 1.001) return;
      var h = s.getBoundingClientRect(), r = node.getBoundingClientRect();
      if (r.left >= h.left && r.right <= h.right && r.top >= h.top && r.bottom <= h.bottom) return;
      panBy(h.left + h.width / 2 - (r.left + r.width / 2), h.top + h.height / 2 - (r.top + r.height / 2));
    }
    return {
      apply: apply, fit: fit, panBy: panBy, show: show,
      zoomBy: function (f) { zoomTo(z * f); },
      level: function () { return z; },
    };
  }

  // ---- the board -------------------------------------------------------------------------------------
  function boardSvg() { return $("board-holder").querySelector("svg"); }
  function renderBoard() {
    var b = view.board;
    if (b.svg) {
      $("board-holder").innerHTML = b.svg;
      if (boardZoom) boardZoom.fit();
      boardId = b.id;
      kbd = { x: Math.min(kbd.x, b.w - 1), y: Math.min(kbd.y, b.h - 1), holding: false, line: "" };
      placeCursor(false);
      $("result-card").hidden = true;
    }
    var layer = boardSvg() && boardSvg().querySelector("#hr-lines");
    if (layer && layer.dataset.sig !== view.layer) {
      layer.dataset.sig = view.layer;
      layer.innerHTML = view.layer;
    }
    setText($("board-chapter"), b.chapter + " · room " + b.number + " of " + b.of + " · " + b.w + " by " + b.h);
    setText($("board-heading"), b.name);
    var note = $("board-new");
    note.hidden = !b.new;
    setText(note, b.new ? "New on this deck. " + b.new : "");
    var words = $("words-lines");
    if (words.dataset.sig !== b.id) {
      words.dataset.sig = b.id;
      words.textContent = "";
      b.words.forEach(function (l) { words.appendChild(el("li", null, l)); });
    }
    var joined = b.lines.filter(function (l) { return l.state === "connected"; }).length;
    setText($("board-line"), "Lines joined " + joined + "/" + b.lines.length + " · cells still empty " + b.empty);
    renderChips();
    $("undo-button").disabled = !view.can_undo;
    document.documentElement.setAttribute("data-board-status", b.status_name);
  }
  function renderChips() {
    var ul = $("line-chips");
    var pc = document.documentElement.getAttribute("data-layout") === "pc";
    var sig = view.board.id + view.board.lines.map(function (l) { return l.c + l.state + (l.locked ? "L" : ""); }).join("");
    if (ul.dataset.sig === sig) return;
    ul.dataset.sig = sig;
    ul.textContent = "";
    view.board.lines.forEach(function (l) {
      var li = el("li");
      var b = el("button", l.state === "connected" ? "joined" : "");
      b.type = "button";
      b.className += " hr-c-" + l.c;
      b.dataset.testid = "hull-repair-line-" + l.c;
      var g = el("span", "glyph", GLYPHS[l.shape]);
      g.setAttribute("aria-hidden", "true");
      b.appendChild(g);
      b.appendChild(el("span", null, l.c + " " + l.name));
      b.appendChild(el("span", "state", l.state === "connected" ? "joined" : (l.state === "drawing" ? "drawing" : "open")));
      b.setAttribute("aria-label", l.name + " line, letter " + l.c + ", " + (l.state === "connected" ? "joined" : l.state === "drawing" ? "not finished" : "not started") + ". Press to clear this line.");
      b.addEventListener("click", function () { send({ action: "clear_line", line: l.c }); });
      li.appendChild(b);
      if (pc && (l.state === "connected" || l.locked)) {          // R4-HRPC-3: the same lock as right-click or L
        var lock = el("button", "lock-btn", l.locked ? "🔒 Locked" : "🔓 Lock");
        lock.type = "button";
        lock.id = "lock-" + l.c;
        lock.setAttribute("aria-pressed", String(Boolean(l.locked)));
        lock.setAttribute("aria-label", "Lock the " + l.name + " line so nothing can cut it");
        lock.addEventListener("click", function () {
          send({ action: "lock", line: l.c });
          var again = document.getElementById("lock-" + l.c);
          if (again) again.focus();
        });
        li.appendChild(lock);
      }
      ul.appendChild(li);
    });
  }
  function renderResult() {
    var r = view.result;
    var card = $("result-card");
    if (!r) { card.hidden = true; return; }
    card.hidden = false;
    card.className = "result-card " + r.status_name;
    if (r.status === 2) {
      setText($("result-title"), "Room restored");
      setText($("result-text"), "Every line is joined and every cell is covered." + (r.first ? " The room is back on." : ""));
    } else {
      setText($("result-title"), "Room patched");
      setText($("result-text"), "Every line is joined. " + plural(r.empty, "cell is", "cells are") + " still empty: cover them all to restore this room." + (r.first ? " The room is back on, dimly." : ""));
    }
    var log = $("result-log");
    log.hidden = !(r.first && r.log);
    setText(log, r.log ? "Log, " + r.room + ": " + r.log : "");
    var next = $("next-button");
    next.hidden = !r.next;
    if (r.next) setText(next, "Next room: " + r.next_name);

    var oneMore = $("one-more-button");
    oneMore.hidden = !r.next;
    if (r.next) oneMore.setAttribute("aria-label", "One more board: " + r.next_name);
  }
  // R4-HRMO-4: on a phone the station is a vertical scroll of decks with a small picture of every room.
  var phoneQuery = window.matchMedia ? window.matchMedia("(max-width: 640px)") : null;
  function onPhone() { return Boolean(phoneQuery && phoneQuery.matches) && document.documentElement.getAttribute("data-layout") !== "pc"; }
  function fillThumbs() {
    if (!engine || !onPhone() || $("rooms-panel").hidden) return;
    var thumbs = JSON.parse(engine.handle(JSON.stringify({ action: "thumbs" }))).thumbs;
    Array.prototype.forEach.call(document.querySelectorAll("#rooms-body .room-thumb"), function (span) {
      span.innerHTML = thumbs[span.getAttribute("data-id")] || "";
    });
  }
  function deckJump(holder, decks) {
    var nav = el("nav", "deck-jump");
    nav.setAttribute("aria-label", "Jump to a deck");
    decks.forEach(function (c) {
      var b = el("button", null, c.name);
      b.type = "button";
      b.addEventListener("click", function () {
        var to = document.getElementById("deck-" + c.id);
        if (to) { to.scrollIntoView({ block: "start" }); to.focus({ preventScroll: true }); }
      });
      nav.appendChild(b);
    });
    holder.appendChild(nav);
  }
  function renderRooms() {
    var holder = $("rooms-body");
    var phone = onPhone();
    var sig = (phone ? "p" : "w") + JSON.stringify(view.rooms.map(function (c) { return c.rooms.map(function (r) { return r.status + (r.current ? "c" : ""); }); }));
    if (holder.dataset.sig === sig) return;
    holder.dataset.sig = sig;
    holder.textContent = "";
    if (phone) deckJump(holder, view.rooms.filter(function (c) { return c.total; }));
    view.rooms.forEach(function (c) {
      if (!c.total) return;
      var sec = el("section", "chapter");
      sec.id = "deck-" + c.id;
      sec.tabIndex = -1;
      sec.appendChild(el("h3", null, c.name + " (" + c.patched + "/" + c.total + " patched, " + c.restored + " restored)"));
      sec.appendChild(el("p", "note", c.blurb));
      var ul = el("ul", "room-grid");
      c.rooms.forEach(function (r) {
        var li = el("li");
        var b = el("button", "room-btn s" + r.status + (r.current ? " current" : ""));
        b.type = "button";
        b.dataset.testid = "hull-repair-room-" + r.id;
        if (phone) {
          var thumb = el("span", "room-thumb");
          thumb.setAttribute("data-id", r.id);
          b.appendChild(thumb);
        }
        b.appendChild(el("span", "rname", r.number + ". " + r.name));
        b.appendChild(el("span", "rmeta", r.status_name.charAt(0).toUpperCase() + r.status_name.slice(1) + " · " + r.size + " · " + plural(r.lines, "line", "lines")));
        b.setAttribute("aria-label", r.number + ", " + r.name + ". " + (r.status_name + ", " + r.size + ", " + plural(r.lines, "line", "lines")) + (r.current ? ". Current room" : ""));
        b.addEventListener("click", function () {
          send({ action: "pick", board: r.id });
          $("rooms-panel").hidden = true;
          $("rooms-toggle-button").setAttribute("aria-expanded", "false");
          var anchor = $("board-panel");
          if (anchor.scrollIntoView) anchor.scrollIntoView({ block: "start" });
        });
        li.appendChild(b);
        ul.appendChild(li);
      });
      sec.appendChild(ul);
      holder.appendChild(sec);
    });
    fillThumbs();
  }
  function renderMap() {
    var holder = $("map-holder");
    if (holder.dataset.sig === view.map) return;
    holder.dataset.sig = view.map;
    holder.innerHTML = view.map;
    if (mapZoom) mapZoom.apply();
  }
  // R4-HRPC-1: zoom and pan the cutaway (wheel, drag, buttons, + - 0 keys) and read a room by pointing at it.
  function wireMapZoom() {
    var holder = $("map-holder");
    mapZoom = makeBoardZoom(holder, {
      max: 4,
      wheelNeedsCtrl: function () { return document.documentElement.getAttribute("data-layout") !== "pc"; },
      onChange: function (z) { $("map-fit-button").disabled = z <= 1.001; },
    });
    function read(e) {
      var room = e.target.closest ? e.target.closest(".hr-room[data-id]") : null;
      var t = room && room.querySelector("title");
      setText($("map-readout"), t ? t.textContent : MAP_HINT);
    }
    holder.addEventListener("mouseover", read);
    holder.addEventListener("focusin", function (e) { read(e); mapZoom.show(e.target); });
    holder.addEventListener("mouseleave", function () { setText($("map-readout"), MAP_HINT); });
    $("map-zoom-in-button").addEventListener("click", function () { mapZoom.zoomBy(1.4); });
    $("map-zoom-out-button").addEventListener("click", function () { mapZoom.zoomBy(1 / 1.4); });
    $("map-fit-button").addEventListener("click", function () { mapZoom.fit(); });
    $("rooms-panel").addEventListener("keydown", function (e) {
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.key === "+" || e.key === "=") mapZoom.zoomBy(1.4);
      else if (e.key === "-") mapZoom.zoomBy(1 / 1.4);
      else if (e.key === "0") mapZoom.fit();
      else return;
      e.preventDefault();
    });
  }
  function onMapClick(e) {
    var room = e.target.closest ? e.target.closest(".hr-room[data-id]") : null;
    if (!room) return;
    send({ action: "pick", board: room.getAttribute("data-id") });
    $("rooms-panel").hidden = true;
    $("rooms-toggle-button").setAttribute("aria-expanded", "false");
    var anchor = $("board-panel");
    if (anchor.scrollIntoView) anchor.scrollIntoView({ block: "start" });
  }
  var knownEarned = null;
  function renderAchievements() {
    var list = $("achievements-list");
    var earnedNow = [];
    var sig = view.achievements.map(function (a) { return a.id + a.have; }).join(",");
    if (list.dataset.sig !== sig) {
      list.dataset.sig = sig;
      list.textContent = "";
      view.achievements.forEach(function (a) {
        var li = el("li", a.earned ? "earned" : "");
        li.setAttribute("data-achievement-id", a.id);
        li.appendChild(el("span", "tick", a.earned ? "Earned" : a.have + "/" + a.need));
        var name = el("strong", null, " " + a.label + " ");
        name.setAttribute("data-achievement-label", "");
        li.appendChild(name);
        li.appendChild(el("span", null, a.description));
        list.appendChild(li);
      });
    }
    view.achievements.forEach(function (a) { if (a.earned) earnedNow.push(a.id); });
    $("achievements-toggle-button").textContent = "Achievements (" + earnedNow.length + "/" + view.achievements.length + ")";
    if (knownEarned !== null) {
      earnedNow.filter(function (id) { return knownEarned.indexOf(id) === -1; }).forEach(function (id) {
        var a = view.achievements.filter(function (x) { return x.id === id; })[0];
        showToast("Achievement unlocked: " + a.label + ".");
        announce("Achievement unlocked: " + a.label + ".");
      });
    }
    knownEarned = earnedNow;
  }
  function renderLog() {
    var found = view.log.filter(function (e) { return e.found; }).length;
    setText($("log-summary"), found + " of " + view.log.length + " log lines found. Each room you patch adds its line, in any order, and nothing here can be missed.");
    $("log-toggle-button").textContent = "Repair log (" + found + "/" + view.log.length + ")";
    var list = $("log-list");
    var sig = view.log.map(function (e) { return e.found ? "1" : "0"; }).join("");
    if (list.dataset.sig === sig) return;
    list.dataset.sig = sig;
    list.textContent = "";
    view.log.forEach(function (e) {
      var li = el("li", e.found ? "" : "missing");
      li.appendChild(el("span", "log-room", e.name));
      li.appendChild(document.createTextNode(" (" + e.deck + ")"));
      if (e.found) li.appendChild(el("p", "log-line story-text", e.line));
      else li.appendChild(el("p", "note", "Not found yet: patch this room to read its line."));
      list.appendChild(li);
    });
  }
  function renderGoalStrip() {
    var list = $("goals-list");
    var sig = view.goals.map(function (g) { return g.id + g.have; }).join(",");
    if (list.dataset.sig === sig) return;
    list.dataset.sig = sig;
    list.textContent = "";
    if (!view.goals.length) { list.appendChild(el("li", null, "Every goal you can reach right now is done. Pick any room to find the next one.")); return; }
    view.goals.forEach(function (g) {
      var li = el("li");
      li.appendChild(el("strong", null, g.label + ": "));
      li.appendChild(document.createTextNode(g.description + " "));
      var bar = el("span", "bar");
      bar.setAttribute("aria-hidden", "true");
      var fill = el("span", "bar-fill");
      fill.style.width = Math.round(100 * g.have / g.need) + "%";
      bar.appendChild(fill);
      li.appendChild(bar);
      li.appendChild(el("span", "goal-count", " " + g.have + "/" + g.need));
      list.appendChild(li);
    });
  }
  function renderHints() {
    var h = view.hint;
    var btn = $("hint-button");
    btn.hidden = h.rung >= h.max;
    $("hint-limit").hidden = !(h.max < 3 && h.rung >= h.max);
    setText(btn, h.rung === 0 ? "Would you like a suggestion?" : (h.rung === 1 ? "Another hint" : "Another hint: the answer"));
    $("hint-nudge").hidden = !h.nudge;
    setText($("hint-nudge"), h.nudge ? "Nudge: " + h.nudge : "");
    $("hint-hint").hidden = !h.hint;
    setText($("hint-hint"), h.hint ? "Hint: " + h.hint : "");
    $("hint-answer").hidden = !h.answer;
  }
  function renderHomeProgress() {
    if (!view || !view.totals || !view.board) return;
    var restored = view.totals.restored || 0;
    var total = view.totals.rooms || 1;
    setText($("hp-text"), "Rooms restored: " + restored + " of " + total + " · Deck: " + view.board.chapter);
    $("hp-fill").style.width = Math.round((restored / total) * 100) + "%";
  }

  function syncThumbUndo() {
    if (thumbUndo && view) thumbUndo.disabled = !view.can_undo;
  }

  function render() {
    syncThumbUndo();
    renderAbout();
    renderBoard();
    renderStats();
    renderResult();
    renderRooms();
    renderMap();
    renderLog();
    renderAchievements();
    renderGoalStrip();
    renderHints();
    renderHomeProgress();
    document.dispatchEvent(new CustomEvent("hull-repair-view"));
  }

  // ---- sound (shared/sfx.js: generated in code, off unless the player turns it on, never the only signal) ----
  function lineStates(v) {
    var out = {};
    if (v && v.board && v.board.lines) v.board.lines.forEach(function (l) { out[l.c] = l.state; });
    return out;
  }
  function soundFor(request, previous) {
    if (!window.NoyvjSfx || !previous || !view || !previous.board || previous.board.id !== view.board.id) return;
    if (["begin", "move", "end", "undo", "redo", "jump", "clear", "clear_line"].indexOf(request.action) < 0) return;
    var was = lineStates(previous);
    var now = lineStates(view);
    var joined = false;
    var cut = false;
    Object.keys(now).forEach(function (c) {
      if (was[c] !== "connected" && now[c] === "connected") joined = true;
      if ((was[c] && was[c] !== "open" && now[c] === "open") || (was[c] === "connected" && now[c] !== "connected")) cut = true;
    });
    var restored = request.action === "end" && view.result && view.result.status === 2 && !(previous.result && previous.result.status === 2);
    if (restored) window.NoyvjSfx.play("bell");
    else if (joined) { window.NoyvjSfx.play("confirm"); HR_Haptics.connect(); }
    else if (cut || (request.action === "move" && view.tally.erased > previous.tally.erased)) window.NoyvjSfx.play("click_low");
  }

  // ---- talking to the engine --------------------------------------------------------------------------------
  function persist() {
    try {
      var proxy = engine.getState();
      var obj = proxy.toJs({ dict_converter: Object.fromEntries });
      if (proxy.destroy) proxy.destroy();
      lsSet(STORE_KEY, JSON.stringify(obj));
    } catch (e) { /* the save widget keeps the real copy */ }
  }
  function send(request, quiet) {
    if (!engine) return null;
    var result = JSON.parse(engine.handle(JSON.stringify(request)));
    if (result.error) { $("engine-status").textContent = "Something went wrong: " + result.error; return null; }
    var previous = view;
    view = result;
    if (!quiet) showToast("");
    if (request.action === "pick" || request.action === "next" || request.action === "reset") $("result-card").hidden = true;
    render();
    if (result.ok === false && result.message) setText($("board-line"), result.message);
    if (request.action === "end" && view.result && (!previous || !previous.result || previous.result.status !== view.result.status)) {
      announce(view.result.status === 2 ? "Room restored." : "Room patched. " + plural(view.result.empty, "cell", "cells") + " still empty.");
    }
    soundFor(request, previous);
    if (request.action === "end" || request.action === "undo" || request.action === "redo" || request.action === "jump" || request.action === "clear" || request.action === "clear_line" || request.action === "pick" || request.action === "next" || request.action === "hint" || request.action === "load_answer") persist();
    return result;
  }

  // ---- pointer drawing ---------------------------------------------------------------------------------------
  function cellAt(e) {
    var svg = boardSvg();
    if (!svg || !view) return null;
    var m = svg.getScreenCTM();
    if (!m) return null;
    var p = svg.createSVGPoint();
    p.x = e.clientX;
    p.y = e.clientY;
    var q = p.matrixTransform(m.inverse());   // viewBox units, so the zoom needs nothing else here
    var b = view.board;
    var x = Math.floor(q.x / b.cell);
    var y = Math.floor(q.y / b.cell);
    if (x < 0 || y < 0 || x >= b.w || y >= b.h) return null;
    return [x, y];
  }
  // R4-HRMO-3: a second finger means "zoom", so whatever the first finger had started is put back exactly.
  function cancelTouch() {
    if (!drag) return;
    var was = drag;
    drag = null;
    var holder = $("board-holder");
    if (holder.releasePointerCapture) { try { holder.releasePointerCapture(was.id); } catch (err) { /* ignore */ } }
    clearFingerGhost();
    if (was.active) send({ action: "cancel_touch" });
  }
  function stepsBetween(a, b) {
    var out = [];
    var x = a[0];
    var y = a[1];
    while (x !== b[0] || y !== b[1]) {
      var dx = b[0] - x;
      var dy = b[1] - y;
      if (Math.abs(dx) >= Math.abs(dy)) x += dx > 0 ? 1 : -1; else y += dy > 0 ? 1 : -1;
      out.push([x, y]);
    }
    return out;
  }
  // R4-HRMO-1: while a finger drags a line, a faint copy of that line floats just above the finger so the thumb never hides it.
  function clearFingerGhost() {
    var svg = boardSvg();
    var old = svg && svg.querySelector("#hr-finger-ghost");
    if (old) old.remove();
  }
  function updateFingerGhost() {
    var svg = boardSvg();
    clearFingerGhost();
    if (!svg || !view || !drag || document.documentElement.getAttribute("data-effects") === "off") return;
    var letter = "";
    var paths = view.board.paths || {};
    Object.keys(paths).forEach(function (c) {
      var p = paths[c];
      if (p.length > 1 && p[p.length - 1][0] === drag.last[0] && p[p.length - 1][1] === drag.last[1]) letter = c;
    });
    var line = letter && svg.querySelector('#hr-lines g.hr-line[data-line="' + letter + '"]');
    if (!line) return;
    var copy = line.cloneNode(true);
    copy.removeAttribute("data-line");
    var ghost = document.createElementNS("http://www.w3.org/2000/svg", "g");
    ghost.id = "hr-finger-ghost";
    ghost.setAttribute("class", "hr-finger-ghost");
    ghost.setAttribute("transform", "translate(0," + (-0.9 * view.board.cell) + ")");
    ghost.appendChild(copy);
    svg.appendChild(ghost);
  }
  function onPointerDown(e) {
    if (e.button !== undefined && e.button !== 0) return;
    if (drag && drag.id !== e.pointerId) return;
    var cell = cellAt(e);
    if (!cell) return;
    e.preventDefault();
    var holder = $("board-holder");
    if (holder.setPointerCapture) { try { holder.setPointerCapture(e.pointerId); } catch (err) { /* synthetic events */ } }
    var res = send({ action: "begin", x: cell[0], y: cell[1] }, true);
    drag = { last: cell, active: Boolean(res && res.ok), id: e.pointerId, touch: e.pointerType === "touch" };
    kbd.x = cell[0];
    kbd.y = cell[1];
    placeCursor(false);
  }
  function onPointerMove(e) {
    if (!drag || !drag.active) return;
    var cell = cellAt(e);
    if (!cell || (cell[0] === drag.last[0] && cell[1] === drag.last[1])) return;
    e.preventDefault();
    var steps = stepsBetween(drag.last, cell);
    drag.last = cell;
    var res = send({ action: "move", cells: steps }, true);
    if (res && res.ok === false) setText($("board-line"), res.message);
    else HR_Haptics.tick(steps.length);
    if (drag.touch) updateFingerGhost();
  }
  function onPointerUp(e) {
    if (!drag) return;
    var was = drag;
    drag = null;
    var holder = $("board-holder");
    if (holder.releasePointerCapture) { try { holder.releasePointerCapture(was.id); } catch (err) { /* ignore */ } }
    clearFingerGhost();
    if (was.active) send({ action: "end" });
    else if (view && view.message && view.ok === false) showToast(view.message);
  }

  // R4-HRPC-3 (Desktop): lock or unlock the finished line on a cell (right-click, or L with the keyboard cursor on it).
  function lockAt(cell) {
    if (!view || drag) return;
    var on = view.board.lines.filter(function (l) {
      return currentPath(l.c).some(function (p) { return p[0] === cell[0] && p[1] === cell[1]; });
    });
    var line = on.filter(function (l) { return l.locked || l.state === "connected"; })[0] || on[0];
    if (!line) { setText($("board-line"), "Point at a finished line to lock it."); return; }
    var res = send({ action: "lock", line: line.c });
    if (res && res.message) { setText($("board-line"), res.message); announce(res.message); }
  }
  window.hullRepairLock = {
    atPointer: function (e) { lockAt(cellAt(e) || [kbd.x, kbd.y]); },
    atCursor: function () { lockAt([kbd.x, kbd.y]); },
  };

  // R4-HRPC-5 (Desktop): Undo, Redo and the history list. A line held by the keyboard is put down first.
  function historyMove(request) {
    if (!view || drag) return;
    if (kbd.holding) { kbd.holding = false; send({ action: "end" }, true); }
    var res = send(request);
    if (res && res.ok === false && res.message) announce(res.message);
    else if (res) announce(res.history.filter(function (h) { return h.current; })[0].label + ".");
  }
  window.hullRepairHistory = {
    view: function () { return view; },
    open: function (bid) {                       // R4-HRPC-8: open a room by id, as a click on the map does
      send({ action: "pick", board: bid });
      $("rooms-panel").hidden = true;
      $("rooms-toggle-button").setAttribute("aria-expanded", "false");
    },
    undo: function () { historyMove({ action: "undo" }); },
    redo: function () { historyMove({ action: "redo" }); },
    jump: function (step) { historyMove({ action: "jump", step: step }); },
  };

  // ---- keyboard drawing ----------------------------------------------------------------------------------------
  function placeCursor(show) {
    var svg = boardSvg();
    if (!svg) return;
    var c = svg.querySelector("#hr-cursor");
    if (!c || !view) return;
    var cell = view.board.cell;
    c.setAttribute("x", kbd.x * cell);
    c.setAttribute("y", kbd.y * cell);
    if (show !== false) c.removeAttribute("hidden"); else c.setAttribute("hidden", "hidden");
    if (show !== false && boardZoom) boardZoom.show(c);
  }
  function describeCursor(prefix) {
    var res = send({ action: "cell", x: kbd.x, y: kbd.y }, true);
    if (res && res.cell_text) announce((prefix ? prefix + " " : "") + res.cell_text);
  }
  function currentPath(line) {
    var l = view.board.paths && view.board.paths[line];
    return l || [];
  }
  function onBoardKey(e) {
    if (!view || e.ctrlKey || e.metaKey || e.altKey) return;
    if (boardZoom && (e.key === "+" || e.key === "=" || e.key === "-" || e.key === "0")) {     // zoom without fingers
      e.preventDefault();
      if (e.key === "0") boardZoom.fit(); else boardZoom.zoomBy(e.key === "-" ? 0.8 : 1.25);
      placeCursor(true);
      return;
    }
    var b = view.board;
    var key = e.key;
    var dirs = { ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0] };
    if (dirs[key]) {
      e.preventDefault();
      var nx = kbd.x + dirs[key][0];
      var ny = kbd.y + dirs[key][1];
      if (nx < 0 || ny < 0 || nx >= b.w || ny >= b.h) return;
      kbd.x = nx;
      kbd.y = ny;
      placeCursor(true);
      if (kbd.holding) {
        var res = send({ action: "move", cells: [[nx, ny]] }, true);
        if (res && res.ok === false) { announce(res.message); kbd.x -= dirs[key][0]; kbd.y -= dirs[key][1]; placeCursor(true); return; }
      }
      describeCursor("");
      return;
    }
    if (key === "Enter" || key === " ") {
      e.preventDefault();
      if (kbd.holding) {
        kbd.holding = false;
        send({ action: "end" });
        announce("Let go.");
      } else {
        var r = send({ action: "begin", x: kbd.x, y: kbd.y }, true);
        if (r && r.ok) { kbd.holding = true; placeCursor(true); announce("Holding a line. Arrow keys draw, Enter lets go."); }
        else if (r) announce(r.message);
      }
      return;
    }
    if (key === "Escape" && kbd.holding) {
      e.preventDefault();
      kbd.holding = false;
      send({ action: "end" });
      announce("Let go.");
      return;
    }
    if (key === "Backspace" || key === "Delete") {
      e.preventDefault();
      if (!kbd.holding) { announce("Press Enter on a line's end to pick it up first."); return; }
      var line = null;
      Object.keys(b.paths || {}).forEach(function (c) {
        var p = b.paths[c];
        var last = p[p.length - 1];
        if (last && last[0] === kbd.x && last[1] === kbd.y) line = c;
      });
      if (!line || b.paths[line].length < 2) { announce("Nothing to take back."); return; }
      var back = b.paths[line][b.paths[line].length - 2];
      kbd.x = back[0];
      kbd.y = back[1];
      send({ action: "move", cells: [back] }, true);
      placeCursor(true);
      describeCursor("");
      return;
    }
    if ((key === "z" || key === "Z") && !kbd.holding) {
      e.preventDefault();
      send({ action: "undo" });
    }
  }
  // R4-HRPC-4 (Desktop): Tab picks the next line that is not joined yet, Shift+Tab the one before. The cursor jumps to the
  // end of that line and the line is picked up, so the arrow keys extend it and Backspace takes a cell back (as when you
  // press Enter on it). Returns false when there is no further line, so Tab then leaves the board (no keyboard trap).
  function pickLine(step) {
    if (!view || !view.board || !view.board.lines) return false;
    var lines = view.board.lines;
    var at = -1;
    lines.forEach(function (l, i) { if (l.c === kbd.line) at = i; });
    var i = at < 0 ? (step > 0 ? 0 : lines.length - 1) : at + step;
    while (i >= 0 && i < lines.length && lines[i].state === "connected") i += step;
    if (kbd.holding) { kbd.holding = false; send({ action: "end" }, true); }
    if (i < 0 || i >= lines.length) { kbd.line = ""; return false; }
    var line = lines[i];
    var path = currentPath(line.c);
    var target = path.length > 1 ? path[path.length - 1] : line.src;
    kbd.x = target[0];
    kbd.y = target[1];
    var r = send({ action: "begin", x: kbd.x, y: kbd.y }, true);
    placeCursor(true);
    if (!r || !r.ok) { kbd.line = ""; if (r && r.message) announce(r.message); return true; }
    kbd.holding = true;
    kbd.line = line.c;
    announce("Line " + line.c + ", " + line.name + ". Arrow keys draw, Backspace takes a cell back, Tab picks the next line, Escape lets go.");
    return true;
  }
  window.hullRepairPickLine = pickLine;
  function onGlobalKey(e) {
    if (!view || e.ctrlKey || e.metaKey || e.altKey) return;
    var tag = e.target && e.target.tagName;
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || tag === "BUTTON" || tag === "SUMMARY" || tag === "A") return;
    if (e.target === $("board-holder")) return;
    if (document.querySelector("dialog[open], .confirm-dialog, [role='dialog']:not([hidden])")) return;
    if (e.key === "z" || e.key === "Z") { e.preventDefault(); send({ action: "undo" }); }
  }

  function askThen(id, message, confirmLabel, go) {
    if (window.ConfirmDialog) window.ConfirmDialog.ask({ id: id, message: message, confirmLabel: confirmLabel, allowSkip: false, onConfirm: go });
    else go();
  }

  // ---- difficulty (AN-17, shared/difficulty.js): the page keeps the choice, the engine applies it and is never told to save it ----
  function sendDifficulty() {
    if (!engine) return null;
    if (!window.NoyvjDifficulty) return send({ action: "open" });
    return send({ action: "difficulty", level: window.NoyvjDifficulty.get(DIFF_GAME) });
  }
  function wireDifficulty() {
    if (!window.NoyvjDifficulty) return;
    window.NoyvjDifficulty.mount("#difficulty-slot", { game: DIFF_GAME, collapsible: true, descriptions: DIFF_TEXT });
    window.NoyvjDifficulty.onChange(function (d) { if (d.game === DIFF_GAME) sendDifficulty(); });
  }

  function wire() {
    wireDifficulty();

    // Phone comfort settings (R4-HRMO-8 hand layout, R4-HRMO-9 big ports): per-device, kept in localStorage, never in the save.
    function lsRead(key) { try { return localStorage.getItem(key); } catch (e) { return null; } }
    function applyHand(left) {
      document.documentElement.setAttribute("data-hand", left ? "left" : "right");
      try { localStorage.setItem("hull-repair-hand", left ? "left" : "right"); } catch (e) { /* not saved */ }
    }
    function applyBigPorts(on) {
      $("board-holder").classList.toggle("hr-big-ports", Boolean(on));
      try { localStorage.setItem("hull-repair-big-ports", on ? "1" : "0"); } catch (e) { /* not saved */ }
    }
    var leftHanded = lsRead("hull-repair-hand") === "left";
    var bigPorts = lsRead("hull-repair-big-ports") === "1";
    applyHand(leftHanded);
    applyBigPorts(bigPorts);
    $("hand-checkbox").checked = leftHanded;
    $("big-ports-checkbox").checked = bigPorts;
    $("hand-checkbox").addEventListener("change", function () { applyHand(this.checked); });
    $("big-ports-checkbox").addEventListener("change", function () { applyBigPorts(this.checked); });
    $("display-reset-button").addEventListener("click", function () {
      applyHand(false);
      applyBigPorts(false);
      $("hand-checkbox").checked = false;
      $("big-ports-checkbox").checked = false;
    });

    $("one-more-button").addEventListener("click", function () { send({ action: "next" }); });
    $("toast").addEventListener("click", function () { showToast(""); });
    wirePanelToggle("rooms-toggle-button", "rooms-panel");
    $("rooms-toggle-button").addEventListener("click", fillThumbs);
    $("map-show-button").addEventListener("click", function () {
      var on = $("rooms-panel").classList.toggle("show-map");
      this.setAttribute("aria-pressed", String(on));
      this.textContent = on ? "Hide the cutaway map" : "Show the cutaway map";
    });
    if (phoneQuery && phoneQuery.addEventListener) phoneQuery.addEventListener("change", function () { if (view) renderRooms(); });
    wirePanelToggle("log-toggle-button", "log-panel");
    wirePanelToggle("achievements-toggle-button", "achievements-panel");
    wirePanelToggle("changelog-toggle-button", "changelog-panel");
    wirePanelToggle("info-page-toggle-button", "info-page-panel");
    $("map-holder").addEventListener("click", onMapClick);
    wireMapZoom();
    $("hint-button").addEventListener("click", function () { send({ action: "hint" }); });
    $("answer-load-button").addEventListener("click", function () { send({ action: "load_answer" }); });
    var holder = $("board-holder");
    holder.addEventListener("pointerdown", onPointerDown);
    holder.addEventListener("pointermove", onPointerMove);
    holder.addEventListener("pointerup", onPointerUp);
    holder.addEventListener("pointercancel", onPointerUp);
    boardZoom = makeBoardZoom(holder, {
      max: 4,
      noDblclick: true,                          // a double tap on a line's end takes two cells back: never steal it
      blockPan: function () { return true; },    // one finger or the mouse always draws; two fingers pan
      onPinchStart: cancelTouch,
      onChange: function (z) { $("board-fit-button").hidden = z <= 1.001; },
    });
    $("board-zoom-in-button").addEventListener("click", function () { boardZoom.zoomBy(1.25); });
    $("board-zoom-out-button").addEventListener("click", function () { boardZoom.zoomBy(0.8); });
    $("board-fit-button").addEventListener("click", function () { boardZoom.fit(); });
    holder.addEventListener("keydown", onBoardKey);
    holder.addEventListener("focus", function () { placeCursor(true); });
    holder.addEventListener("blur", function () { if (!kbd.holding) placeCursor(false); });
    $("next-button").addEventListener("click", function () { send({ action: "next" }); });
    $("undo-button").addEventListener("click", function () { send({ action: "undo" }); });
    $("clear-button").addEventListener("click", function () { send({ action: "clear" }); });
    $("reset-button").addEventListener("click", function () {
      askThen("hull-repair-reset", "Start the whole station over? Your repairs, lines and tally will be erased.", "Erase it", function () { send({ action: "reset" }); });
    });
    document.addEventListener("keydown", onGlobalKey);
    // The save widget loads a save straight into the engine; this redraws afterwards.
    window.hullRepairRefresh = function () { if (engine) { boardId = null; send({ action: "open" }); persist(); } };   // a loaded save must survive a reload

    // Thumb-height Undo button (shown by CSS on a phone) and two-finger tap on the board (R4-HRMO-5)
    thumbUndo = el("button", "hr-undo-btn", "Undo");
    thumbUndo.type = "button";
    thumbUndo.id = "thumb-undo-button";
    thumbUndo.setAttribute("aria-label", "Undo the last move");
    thumbUndo.disabled = true;
    thumbUndo.addEventListener("click", function () { if (view && view.can_undo) send({ action: "undo" }); });
    document.body.appendChild(thumbUndo);
    var tap = null;
    function onBoardTouchStart(e) {
      if (e.touches.length === 2) {
        tap = { time: e.timeStamp, pts: [[e.touches[0].clientX, e.touches[0].clientY], [e.touches[1].clientX, e.touches[1].clientY]] };
      } else if (e.touches.length > 2) {
        tap = null;
      }
    }
    function onBoardTouchMove(e) {
      if (!tap) return;
      for (var i = 0; i < e.touches.length && i < 2; i++) {
        if (Math.hypot(e.touches[i].clientX - tap.pts[i][0], e.touches[i].clientY - tap.pts[i][1]) > 30) { tap = null; return; }
      }
      if (e.touches.length === 2) {      // the same 12 px that starts a pinch (makeBoardZoom) ends the tap
        var a = e.touches[0], b = e.touches[1], p = tap.pts;
        var spread = Math.abs(Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY) - Math.hypot(p[0][0] - p[1][0], p[0][1] - p[1][1]));
        var moved = Math.hypot((a.clientX + b.clientX - p[0][0] - p[1][0]) / 2, (a.clientY + b.clientY - p[0][1] - p[1][1]) / 2);
        if (spread >= 12 || moved >= 12) tap = null;
      }
    }
    function onBoardTouchEnd(e) {
      if (tap && e.touches.length === 0 && e.timeStamp - tap.time < 500 && view && view.can_undo) send({ action: "undo" });
      if (e.touches.length === 0) tap = null;
    }
    holder.addEventListener("touchstart", onBoardTouchStart, { passive: true });
    holder.addEventListener("touchmove", onBoardTouchMove, { passive: true });
    holder.addEventListener("touchend", onBoardTouchEnd);
    holder.addEventListener("touchcancel", function () { tap = null; });
  }

  var TUTORIAL_STEPS = [
    { title: "Welcome to the station", text: "Tern is dark and needs its power and pipes laid again, one room at a time. Join each pair of matching ports with a line. Nothing is timed, and a wrong line only costs you a tap to take it back. Skip any time and reopen this from the Tutorial button." },
    { selector: "#board-holder", title: "The board", text: "Solid shapes are sources and ringed shapes are sinks; a source and sink with the same shape and letter belong together. Drag from a port to lay a line, and drop it on its partner. Lines move one cell at a time and never cross or share a cell. Holes are hull that is gone." },
    { selector: "#line-chips", title: "Your lines", text: "Each line shows whether it is joined. Tap one to clear just that line. Dragging back along a line shortens it, dragging across another line cuts it, and tapping the end of a line takes one cell back." },
    { selector: "#board-line", title: "Patched and restored", text: "Joining every line patches the room and lights it dimly. Covering every cell as well restores it fully. The dots mark cells nothing covers yet; every board has exactly one way to cover them all." },
    { selector: "#hint-button", title: "Hints are free", text: "A nudge says where to start, a hint draws the opening of one line as a dotted ghost, and the answer draws the whole layout. Using them never costs anything, and the room still counts." },
    { selector: "#goals", title: "Your goals", text: "Three goals stay in view, in any order. Every line you lay, erase or hint you ask for counts toward something on the screen." },
    { selector: "#rooms-toggle-button", title: "The station", text: "Station opens the map: every patched room lights up there, and the Repair log keeps a line from the people who left. Every deck is open from the start, so pick any room. New parts arrive deck by deck: bridges, valves, mixers, and the valve and mixer decks open with two small practice boards each." },
    { title: "You are ready", text: "Take your time. Your repairs are saved as you go." }
  ];

  async function boot() {
    var changelog = loadChangelog();
    var pyodide = await window.loadPyodide();
    for (var i = 0; i < ENGINE_MODULES.length; i++) {
      var source = await (await fetch(ENGINE_MODULES[i], { cache: "no-cache" })).text();
      pyodide.FS.writeFile(ENGINE_MODULES[i], source, { encoding: "utf8" });
    }
    await pyodide.runPythonAsync(await (await fetch("game.py", { cache: "no-cache" })).text());
    window.pyodide = pyodide;   // the shared save widget looks for it
    engine = { handle: pyodide.globals.get("handle"), getState: pyodide.globals.get("get_state"), loadState: pyodide.globals.get("load_state") };
    var saved = lsGet(STORE_KEY);
    if (saved && saved !== "{}") {
      lsSet(BACKUP_KEY, saved);      // kept until the next good save, so a load problem can never cost the player a game
      try { engine.loadState(pyodide.toPy(JSON.parse(saved))); } catch (e) { /* a bad save never blocks play */ }
    }
    $("engine-status").textContent = "";
    sendDifficulty();
    await changelog;
    if (window.GameTutorial) window.GameTutorial.init(window.hullRepairTutorialSteps ? window.hullRepairTutorialSteps(TUTORIAL_STEPS) : TUTORIAL_STEPS, { gameId: "hull-repair" });
  }

  wire();
  boot().catch(function (err) {
    $("engine-status").textContent = "The station could not start (" + err + "). Reload to try again.";
  });
})();
