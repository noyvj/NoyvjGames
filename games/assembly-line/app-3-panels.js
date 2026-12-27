/* Assembly Line, part 3: difficulty, stats, the order board, the Design Book, Toy Shelf, Parts Cabinet, goals, achievements, About, What's New and the
   tutorial steps. Glue only. */
(function () {
  "use strict";

  var A = window.AssemblyLineApp;
  var $ = A.$, el = A.el, setText = A.setText, changed = A.changed, button = A.button;

  function renderLevels() {
    var box = $("level-buttons");
    if (changed(box, "levels")) {
      A.view.levels.forEach(function (l) {
        var btn = button("level", l.word, "assembly-line-level-" + l.id);
        btn.setAttribute("data-level", l.id);
        box.appendChild(btn);
      });
    }
    A.view.levels.forEach(function (l) {
      box.querySelector('[data-level="' + l.id + '"]').setAttribute("aria-pressed", String(l.current));
      if (l.current) setText($("level-note"), l.note);
    });
  }

  function renderStats() {
    var s = A.view.stats;
    setText($("stat-toys"), s.toys + "/" + s.orders);
    setText($("stat-medals"), s.medals + "/" + s.medals_total);
    setText($("stat-designs"), s.designs);
    setText($("stat-shapes"), s.shapes + "/" + s.shapes_total);
  }

  function renderBoard() {
    var board = $("board");
    var sig = A.view.board.map(function (z) { return z.orders.map(function (o) { return o.status + o.current + o.medals.length; }).join(); }).join("|");
    if (!changed(board, sig)) return;
    A.view.board.forEach(function (chapter) {
      board.appendChild(el("h3", "chapter-title", chapter.title + " · " + chapter.done + "/" + chapter.total));
      board.appendChild(el("p", "note", chapter.blurb));
      var list = el("ul", "order-list");
      chapter.orders.forEach(function (o) {
        var li = el("li");
        var btn = button("order-pick" + (o.delivered ? " delivered" : "") + (o.current ? " current" : ""), undefined, "assembly-line-order-" + o.id);
        btn.setAttribute("data-order", o.id);
        btn.appendChild(el("span", "pick-name", o.title));
        btn.appendChild(el("span", "pick-status", (o.current ? "On the floor. " : "") + o.status + " · " + o.size));
        if (o.medals.length) btn.appendChild(el("span", "pick-medals", "★ " + o.medals.join(", ")));
        li.appendChild(btn);
        list.appendChild(li);
      });
      board.appendChild(list);
    });
  }

  function renderBook() {
    var b = A.view.book;
    setText($("book-summary"), b.total ? b.total + " working design" + (b.total === 1 ? "" : "s") + " kept." :
      "No designs yet. Every working line you run is kept here.");
    var floors = $("book-floors");
    if (changed(floors, b.open + b.floors.map(function (f) { return f.id + f.count; }).join())) {
      b.floors.forEach(function (f) {
        var btn = button("chip", f.name + " (" + f.count + ")", "assembly-line-book-" + f.id);
        btn.setAttribute("data-book", f.id);
        btn.setAttribute("aria-pressed", String(f.id === b.open));
        floors.appendChild(btn);
      });
    }
    var list = $("book-list");
    if (!changed(list, "b" + b.open + b.designs.map(function (d) { return d.words.join() + d.on_floor; }).join("|"))) return;
    b.designs.forEach(function (d) {
      var li = el("li", "design-card" + (d.on_floor ? " on-floor" : ""));
      li.appendChild(A.art("div", "design-art", d.art));
      li.appendChild(el("p", "entry-name", "Design " + d.number));
      li.appendChild(el("p", "note", d.words.join(", ")));
      if (d.medals.length) li.appendChild(el("p", "pick-medals", "★ " + d.medals.join(", ")));
      var btn = button(null, d.on_floor ? "On the floor now" : "Put on the floor", "assembly-line-load-" + d.index);
      btn.setAttribute("data-load", d.index);
      btn.setAttribute("aria-label", "Put design " + d.number + " of " + b.name + " on the floor");
      li.appendChild(btn);
      list.appendChild(li);
    });
  }

  function cards(list, rows, sig, build) {
    if (!changed(list, sig)) return;
    rows.forEach(function (row) {
      var li = el("li", "collect-card" + (build.seen(row) ? " seen" : ""));
      li.appendChild(A.art("div", "entry-art", row.art));
      li.appendChild(el("p", "entry-name", row.name));
      li.appendChild(el("p", "note", build.note(row)));
      list.appendChild(li);
    });
  }

  function renderCollections() {
    var s = A.view.stats;
    setText($("shelf-summary"), s.toys + " of " + s.orders + " toys on the shelf.");
    setText($("cabinet-summary"), s.shapes + " of " + s.shapes_total + " shapes made.");
    cards($("shelf-list"), A.view.shelf, "s" + A.view.shelf.map(function (r) { return r.made ? r.medals + 1 : 0; }).join(), {
      seen: function (r) { return r.made; },
      note: function (r) { return r.made ? r.medals + " of 3 medals" : "Not delivered yet"; }
    });
    cards($("cabinet-list"), A.view.cabinet, "c" + A.view.cabinet.map(function (r) { return r.seen ? 1 : 0; }).join(""), {
      seen: function (r) { return r.seen; },
      note: function (r) { return r.seen ? "Made" : "Not made yet"; }
    });
  }

  function renderGoals() {
    var list = $("goals-list");
    if (!changed(list, "g" + A.view.goals.map(function (g) { return g.id + g.have; }).join(","))) return;
    if (!A.view.goals.length) { list.appendChild(el("li", null, "Every goal is done. The shelf is full and the works hum.")); return; }
    A.view.goals.forEach(function (g) {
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

  function renderAchievements() {
    var v = A.view;
    var list = $("achievements-list");
    if (changed(list, v.achievements.map(function (a) { return a.id + a.have; }).join(","))) {
      v.achievements.forEach(function (a) {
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
    var earnedNow = v.achievements.filter(function (a) { return a.earned; }).map(function (a) { return a.id; });
    setText($("achievements-count"), v.achievements_summary.text);
    setText($("achievements-toggle-button"), "Achievements (" + earnedNow.length + "/" + v.achievements.length + ")");
    if (A.knownEarned !== null) {
      v.achievements.forEach(function (a) { if (a.earned && A.knownEarned.indexOf(a.id) === -1) A.unlocked.push(a.label); });
    }
    A.knownEarned = earnedNow;
  }

  function fillList(list, lines) {
    list.textContent = "";
    lines.forEach(function (t) { list.appendChild(el("li", null, t)); });
  }
  function renderInfo() {
    var info = A.view.info;
    if (!info || $("how-list").children.length) return;
    setText($("info-page-framing"), info.framing);
    setText($("how-heading"), info.how_heading);
    setText($("pledge-heading"), info.pledge_heading);
    fillList($("how-list"), info.how);
    fillList($("pledge-list"), info.pledge);
  }

  // ---- what's new: the page sets window.CHANGELOG_JSON (the raw text of changelog.json) for shared/whats-new-banner.js ----
  function renderChangelog(entries) {
    var holder = $("changelog-entries");
    holder.textContent = "";
    entries.forEach(function (entry) {
      var row = el("article", "changelog-entry");
      row.appendChild(el("div", "changelog-date", entry.date));
      row.appendChild(el("p", "changelog-text", entry.entry));
      holder.appendChild(row);
    });
    $("changelog-toggle-button").textContent = "What's New (" + entries.length + ")";
  }
  A.loadChangelog = function () {
    return fetch("changelog.json").then(function (r) { return r.text(); }).then(function (text) {
      window.CHANGELOG_JSON = text;
      var data = JSON.parse(text);
      var list = Array.isArray(data) ? data : (data && data.changelog) || [];
      renderChangelog(list.slice().sort(function (a, b) { return a.date === b.date ? 0 : (a.date < b.date ? 1 : -1); }));   // same day: file order, newest first
    }).catch(function () { renderChangelog([]); });
  };

  var TUTORIAL_STEPS = [
    { title: "The toy works", text: "Raw stock comes out of the feeders. Lay a line that turns it into the ordered toy and carries it to the loading dock. Skip any time and reopen this from the Tutorial button." },
    { selector: "#table-panel", title: "The floor", text: "Choose a piece, then tap squares. Tap a path one square after another and the belts turn to follow. Tap a piece again with itself to turn it." },
    { selector: "#level-panel", title: "How much help", text: "Easy shows which part is on each square while you build. Hard shows nothing until you run the line. Medals are the same at every level." },
    { selector: "#board-panel", title: "Order board", text: "Every order is open. Each has three medals: fewest pieces, fewest squares, fewest coins. The Free Floor is below." },
    { selector: "#book-toggle-button", title: "Design Book", text: "Every working design is kept. Put any of them back on the floor and improve it." },
    { selector: "#goals", title: "Your goals", text: "The next three achievements stay in view. Do them in any order." },
    { selector: "#settings-toggle-button", title: "Effects and sound", text: "Every effect has its own switch. Sound is off until you turn it on." },
    { title: "You are ready", text: "Nothing is timed and nothing is lost: a line that jams just says where. Your game is saved as you go." }
  ];
  A.TUTORIAL_STEPS = TUTORIAL_STEPS;
  A.initTutorial = function () {
    var steps = window.ASSEMBLY_LINE_PC_TUTORIAL_STEPS || TUTORIAL_STEPS;
    if (window.GameTutorial) window.GameTutorial.init(steps, { gameId: "assembly-line" });
  };

  A.wirePanels = function () {
    ["book", "shelf", "cabinet", "achievements", "changelog", "info-page"].forEach(function (name) {
      A.wirePanelToggle(name + "-toggle-button", name + "-panel");
    });
    $("level-buttons").addEventListener("click", function (e) {
      var btn = e.target.closest("[data-level]");
      if (!btn) return;
      A.lsSet(A.LEVEL_KEY, btn.getAttribute("data-level"));
      A.send({ action: "difficulty", level: btn.getAttribute("data-level") });
    });
    $("board").addEventListener("click", function (e) {
      var btn = e.target.closest("[data-order]");
      if (btn) A.startOrder(btn.getAttribute("data-order"));
    });
    $("book-floors").addEventListener("click", function (e) {
      var btn = e.target.closest("[data-book]");
      if (!btn) return;
      var id = btn.getAttribute("data-book");
      A.send({ action: "book", order: id });
      var again = $("book-floors").querySelector('[data-book="' + id + '"]');
      if (again) again.focus();
    });
    $("book-list").addEventListener("click", function (e) {
      var btn = e.target.closest("[data-load]");
      if (!btn || !A.view.book.open) return;
      A.act({ action: "load", order: A.view.book.open, index: Number(btn.getAttribute("data-load")) });
    });
  };
  A.renderers.push(renderLevels, renderStats, renderBoard, renderBook, renderCollections, renderGoals, renderAchievements, renderInfo);
})();
