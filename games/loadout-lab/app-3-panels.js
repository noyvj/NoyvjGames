/* Loadout Lab, part 3: the stats strip, the three goals, the hint ladder, the Build Book and the Parts Shelf. Glue only. */
(function () {
  "use strict";

  var A = window.LoadoutLabApp;
  var $ = A.$, el = A.el, button = A.button, changed = A.changed, setText = A.setText;

  function renderStats() {
    var t = A.view.totals;
    setText($("stat-passed"), t.passed + "/" + t.total);
    setText($("stat-builds"), t.builds + "/" + t.builds_total);
    setText($("stat-broken"), t.broken + "/" + t.total);
    setText($("stat-parts"), t.parts + "/24");
  }

  function renderGoals() {
    var list = $("goals-list");
    if (!changed(list, "g" + A.view.goals.map(function (g) { return g.id + g.have; }).join(","))) return;
    if (!A.view.goals.length) { list.appendChild(el("li", null, "Every goal is done. Quill has nothing left to count.")); return; }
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

  function renderHints() {
    var c = A.view.challenge, h = c.hint;
    var btn = $("hint-button");
    btn.hidden = h.rung >= 3;
    setText(btn, h.rung === 0 ? "Would you like a suggestion?" : (h.rung === 1 ? "Another hint: one part" : "Show a whole passing build"));
    $("hint-nudge").hidden = !h.nudge;
    setText($("hint-nudge"), h.nudge ? "Nudge: " + h.nudge : "");
    $("hint-hint").hidden = !h.hint;
    setText($("hint-hint"), h.hint ? "Hint: " + h.hint : "");
    $("hint-answer").hidden = !h.answer;
    setText($("hint-answer"), h.answer ? "Answer: " + h.answer : "");
    $("build-button").hidden = !h.answer;
    $("clue-button").hidden = Boolean(c.clue) || c.stamped;
    $("hint-clue").hidden = !c.clue;
    setText($("hint-clue"), c.clue ? "Clue: " + c.clue : "");
  }

  function buildName(code) {
    return A.view.shelf.map(function (group, s) { return group.parts[Number(code.charAt(s))].name; }).join(", ");
  }

  function renderBook() {
    var t = A.view.totals;
    setText($("book-summary"), t.builds + " of " + t.builds_total + " passing builds filed. " + t.broken + " of " + t.total +
      " Broken stamps. Every build found for " + t.complete + " challenges.");
    setText($("book-toggle-button"), "Build Book (" + t.builds + ")");
    var pages = $("book-pages");
    var sig = "b" + JSON.stringify(A.view.book) + A.view.chapters.map(function (c) {
      return +c.open + c.challenges.map(function (x) { return +x.stamped; }).join("");
    }).join();
    var openPages = Array.prototype.map.call(pages.querySelectorAll("details[open]"), function (d) { return d.getAttribute("data-page"); });
    if (!changed(pages, sig)) return;
    A.view.chapters.forEach(function (chapter) {
      pages.appendChild(el("h3", null, chapter.name + " (" + chapter.done + "/" + chapter.total + " passed)"));
      if (!chapter.open) pages.appendChild(el("p", "note", chapter.need));
      chapter.challenges.forEach(function (c) {
        if (!c.open) return;
        var page = el("details", "book-page");
        page.setAttribute("data-page", c.id);
        page.open = openPages.indexOf(c.id) !== -1;
        page.appendChild(el("summary", null, c.name + ": found " + c.filed + " of " + c.passes + " passes" + (c.stamped ? " · ★ Broken" : "")));
        var list = el("ul", "plain-list");
        (A.view.book[c.id] || []).forEach(function (code) {
          var li = el("li");
          li.appendChild(el("span", null, buildName(code)));
          var open = button("small", "Put on the bench");
          open.setAttribute("data-load", c.id + ":" + code);
          li.appendChild(open);
          list.appendChild(li);
        });
        page.appendChild(list);
        var go = button("small", "Open this job");
        go.setAttribute("data-open-job", c.id);
        page.appendChild(go);
        pages.appendChild(page);
      });
    });
  }

  function renderShelf() {
    var used = A.view.used_parts;
    setText($("shelf-summary"), A.view.totals.parts + " of 24 parts run.");
    setText($("shelf-toggle-button"), "Parts Shelf (" + A.view.totals.parts + "/24)");
    var holder = $("shelf-parts");
    if (!changed(holder, "s" + JSON.stringify(used) + JSON.stringify(A.view.book))) return;
    var names = {};
    A.view.chapters.forEach(function (ch) { ch.challenges.forEach(function (c) { names[c.id] = c.name; }); });
    A.view.shelf.forEach(function (group, s) {
      holder.appendChild(el("h3", null, group.name + "s"));
      var grid = el("div", "card-grid");
      group.parts.forEach(function (part, n) {
        var info = used[part.id];
        var card = el("article", "card" + (info.run ? " run" : ""));
        var head = el("p", "card-title");
        var icon = el("span", "part-icon");
        icon.innerHTML = A.view.icons[part.id];
        head.appendChild(icon);
        head.appendChild(el("span", null, part.name));
        card.appendChild(head);
        card.appendChild(el("p", "note", part.numbers + (part.note ? ". " + part.note : "") + " (" + part.tags.join(", ") + ")"));
        card.appendChild(el("p", "note", info.run ? "Run on the bench. In " + info.filed + " filed builds." : "Not run yet."));
        if (info.filed) {
          var box = el("details");
          box.appendChild(el("summary", null, "Which builds"));
          var list = el("ul", "plain-list");
          Object.keys(A.view.book).sort().forEach(function (id) {
            A.view.book[id].forEach(function (code) {
              if (Number(code.charAt(s)) === n) list.appendChild(el("li", null, names[id] + ": " + buildName(code)));
            });
          });
          box.appendChild(list);
          card.appendChild(box);
        }
        grid.appendChild(card);
      });
      holder.appendChild(grid);
    });
    var pairs = $("pair-list");
    if (changed(pairs, "p")) A.view.pair_rules.forEach(function (p) { pairs.appendChild(el("li", null, p.name + ". " + p.text)); });
  }

  A.wirePanels = function () {
    $("hint-button").addEventListener("click", function () {
      if ($("hint-button").hidden) return;
      A.go({ action: "hint" });
      if ($("hint-button").hidden && document.activeElement === document.body) $("hint-box").focus();
    });
    $("build-button").addEventListener("click", function () { A.go({ action: "build" }); A.toBench(); });
    $("clue-button").addEventListener("click", function () { A.go({ action: "clue" }); });
    A.wirePanelToggle("book-toggle-button", "book-panel");
    A.wirePanelToggle("shelf-toggle-button", "shelf-panel");
    $("book-pages").addEventListener("click", function (e) {
      var load = e.target.closest("[data-load]");
      var open = e.target.closest("[data-open-job]");
      if (load) {
        var at = load.getAttribute("data-load").split(":");
        A.go({ action: "challenge", id: at[0] });
        A.go({ action: "load", code: at[1] });
        A.toBench();
      } else if (open) {
        A.go({ action: "challenge", id: open.getAttribute("data-open-job") });
        A.toBench();
      }
    });
  };
  A.renderers.push(renderStats, renderGoals, renderHints, renderBook, renderShelf);
})();
