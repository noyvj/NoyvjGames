/* Margin Cipher: draws the note, the book page and the key. Glue only: the reading itself is the engine's answer (cipher.py). */
(function () {
  "use strict";
  var word = null, shift = 0, lastLevel = null, lastSaved = "";

  function usesWord(m) { return m !== "shift"; }
  function usesShift(m) { return m === "shift" || m === "lock"; }
  function turn(method, by) {
    var low = method === "shift" ? 1 : 0;
    if (shift < low) shift = by > 0 ? low : 25;   // nothing set yet: down starts from the top
    else shift = low + ((shift - low + by) % (26 - low) + (26 - low)) % (26 - low);
  }
  function read(board, api) {
    if (usesWord(board.method) && word === null) { api.toast("Tap the key word on the page first."); api.announce("Tap the key word first."); return; }
    if (board.method === "shift" && !shift) { api.toast("Set the number first."); api.announce("Set the number first."); return; }
    api.move({ do: "try", word: usesWord(board.method) ? word : null, shift: usesShift(board.method) ? shift : 0 });
  }

  function draw(holder, view, api) {
    var board = view.board;
    var saved = view.level.id + ":" + board.word + ":" + board.shift;
    if (view.level.id !== lastLevel || saved !== lastSaved) { lastLevel = view.level.id; lastSaved = saved; word = board.word; shift = board.shift; }
    var marks = board.marks || {};

    holder.appendChild(api.el("p", "note", board.how));
    var note = api.el("div", "margin-note");
    note.appendChild(api.el("span", "small-label", "In the margin"));
    note.appendChild(api.el("p", "cipher-text", board.cipher));
    if (board.reading) {
      note.appendChild(api.el("span", "small-label", "With your key it reads"));
      note.appendChild(api.el("p", "reading-text", board.reading));
    }
    holder.appendChild(note);

    var book = api.el("div", "book-page");
    book.appendChild(api.el("h3", null, board.title));
    var n = 0;
    board.page.forEach(function (line, at) {
      var row = api.el("p", "book-line" + (marks.line === at ? " mark" : ""));
      row.appendChild(api.el("span", "line-number", String(at + 1)));
      if (!usesWord(board.method)) {
        row.appendChild(api.el("span", null, line));
      } else {
        line.split(" ").forEach(function (token) {
          var index = n++;
          var b = api.el("button", "page-word", token);
          b.type = "button";
          b.dataset.key = "word-" + index;
          b.dataset.word = index;
          b.setAttribute("aria-pressed", String(word === index));
          b.addEventListener("click", function () { word = word === index ? null : index; api.redraw(); });
          row.appendChild(b);
        });
      }
      book.appendChild(row);
    });
    holder.appendChild(book);

    var keybar = api.el("div", "key-bar");
    if (usesShift(board.method)) {
      var dial = api.el("div", "dial");
      dial.setAttribute("role", "group");
      dial.setAttribute("aria-label", "Number");
      [["minus", "−", -1, "One lower"], ["plus", "+", 1, "One higher"]].forEach(function (spec, i) {
        var b = api.el("button", null, spec[1]);
        b.type = "button";
        b.dataset.key = spec[0];
        b.dataset.turn = spec[2];
        b.setAttribute("aria-label", spec[3]);
        b.addEventListener("click", function () { turn(board.method, spec[2]); api.redraw(); });
        if (i === 1) dial.appendChild(api.el("output", "dial-value", "Number: " + shift));
        dial.appendChild(b);
      });
      keybar.appendChild(dial);
    }
    var go = api.el("button", "primary", "Read the note");
    go.type = "button";
    go.dataset.key = "read";
    go.addEventListener("click", function () { read(board, api); });
    keybar.appendChild(go);
    holder.appendChild(keybar);
  }

  window.NoyvjLibrary.start({
    slug: "library-cipher",
    modules: ["cipher.py", "levels.py", "rules.py"],
    words: { done: "Read.", locked: "Still in code" },
    draw: draw,
    tutorial: [
      { title: "Notes in the margin", text: "Each note is in code, and its key is hidden in another book. Nothing is timed. Skip any time." },
      { selector: "#level-note", title: "The riddle", text: "This line says what to look for on the page." },
      { selector: "#board", title: "Find the key", text: "Tap the key word on the page, or set the number, then press Read the note. Trying costs nothing." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then the line to read, then the key itself. Only when you ask." },
      { title: "Begin", text: "Start with the lantern count. Your work is saved as you go." }
    ]
  });
})();
