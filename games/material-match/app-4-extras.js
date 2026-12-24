/* Material Match, part 4: the three goals, the points of view and hint ladder under a brief, and the Materials Book.
   Glue only. */
(function () {
  "use strict";

  var A = window.MaterialMatchApp;
  var $ = A.$, el = A.el, setText = A.setText, button = A.button;

  function renderGoals() {
    var list = $("goals");
    if (!A.changed(list, JSON.stringify(A.view.goals))) return;
    A.view.goals.forEach(function (g) {
      var li = el("li", g.done ? "done" : "");
      li.appendChild(el("span", null, (g.done ? "✓ " : "") + g.text));
      li.appendChild(el("span", "goal-count", g.have + " of " + g.need));
      list.appendChild(li);
    });
  }

  function renderNotes() {
    var b = A.view.brief, box = $("notes");
    box.hidden = !b.notes.length;
    var holder = $("note-list");
    if (!A.changed(holder, b.id + b.notes.map(function (n) { return n.read; }).join())) return;
    b.notes.forEach(function (n, i) {
      var item = el("div", "note-item");
      if (!n.read) {
        var hear = button("note-hear", "Hear " + n.who.replace(/^The /, "the "), function () {
          A.send({ action: "note", index: i });
          var again = $("note-list").children[i];
          if (again) again.focus();
        });
        hear.setAttribute("data-testid", "material-match-note-" + i);
        item.appendChild(hear);
      } else {
        item.tabIndex = -1;
        var p = el("p");
        p.appendChild(el("strong", null, n.who + ": "));
        p.appendChild(document.createTextNode(n.says));
        item.appendChild(p);
        var a = el("a", "figure-source", "From " + n.source);
        a.href = n.url; a.target = "_blank"; a.rel = "noopener noreferrer";
        item.appendChild(a);
      }
      holder.appendChild(item);
    });
  }

  function renderHints() {
    var b = A.view.brief, list = $("hint-list");
    if (A.changed(list, b.id + b.hints.map(function (h) { return h.text; }).join())) {
      b.hints.forEach(function (h) {
        var li = el("li");
        li.appendChild(el("strong", null, h.label + ": "));
        li.appendChild(document.createTextNode(h.text));
        list.appendChild(li);
      });
    }
    var ask = $("hint-button");
    ask.hidden = b.hint_level >= b.hint_top;
    setText(ask, b.hint_level === 0 ? "Would you like a suggestion?" : b.hint_level === 1 ? "Another hint" : "Show the answer");
    $("use-answer-button").hidden = b.hint_level < 3 || b.hint_top < 3;
  }

  function renderBook() {
    var holder = $("book-list"), book = A.view.book;
    var known = book.filter(function (m) { return m.known; }).length;
    setText($("book-summary"), known + " of " + book.length + " materials in the book. One goes in when it is part of a pick that works.");
    if (!A.changed(holder, book.map(function (m) { return m.known ? "1" : "0"; }).join(""))) return;
    book.forEach(function (m) {
      var li = el("li", "book-card" + (m.known ? " known" : ""));
      li.appendChild(A.svg(m.svg));
      var body = el("div");
      body.appendChild(el("h3", null, m.name));
      body.appendChild(el("p", "note", m.family + (m.known ? " · ✓ collected" : " · not used yet")));
      if (m.known) {
        body.appendChild(el("p", "book-fact", m.fact));
        var a = el("a", "figure-source", "From " + m.source);
        a.href = m.url; a.target = "_blank"; a.rel = "noopener noreferrer";
        body.appendChild(a);
      }
      li.appendChild(body);
      holder.appendChild(li);
    });
  }

  A.wireExtras = function () {
    $("hint-button").addEventListener("click", function () {
      var level = A.view.brief.hint_level;
      var go = function () { A.send({ action: "hint" }); };
      if (level === 2) A.askThen("material-match-answer", "Show a pick that works for this brief? It takes the puzzle out of this one.", "Show the answer", go);
      else go();
    });
    $("use-answer-button").addEventListener("click", function () { A.send({ action: "useanswer" }); });
    A.wirePanelToggle("book-toggle-button", "book-panel");
  };
  A.renderers.push(renderGoals, renderNotes, renderHints, renderBook);
})();
