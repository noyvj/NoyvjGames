/* Chronicle, extra part 24: things to come back to: the same year across every set. Browser glue only. */
(function () {
  "use strict";

  var A = window.ChronicleApp;
  var $ = A.$, el = A.el, clear = A.clear, send = A.send, announce = A.announce, panel = A.panel,
      button = A.button;
  var chosenYear = null;

  function sources(list) {
    var d = el("details", "year-sources");
    d.appendChild(el("summary", null, "Sources (" + list.length + ")"));
    var ul = el("ul");
    list.forEach(function (s) {
      var li = el("li"), link = el("a", null, s.title);
      link.href = s.url;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      li.appendChild(link);
      li.appendChild(el("span", "source-meta", s.institution + ", read " + s.read));
      ul.appendChild(li);
    });
    d.appendChild(ul);
    return d;
  }

  function show(year) {
    var res = send({ action: "year", year: year });
    var box = clear($("year-body"));
    if (!res || !res.ok) { box.appendChild(el("p", "note", (res && res.error) || "That year cannot be shown.")); return; }
    var found = res.year;
    var head = found.entries.length
      ? found.label + ": " + found.entries.length + (found.entries.length === 1 ? " moment" : " moments") + " you have found."
      : "Nothing you have found yet is from " + found.label + ".";
    box.appendChild(el("p", "checklist-total", head));
    var ul = el("ul", "note-list");
    found.entries.forEach(function (e) {
      var li = el("li");
      li.appendChild(el("strong", null, e.title));
      li.appendChild(el("span", "source-meta", e.date_label + " \u00b7 from " + e.set_title));
      var card = send({ action: "card", set: e.set, event: e.id });
      if (card && card.ok && card.card.sources) li.appendChild(sources(card.card.sources));
      ul.appendChild(li);
    });
    box.appendChild(ul);
  }

  function drawYears() {
    var res = send({ action: "years" });
    var box = clear($("year-chips"));
    if (!res || !res.ok) return;
    if (!res.years.length) box.appendChild(el("p", "note", "Years appear here as you find moments."));
    res.years.forEach(function (y) {
      var b = button(y.label + " (" + y.count + ")", "year-" + y.year, function () {
        chosenYear = y.year;
        $("year-input").value = y.year;
        show(y.year);
        announce("Showing " + y.label + ".");
      });
      b.setAttribute("aria-label", y.label + ": " + y.count + " found");
      box.appendChild(b);
    });
    if (chosenYear !== null) show(chosenYear);
  }

  function askYear() {
    var year = parseInt($("year-input").value, 10);
    if (isNaN(year)) { clear($("year-body")).appendChild(el("p", "note", "Type a year first.")); return; }
    chosenYear = year;
    if (A.engineReady) show(year);
  }

  function say(text) { $("shelf-message").textContent = text; announce(text); }

  function ask(request, done) {
    var res = A.act(request);
    if (res) say(res.ok ? done : res.error);
    return res && res.ok;
  }

  var drawShelf = panel("shelf-toggle-button", "shelf-panel", function () {
    drawRestores();
    $("shelf-keep-button").disabled = !A.view.can_keep;
    var list = clear($("shelf-list"));
    if (!A.view.shelf.length) list.appendChild(el("li", "note", "Nothing on the shelf yet."));
    A.view.shelf.forEach(function (row, i) {
      var li = el("li");
      li.appendChild(el("strong", null, row.name));
      li.appendChild(el("span", "source-meta", row.about));
      var play = button("Play again", "shelf-play-" + i, function () {
        if (ask({ action: "bookmark_play", name: row.name }, "Playing " + row.name + ".")) $("mode-tabs").scrollIntoView({ block: "start" });
      });
      play.setAttribute("aria-label", "Play again: " + row.name);
      var drop = button("Remove", "shelf-drop-" + i, function () { ask({ action: "unbookmark", name: row.name }, "Removed " + row.name + "."); });
      drop.setAttribute("aria-label", "Remove from the shelf: " + row.name);
      li.appendChild(play);
      li.appendChild(drop);
      list.appendChild(li);
    });
  });
  function drawRestores() {
    $("restore-save-button").disabled = !A.view.can_keep;
    var list = clear($("restore-list"));
    if (!A.view.restores.length) list.appendChild(el("li", "note", "No restore points yet."));
    A.view.restores.forEach(function (row, i) {
      var li = el("li");
      li.appendChild(el("strong", null, row.name));
      li.appendChild(el("span", "source-meta", row.about));
      var back = button("Rewind to here", "restore-load-" + i, function () {
        A.selected = null; A.webPick = null;
        if (ask({ action: "restore_load", name: row.name }, "Rewound to " + row.name + ".")) $("mode-tabs").scrollIntoView({ block: "start" });
      });
      back.setAttribute("aria-label", "Rewind to " + row.name);
      var drop = button("Remove", "restore-drop-" + i, function () { ask({ action: "restore_remove", name: row.name }, "Removed " + row.name + "."); });
      drop.setAttribute("aria-label", "Remove restore point: " + row.name);
      li.appendChild(back);
      li.appendChild(drop);
      list.appendChild(li);
    });
  }
  function mark() {
    if (ask({ action: "restore_save", name: $("restore-name").value }, "Spot marked.")) $("restore-name").value = "";
  }
  $("restore-save-button").addEventListener("click", mark);
  $("restore-name").addEventListener("keydown", function (ev) { if (ev.key === "Enter") mark(); });

  function keep() {
    if (ask({ action: "bookmark", name: $("shelf-name").value }, "Kept on the shelf.")) $("shelf-name").value = "";
    drawShelf();
  }
  $("shelf-keep-button").addEventListener("click", keep);
  $("shelf-name").addEventListener("keydown", function (ev) { if (ev.key === "Enter") keep(); });

  panel("year-toggle-button", "year-panel", drawYears);
  $("year-go-button").addEventListener("click", askYear);
  $("year-input").addEventListener("keydown", function (ev) { if (ev.key === "Enter") askYear(); });

  // what the other parts use (see the File map in CLAUDE.md)
  A.sourceList = sources;
})();
