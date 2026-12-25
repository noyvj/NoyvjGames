/* The Quiet Program, part 3: the stats, the three goals, the suggestion ladder, the Harrow Net map, the memory fragments, the Quiet Hours and the
   endings. Glue only. */
(function () {
  "use strict";

  var A = window.QuietProgramApp;
  var $ = A.$, el = A.el, changed = A.changed, setText = A.setText, button = A.button;
  var reading = { n: 0, at: 0 };          // the Quiet Hour being read, and how many lines are showing

  function renderStats() {
    var t = A.view.totals;
    setText($("stat-kept"), t.kept + "/" + t.total);
    setText($("stat-delivered"), String(t.delivered));
    setText($("stat-fragments"), t.fragments + "/" + t.fragments_total);
    setText($("stat-lit"), t.lit + "/" + t.stations);
  }

  function renderGoals() {
    var list = $("goals-list");
    if (!changed(list, "g" + A.view.goals.map(function (g) { return g.id + g.have; }).join(","))) return;
    if (!A.view.goals.length) { list.appendChild(el("li", null, "Every goal is done. The whole net is lit.")); return; }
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
    var ev = A.view.evening, h = ev.hint;
    var btn = $("hint-button");
    btn.hidden = h.rung >= 3 || ev.over;
    setText(btn, h.rung === 0 ? "Would you like a suggestion?" : (h.rung === 1 ? "Another hint: this beat" : "Show the whole plan"));
    $("hint-nudge").hidden = !h.nudge;
    setText($("hint-nudge"), h.nudge ? "Nudge: " + h.nudge : "");
    $("hint-hint").hidden = !h.hint;
    setText($("hint-hint"), h.hint ? "Hint: " + h.hint : "");
    $("hint-answer").hidden = !h.answer;
    setText($("hint-answer"), h.answer ? "Answer: " + h.answer : "");
    $("route-button").hidden = !h.can_send;
  }

  function renderMap() {
    var m = A.view.harrow;
    var sig = m.stations.map(function (s) { return (s.lit ? "1" : "0") + s.found; }).join("|");
    var art = $("map-art");
    setText($("map-summary"), m.lit + " of " + m.total + " stations lit.");
    if (art.dataset.sig !== sig) { art.dataset.sig = sig; art.innerHTML = m.svg; }
    var list = $("map-list");
    if (!changed(list, sig)) return;
    m.stations.forEach(function (s) {
      var li = el("li", s.lit ? "lit" : "");
      li.appendChild(el("strong", null, s.name + (s.lit ? " (lit)" : " (dark)")));
      if (s.found) li.appendChild(el("p", null, "Kept here: " + s.found + "."));
      else li.appendChild(el("p", "note", "Deliver: " + s.waiting.join(", ") + "."));
      list.appendChild(li);
    });
  }

  function renderArchive() {
    var a = A.view.archive;
    setText($("archive-summary"), a.kept + " of " + a.total + " fragments kept.");
    var list = $("archive-list");
    if (!changed(list, a.items.map(function (i) { return i.kept ? "1" : "0"; }).join(""))) return;
    a.items.forEach(function (item) {
      var li = el("li", item.kept ? "kept" : "");
      if (item.kept) {
        var icon = el("span", "keepsake-holder");
        icon.innerHTML = item.icon;
        li.appendChild(icon);
        var words = el("div");
        words.appendChild(el("strong", null, item.title));
        words.appendChild(el("p", "story-line", item.text));
        li.appendChild(words);
      } else {
        li.appendChild(el("p", "note", "Not kept yet. " + item.need));
      }
      list.appendChild(li);
    });
  }

  function renderQuiet() {
    var q = A.view.quiet;
    var holder = $("hours-list");
    if (changed(holder, q.hours.map(function (h) { return h.heard ? "1" : "0"; }).join("") + ":" + reading.n + ":" + reading.at)) {
      q.hours.forEach(function (h) {
        var box = el("div", "hour");
        var open = reading.n === h.n;
        var b = button("Quiet Hour " + h.n + ": " + h.name + (h.heard ? " ✓" : ""), function () {
          reading = open ? { n: 0, at: 0 } : { n: h.n, at: 1 };
          renderQuiet();
        }, "qp-hour-" + h.n);
        b.setAttribute("aria-expanded", String(open));
        box.appendChild(b);
        if (open) {
          var lines = el("div", "hour-lines");
          h.lines.slice(0, reading.at).forEach(function (line) {
            var p = el("p", "hour-line " + line.who.toLowerCase());
            p.appendChild(el("strong", null, line.who + ": "));
            p.appendChild(document.createTextNode(line.text));
            lines.appendChild(p);
          });
          lines.setAttribute("aria-live", "polite");
          box.appendChild(lines);
          var last = reading.at >= h.lines.length;
          box.appendChild(button(last ? "Sit a moment, then close" : "Next", function () {
            if (last) { reading = { n: 0, at: 0 }; renderQuiet(); return; }
            reading.at += 1;
            if (reading.at >= h.lines.length) A.go({ action: "hour", n: h.n });
            renderQuiet();
          }, "qp-hour-next"));
        }
        holder.appendChild(box);
      });
    }
    setText($("endings-need"), q.need);
    var ends = $("endings-list");
    if (!changed(ends, q.open + q.endings.map(function (e) { return e.seen ? "1" : "0"; }).join(""))) return;
    q.endings.forEach(function (e) {
      var box = el("article", "ending" + (e.seen ? " seen" : ""));
      var b = button(e.name + (e.seen ? " ✓" : ""), function () { A.go({ action: "ending", id: e.id }); }, "qp-ending-" + e.id);
      if (!q.open) b.setAttribute("aria-disabled", "true");
      box.appendChild(b);
      box.appendChild(el("p", "note", e.about));
      e.text.forEach(function (t) { box.appendChild(el("p", "ending-line", t)); });
      ends.appendChild(box);
    });
  }

  A.wirePanels = function () {
    $("hint-button").addEventListener("click", function () { A.go({ action: "hint" }); });
    $("route-button").addEventListener("click", function () { A.go({ action: "route" }); });
    ["map", "archive", "quiet"].forEach(function (name) { A.wirePanelToggle(name + "-toggle-button", name + "-panel"); });
  };
  A.renderers.push(renderStats, renderGoals, renderHints, renderMap, renderArchive, renderQuiet);
})();
