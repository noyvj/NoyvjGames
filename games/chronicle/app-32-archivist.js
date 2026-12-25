/* Chronicle, extra part 32: the archivist, a small lamp drawn in code, and the torn records it keeps. Browser glue only. */
(function () {
  "use strict";

  var A = window.ChronicleApp;
  var $ = A.$, el = A.el, clear = A.clear, act = A.act, announce = A.announce, panel = A.panel, button = A.button,
      exercise = A.exercise;

  var holding = null;           // the scrap picked up
  var SHELF_WORDS = { restored: "restored", damaged: "damaged", waiting: "waiting for a found moment" };

  function lamp(share) {
    var warm = (0.15 + 0.75 * share).toFixed(2);
    var n = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    n.setAttribute("viewBox", "0 0 80 90");
    n.setAttribute("class", "archivist-lamp");
    n.setAttribute("aria-hidden", "true");
    n.innerHTML = '<circle cx="40" cy="36" r="36" fill="#f4c96a" opacity="' + (warm * 0.5).toFixed(2) + '"/>' +
      '<polygon points="22,40 40,12 58,40" fill="#56618a"/><polygon points="40,12 58,40 40,40" fill="#3d476a"/>' +
      '<polygon points="30,40 50,40 40,54" fill="rgba(255,213,128,' + warm + ')"/>' +
      '<polygon points="37,54 43,54 45,78 35,78" fill="#3d476a"/><polygon points="24,78 56,78 62,86 18,86" fill="#56618a"/>';
    return n;
  }

  function place(scrap, slot) {
    var res = act({ action: "scraps_place", scrap: scrap, slot: slot });
    if (res && res.ok) announce(res.view.scraps.open.message);
  }

  var draw = panel("archivist-toggle-button", "archivist-panel", function () {
    var a = A.view.scraps, box = clear($("archivist-body")), open = a.open;
    var top = el("div", "archivist-top");
    top.appendChild(lamp(open ? open.placed / 5 : a.restored / Math.max(1, a.total)));
    top.appendChild(el("p", "archivist-line", open ? open.line : "Choose a shelf and we will mend it together."));
    box.appendChild(top);
    box.appendChild(el("p", "checklist-total", "Shelves restored: " + a.restored + " of " + a.total + "."));
    var shelves = el("div", "class-options");
    a.shelves.forEach(function (s) {
      var b = button((s.state === "restored" ? "\u2714 " : "") + s.title + ": " + SHELF_WORDS[s.state], "scraps-shelf-" + s.id, function () {
        holding = null;
        exercise.ask({ action: "scraps_open", shelf: s.id }, box);
      }, "opt-btn");
      b.disabled = s.state === "waiting";
      shelves.appendChild(b);
    });
    box.appendChild(shelves);
    if (!open) return;
    box.appendChild(el("h3", null, "The record on the " + open.title + " shelf"));
    var slots = el("ol", "pair-slots");
    open.slots.forEach(function (text, n) {
      var li = el("li");
      var b = button(text === null ? "Gap " + (n + 1) : text, "scraps-slot-" + n, function () {
        if (holding === null) { announce("Pick up a scrap first."); return; }
        var scrap = holding;
        holding = null;
        place(scrap, n);
      }, "opt-btn");
      b.disabled = text !== null;
      li.appendChild(b);
      slots.appendChild(li);
    });
    box.appendChild(slots);
    if (open.scraps.length) box.appendChild(el("p", "note", "Torn scraps: pick one up, then press the gap it belongs in."));
    var loose = el("div", "scrap-pile");
    open.scraps.forEach(function (s) {
      var b = button(s.text, "scraps-scrap-" + s.n, function () {
        holding = holding === s.n ? null : s.n;
        draw();
        var again = $("archivist-body").querySelector('[data-fk="scraps-scrap-' + s.n + '"]');
        if (again) again.focus();
      }, "scrap");
      b.setAttribute("aria-pressed", String(holding === s.n));
      loose.appendChild(b);
    });
    box.appendChild(loose);
    if (open.message) box.appendChild(el("p", "message-line", open.message));
    if (open.record) {
      box.appendChild(el("p", null, open.record.text));
      box.appendChild(exercise.sources(open.record.sources));
    }
  });
})();
