/* AI Mistakes view, part 2: the stats and the Lab Wall (the collection of cases). */
(function () {
  "use strict";
  var A = (window.AIM = window.AIM || {});

  function setPanel(panelId, buttonId, open) {
    A.$(panelId).hidden = !open;
    A.$(buttonId).setAttribute("aria-expanded", String(open));
  }
  A.setPanel = setPanel;

  function renderStats(t) {
    A.setText(A.$("stat-checked"), t.checked + "/" + t.cases);
    A.setText(A.$("stat-spotted"), t.spotted + "/" + t.mistakes);
    A.setText(A.$("stat-kinds"), t.kinds + "/" + t.kinds_total);
    A.setText(A.$("stat-fixes"), String(t.fixes));
  }

  var wallSig = "";
  function renderWall(view) {
    var t = view.totals, el = A.el;
    A.setText(A.$("wall-count"), t.checked + " of " + t.cases + " cases checked (" + t.percent + "%), " + t.clean + " Clean.");
    A.$("wall-bar").value = t.percent;
    var sig = JSON.stringify(view.wall);
    if (sig === wallSig) return;
    wallSig = sig;
    var holder = A.$("wall-list");
    holder.textContent = "";
    view.wall.forEach(function (ch) {
      var block = el("div", "chapter-block");
      block.appendChild(el("h3", null, ch.name + " - " + ch.done + " of " + ch.total + " checked"));
      block.appendChild(el("p", "note", ch.blurb));
      var grid = el("ul", "wall-grid");
      ch.cases.forEach(function (c) {
        var li = el("li");
        var b = el("button", "wall-card" + (c.mark ? " filled" : "") + (c.current ? " current" : ""));
        b.type = "button";
        b.setAttribute("data-testid", "aim-case-" + c.id);
        b.appendChild(el("span", "wc-name", c.number + ". " + c.title));
        b.appendChild(el("span", "wc-mark", c.mark ? "Checked: " + c.mark_name : "Not checked"));
        b.addEventListener("click", function () {
          A.send({ action: "pick", case: c.id });
          setPanel("cases-panel", "cases-toggle-button", false);
          A.$("case-panel").focus({ preventScroll: true });
          A.$("case-panel").scrollIntoView({ block: "start" });
        });
        li.appendChild(b);
        grid.appendChild(li);
      });
      block.appendChild(grid);
      holder.appendChild(block);
    });
  }

  A.resetPanels = function () { wallSig = ""; };
  A.renderPanels = function (view) {
    renderStats(view.totals);
    renderWall(view);
  };
})();
