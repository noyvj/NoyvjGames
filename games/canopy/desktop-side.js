/* The side column's extra trays. R4-CAPC-5: the Ranger contracts stay pinned here, and each line moves the
   cursor to the plot it is about. */
(function () {
  "use strict";
  const desk = window.CanopyDesk;
  if (!desk) return;

  desk.setup(function () {
    const side = document.getElementById("pc-side");
    const tray = desk.el("section", { id: "desk-contracts", class: "desk-tray section", "aria-label": "Pinned Ranger contracts" });
    side.appendChild(tray);
    let shown = "";

    function render() {
      const data = desk.json("desk_contract_tray_json");
      const stamp = JSON.stringify(data);
      if (!data || stamp === shown) return;
      shown = stamp;
      /* Rebuilding would drop the keyboard focus, so remember which line had it. */
      const had = tray.contains(document.activeElement) ? [...tray.querySelectorAll("button")].indexOf(document.activeElement) : -1;
      tray.replaceChildren(desk.el("h3", { text: "📜 Ranger contracts" }));
      if (data.closed) tray.appendChild(desk.el("p", { text: "Closed during a challenge run." }));
      else if (!data.rows.length) tray.appendChild(desk.el("p", { text: "The next contract is on its way." }));
      data.rows.forEach((row) => {
        const line = desk.el("button", { type: "button", class: "desk-contract", title: row.why },
          desk.el("span", { class: "desk-contract-text", text: row.text }),
          desk.el("span", { class: "desk-contract-count", text: row.progress + "/" + row.target }),
          desk.el("span", { class: "desk-contract-where", text: row.label ? "→ " + row.label + ", " + row.why : row.why }));
        line.addEventListener("click", () => {
          const now = desk.json("desk_contract_tray_json");
          const fresh = now && now.rows.find((r) => r.text === row.text);
          if (fresh && fresh.plot !== null) desk.goTo(fresh.plot);
        });
        line.setAttribute("aria-disabled", String(row.plot === null));
        tray.appendChild(line);
      });
      if (had >= 0) { const again = tray.querySelectorAll("button")[had]; if (again) again.focus({ preventScroll: true }); }
    }
    desk.onRender(render);
  });
})();
