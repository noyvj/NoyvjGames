/* Chronicle, extra part 11: the notes window. Notes are grouped by set and kept with the save; on a wide screen the
 * window docks beside the game. Export gives a plain text study document. */
(function () {
  "use strict";

  var A = window.ChronicleApp;
  var $ = A.$, el = A.el, clear = A.clear, act = A.act, announce = A.announce, kit = A.kit;

  function notes() { return (A.view && A.view.notes) || []; }

  function bySet() {
    var groups = [];
    notes().forEach(function (n) {
      var g = groups.filter(function (x) { return x.set === n.set; })[0];
      if (!g) { g = { set: n.set, title: n.set_title, notes: [] }; groups.push(g); }
      g.notes.push(n);
    });
    return groups;
  }

  function asText() {
    var out = ["Chronicle study notes", ""];
    bySet().forEach(function (g) {
      out.push("== " + g.title + " ==");
      g.notes.forEach(function (n) {
        out.push("- " + n.text);
        if (n.about) out.push("  (about: " + n.about + ")");
      });
      out.push("");
    });
    return out.join("\n");
  }

  function draw() {
    var panel = $("notes-panel");
    var docked = !panel.hidden && kit.isPC() && window.innerWidth >= 1100;
    panel.classList.toggle("docked", docked);
    document.body.classList.toggle("notes-docked", docked);
    if (panel.hidden) return;
    var list = clear($("notes-list"));
    var groups = bySet();
    if (!groups.length) list.appendChild(el("p", "note", "No notes yet. Write one below, or right-click a claim and choose Add note."));
    groups.forEach(function (g) {
      list.appendChild(el("h3", null, g.title));
      var ul = el("ul", "note-list");
      g.notes.forEach(function (n) {
        var li = el("li");
        li.appendChild(el("p", null, n.text));
        if (n.about) li.appendChild(el("p", "note", "About: " + n.about));
        var del = el("button", "small-btn", "Delete");
        del.type = "button";
        del.setAttribute("data-fk", "note-" + n.set + "-" + n.n);
        del.setAttribute("aria-label", "Delete note: " + n.text.slice(0, 60));
        del.addEventListener("click", function () {
          var res = act({ action: "note_delete", set: n.set, n: n.n });
          if (res && res.ok) { announce("Note deleted."); $("notes-input").focus(); }
        });
        li.appendChild(del);
        ul.appendChild(li);
      });
      list.appendChild(ul);
    });
    $("notes-export-button").setAttribute("aria-disabled", String(!groups.length));
    $("notes-copy-button").setAttribute("aria-disabled", String(!groups.length));
  }

  function toggle(show) {
    var panel = $("notes-panel");
    panel.hidden = show === undefined ? !panel.hidden : !show;
    $("notes-toggle-button").setAttribute("aria-expanded", String(!panel.hidden));
    if (!panel.hidden && !A.engineReady) A.startEngine();
    draw();
  }

  $("notes-toggle-button").addEventListener("click", function () { toggle(); });
  $("notes-close-button").addEventListener("click", function () { toggle(false); $("notes-toggle-button").focus(); });
  $("notes-add-button").addEventListener("click", function () {
    var res = act({ action: "note_add", text: $("notes-input").value });
    if (!res) return;
    $("notes-message").textContent = res.ok ? "Note saved." : res.error;
    if (res.ok) $("notes-input").value = "";
    announce($("notes-message").textContent);
  });
  $("notes-export-button").addEventListener("click", function () {
    if (notes().length) kit.download("chronicle-notes.txt", asText());
  });
  $("notes-copy-button").addEventListener("click", function () {
    if (!notes().length) return;
    var done = function (text) { $("notes-message").textContent = text; announce(text); };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(asText()).then(function () { done("Notes copied."); }, function () { done("Copy did not work here; use Export instead."); });
    else done("Copy did not work here; use Export instead.");
  });
  A.hooks.push(draw);
})();
