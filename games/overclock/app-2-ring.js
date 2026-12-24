/* Overclock, part 2: the Reactor Ring. One widget for the chart, the refit and the fight: slot buttons on a circle, slot 1 at the top (it fires), going
   clockwise in firing order. Pick a slot, then a neighbour (any slot outside a fight) to swap them. Glue only. */
(function () {
  "use strict";

  var A = window.OverclockApp;
  var $ = A.$, el = A.el;

  // Small original line glyphs, one per module, so no module is told apart by colour alone.
  var GLYPHS = {
    laser: "M3 12h13M16 8l5 4-5 4M3 7h5M3 17h5",
    shield: "M12 3l8 3v6c0 5-4 8-8 9-4-1-8-4-8-9V6z",
    coolant: "M12 3v18M4 7.5l16 9M20 7.5l-16 9",
    repair: "M9 3h6v6h6v6h-6v6H9v-6H3V9h6z",
    amplifier: "M5 4l14 8-14 8z",
    missile: "M12 2l4 6v9l3 4h-4l-1-2h-4l-1 2H5l3-4V8z",
    capacitor: "M4 9h16M4 15h16M12 3v6M12 15v6",
    lance: "M4 20L18 6M18 6h-6M18 6v6M4 14l3 3",
    scanner: "M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0M12 12l6-6",
    mirror: "M12 3v18M8 8L4 12l4 4M16 8l4 4-4 4",
    radiator: "M5 5v14M10 5v14M15 5v14M20 5v14",
    decoy: "M12 4a5 5 0 0 1 5 5v11l-3-2-2 2-2-2-3 2V9a5 5 0 0 1 5-5zM10 10h.1M14 10h.1"
  };

  A.glyph = function (moduleId) {
    var svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("class", "glyph");
    svg.setAttribute("aria-hidden", "true");
    var path = document.createElementNS("http://www.w3.org/2000/svg", "path");
    path.setAttribute("d", GLYPHS[moduleId] || "M4 4h16v16H4z");
    svg.appendChild(path);
    return svg;
  };

  function ringData() {
    var v = A.view;
    if (v.run && v.phase !== "cleared") return v.run.slots;
    return v.hangar.slots;
  }
  A.ringSlots = ringData;
  A.ringSize = function () { return ringData().length; };
  A.editing = function () { return A.view.phase === "map" || A.view.phase === "refit"; };

  function neighbours(a, b, n) { return (a + 1) % n === b || (b + 1) % n === a; }

  A.swapPair = function (a, b) {
    var n = A.ringSize();
    A.ui.selected = null;
    if (A.editing()) A.send({ action: "move", a: a, b: b });
    else if (neighbours(a, b, n)) {
      A.send({ action: "swap", slot: (a + 1) % n === b ? a : b });
      A.sound("tap");
    }
    A.focusSlot(b);
  };
  A.focusSlot = function (i) {
    var node = $("ring").querySelector('[data-key="slot-' + i + '"]');
    if (node) node.focus();
  };

  A.pickSlot = function (i) {
    var was = A.ui.selected;
    var n = A.ringSize();
    if (was !== null && was !== i && (A.editing() || neighbours(was, i, n))) { A.swapPair(was, i); return; }
    A.ui.selected = was === i ? null : i;
    A.render();
  };

  function label(slot, i, selected) {
    var parts = ["Slot " + (i + 1) + (i === 0 ? ", fires next" : ""), slot.name];
    if (slot.notes.length) parts.push(slot.notes.join(", "));
    if (selected) parts.push("selected");
    return parts.join(", ");
  }

  function render() {
    var v = A.view;
    var holder = $("ring");
    var slots = ringData();
    var n = slots.length;
    var hidden = v.phase === "cleared";
    $("ring-panel").hidden = hidden;
    if (hidden) return;
    if (A.ui.selected !== null && A.ui.selected >= n) A.ui.selected = null;
    var sel = A.ui.selected;
    var sig = v.phase + "|" + sel + "|" + slots.map(function (s) { return s.id + s.notes.join() + (s.off ? "x" : ""); }).join(";");
    holder.setAttribute("data-slots", String(n));
    A.rebuild(holder, sig, function () {
      slots.forEach(function (slot, i) {
        var angle = (-90 + i * 360 / n) * Math.PI / 180;
        var b = A.button("slot kind-" + slot.kind, undefined, function () { A.pickSlot(i); });
        var from = (-90 + (i + 1) * 360 / n) * Math.PI / 180;      // where this module sat before the ring turned
        b.style.left = (50 + 37 * Math.cos(angle)) + "%";
        b.style.top = (50 + 37 * Math.sin(angle)) + "%";
        b.style.setProperty("--px", (50 + 37 * Math.cos(from)) + "%");
        b.style.setProperty("--py", (50 + 37 * Math.sin(from)) + "%");
        b.setAttribute("data-key", "slot-" + i);
        b.setAttribute("data-slot", String(i));
        b.setAttribute("data-module", slot.id);
        b.setAttribute("aria-label", label(slot, i, sel === i));
        b.setAttribute("aria-pressed", String(sel === i));
        if (i === 0) b.classList.add("top");
        if (slot.off) b.classList.add("off");
        if (slot.amp) b.classList.add("amped");
        b.appendChild(el("span", "slot-num", String(i + 1)));
        b.appendChild(A.glyph(slot.id));
        b.appendChild(el("span", "slot-name", slot.name));
        var mark = slot.off ? "OFF" : (slot.id === "capacitor" && v.phase === "fight" ? slot.charge + "⚡" : slot.amp ? "+50%" : "");
        if (mark) b.appendChild(el("span", "slot-mark", mark.replace("⚡", " chg")));
        holder.appendChild(b);
      });
      var centre = el("div", "ring-centre");
      centre.appendChild(el("span", "ring-centre-label", "Fires next"));
      centre.appendChild(el("strong", "ring-centre-name", slots[0].name));
      centre.appendChild(el("span", "ring-centre-arrow", "↻"));
      holder.appendChild(centre);
    });
    A.setText($("ring-help"), A.editing() ? "Slot 1 fires first, then clockwise. Pick two slots to swap them." + (window.NOYVJ_LAYOUT === "pc" ? " Wheel over a slot to change its module." : "")
      : "Pick a slot, then a neighbour, to swap. " + v.run.swaps_left + " of " + v.run.swaps_max + " swaps left.");
    var shown = sel === null ? slots[0] : slots[sel];
    A.setText($("slot-info"), shown.name + ": " + shown.text + (shown.notes.length ? " (" + shown.notes.join(", ") + ")" : "") +
      " Overclock heat " + shown.oc_heat + ".");
  }

  A.renderers.push(render);
})();
