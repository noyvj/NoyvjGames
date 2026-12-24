/* Chronicle, extra part 13: the set picker as a shelf in the Desktop layout: one card per set with a progress ring, and
 * its counts of claims and sources when pointed at or focused. The drop-down above stays for every screen. */
(function () {
  "use strict";

  var A = window.ChronicleApp;
  var $ = A.$, el = A.el, clear = A.clear, act = A.act, kit = A.kit, announce = A.announce;
  var NS = "http://www.w3.org/2000/svg";

  function ring(percent) {
    var svg = document.createElementNS(NS, "svg");
    svg.setAttribute("viewBox", "0 0 40 40");
    svg.setAttribute("class", "ring");
    svg.setAttribute("aria-hidden", "true");
    var round = 2 * Math.PI * 16;
    [["ring-back", null], ["ring-fill", round * percent / 100 + " " + round]].forEach(function (c) {
      var n = document.createElementNS(NS, "circle");
      n.setAttribute("cx", "20"); n.setAttribute("cy", "20"); n.setAttribute("r", "16"); n.setAttribute("class", c[0]);
      if (c[1]) { n.setAttribute("stroke-dasharray", c[1]); n.setAttribute("transform", "rotate(-90 20 20)"); }
      svg.appendChild(n);
    });
    return svg;
  }

  function draw() {
    var grid = clear($("set-grid"));
    grid.hidden = !(kit.isPC() && A.view && A.view.sets);
    if (grid.hidden) return;
    A.view.sets.forEach(function (s) {
      var b = el("button", "shelf-card");
      b.type = "button";
      b.setAttribute("data-fk", "shelf-" + s.id);
      b.setAttribute("data-set", s.id);
      b.setAttribute("aria-pressed", String(s.id === A.view.set.id));
      var counts = s.claims + " claims, " + s.sources + " sources";
      b.setAttribute("aria-label", s.title + ": " + s.percent + "% found. " + counts);
      b.setAttribute("title", counts);
      b.appendChild(ring(s.percent));
      b.appendChild(el("span", "shelf-title", s.title));
      b.appendChild(el("span", "shelf-percent", s.percent + "% found"));
      b.appendChild(el("span", "shelf-counts", counts));
      b.addEventListener("click", function () {
        if (s.id === A.view.set.id) { announce(s.title + " is the set being played."); return; }
        act({ action: "choose_set", set: s.id });
      });
      grid.appendChild(b);
    });
  }
  A.hooks.push(draw);
})();
