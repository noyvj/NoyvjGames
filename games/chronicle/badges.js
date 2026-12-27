/* R4-CLP-9: an optional friends list of finished sets, with no chat and no names (server rules in app/badges.py).
 * Sharing needs an account and publishes only an emblem picked from a fixed list and which sets are finished, under a
 * code. A friend adds that code here (no account needed); the list of codes stays in this browser. Nothing is asked of
 * the server until the panel is opened, and this never touches the save. Signed out or offline, Chronicle is
 * unchanged. It is kept apart from the app parts on purpose: they make no network calls of their own. */
(function () {
  "use strict";

  var API = "https://noyvjgames.fastapicloud.dev";
  var FRIENDS_KEY = "chronicle-friends-v1";
  var MAX_FRIENDS = 20;
  var CODE_RE = /^[A-Za-z0-9 -]{12,20}$/;
  var EMBLEMS = {
    lamp: { icon: "🪔", name: "Lamp" },
    quill: { icon: "🪶", name: "Quill" },
    compass: { icon: "🧭", name: "Compass" },
    hourglass: { icon: "⏳", name: "Hourglass" },
    key: { icon: "🗝️", name: "Key" },
    scroll: { icon: "📜", name: "Scroll" },
    anchor: { icon: "⚓", name: "Anchor" },
    owl: { icon: "🦉", name: "Owl" }
  };
  var SET_NAMES = {
    "presidents-sample": "American presidency",
    "history-of-computing": "History of computing",
    "ancient-greece": "Ancient Greece",
    "history-of-food": "History of food",
    "space-race": "Space race"
  };
  // The server refuses a card naming a set it does not know. Remove an id here once app/badges.py SET_IDS has it.
  var NOT_ON_SERVER = ["space-race"];

  var panel = document.getElementById("badges-panel");
  var toggle = document.getElementById("badges-toggle-button");
  var body = document.getElementById("badges-body");
  var message = document.getElementById("badges-message");
  if (!panel || !toggle || !body || !message) return;

  var card = null;        // my shared card from the server, or null
  var cardKnown = false;  // true once the server has answered about it
  var emblem = "lamp";
  var seen = {};          // code -> {emblem, sets} or {gone: true}
  var invited = null;

  function has(table, key) { return typeof key === "string" && Object.prototype.hasOwnProperty.call(table, key); }

  function el(tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
  }

  function button(label, onClick, cls) {
    var b = el("button", cls || "small-btn", label);
    b.type = "button";
    b.addEventListener("click", onClick);
    return b;
  }

  function headers() { return typeof hubAuthHeaders === "function" ? hubAuthHeaders() : {}; }
  function signedIn() { return !!headers().Authorization; }

  async function call(method, path, payload) {
    var options = { method: method, cache: "no-store", headers: headers() };
    if (payload) {
      options.headers["Content-Type"] = "application/json";
      options.body = JSON.stringify(payload);
    }
    var res;
    try {
      res = await fetch(API + path, options);
    } catch (err) {
      throw new Error("The friends list can't be reached right now.");
    }
    var data = null;
    try { data = await res.json(); } catch (err) { data = null; }
    if (!res.ok) {
      var detail = data && typeof data.detail === "string" && data.detail !== "Not Found" ? data.detail : "That did not work. Try again in a moment.";
      if (res.status === 401) detail = "Your sign-in has ended. Sign in again from the hub.";
      var error = new Error(detail);
      error.status = res.status;
      throw error;
    }
    return data;
  }

  // the sets finished here (app-34-finished.js writes them on the panel), or null while the engine is not ready
  function finished() {
    var ids = panel.getAttribute("data-finished");
    return ids === null ? null : ids.split(" ").filter(function (id) { return has(SET_NAMES, id); });
  }

  function friends() {
    try {
      var list = JSON.parse(localStorage.getItem(FRIENDS_KEY) || "[]");
      return Array.isArray(list) ? list.filter(function (c) { return typeof c === "string" && /^[A-Z0-9]{12}$/.test(c); }).slice(0, MAX_FRIENDS) : [];
    } catch (err) {
      return [];
    }
  }

  function saveFriends(list) {
    try { localStorage.setItem(FRIENDS_KEY, JSON.stringify(list.slice(0, MAX_FRIENDS))); } catch (err) { /* storage off */ }
  }

  function link(code) { return new URL("index.html", window.location.href).href.split(/[?#]/)[0] + "#friend=" + code; }

  function badges(sets) {
    var row = el("span", "friend-badges");
    var list = (sets || []).filter(function (id) { return has(SET_NAMES, id); });
    if (!list.length) row.appendChild(el("span", "note", "No finished sets yet"));
    list.forEach(function (id) { row.appendChild(el("span", "badge friend-badge", "★ " + SET_NAMES[id])); });
    return row;
  }

  function emblemLabel(key) {
    var wrap = el("span", "friend-emblem");
    var icon = el("span", null, has(EMBLEMS, key) ? EMBLEMS[key].icon : "❔");
    icon.setAttribute("aria-hidden", "true");
    wrap.appendChild(icon);
    wrap.appendChild(el("strong", null, has(EMBLEMS, key) ? EMBLEMS[key].name : "Friend"));
    return wrap;
  }

  async function publish() {
    var sets = finished();
    if (sets === null) throw new Error("The archive is still warming up. Try again in a moment.");
    var known = sets.filter(function (id) { return NOT_ON_SERVER.indexOf(id) < 0; });
    card = await call("PUT", "/users/me/badge-card", { emblem: emblem, sets: known });
  }

  function mySection() {
    var box = el("div", "friend-mine");
    box.appendChild(el("h3", null, "Your badges"));
    var sets = finished();
    if (sets !== null) box.appendChild(el("p", "friend-own")).appendChild(badges(sets));
    if (!signedIn()) {
      box.appendChild(el("p", "note", "Sign in on the hub to share your badges. Adding a friend's code needs no account."));
      return box;
    }
    if (!cardKnown) return box;
    var label = el("label", null, "Your emblem ");
    var select = el("select");
    select.id = "badges-emblem";
    Object.keys(EMBLEMS).forEach(function (key) {
      var option = el("option", null, EMBLEMS[key].icon + " " + EMBLEMS[key].name);
      option.value = key;
      option.selected = key === emblem;
      select.appendChild(option);
    });
    select.addEventListener("change", function () {
      emblem = select.value;
      if (card) act(async function () { await publish(); return "Emblem changed."; });
    });
    label.appendChild(select);
    box.appendChild(label);
    if (!card) {
      box.appendChild(el("p", "note", "Sharing stores your emblem and which sets you have finished, under a code. No name goes with it. While sharing is on, opening this panel keeps it up to date."));
      var share = button("Share my badges", function () { act(async function () { await publish(); return "Shared. Send your friend the link."; }); }, "primary");
      share.id = "badges-share";
      box.appendChild(share);
      return box;
    }
    var row = el("p", "friend-code");
    row.appendChild(document.createTextNode("Your code: "));
    row.appendChild(el("strong", null, card.code));
    box.appendChild(row);
    var tools = el("div", "builder");
    tools.appendChild(button("Copy friend link", function () {
      navigator.clipboard.writeText(link(card.code)).then(
        function () { message.textContent = "Friend link copied."; },
        function () { message.textContent = "Couldn't copy. Give your friend the code instead."; });
    }));
    var stop = button("Stop sharing", function () {
      act(async function () {
        await call("DELETE", "/users/me/badge-card");
        card = null;
        return "Stopped. That code no longer works.";
      });
    });
    stop.id = "badges-stop";
    tools.appendChild(stop);
    box.appendChild(tools);
    return box;
  }

  function friendSection() {
    var box = el("div", "friend-list-box");
    box.appendChild(el("h3", null, "Friends"));
    var row = el("div", "builder");
    var label = el("label", null, "A friend's code ");
    var input = el("input");
    input.type = "text";
    input.id = "badges-code-input";
    input.maxLength = 20;
    input.autocomplete = "off";
    input.spellcheck = false;
    if (invited) input.value = invited;
    label.appendChild(input);
    row.appendChild(label);
    var add = button("Add friend", function () { addFriend(input.value); }, "primary");
    add.id = "badges-add";
    row.appendChild(add);
    box.appendChild(row);
    var codes = friends();
    if (!codes.length) box.appendChild(el("p", "note", "No friends added yet."));
    var ul = el("ul", "note-list friend-list");
    codes.forEach(function (code) {
      var li = el("li");
      var got = seen[code];
      li.appendChild(emblemLabel(got && got.emblem));
      if (got && got.gone) li.appendChild(el("span", "note", "No longer shared"));
      else if (got) li.appendChild(badges(got.sets));
      else li.appendChild(el("span", "note", "Not loaded"));
      li.appendChild(button("Remove", function () {
        saveFriends(friends().filter(function (c) { return c !== code; }));
        delete seen[code];
        draw();
      }));
      ul.appendChild(li);
    });
    box.appendChild(ul);
    return box;
  }

  function draw() {
    body.textContent = "";
    body.appendChild(mySection());
    body.appendChild(friendSection());
  }

  async function act(work) {
    message.textContent = "Loading...";
    try {
      message.textContent = await work();
    } catch (err) {
      message.textContent = err.message;
    }
    draw();
  }

  async function look(code) { return call("GET", "/badge-cards/" + code); }

  function addFriend(text) {
    var typed = String(text || "").trim();
    var code = typed.replace(/[ -]/g, "").toUpperCase();
    if (!CODE_RE.test(typed) || code.length !== 12) {
      message.textContent = "Type the code your friend gave you.";
      return;
    }
    var codes = friends();
    if (codes.indexOf(code) !== -1) { message.textContent = "That friend is already on your list."; return; }
    if (codes.length >= MAX_FRIENDS) { message.textContent = "Your list is full. Remove someone first."; return; }
    act(async function () {
      seen[code] = await look(code);
      saveFriends(codes.concat([code]));
      invited = null;
      if (/^#friend=/.test(window.location.hash)) window.history.replaceState(null, "", window.location.pathname + window.location.search);
      return "Added.";
    });
  }

  // runs when the panel opens: my card (kept up to date while shared), then each friend's
  async function refresh() {
    draw();
    message.textContent = "";
    if (signedIn()) {
      try {
        var mine = await call("GET", "/users/me/badge-card");
        card = mine.shared ? mine : null;
        cardKnown = true;
        if (card && has(EMBLEMS, card.emblem)) emblem = card.emblem;
        await whenReady();
        var sets = finished();
        if (card && sets !== null && sets.slice().sort().join() !== card.sets.slice().sort().join()) await publish();
      } catch (err) {
        message.textContent = err.message;
      }
      draw();
    }
    var codes = friends();
    for (var i = 0; i < codes.length; i++) {
      try {
        seen[codes[i]] = await look(codes[i]);
      } catch (err) {
        if (err.status === 404) seen[codes[i]] = { gone: true };
        else { message.textContent = err.message; break; }
      }
    }
    if (codes.length) draw();
  }

  // the finished sets come from the engine, which may still be warming up
  function whenReady() {
    return new Promise(function (resolve) {
      var tries = 0;
      (function check() {
        if (finished() !== null || tries++ > 300) return resolve();
        window.setTimeout(check, 200);
      })();
    });
  }

  toggle.addEventListener("click", function () {
    panel.hidden = !panel.hidden;
    toggle.setAttribute("aria-expanded", String(!panel.hidden));
    if (panel.hidden) return;
    refresh().catch(function () { /* the message line already says what happened */ });
  });

  // A friend link (…/chronicle/index.html#friend=CODE) opens the panel with the code filled in. Adding takes a press.
  function openLink() {
    var match = /^#friend=([A-Za-z0-9-]{12,20})$/.exec(window.location.hash);
    if (!match) return;
    invited = match[1];
    if (panel.hidden) toggle.click(); else draw();
    message.textContent = "Press Add friend to put this code on your list.";
    window.setTimeout(function () { panel.scrollIntoView({ block: "start" }); }, 50);
  }
  window.addEventListener("hashchange", openLink);
  openLink();
})();
