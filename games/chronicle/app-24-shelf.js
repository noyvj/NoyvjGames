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
      li.appendChild(el("span", "source-meta", s.institution + ", read " + s.accessed));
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

  function ask() {
    var year = parseInt($("year-input").value, 10);
    if (isNaN(year)) { clear($("year-body")).appendChild(el("p", "note", "Type a year first.")); return; }
    chosenYear = year;
    if (A.engineReady) show(year);
  }

  panel("year-toggle-button", "year-panel", drawYears);
  $("year-go-button").addEventListener("click", ask);
  $("year-input").addEventListener("keydown", function (ev) { if (ev.key === "Enter") ask(); });
})();
