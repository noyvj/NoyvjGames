/* Repair the Ship's Code, part 4: the hint ladder and the Bug Bestiary. Glue only. */
(function () {
  "use strict";

  var A = window.ShipCodeApp;
  var $ = A.$, el = A.el, setText = A.setText, changed = A.changed;

  function renderAnswer(holder, hint) {
    holder.appendChild(el("p", "note strong", "Answer: change the code like this."));
    hint.answer.forEach(function (row) {
      var box = el("div", "diff");
      box.appendChild(el("p", "note", "Line " + row.line));
      var old = el("pre", "old", "- " + row.old);
      old.setAttribute("aria-label", "Take out: " + row.old.trim());
      box.appendChild(old);
      if (row["new"]) {
        var fresh = el("pre", "new", row["new"].split("\n").map(function (t) { return "+ " + t; }).join("\n"));
        fresh.setAttribute("aria-label", "Put in: " + row["new"].trim());
        box.appendChild(fresh);
      } else {
        box.appendChild(el("p", "note", "Delete this line."));
      }
      holder.appendChild(box);
    });
  }

  function renderHints() {
    var h = A.view.hint;
    var btn = $("hint-button");
    btn.hidden = !h.can_ask;
    setText(btn, h.button);
    [["hint-nudge", "Nudge: ", h.nudge], ["hint-hint", "Hint: ", h.hint]].forEach(function (row) {
      $(row[0]).hidden = !row[2];
      setText($(row[0]), row[2] ? row[1] + row[2] : "");
    });
    var answer = $("hint-answer");
    answer.hidden = !h.answer.length;
    if (changed(answer, A.view.level.id + JSON.stringify(h.answer)) && h.answer.length) renderAnswer(answer, h);
    $("apply-button").hidden = !h.can_apply;
  }

  function renderBestiary() {
    var list = $("bestiary-list");
    var s = A.view.stats;
    setText($("bestiary-summary"), s.kinds + " of " + s.kinds_total + " kinds of bug met.");
    setText($("bestiary-toggle-button"), "Bug Bestiary (" + s.kinds + "/" + s.kinds_total + ")");
    if (!changed(list, A.view.bestiary.map(function (k) { return k.have; }).join(","))) return;
    A.view.bestiary.forEach(function (kind) {
      var li = el("li", "card" + (kind.met ? " met" : ""));
      li.setAttribute("data-kind", kind.id);
      li.appendChild(el("p", "card-name", (kind.met ? "✓ " : "") + kind.name));
      li.appendChild(el("p", "note", kind.words));
      if (kind.met) li.appendChild(el("p", "note", "Caught " + kind.have + " of " + kind.total + ": " + kind.examples.join(", ")));
      list.appendChild(li);
    });
  }

  A.wirePanels = function () {
    A.wirePanelToggle("bestiary-toggle-button", "bestiary-panel");
    $("hint-button").addEventListener("click", function () {
      var btn = $("hint-button");
      A.send({ action: "hint" });
      if (btn.hidden) $("hint-box").focus();
    });
    $("apply-button").addEventListener("click", function () {
      A.send({ action: "apply" });
      $("run-button").focus();
    });
  };
  A.renderers.push(renderHints, renderBestiary);
})();
