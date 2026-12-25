/* Last Line, Desktop: several towers picked at once and upgraded together. Drag a box round them (Shift+drag when zoomed in, since a plain drag
   then moves the view), Shift+click to add or drop one, or press A for all. Picking spends nothing; the button (or U) does. */
(function () {
  "use strict";

  var A = window.LastLineApp;
  if (!A.isPc) return;
  var $ = A.$, el = A.el, setText = A.setText;
  var picked = [], seed = "";
  var view = $("board-view"), box = null, drag = null;

  function towers() { return A.view.pads.filter(function (p) { return p.tower; }); }

  function draw() {
    var v = A.view;
    if (v.run.seed + v.run.mode !== seed) { seed = v.run.seed + v.run.mode; picked = []; }
    var list = towers().filter(function (p) { return picked.indexOf(p.cell) !== -1; });
    picked = list.map(function (p) { return p.cell; });
    var g = A.marks("group");
    list.forEach(function (p) {
      A.svg(g, "rect", { x: p.x - 0.12, y: p.y - 0.12, width: 1.24, height: 1.24, class: "mark-picked" });
    });
    var can = list.filter(function (p) { return p.tower.upgrade_cost !== null; });
    var cost = can.reduce(function (sum, p) { return sum + p.tower.upgrade_cost; }, 0);
    var cheapest = Math.min.apply(null, can.map(function (p) { return p.tower.upgrade_cost; }));
    var up = $("group-upgrade-button");
    up.hidden = !list.length;
    $("group-clear-button").hidden = !list.length;
    up.disabled = Boolean(v.run.over) || Boolean(A.replay) || !can.length || cheapest > v.run.gold;
    setText(up, "Upgrade " + A.plural(list.length, "tower") + " (" + cost + " gold)");
    $("group-all-button").disabled = !towers().length;
    $("group-bar").hidden = !towers().length;
  }

  A.pickGroup = function (cells) {
    picked = cells.slice();
    draw();
    A.announce(picked.length ? A.plural(picked.length, "tower") + " picked." : "No towers picked.");
  };
  A.groupSize = function () { return picked.length; };
  A.upgradeGroup = function () {
    if (!picked.length || A.replay) return;
    A.send({ action: "upgrade_many", pads: picked });
  };

  function toggle(cell) {
    var at = picked.indexOf(cell);
    var next = picked.slice();
    if (at === -1) next.push(cell);
    else next.splice(at, 1);
    A.pickGroup(next);
  }

  function boxRect(e) {
    return { left: Math.min(drag.x, e.clientX), right: Math.max(drag.x, e.clientX), top: Math.min(drag.y, e.clientY), bottom: Math.max(drag.y, e.clientY) };
  }
  view.addEventListener("pointerdown", function (e) {
    if (e.pointerType !== "mouse" || e.button !== 0 || A.replay || e.target.closest("#minimap")) return;
    if (A.zoom.level() > 1.001 && !e.shiftKey) return;
    var pad = e.target.closest("button[data-cell]");
    drag = { x: e.clientX, y: e.clientY, id: e.pointerId, shift: e.shiftKey, pad: pad ? Number(pad.getAttribute("data-cell")) : null, moved: false };
  });
  view.addEventListener("pointermove", function (e) {
    if (!drag || e.pointerId !== drag.id) return;
    if (!drag.moved && Math.abs(e.clientX - drag.x) + Math.abs(e.clientY - drag.y) < 6) return;
    if (!drag.moved) {
      drag.moved = true;
      box = el("div", "select-box");
      document.body.appendChild(box);
      try { view.setPointerCapture(e.pointerId); } catch (err) { /* synthetic events */ }
    }
    var r = boxRect(e);
    box.style.left = r.left + "px";
    box.style.top = r.top + "px";
    box.style.width = (r.right - r.left) + "px";
    box.style.height = (r.bottom - r.top) + "px";
  });
  ["pointerup", "pointercancel"].forEach(function (name) {
    view.addEventListener(name, function (e) {
      if (!drag || e.pointerId !== drag.id) return;
      var d = drag;
      if (d.moved) {
        var r = boxRect(e);
        var inside = towers().filter(function (p) {
          var node = $("board").querySelector('[data-cell="' + p.cell + '"]');
          if (!node) return false;
          var n = node.getBoundingClientRect(), x = n.left + n.width / 2, y = n.top + n.height / 2;
          return x >= r.left && x <= r.right && y >= r.top && y <= r.bottom;
        }).map(function (p) { return p.cell; });
        if (d.shift) inside = picked.concat(inside.filter(function (c) { return picked.indexOf(c) === -1; }));
        A.swallowClick();
        A.pickGroup(inside);
        box.remove();
        box = null;
      } else if (d.shift && d.pad !== null && name === "pointerup") {
        A.swallowClick();
        var pad = A.padAt(d.pad);
        if (pad && pad.tower) toggle(d.pad);
      }
      drag = null;
    });
  });

  $("group-all-button").addEventListener("click", function () { A.pickGroup(towers().map(function (p) { return p.cell; })); });
  $("group-clear-button").addEventListener("click", function () { A.pickGroup([]); });
  $("group-upgrade-button").addEventListener("click", A.upgradeGroup);
  document.addEventListener("keydown", function (e) {
    if (e.defaultPrevented || A.keysBusy(e) || A.replay) return;
    var k = e.key.toLowerCase();
    if (k === "a") A.pickGroup(towers().map(function (p) { return p.cell; }));
    else if (k === "u" && picked.length) A.upgradeGroup();
    else return;
    e.preventDefault();
  });
  window.addEventListener("keydown", function (e) {
    if (e.key !== "Escape" || !picked.length || A.armed || A.keysBusy(e)) return;
    e.preventDefault();
    e.stopPropagation();
    A.pickGroup([]);
  }, true);
  A.renderers.push(draw);
})();
