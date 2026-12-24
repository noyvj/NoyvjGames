/*
 * Shared strategy notes (planning/TODO.md QI-55): known good strategies, readable inside the game so nobody
 * has to leave it to look them up. Every note is hidden until asked for, one at a time.
 *
 * Adopting it in a game:
 *   1. A button:  <button type="button" data-strategy-toggle>Strategy notes</button>
 *   2. One tag:   <script src="../../shared/strategy-notes.js" data-game-id="continuum"></script>
 *   3. games/<slug>/strategy.json:
 *        { "notes": [ { "id": "stores", "title": "Why nobody is being born", "text": "..." } ] }
 *      A title says what the note is about without giving the answer away. Write only what the game's code
 *      really does, and check each claim by running the engine (tests/test_strategy_notes.py per game).
 *
 * The file is fetched the first time the button is pressed. Note text is set as plain text, never markup.
 * Which notes are open is not remembered: closing the window hides them all again.
 *
 * API (window.NoyvjStrategy): open(), close(), isOpen().
 */
(function (root) {
  "use strict";
  if (root.NoyvjStrategy) return;

  var doc = root.document;
  var script = doc.currentScript;
  var data = (script && script.dataset) || {};
  var url = data.src || "strategy.json";

  var overlay = null;
  var list = null;
  var closeButton = null;
  var opener = null;
  var loaded = false;

  function el(tag, cls, text) {
    var node = doc.createElement(tag);
    if (cls) node.className = cls;
    if (text) node.textContent = text;
    return node;
  }

  function build() {
    if (overlay) return;
    var style = el("style");
    style.textContent =
      "#noyvj-strategy{position:fixed;inset:0;z-index:2147482000;display:flex;align-items:center;justify-content:center;" +
      "padding:10px;background:rgba(0,0,0,.66);box-sizing:border-box}" +
      "#noyvj-strategy[hidden]{display:none!important}" +
      "#noyvj-strategy .ns-box{width:100%;max-width:600px;max-height:100%;overflow:auto;box-sizing:border-box;padding:14px;" +
      "border-radius:12px;border:2px solid #8c94a8;background:#14171f;color:#f2f4f8;font:15px/1.5 system-ui,sans-serif;text-align:left}" +
      "#noyvj-strategy h2{margin:0 0 4px;font-size:20px;color:#f2f4f8}" +
      "#noyvj-strategy h3{margin:0;font-size:15px;flex:1 1 180px;min-width:0;color:#f2f4f8}" +
      "#noyvj-strategy p{margin:6px 0;overflow-wrap:anywhere;color:#f2f4f8}" +
      "#noyvj-strategy ul{list-style:none;margin:10px 0;padding:0}" +
      "#noyvj-strategy li{border-top:1px solid #3a4152;padding:8px 0}" +
      "#noyvj-strategy .ns-row{display:flex;flex-wrap:wrap;gap:8px;align-items:center}" +
      "#noyvj-strategy button{min-height:44px;min-width:44px;margin:0;padding:6px 14px;font:inherit;font-weight:600;" +
      "color:#14171f;background:#f2f4f8;border:2px solid #f2f4f8;border-radius:8px;cursor:pointer}";
    doc.head.appendChild(style);

    overlay = el("div");
    overlay.id = "noyvj-strategy";
    overlay.hidden = true;
    var box = el("div", "ns-box");
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-modal", "true");
    box.setAttribute("aria-labelledby", "noyvj-strategy-title");
    var title = el("h2", "", "Strategy notes");
    title.id = "noyvj-strategy-title";
    box.appendChild(title);
    box.appendChild(el("p", "", "Each note stays hidden until you ask for it."));
    list = el("ul");
    box.appendChild(list);
    closeButton = el("button", "", "Close");
    closeButton.type = "button";
    closeButton.addEventListener("click", close);
    box.appendChild(closeButton);
    overlay.appendChild(box);
    overlay.addEventListener("click", function (event) { if (event.target === overlay) close(); });
    (doc.body || doc.documentElement).appendChild(overlay);
  }

  function addNote(note, index) {
    var item = el("li");
    var row = el("div", "ns-row");
    row.appendChild(el("h3", "", String(note.title || "Note " + (index + 1))));
    var button = el("button", "", "Show");
    button.type = "button";
    button.setAttribute("aria-expanded", "false");
    button.setAttribute("aria-controls", "noyvj-strategy-note-" + index);
    button.setAttribute("aria-label", "Show the note: " + String(note.title || index + 1));
    var body = el("p");
    body.id = "noyvj-strategy-note-" + index;
    body.hidden = true;
    button.addEventListener("click", function () {
      var show = body.hidden;
      body.textContent = show ? String(note.text || "") : "";
      body.hidden = !show;
      button.textContent = show ? "Hide" : "Show";
      button.setAttribute("aria-expanded", show ? "true" : "false");
      button.setAttribute("aria-label", (show ? "Hide" : "Show") + " the note: " + String(note.title || index + 1));
    });
    row.appendChild(button);
    item.appendChild(row);
    item.appendChild(body);
    list.appendChild(item);
  }

  function fill() {
    list.textContent = "";
    var message = el("li", "", "Loading the notes...");
    list.appendChild(message);
    root.fetch(url)
      .then(function (response) { if (!response.ok) throw new Error(response.status); return response.json(); })
      .then(function (json) {
        list.textContent = "";
        (json.notes || []).forEach(addNote);
        loaded = true;
      })
      .catch(function () { message.textContent = "The notes could not be loaded. Close this and try again."; });
  }

  function hideAll() {
    var buttons = list.querySelectorAll("button[aria-expanded='true']");
    for (var i = 0; i < buttons.length; i += 1) buttons[i].click();
  }

  function open() {
    build();
    if (!overlay.hidden) return;
    opener = doc.activeElement;
    overlay.hidden = false;
    if (!loaded) fill();
    closeButton.focus();
  }

  function close() {
    if (!overlay || overlay.hidden) return;
    hideAll();
    overlay.hidden = true;
    if (opener && opener.focus) opener.focus();
  }

  function keys(event) {
    if (!overlay || overlay.hidden) return;
    if (event.key === "Escape") { event.preventDefault(); event.stopImmediatePropagation(); close(); return; }
    if (event.key === "Tab") {
      var items = overlay.querySelectorAll("button");
      if (!items.length) return;
      var first = items[0];
      var last = items[items.length - 1];
      var inside = overlay.contains(doc.activeElement);
      if (event.shiftKey && (doc.activeElement === first || !inside)) { event.preventDefault(); last.focus(); }
      else if (!event.shiftKey && (doc.activeElement === last || !inside)) { event.preventDefault(); first.focus(); }
    }
    event.stopImmediatePropagation(); // the game's own shortcuts wait while the notes are up
  }

  root.addEventListener("keydown", keys, true);
  doc.addEventListener("click", function (event) {
    var toggle = event.target && event.target.closest && event.target.closest("[data-strategy-toggle]");
    if (toggle) { event.preventDefault(); open(); }
  });
  root.NoyvjStrategy = { open: open, close: close, isOpen: function () { return Boolean(overlay && !overlay.hidden); } };
})(window);
