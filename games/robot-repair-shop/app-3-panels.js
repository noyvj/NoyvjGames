/* Robot Repair Shop, part 3: the stats strip, the Robots panel with its shelves and the tally. Glue only. */
(function () {
  "use strict";

  var A = window.RobotRepairApp;
  var $ = A.$, el = A.el, send = A.send, bumpStat = A.bumpStat;

  function renderStats() {
    var t = A.view.totals, tally = A.view.tally;
    bumpStat("stat-fixed", t.fixed + "/" + t.robots);
    bumpStat("stat-tags", t.tags);
    bumpStat("stat-probes", tally.probes || 0);
    bumpStat("stat-rewires", tally.rewires || 0);
    bumpStat("stat-tests", tally.tests || 0);
    bumpStat("stat-restarts", tally.restarts || 0);
  }

  function renderShelves() {
    var body = $("shelves-body");
    var sig = JSON.stringify(A.view.shelves);
    if (body.dataset.sig === sig) return;
    body.dataset.sig = sig;
    body.textContent = "";
    A.view.shelves.forEach(function (shelf) {
      var section = el("section", "shelf" + (shelf.open ? "" : " locked"));
      section.appendChild(el("h3", null, "Shelf " + shelf.number + ": " + shelf.name + " (" + shelf.fixed + "/" + shelf.robots.length + " fixed)"));
      section.appendChild(el("p", "note", shelf.open ? shelf.blurb : shelf.need));
      var ul = el("ul", "robot-grid");
      shelf.robots.forEach(function (r) {
        var li = document.createElement("li");
        var btn = el("button", "robot-btn" + (r.fixed ? " fixed" : "") + (r.current ? " current" : ""));
        btn.type = "button";
        btn.setAttribute("data-id", r.id);
        btn.setAttribute("data-testid", "robot-repair-shop-robot-" + r.id);
        btn.disabled = !r.open;
        btn.appendChild(el("span", "rname", r.name));
        btn.appendChild(el("span", "rmeta", !r.open ? "Shelf closed" : (r.fixed ? "Fixed" + (r.tag ? ", few probes" : "") : "Waiting")));
        li.appendChild(btn);
        ul.appendChild(li);
      });
      section.appendChild(ul);
      body.appendChild(section);
    });
  }

  function onPick(e) {
    var node = e.target.closest ? e.target.closest("[data-id]") : null;
    if (!node || node.disabled) return;
    A.clearPicked();
    send({ action: "pick", robot: node.getAttribute("data-id") });
    if (window.NOYVJ_LAYOUT !== "pc" && $("bench-panel").scrollIntoView) $("bench-panel").scrollIntoView({ block: "start" });      // the Desktop layout never scrolls the page
  }

  A.wirePanels = function () {
    A.wirePanelToggle("shelves-toggle-button", "shelves-panel");
    $("shelves-body").addEventListener("click", onPick);
  };
  A.renderers.push(renderStats, renderShelves);
})();
