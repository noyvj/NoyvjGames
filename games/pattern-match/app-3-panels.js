/* Pattern Match, part 3: the Signal Log, the Toolbox, the sky map, the stats, the three goals and the hint ladder. Glue only. */
(function () {
  "use strict";

  var A = window.PatternMatchApp;
  var $ = A.$, el = A.el, changed = A.changed, setText = A.setText;

  function renderStats() {
    var t = A.view.totals;
    setText($("stat-cleared"), t.cleared + "/" + t.total);
    setText($("stat-tools"), t.tools + "/" + t.tools_total);
    setText($("stat-pars"), String(t.pars));
    setText($("stat-practice"), String(t.practice));
    setText($("percent-text"), t.percent + "% of the sky lit");
    $("percent-fill").style.width = t.percent + "%";
    var holder = $("sky-holder");
    if (holder.dataset.sig !== A.view.sky) { holder.dataset.sig = A.view.sky; holder.innerHTML = A.view.sky; }     // drawn by render.py, never from typed text
  }

  function renderLog() {
    var holder = $("log-entries");
    var t = A.view.totals;
    setText($("log-summary"), t.cleared + " of " + t.total + " transmissions logged.");
    setText($("log-toggle-button"), "Signal Log (" + t.cleared + ")");
    if (!changed(holder, "l" + A.view.log.map(function (e) { return e.id + e.pattern; }).join())) return;
    A.view.log.slice().reverse().forEach(function (entry) {
      var row = el("article", "log-entry");
      row.appendChild(el("p", "log-title", entry.chapter + " " + entry.number + ": " + entry.title));
      row.appendChild(el("p", "log-note", entry.note));
      var lines = el("ul", "log-lines");
      entry.lines.forEach(function (line) { var li = el("li"); li.appendChild(el("code", "line-text", line)); lines.appendChild(li); });
      row.appendChild(lines);
      var used = el("p", "note", "Your pattern: ");
      used.appendChild(el("code", "code", entry.pattern));
      row.appendChild(used);
      var open = el("button", null, "Open this tape");
      open.type = "button";
      open.setAttribute("data-open-tape", entry.id);
      row.appendChild(open);
      holder.appendChild(row);
    });
    if (!A.view.log.length) holder.appendChild(el("p", "note", "Nothing yet. Clear a tape and its messages land here."));
  }

  function renderToolbox() {
    var holder = $("toolbox-list");
    var t = A.view.totals;
    setText($("toolbox-summary"), t.tools + " of " + t.tools_total + " tools collected.");
    if (!changed(holder, A.view.toolbox.map(function (c) { return c.known ? "1" : "0"; }).join(""))) return;
    A.view.toolbox.forEach(function (tool) {
      var li = el("li", "tool" + (tool.known ? " known" : ""));
      li.setAttribute("data-tool", tool.id);
      var head = el("p", "tool-name");
      head.appendChild(el("code", "code", tool.mark));
      head.appendChild(document.createTextNode(" " + tool.name + (tool.known ? " ✓ collected" : "")));
      li.appendChild(head);
      li.appendChild(el("p", "note", tool.line));
      li.appendChild(el("p", "tool-example", "Example: " + tool.example));
      holder.appendChild(li);
    });
  }

  function renderGoals() {
    var list = $("goals-list");
    if (!changed(list, "g" + A.view.goals.map(function (g) { return g.id + g.have; }).join(","))) return;
    if (!A.view.goals.length) { list.appendChild(el("li", null, "Every goal is done. The whole sky is quiet and lit.")); return; }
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
    var t = A.view.tape, h = t.hint;
    var btn = $("hint-button");
    btn.hidden = h.rung >= A.view.hint_top;
    setText(btn, h.rung === 0 ? "Would you like a suggestion?" : (h.rung === 1 ? "Another hint: which tool" : "Show the answer"));
    $("hint-nudge").hidden = !h.nudge;
    setText($("hint-nudge"), h.nudge ? "Nudge: " + h.nudge : "");
    $("hint-hint").hidden = !h.hint;
    setText($("hint-hint"), h.hint ? "Hint: " + h.hint : "");
    $("hint-answer").hidden = !h.answer;
    setText($("hint-answer-code"), h.answer);
    $("use-button").hidden = !h.answer;
    $("again-button").hidden = h.rung === 0;
  }

  A.wirePanels = function () {
    $("hint-button").addEventListener("click", function () {
      A.go({ action: "hint" });
      if ($("hint-button").hidden && document.activeElement === document.body) $("hint-box").focus();
    });
    $("use-button").addEventListener("click", function () {
      var reply = A.go({ action: "use" });
      if (reply) $("pattern").value = reply.tape.pattern;
    });
    $("again-button").addEventListener("click", function () {
      var reply = A.go({ action: "again" });
      if (reply) { $("pattern").value = ""; $("pattern").focus(); }
    });
    A.wirePanelToggle("log-toggle-button", "log-panel");
    A.wirePanelToggle("toolbox-toggle-button", "toolbox-panel");
    $("log-entries").addEventListener("click", function (e) {
      var b = e.target.closest("[data-open-tape]");
      if (!b) return;
      A.go({ action: "tape", id: b.getAttribute("data-open-tape") });
      A.toReceiver();
    });
  };
  A.renderers.push(renderStats, renderLog, renderToolbox, renderGoals, renderHints);
})();
