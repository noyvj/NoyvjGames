/* R4-CAPC-1: a hover card on a plot (tree age, growth per tick, recovery stage, what a click does). It also
   follows keyboard focus, so the arrows read a plot the same way the pointer does. */
(function () {
  "use strict";
  const desk = window.CanopyDesk;
  if (!desk) return;

  desk.setup(function () {
    const card = desk.el("div", { id: "desk-card", role: "tooltip", "aria-hidden": "true" });
    card.hidden = true;
    document.body.appendChild(card);
    let shown = null; // the plot index the card describes

    const rows = [["Tree", "age"], ["Growth", "gain"], ["Value", "value"], ["Soil", "soil"], ["Stage", "stage"]];

    function fill(data) {
      card.replaceChildren(desk.el("h3", { text: "Plot " + data.label + ": " + data.state }));
      const list = desk.el("dl", {});
      rows.forEach(([name, key]) => list.append(desk.el("dt", { text: name }), desk.el("dd", { text: data[key] })));
      card.append(list);
      if (data.note) card.append(desk.el("p", { class: "desk-card-note", text: "Note: " + data.note }));
      card.append(desk.el("p", { class: "desk-card-click", text: data.click }));
    }

    function place() {
      const t = desk.tile(shown);
      if (!t) return;
      const r = t.getBoundingClientRect();
      const w = card.offsetWidth, h = card.offsetHeight;
      let left = r.right + 10;
      if (left + w > window.innerWidth - 8) left = r.left - w - 10;
      card.style.left = Math.max(8, left) + "px";
      card.style.top = Math.max(8, Math.min(r.top, window.innerHeight - h - 8)) + "px";
    }

    function show(index) {
      const data = index === null ? null : desk.json("desk_plot_card_json", index);
      if (!data) { hide(); return; }
      shown = index;
      fill(data);
      card.hidden = false;
      place();
    }
    function hide() {
      shown = null;
      card.hidden = true;
    }

    const grid = desk.grid();
    grid.addEventListener("mouseover", (e) => { const i = desk.indexOf(e.target); if (i !== null && i !== shown) show(i); });
    grid.addEventListener("mouseleave", hide);
    grid.addEventListener("focusin", (e) => { const i = desk.indexOf(e.target); if (i !== null) show(i); });
    grid.addEventListener("focusout", (e) => { if (!grid.matches(":hover") && e.relatedTarget && !grid.contains(e.relatedTarget)) hide(); });
    document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !card.hidden) hide(); });
    desk.onRender(() => { if (shown !== null) show(shown); });

    desk.card = { hide, fill, data: (index) => desk.json("desk_plot_card_json", index) };
  });
})();
