/* Chronicle, extra part 26: the calm extras. The Slow Gallery drifts through the moments already found, one at a time
 * with their sources, and asks for nothing. Browser glue only. */
(function () {
  "use strict";

  var A = window.ChronicleApp;
  var $ = A.$, el = A.el, clear = A.clear, send = A.send, glyph = A.glyph, panel = A.panel;
  var SECONDS = 14;
  var rows = [], at = 0, timer = null, playing = false;

  function still() { return document.documentElement.getAttribute("data-reduced-motion") === "true"; }

  function show() {
    var box = clear($("gallery-stage"));
    var row = rows[at];
    if (!row) { box.appendChild(el("p", "note", "Moments you have found drift past here. Place a few first.")); return; }
    var card = el("article", "gallery-card");
    card.appendChild(glyph(row.kind));
    card.appendChild(el("p", "gallery-date", row.date_label));
    card.appendChild(el("h3", null, row.title));
    if (row.lane !== "set") card.appendChild(el("p", "note", "Meanwhile, " + row.lane));
    card.appendChild(el("p", "note", "Sources"));
    var ul = el("ul", "gallery-sources");
    row.sources.forEach(function (s) {
      var li = el("li"), link = el("a", null, s.title);
      link.href = s.url;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      li.appendChild(link);
      li.appendChild(el("span", "source-meta", s.institution));
      ul.appendChild(li);
    });
    card.appendChild(ul);
    card.appendChild(el("p", "note", (at + 1) + " of " + rows.length));
    box.appendChild(card);
  }

  function schedule() {
    clearTimeout(timer);
    timer = null;
    if (!playing || rows.length < 2) return;
    timer = setTimeout(function () {
      if ($("gallery-panel").hidden) { play(false); return; }
      // never pull a link away from under someone who is using it
      if (!$("gallery-stage").contains(document.activeElement)) step(1);
      schedule();
    }, SECONDS * 1000);
  }

  function play(on) {
    playing = on;
    $("gallery-play-button").textContent = on ? "Pause" : "Drift";
    $("gallery-play-button").setAttribute("aria-pressed", String(on));
    schedule();
  }

  function step(by) {
    if (!rows.length) return;
    at = (at + by + rows.length) % rows.length;
    show();
  }

  function load() {
    var res = send({ action: "lanes" });
    var next = res && res.ok ? res.lanes.rows : [];
    var same = next.length === rows.length && next.every(function (r, i) { return r.id === rows[i].id; });
    if (same && $("gallery-stage").firstChild) return;     // an unrelated redraw must not disturb the card
    rows = next;
    at = Math.min(at, Math.max(0, rows.length - 1));
    show();
  }

  panel("gallery-toggle-button", "gallery-panel", load);
  $("gallery-toggle-button").addEventListener("click", function () { play(!$("gallery-panel").hidden && !still()); });
  $("gallery-play-button").addEventListener("click", function () { play(!playing); });
  $("gallery-back-button").addEventListener("click", function () { step(-1); schedule(); });
  $("gallery-next-button").addEventListener("click", function () { step(1); schedule(); });
})();
