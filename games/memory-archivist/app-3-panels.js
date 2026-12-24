/* Memory Archivist, part 3: the stats, the three goals, the suggestion ladder, the Archive drawers and the timeline. Glue only. */
(function () {
  "use strict";

  var A = window.MemoryArchivistApp;
  var $ = A.$, el = A.el, changed = A.changed, setText = A.setText;
  var openDrawer = null;

  function renderStats() {
    var t = A.view.totals;
    setText($("stat-restored"), t.restored + "/" + t.total);
    setText($("stat-percent"), t.percent + "%");
    setText($("stat-placed"), String(t.placed));
    setText($("stat-banks"), t.banks_done + "/" + t.banks);
  }

  function renderGoals() {
    var list = $("goals-list");
    if (!changed(list, "g" + A.view.goals.map(function (g) { return g.id + g.have; }).join(","))) return;
    if (!A.view.goals.length) { list.appendChild(el("li", null, "Every goal is done. Every drawer is full.")); return; }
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
    var m = A.view.memory, h = m.hint;
    var btn = $("hint-button");
    btn.hidden = h.rung >= 3 || m.restored;
    setText(btn, h.rung === 0 ? "Would you like a suggestion?" : (h.rung === 1 ? "Another hint: the next slot" : "Show the whole order"));
    $("hint-nudge").hidden = !h.nudge;
    setText($("hint-nudge"), h.nudge ? "Nudge: " + h.nudge : "");
    $("hint-hint").hidden = !h.hint;
    setText($("hint-hint"), h.hint ? "Hint: " + h.hint : "");
    $("hint-answer").hidden = !h.answer;
    setText($("hint-answer"), h.answer ? "Answer: " + h.answer : "");
    $("answer-button").hidden = !h.answer;
  }

  function drawerData(id) { return A.view.archive.filter(function (d) { return d.id === id; })[0]; }

  function renderArchive() {
    var t = A.view.totals;
    setText($("archive-summary"), t.restored + " of " + t.total + " memories restored (" + t.percent + "%), " + t.read + " read to the end.");
    setText($("archive-toggle-button"), "Archive (" + t.restored + ")");
    var holder = $("drawers");
    var sig = "a" + A.view.archive.map(function (d) { return d.id + +d.read; }).join() + A.view.banks.map(function (b) { return +b.open; }).join("");
    if (changed(holder, sig)) {
      var byId = {};
      A.view.archive.forEach(function (d) { byId[d.id] = d; });
      A.view.banks.forEach(function (bank) {
        holder.appendChild(el("h3", null, bank.name + " (" + bank.done + "/" + bank.total + ")"));
        if (!bank.open) holder.appendChild(el("p", "note", bank.need));
        var row = el("div", "drawer-row");
        bank.memories.forEach(function (x) {
          var d = byId[x.id];
          var b = el("button", "drawer" + (d ? " full" : "") + (d && d.read ? " read" : ""),
                     d ? (d.read ? "\u2713 " : "\u25c6 ") + d.title : "Drawer " + x.number + ": empty");
          b.type = "button";
          b.setAttribute("data-drawer", x.id);
          b.disabled = !d;
          row.appendChild(b);
        });
        holder.appendChild(row);
      });
    }
    var open = openDrawer && drawerData(openDrawer);
    if (!open) openDrawer = null;
    $("drawer-open").hidden = !open;
    if (open) {
      setText($("drawer-title"), open.title + " \u00b7 station day " + open.day);
      setText($("drawer-text"), open.text);
    }
  }

  function renderTimeline() {
    var list = $("timeline");
    if (list.hidden) return;
    if (!changed(list, "t" + A.view.timeline.map(function (x) { return x.id; }).join())) return;
    A.view.timeline.forEach(function (x) {
      var li = el("li", x.id ? "lit" : "dark");
      if (x.id) {
        li.appendChild(el("strong", null, "Day " + x.day + " \u00b7 " + x.title + ". "));
        li.appendChild(document.createTextNode(x.line));
      } else li.appendChild(el("span", null, "Day " + x.day + " \u00b7 a dark space"));
      list.appendChild(li);
    });
  }

  A.wirePanels = function () {
    $("hint-button").addEventListener("click", function () {
      if ($("hint-button").hidden) return;
      A.go({ action: "hint" });
      if ($("hint-button").hidden && document.activeElement === document.body) $("hint-box").focus();
    });
    $("answer-button").addEventListener("click", function () {
      var reply = A.go({ action: "place_answer" });
      if (reply && reply.memory.restored) A.toMemory();
    });
    A.wirePanelToggle("archive-toggle-button", "archive-panel");
    $("drawers").addEventListener("click", function (e) {
      var b = e.target.closest("[data-drawer]");
      if (!b) return;
      openDrawer = b.getAttribute("data-drawer");
      renderArchive();
      $("drawer-open").focus();
    });
    $("drawer-close-button").addEventListener("click", function () {
      var id = openDrawer;
      openDrawer = null;
      A.go({ action: "read", id: id });
      var b = document.querySelector('[data-drawer="' + id + '"]');
      if (b) b.focus();
    });
    $("timeline-button").addEventListener("click", function () {
      var list = $("timeline");
      list.hidden = !list.hidden;
      $("timeline-button").setAttribute("aria-expanded", String(!list.hidden));
      setText($("timeline-button"), list.hidden ? "Show the station's whole story" : "Hide the station's whole story");
      if (!list.hidden) A.go({ action: "timeline" });
    });
  };
  A.renderers.push(renderStats, renderGoals, renderHints, renderArchive, renderTimeline);
})();
