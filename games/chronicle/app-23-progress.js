/* Chronicle, extra part 23: the progress figures around the puzzles: the one "things I understand" total, and the
 * small helper that opens the extra panels. Browser glue only. */
(function () {
  "use strict";

  var A = window.ChronicleApp;
  var $ = A.$, el = A.el, clear = A.clear, send = A.send, startEngine = A.startEngine;

  // a toolbar button that shows one panel; draw() runs when it opens and after every redraw while it is open
  function panel(buttonId, panelId, draw) {
    function paint() { if (A.engineReady && A.view && !A.view.empty && !$(panelId).hidden) draw(); }
    $(buttonId).addEventListener("click", function () {
      var box = $(panelId);
      box.hidden = !box.hidden;
      $(buttonId).setAttribute("aria-expanded", String(!box.hidden));
      if (!box.hidden && !A.engineReady) startEngine();
      paint();
    });
    A.hooks.push(paint);
    return paint;
  }

  function button(label, fk, onClick, cls) {
    var b = el("button", cls || "small-btn", label);
    b.type = "button";
    b.setAttribute("data-fk", fk);
    b.addEventListener("click", onClick);
    return b;
  }

  A.hooks.push(function () {
    var u = A.view && A.view.understood, line = $("understood-line");
    line.hidden = !u;
    if (u) line.textContent = "Things I understand: " + u.total + (u.words ? " (includes " + u.words + ")" : "");
  });

  var MODE_NAMES = { timeline: "Timeline", web: "Cause web", myth: "Myth or record", account: "Whose account?", decision: "Decision points" };
  panel("checklist-toggle-button", "checklist-panel", function () {
    var res = send({ action: "checklist" });
    if (!res || !res.ok) return;
    var list = res.checklist, box = clear($("checklist-body"));
    box.appendChild(el("p", "checklist-total", list.found + " of " + list.total + " found in " + list.title + "."));
    list.groups.forEach(function (g) {
      var d = el("details", "checklist-group");
      d.open = openGroups[g.id] === true;
      var head = el("summary", null, g.title + ": " + g.found + " of " + g.total + (g.missing.length ? "" : " \u2714 complete"));
      head.setAttribute("data-fk", "check-" + g.id);
      d.appendChild(head);
      d.addEventListener("toggle", function () { openGroups[g.id] = d.open; });
      var ul = el("ul", "note-list");
      g.missing.forEach(function (m, i) {
        var li = el("li");
        li.appendChild(el("strong", null, m.what));
        li.appendChild(el("span", "source-meta", m.how));
        li.appendChild(button("Go to " + MODE_NAMES[m.mode], "go-" + g.id + "-" + i, function () {
          goTo(m.mode);
        }));
        ul.appendChild(li);
      });
      d.appendChild(ul);
      box.appendChild(d);
    });
  });
  var openGroups = {};

  // the strip stays at the top of the window while the board scrolls under it
  A.hooks.push(function () {
    var list = A.view && A.view.goals, strip = $("goals-strip");
    strip.hidden = !list;
    if (!list) return;
    var box = clear($("goals-list"));
    list.forEach(function (g) {
      var li = el("li");
      li.appendChild(button(g.text, "goal-" + g.id, function () { goTo(g.mode); }, "goal-btn"));
      box.appendChild(li);
    });
  });

  function goTo(mode) {
    A.switchMode(mode);
    $("mode-" + mode + "-button").focus({ preventScroll: true });
    $("mode-tabs").scrollIntoView({ block: "start" });
  }

  // shown once per visit, only to someone who arrived with progress already made
  var welcomed = null;
  A.hooks.push(function () {
    if (!A.engineReady || welcomed !== null || !A.view || !A.view.understood) return;
    welcomed = A.view.understood.total > 0;
    if (!welcomed) return;
    $("welcome-where").textContent = "Here is where you left off: " + A.view.where + ".";
    var box = clear($("welcome-next"));
    A.view.goals.forEach(function (g) {
      var li = el("li");
      li.appendChild(button(g.text, "welcome-" + g.id, function () { closeWelcome(); goTo(g.mode); }));
      box.appendChild(li);
    });
    $("welcome-card").hidden = false;
  });
  function closeWelcome() { $("welcome-card").hidden = true; }
  $("welcome-close-button").addEventListener("click", function () { closeWelcome(); $("mode-tabs").querySelector("[aria-selected='true']").focus(); });

  // what the other parts use (see the File map in CLAUDE.md)
  A.panel = panel; A.button = button; A.goTo = goTo;
})();
