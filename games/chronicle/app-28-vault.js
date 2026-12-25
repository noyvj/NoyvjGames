/* Chronicle, extra part 28: the vault. A dim low-poly archive drawn in code: one shelf for each kind of thing, a lamp
 * that warms as its shelf fills, and a case for each item that lights up once it is found. Browser glue only. */
(function () {
  "use strict";

  var A = window.ChronicleApp;
  var $ = A.$, el = A.el, clear = A.clear, send = A.send, panel = A.panel, button = A.button,
      openArchive = A.openArchive;

  function svg(box, body, cls) {
    var n = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    n.setAttribute("viewBox", box);
    n.setAttribute("aria-hidden", "true");
    n.setAttribute("class", cls);
    n.innerHTML = body;
    return n;
  }
  function poly(points, fill) { return '<polygon points="' + points + '" fill="' + fill + '"/>'; }

  // what stands inside a lit case, one low-poly shape for each kind
  var OBJECTS = {
    event: poly("14,34 24,14 30,34", "#e8c46a") + poly("24,14 34,34 30,34", "#b98f3c"),
    context: poly("24,14 34,22 24,26", "#7fc3d0") + poly("24,14 14,22 24,26", "#5a9aab") + poly("14,22 24,36 24,26", "#3f7484") + poly("34,22 24,36 24,26", "#4c879a"),
    person: poly("20,16 24,12 28,16 26,22 22,22", "#e3b58c") + poly("15,34 19,24 29,24 33,34", "#8a6fb0") + poly("24,24 29,24 33,34", "#6c5390"),
    place: poly("12,34 20,18 26,28", "#7fae78") + poly("20,34 29,14 37,34", "#5e8a5b") + poly("29,14 37,34 31,34", "#47704a"),
    relation: poly("12,28 18,22 22,30", "#e8c46a") + poly("28,20 36,16 34,26", "#e8c46a") + '<path d="M18 26L31 21" stroke="#e8c46a" stroke-width="2.5"/>',
    record: poly("15,14 31,12 34,34 17,35", "#d8d0ba") + poly("31,12 34,34 29,30", "#aaa18a"),
    account: poly("13,17 25,13 27,32 15,35", "#cfc7b0") + poly("23,16 35,19 33,36 22,33", "#a89f87"),
    decision: poly("22,36 22,24 26,24 26,36", "#b98f3c") + poly("24,26 12,16 16,13", "#e8c46a") + poly("24,26 36,16 32,13", "#e8c46a"),
  };

  function caseArt(kind, found) {
    var art = poly("6,10 24,2 42,10 24,16", found ? "#46557f" : "#232a40") +
      poly("6,10 24,16 24,44 6,38", found ? "#2c3756" : "#171c2b") +
      poly("24,16 42,10 42,38 24,44", found ? "#232d47" : "#121622") +
      poly("9,13 39,13 36,37 12,37", found ? "#3a4a72" : "#1a2031");
    if (found) art += OBJECTS[kind] || OBJECTS.event;
    return svg("0 0 48 46", art, "vault-art");
  }

  function lampArt(share) {
    var warm = (0.12 + 0.6 * share).toFixed(2);
    return svg("0 0 48 56", '<circle cx="24" cy="22" r="22" fill="#f4c96a" opacity="' + (warm * 0.45).toFixed(2) + '"/>' +
      poly("14,24 24,8 34,24", "#3b3f52") + poly("24,8 34,24 24,24", "#2a2d3c") + poly("18,24 30,24 24,32", "rgba(255,213,128," + warm + ")") +
      poly("22,32 26,32 27,48 21,48", "#2a2d3c") + poly("14,48 34,48 38,54 10,54", "#3b3f52"), "vault-lamp");
  }

  var chosen = null;

  function about(entry, group) {
    var box = clear($("vault-about"));
    if (!entry.found) { box.appendChild(el("p", "note", "An empty case on the " + group.title + " shelf. " + (entry.hint ? "Where to look: " + entry.hint + "." : ""))); return; }
    box.appendChild(el("p", "checklist-total", entry.title));
    if (entry.date_label) box.appendChild(el("p", "note", entry.date_label));
    box.appendChild(button("Open in the archive", "vault-open", function () {
      if ($("archive-panel").hidden) $("archive-toggle-button").click();
      else openArchive();
      var tile = document.querySelector('#archive-body [data-fk="tile-' + entry.id + '"]');
      if (tile) { tile.click(); tile.focus(); }
    }));
  }

  panel("vault-toggle-button", "vault-panel", function () {
    var res = send({ action: "archive" });
    if (!res || !res.ok) return;
    var box = clear($("vault-room"));
    res.archive.groups.forEach(function (g) {
      var found = g.entries.filter(function (e) { return e.found; }).length;
      var bay = el("section", "vault-bay");
      var head = el("h3", null, g.title + ": " + found + " of " + g.entries.length);
      bay.appendChild(lampArt(g.entries.length ? found / g.entries.length : 0));
      bay.appendChild(head);
      var shelf = el("div", "vault-shelf");
      g.entries.forEach(function (e) {
        var b = button("", "vault-" + g.id + "-" + e.id, function () { chosen = e.id; about(e, g); }, "vault-case" + (e.found ? " lit" : ""));
        b.setAttribute("aria-label", e.found ? e.title : "Empty case on the " + g.title + " shelf");
        b.appendChild(caseArt(e.kind, e.found));
        shelf.appendChild(b);
        if (chosen === e.id) about(e, g);
      });
      bay.appendChild(shelf);
      bay.appendChild(svg("0 0 100 8", poly("0,0 100,0 98,4 2,4", "#4a3a2c") + poly("2,4 98,4 97,8 3,8", "#2f2419"), "vault-plank"));
      bay.lastChild.setAttribute("preserveAspectRatio", "none");
      box.appendChild(bay);
    });
  });
})();
