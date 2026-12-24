/* Terminal Logs, part 3: the stats, goals, ship map, hint ladder, Archive Index and the Endings book. Glue only. */
(function () {
  "use strict";

  var A = window.TerminalLogsApp;
  var $ = A.$, el = A.el, changed = A.changed, setText = A.setText;

  function renderStats() {
    var t = A.view.totals;
    setText($("stat-read"), t.read + "/" + t.files);
    setText($("stat-ran"), t.ran + "/" + t.scripts);
    setText($("stat-forks"), t.forks + "/" + t.forks_total);
    setText($("stat-endings"), t.endings + "/" + t.endings_total);
    setText($("percent-text"), t.percent + "% of the archive read");
    $("percent-fill").style.width = t.percent + "%";
    var holder = $("map-holder");
    if (holder.dataset.sig !== A.view.map) { holder.dataset.sig = A.view.map; holder.innerHTML = A.view.map; }     // drawn by render.py
  }

  function renderGoals() {
    var list = $("goals-list");
    if (!changed(list, "g" + A.view.goals.map(function (g) { return g.id + g.have; }).join(","))) return;
    if (!A.view.goals.length) { list.appendChild(el("li", null, "Every goal is done. The ship is quiet.")); return; }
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
    var h = A.view.hint;
    var b = $("hint-button");
    setText(b, h.rung === 0 ? "Would you like a suggestion?" : h.rung === 1 ? "Another hint" : h.rung === 2 ? "Another hint: the answer" : "No more hints");
    b.setAttribute("aria-disabled", String(h.rung >= 3));
    $("hint-nudge").hidden = !h.nudge;
    setText($("hint-nudge"), h.nudge ? "Nudge: " + h.nudge : "");
    $("hint-hint").hidden = !h.hint;
    setText($("hint-hint"), h.hint ? "Hint: " + h.hint : "");
    $("hint-answer").hidden = !h.answer;
    setText($("hint-answer"), h.answer ? "Answer: " + h.answer : "");
    var doIt = $("hint-do");
    doIt.hidden = !(h.command || h.rewind !== null);
    setText(doIt, h.command ? "Run: " + h.command : h.rewind !== null ? "Rewind now" : "Do it");
  }

  function renderIndex() {
    var v = A.view, t = v.totals;
    setText($("index-summary"), t.read + " of " + t.files + " files read.");
    setText($("index-toggle-button"), "Archive Index (" + t.read + ")");
    var holder = $("index-groups");
    if (!changed(holder, JSON.stringify(v.index))) return;
    v.index.forEach(function (group) {
      var box = el("details", "index-group");
      box.open = group.dir === v.cwd;
      box.appendChild(el("summary", null, "/" + group.dir + " — " + group.name + " " + group.done + "/" + group.total + (group.done === group.total ? " ✓" : "")));
      var ul = el("ul", "index-list");
      group.files.forEach(function (f) {
        var li = el("li");
        if (!f.path) li.appendChild(el("span", "note", "(not yet written)"));
        else li.appendChild(A.button("index-btn", (f.read ? "✓ " : "") + f.path.split("/")[1], { "data-open": f.path, "data-key": f.path,
          "aria-label": f.path + (f.read ? ", read" : ", unread") }));
        ul.appendChild(li);
      });
      box.appendChild(ul);
      holder.appendChild(box);
    });
    A.restoreFocus(holder);
  }

  function renderBook() {
    var v = A.view, holder = $("book-entries");
    setText($("book-summary"), v.totals.endings + " of " + v.totals.endings_total + " endings seen.");
    setText($("book-toggle-button"), "Endings (" + v.totals.endings + "/" + v.totals.endings_total + ")");
    if (!changed(holder, v.book.map(function (e) { return e.seen ? "1" : "0"; }).join(""))) return;
    v.book.forEach(function (entry, i) {
      var box = el("article", "book-entry" + (entry.seen ? " seen" : ""));
      box.appendChild(el("p", "book-title", entry.seen ? entry.title + " ✓" : "Ending " + (i + 1) + ": not yet seen"));
      if (entry.seen) entry.text.forEach(function (t) { box.appendChild(el("p", null, t)); });
      holder.appendChild(box);
    });
  }

  A.wirePanels = function () {
    $("hint-button").addEventListener("click", function () {
      if ($("hint-button").getAttribute("aria-disabled") === "true") return;
      A.send({ action: "hint" });
    });
    $("hint-do").addEventListener("click", function () {
      var h = A.view.hint;
      if (h.command) A.run(h.command);
      else if (h.rewind !== null) A.rewind(h.rewind);
      $("terminal-panel").focus();
    });
    $("index-groups").addEventListener("click", function (event) {
      var t = event.target.closest("[data-open]");
      if (t) { A.run("read " + t.getAttribute("data-open")); $("terminal-panel").focus(); $("screen").scrollIntoView({ block: "nearest" }); }
    });
  };
  A.renderers.push(renderStats, renderGoals, renderHints, renderIndex, renderBook);
})();
