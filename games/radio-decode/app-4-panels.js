/* Radio Decode, part 4: the Logbook (the map of every station and the entries, each with its raw signal) and the Toolkit shelf. Glue only. */
(function () {
  "use strict";

  var A = window.RadioDecodeApp;
  var $ = A.$, el = A.el, changed = A.changed;

  function renderMap() {
    var holder = $("band-map");
    var sig = A.view.logbook.map(function (b) { return b.open + b.ids.map(function (s) { return s.filed ? "1" : "0"; }).join(""); }).join();
    if (!changed(holder, sig)) return;
    A.view.logbook.forEach(function (band) {
      var row = el("div", "map-row");
      row.appendChild(el("span", "map-name", band.name + (band.open ? "" : " (shut)")));
      var lights = el("span", "map-lights");
      band.ids.forEach(function (s) {
        var btn = el("button", "light" + (s.filed ? " lit" : ""), s.filed ? "✓" : String(s.number));
        btn.type = "button";
        btn.setAttribute("data-id", s.id);
        btn.setAttribute("aria-label", band.name + " station " + s.number + (s.filed ? ", decoded" : ", not decoded yet"));
        if (!band.open) btn.setAttribute("aria-disabled", "true");
        lights.appendChild(btn);
      });
      row.appendChild(lights);
      holder.appendChild(row);
    });
  }

  function renderEntries() {
    var holder = $("logbook-entries");
    var t = A.view.totals;
    A.setText($("logbook-summary"), t.decoded + " of " + t.total + " messages decoded.");
    var sig = A.view.logbook.map(function (b) { return b.entries.map(function (e) { return e.id; }).join(); }).join(";");
    if (!changed(holder, sig)) return;
    A.view.logbook.forEach(function (band) {
      if (!band.entries.length) return;
      var section = el("section", "log-band");
      section.appendChild(el("h3", null, band.name + " (" + band.entries.length + "/" + band.total + ")"));
      band.entries.forEach(function (entry) {
        var row = el("article", "log-entry");
        row.setAttribute("data-entry", entry.id);
        row.appendChild(el("p", "log-title", entry.number + ". " + entry.title));
        row.appendChild(el("p", "log-plain", entry.plain));
        row.appendChild(el("p", "note story-text", entry.after));
        var raw = el("details", "log-raw");
        raw.appendChild(el("summary", null, "Raw signal (" + entry.how + ")"));
        raw.appendChild(el("p", "signal small", entry.signal));
        row.appendChild(raw);
        section.appendChild(row);
      });
      holder.appendChild(section);
    });
  }

  function renderToolkit() {
    var holder = $("toolkit-list");
    var t = A.view.totals;
    A.setText($("toolkit-summary"), t.decoders + " of " + t.decoders_total + " cards filled in.");
    if (!changed(holder, A.view.toolkit.map(function (c) { return c.filled ? "1" : "0"; }).join(""))) return;
    A.view.toolkit.forEach(function (card) {
      var li = el("li", "card" + (card.filled ? " filled" : ""));
      li.setAttribute("data-card", card.id);
      li.appendChild(el("p", "card-name", (card.filled ? "✓ " : "") + card.name));
      li.appendChild(el("p", "note", card.line));
      if (card.filled) {
        li.appendChild(el("p", "card-how", card.how));
        li.appendChild(el("p", "card-example", "Example: " + card.example));
      } else {
        li.appendChild(el("p", "note card-empty", "Not filled in yet: file one message with it."));
      }
      holder.appendChild(li);
    });
  }

  A.wirePanels = function () {
    A.wirePanelToggle("logbook-toggle-button", "logbook-panel");
    A.wirePanelToggle("toolkit-toggle-button", "toolkit-panel");
    $("band-map").addEventListener("click", function (e) {
      A.onStation(e);
      if (window.NOYVJ_LAYOUT !== "pc" && e.target.closest("[data-id]")) $("receiver-panel").scrollIntoView({ block: "start" });
    });
  };
  A.renderers.push(renderMap, renderEntries, renderToolkit);
})();
