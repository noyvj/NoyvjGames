/* Lexis, part 6: the Side rooms panel. One panel, a list of rooms, and one room open at a time. Each room's
   drawing function is registered in A.roomViews by id (see the later parts); it gets (room, body, call) where
   call(op, fields) does something in that room and redraws it. */
(function () {
  "use strict";

  var A = window.LexisApp;
  var $ = A.$, setText = A.setText;
  var SVG = "http://www.w3.org/2000/svg";
  var current = null;          // the open room's id, or null for the list
  var roomViews = {};

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }
  // A button keyed so focus can find it again after the room is redrawn.
  function button(text, key, onClick, className) {
    var node = el("button", className || "", text);
    node.type = "button";
    node.dataset.key = key;
    node.addEventListener("click", onClick);
    return node;
  }
  function svg(tag, attrs) {
    var node = document.createElementNS(SVG, tag);
    Object.keys(attrs || {}).forEach(function (k) { node.setAttribute(k, attrs[k]); });
    return node;
  }
  // A sign drawn from its stroke paths (one box per part), named for screen readers by `label`.
  function sign(paths, label) {
    var span = el("span", "glyph");
    span.setAttribute("role", "img");
    span.setAttribute("aria-label", label || "a sign");
    paths.forEach(function (d) {
      var box = svg("svg", { viewBox: "0 0 24 24", "class": "part", "aria-hidden": "true" });
      box.appendChild(svg("path", { d: d }));
      span.appendChild(box);
    });
    return span;
  }

  function ask(request) {
    request.action = "room";
    var result = JSON.parse(A.engine.handle(JSON.stringify(request)));
    if (result.error) { setText($("room-status"), "Something went wrong: " + result.error); return null; }
    return result;
  }

  function renderList(rooms) {
    var list = $("rooms-list");
    list.textContent = "";
    rooms.forEach(function (room) {
      var item = el("li", room.story ? "story-room" : "");
      var open = button(room.title + " (" + room.done + " of " + room.total + ")", "open-" + room.id, function () {
        if (!room.locked) openRoom(room.id);
      });
      if (room.locked) open.setAttribute("aria-disabled", "true");
      item.appendChild(open);
      item.appendChild(el("span", "note", room.locked || room.blurb));
      list.appendChild(item);
    });
  }

  function draw(result, focusKey) {
    renderList(result.rooms);
    var room = result.room;
    if (!room) current = null;
    $("rooms-list").hidden = Boolean(room);
    $("room-view").hidden = !room;
    if (!room) return;
    var info = result.rooms.filter(function (r) { return r.id === room.id; })[0];
    $("room-view").className = info && info.story ? "story-room" : "";    // hidden with Story: off
    setText($("room-title"), room.title);
    setText($("room-note"), room.blurb);
    var body = $("room-body");
    body.textContent = "";
    body.dataset.room = room.id;
    if (roomViews[room.id]) roomViews[room.id](room, body, call, result.result);
    if (focusKey) {
      var again = body.querySelector("[data-key='" + focusKey + "']");
      if (again) again.focus();
    }
  }

  // Do something in the open room, redraw it and keep focus where it was.
  function call(op, fields, focusKey) {
    var request = Object.assign({ room: current, op: op }, fields || {});
    var active = document.activeElement;
    var key = focusKey || (active && active.dataset ? active.dataset.key : null);
    var result = ask(request);
    if (!result) return null;
    draw(result, key);
    A.persist();
    return result;
  }

  function openRoom(id) {
    current = id;
    setText($("room-status"), "");
    var result = ask({ room: id });
    if (result) { draw(result); $("room-back-button").focus(); }
  }

  function refreshRooms() {
    if (!A.engine || $("rooms-panel").hidden) return;
    var result = ask(current ? { room: current } : {});
    if (result) draw(result);
  }

  $("rooms-toggle-button").addEventListener("click", function () {
    var panel = $("rooms-panel");
    panel.hidden = !panel.hidden;
    $("rooms-toggle-button").setAttribute("aria-expanded", String(!panel.hidden));
    refreshRooms();
  });
  $("room-back-button").addEventListener("click", function () {
    var left = current;
    current = null;
    setText($("room-status"), "");
    refreshRooms();
    var back = $("rooms-list").querySelector("[data-key='open-" + left + "']");
    if (back) back.focus();
  });

  roomViews.shelf = function (room, body) {
    var grid = el("ul", "shelf");
    room.items.forEach(function (item) {
      var li = el("li", item.seen ? "specimen" : "specimen specimen-empty");
      if (item.seen) {
        var picture = svg("svg", { viewBox: "0 0 24 24", "aria-hidden": "true" });
        picture.appendChild(svg("path", { d: item.d }));
        li.appendChild(picture);
      }
      li.appendChild(el("strong", "", item.name));
      li.appendChild(el("span", "note", item.where));
      grid.appendChild(li);
    });
    body.appendChild(grid);
  };

  // "?pair=CODE&seat=s" and "?message=CODE": a friend's link opens its room once the engine is ready.
  function openFromLink() {
    var query = new URLSearchParams(window.location.search);
    var pairCode = query.get("pair"), messageCode = query.get("message");
    if (!pairCode && !messageCode) return;
    $("rooms-panel").hidden = false;
    $("rooms-toggle-button").setAttribute("aria-expanded", "true");
    openRoom(pairCode ? "pair" : "message");
    if (pairCode) call("seat", { code: pairCode, seat: query.get("seat") });
    else call("read", { code: messageCode });
  }

  // what the other parts use (see the File map in CLAUDE.md)
  A.roomViews = roomViews; A.refreshRooms = refreshRooms; A.roomEl = el; A.roomButton = button;
  A.roomSvg = svg; A.roomSign = sign; A.openFromLink = openFromLink;
})();
