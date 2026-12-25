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

  // the archivist's footnotes: about paperwork only, never about the history itself
  var FOOTNOTES = [
    "This footnote has been filed under F, for footnote. Nobody is proud of the system.",
    "Three sources per claim. The fourth is out getting the paperclips back.",
    "The index to the index is nearly finished. Its index is not.",
    "A form exists for requesting more forms. It is out of stock.",
    "Box 12 is labelled Miscellaneous. So is the shelf it sits on.",
    "The archive regrets that the stapler has been reclassified as an artefact.",
    "Please return folders to where you found them, or to where they should have been.",
    "Dates are kept in order. The people keeping them are another matter.",
    "A memo about reducing memos has been circulated twice.",
    "The rubber stamp says RECEIVED. It has not said anything else in years.",
    "Filed alphabetically, then chronologically, then by whoever got there first.",
    "Somebody has alphabetised the alphabet. We are not discussing it.",
  ];
  var notesOn = A.kit.recall("footnotes", true) !== false;
  function footnote() {
    var line = $("footnote"), u = A.view && A.view.understood;
    line.hidden = !notesOn || !u;
    if (!line.hidden) line.textContent = "Archivist's footnote: " + FOOTNOTES[u.total % FOOTNOTES.length];
  }
  A.hooks.push(footnote);
  $("footnotes-checkbox").checked = notesOn;
  $("footnotes-checkbox").addEventListener("change", function (ev) {
    notesOn = ev.target.checked;
    A.kit.remember("footnotes", notesOn);
    footnote();
  });

  // the curator droid: no voice and no words, only what shows on its face. Decoration, so screen readers skip it.
  var FACES = {
    idle: '<circle cx="24" cy="31" r="2.5"/><circle cx="40" cy="31" r="2.5"/>',
    found: '<path d="M32 22l3 6 7 1-5 5 1 7-6-3-6 3 1-7-5-5 7-1z"/>',
    done: '<path d="M22 31l7 7 13-14" fill="none" stroke-width="4" stroke="currentColor"/>',
    think: '<circle cx="23" cy="31" r="2.5"/><circle cx="32" cy="31" r="2.5"/><circle cx="41" cy="31" r="2.5"/>',
    look: '<path d="M20 31q4-6 8 0M36 31q4-6 8 0" fill="none" stroke-width="3" stroke="currentColor"/>',
  };
  var droidOn = A.kit.recall("droid", true) !== false, seen = null, rest = null;
  function face(name) {
    $("droid").setAttribute("data-face", name);
    $("droid-face").innerHTML = FACES[name];
  }
  A.hooks.push(function () {
    var v = A.view, box = $("droid");
    box.hidden = !droidOn || !v || !v.understood;
    if (box.hidden) return;
    var now = { total: v.understood.total, message: (v.puzzle && v.puzzle.message) || "", status: v.puzzle && v.puzzle.status, mode: v.mode };
    var mood = null;
    if (!seen) mood = "look";
    else if (now.status === "solved" && seen.status === "playing") mood = "done";
    else if (now.total > seen.total) mood = "found";
    else if (now.message && now.message !== seen.message) mood = "think";
    else if (now.mode !== seen.mode) mood = "look";
    seen = now;
    if (!mood) return;
    face(mood);
    clearTimeout(rest);
    rest = setTimeout(function () { face("idle"); }, 4000);
  });
  $("droid-checkbox").checked = droidOn;
  $("droid-checkbox").addEventListener("change", function (ev) {
    droidOn = ev.target.checked;
    A.kit.remember("droid", droidOn);
    $("droid").hidden = !droidOn;
    if (droidOn) face("idle");
  });

  // half-asleep mode: a dim palette, big cards, and one tap does the whole move (no carrying, no dragging)
  var sleep = A.kit.recall("sleep", false) === true;
  function applySleep() {
    document.documentElement.setAttribute("data-sleep", String(sleep));
    $("sleep-toggle-button").setAttribute("aria-pressed", String(sleep));
    $("sleep-note").hidden = !sleep;
  }
  applySleep();
  $("sleep-toggle-button").addEventListener("click", function () {
    sleep = !sleep;
    A.kit.remember("sleep", sleep);
    A.selected = null;
    applySleep();
    A.render();
    A.announce(sleep ? "Bed mode on. One tap places a card." : "Bed mode off.");
  });
  A.hooks.push(function () {
    if (!sleep) return;
    Array.prototype.forEach.call(document.querySelectorAll("#slots .slot, #tray .card"), function (n) { n.draggable = false; });
  });
  document.addEventListener("click", function (ev) {
    if (!sleep || !A.view || !A.view.puzzle || A.view.puzzle.status !== "playing" || !ev.target.closest) return;
    var card = ev.target.closest("#tray .card"), slot = ev.target.closest("#slots .slot");
    if (card) {
      var free = A.view.puzzle.slots.filter(function (s) { return !s.card; })[0];
      if (!free) return;
      ev.stopPropagation();
      A.placeCard(card.getAttribute("data-card"), free.index);
    } else if (slot) {
      var s = A.view.puzzle.slots[parseInt(slot.getAttribute("data-slot"), 10)];
      if (!s.card || s.locked) return;
      ev.stopPropagation();
      A.unplaceSlot(s.index);
    }
  }, true);

  panel("gallery-toggle-button", "gallery-panel", load);
  $("gallery-toggle-button").addEventListener("click", function () { play(!$("gallery-panel").hidden && !still()); });
  $("gallery-play-button").addEventListener("click", function () { play(!playing); });
  $("gallery-back-button").addEventListener("click", function () { step(-1); schedule(); });
  $("gallery-next-button").addEventListener("click", function () { step(1); schedule(); });
})();
