/* R4-DRPC-2: a hover (or focus) card on each gauge: the last five rounds and the biggest change among them,
   with what happened that round. Reads only. */
(function () {
  "use strict";
  const desk = window.DriftDesk;
  if (!desk) return;
  const GAUGES = {
    capacity: { title: "Total capacity", chip: "Capacity", ids: ["total-capacity-display"], value: (r) => r.capacity, unit: "" },
    strain: { title: "Strain", chip: "Strain", ids: ["strain-display", "strain-bar"], value: (r) => r.strain * 100, unit: "%" },
    integration: { title: "Integrated people", chip: null, ids: ["integrated-display"], value: (r) => r.integrated, unit: "" },
    wellbeing: { title: "Wellbeing", chip: "Wellbeing", ids: ["wellbeing-display"], value: (r) => r.wellbeing, unit: "" },
    pending: { title: "Pending integration", chip: "Pending", ids: ["pending-display"], value: (r) => r.pending, unit: "" },
  };

  desk.onRedraw(build);
  let built = false;

  function build() {
    if (built || !document.querySelector("#pc-readouts .pc-readout")) return;
    built = true;
    const card = desk.el("div", { id: "desk-gauge-card", class: "desk-pop", role: "tooltip" });
    card.hidden = true;
    document.body.appendChild(card);
    let shown = null;

    function content(gauge) {
      const g = GAUGES[gauge], data = desk.data();
      const rows = (data ? data.rows : []).filter((r) => g.value(r) !== null);
      const parts = [desk.el("strong", { text: g.title + ": last five rounds" })];
      if (!rows.length) return parts.concat(desk.el("p", { text: "No rounds recorded yet. Advance a round to start the history." }));
      const last = rows.slice(-5);
      parts.push(desk.el("table", {}, desk.el("tbody", {}, ...last.map((r) =>
        desk.el("tr", {}, desk.el("th", { scope: "row", text: "Round " + r.round }), desk.el("td", { text: Math.round(g.value(r)) + g.unit }))))));
      // Each change is measured from the round before it, including the one just before these five.
      let biggest = null;
      rows.slice(-6).forEach((r, i, span) => {
        if (i === 0) return;
        const delta = g.value(r) - g.value(span[i - 1]);
        if (!biggest || Math.abs(delta) >= Math.abs(biggest.delta)) biggest = { row: r, delta: delta };
      });
      if (!biggest) parts.push(desk.el("p", { text: "A change shows after the second round." }));
      else if (Math.abs(biggest.delta) < 0.5) parts.push(desk.el("p", { text: "It has held steady." }));
      else {
        const r = biggest.row;
        parts.push(desk.el("p", { text: `Biggest change: round ${r.round}, ${desk.signed(Math.round(biggest.delta), g.unit)}. `
          + `That round ${Math.round(r.arrivals)} arrived, ${Math.round(r.integrated_new)} were integrated and ${Math.round(r.spent)} funds were spent.` }));
      }
      return parts;
    }

    function show(gauge, anchor) {
      shown = anchor;
      card.replaceChildren(...content(gauge));
      card.hidden = false;
      const box = anchor.getBoundingClientRect();
      const below = box.bottom + 6;
      card.style.left = Math.max(4, Math.min(window.innerWidth - card.offsetWidth - 4, box.left)) + "px";
      card.style.top = (below + card.offsetHeight < window.innerHeight ? below : Math.max(4, box.top - card.offsetHeight - 6)) + "px";
    }
    function hide() {
      card.hidden = true;
      shown = null;
    }
    function attach(node, gauge, focusable) {
      node.classList.add("desk-gauge");
      if (focusable) {
        node.setAttribute("tabindex", "0");
        node.setAttribute("aria-describedby", "desk-gauge-card");
        node.addEventListener("focus", () => show(gauge, node));
        node.addEventListener("blur", hide);
      }
      node.addEventListener("pointerenter", () => show(gauge, node));
      node.addEventListener("pointerleave", hide);
    }

    document.querySelectorAll("#pc-readouts .pc-readout").forEach((chip) => {
      const name = chip.querySelector(".pc-readout-label").textContent;
      const gauge = Object.keys(GAUGES).find((k) => GAUGES[k].chip === name);
      if (!gauge) return;
      attach(chip, gauge, true);
      // The chip's plain browser tooltip would sit on top of the card.
      const clear = () => { if (chip.hasAttribute("title")) chip.removeAttribute("title"); };
      clear();
      new MutationObserver(clear).observe(chip, { attributes: true, attributeFilter: ["title"] });
    });
    for (const [gauge, g] of Object.entries(GAUGES)) {
      g.ids.forEach((id, i) => {
        const node = document.getElementById(id);
        if (node) attach(node, gauge, i === 0 && !node.closest("#pc-hidden-readouts, [hidden]"));
      });
    }
    window.addEventListener("keydown", (e) => {
      if (e.key !== "Escape" || card.hidden) return;
      hide();
      e.__pcMenuOpened = true; // closing the card must not also open the Menu
    }, true);
    desk.onRedraw(() => { if (shown) card.replaceChildren(...content(shownGauge(shown))); });
    function shownGauge(anchor) {
      const label = anchor.querySelector(".pc-readout-label");
      return Object.keys(GAUGES).find((k) => (label ? GAUGES[k].chip === label.textContent : GAUGES[k].ids.includes(anchor.id)));
    }
  }
})();
