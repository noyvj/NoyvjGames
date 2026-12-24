/* Undersleep, Desktop layout only, story mode: two characters' days side by side, chosen with the number keys. Glue only. */
(function () {
  "use strict";

  if (window.NOYVJ_LAYOUT !== "pc") return;
  var A = window.UndersleepApp;
  var $ = A.$, el = A.el;
  var panel = $("compare-panel"), button = $("compare-toggle-button");
  var sides = [null, null];     // character ids: left, right

  A.wirePanelToggle("compare-toggle-button", "compare-panel");
  new MutationObserver(function () {
    A.want.compare = !panel.hidden;
    if (!panel.hidden && A.engine) A.send({ action: "open" });
  }).observe(panel, { attributes: true, attributeFilter: ["hidden"] });

  function byId(id) { return A.view.compare.filter(function (c) { return c.id === id; })[0]; }

  function column(side) {
    var who = byId(sides[side]);
    var box = el("div", "compare-day");
    var pick = el("div", "compare-pick");
    pick.setAttribute("role", "group");
    pick.setAttribute("aria-label", side ? "Who is on the right" : "Who is on the left");
    A.view.compare.forEach(function (c, n) {
      var b = A.button("", (n + 1) + " " + c.name, "cp-" + side + "-" + c.id, function () { sides[side] = c.id; render(); });
      b.setAttribute("aria-pressed", String(c.id === who.id));
      pick.appendChild(b);
    });
    box.appendChild(pick);
    box.appendChild(el("h3", null, who.name + (who.today ? " (today's day)" : "")));
    box.appendChild(el("p", "note", who.chronotype + ". Day " + who.day + ". Wakes around " + who.wake + "."));
    box.appendChild(el("p", "strong", "Rhythm " + who.rhythm + ", energy " + who.energy + ", mood " + who.mood));
    var ring = el("div", "compare-ring");
    ring.innerHTML = who.ring;
    box.appendChild(ring);
    var list = el("ul", "compare-list");
    who.blocks.forEach(function (t) { list.appendChild(el("li", null, t)); });
    box.appendChild(list);
    return box;
  }

  function render() {
    var story = A.view.mode === "story" && A.view.story && A.view.story.anchor;
    button.hidden = !story;
    var proxy = document.querySelector('.pc-icon-button[aria-label="Two days"]');
    if (proxy) proxy.hidden = !story;
    if (!story && !panel.hidden) { panel.hidden = true; return; }
    var data = A.view.compare, box = $("compare-columns");
    if (!story || !data) return;
    if (!byId(sides[0])) sides[0] = data.filter(function (c) { return c.today; })[0].id;
    if (!byId(sides[1])) sides[1] = data.filter(function (c) { return c.id !== sides[0]; })[0].id;
    if (!A.changed(box, JSON.stringify(data) + sides.join())) return;
    box.appendChild(column(0));
    box.appendChild(column(1));
    A.restoreFocus(box);
  }
  A.renderers.push(render);

  document.addEventListener("keydown", function (event) {
    var digit = /^(?:Digit|Numpad)([1-6])$/.exec(event.code || "");
    if (!digit || !A.view || button.hidden || event.ctrlKey || event.metaKey || event.altKey) return;
    var target = event.target;
    var other = target.closest && target.closest(".pc-window-frame");
    if (/INPUT|SELECT|TEXTAREA/.test(target.tagName) || (other && !other.contains(panel)) || (target.closest && target.closest("#block-menu"))) return;
    event.preventDefault();
    if (panel.hidden) {
      button.click();
      A.want.compare = true;
      A.send({ action: "open" });
    }
    var who = A.view.compare && A.view.compare[Number(digit[1]) - 1];
    if (!who) return;
    sides[event.shiftKey ? 0 : 1] = who.id;
    render();
    A.announce((event.shiftKey ? "Left: " : "Right: ") + who.name + ", rhythm " + who.rhythm + ".");
  });
})();
