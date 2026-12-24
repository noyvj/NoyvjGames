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

  /* R4-CAPC-8: the Seed Vault tray. Drag a replanting plot onto it to store its seedling, and drag a stored
     seedling back to a bare plot. The buttons do the same for the selected plot. */
  desk.setup(function () {
    const side = document.getElementById("pc-side");
    const tray = desk.el("section", { id: "desk-seeds", class: "desk-tray section", "aria-label": "Seed Vault tray" });
    side.insertBefore(tray, document.getElementById("desk-contracts"));
    const say = desk.el("p", { class: "desk-seed-say", role: "status" });
    let shown = "", drag = null, swallow = false;

    const selected = () => {
      const t = desk.grid().querySelector(".plot-selected");
      return t ? desk.indexOf(t) : -1;
    };
    function act(name, ...args) {
      say.textContent = desk.call(name, ...args) || "";
      desk.redraw();
    }

    function render() {
      const data = desk.json("desk_seed_tray_json");
      const stamp = JSON.stringify(data);
      if (!data || stamp === shown || drag) return;
      shown = stamp;
      const active = tray.contains(document.activeElement) ? document.activeElement.getAttribute("data-slot") : null;
      const slots = Array.from({ length: data.slots }, (_, n) => {
        const seed = data.seeds[n];
        const slot = desk.el("button", { type: "button", class: "desk-seed", "data-slot": String(n),
          title: seed ? "Drag to a bare plot, or press to plant on the selected plot" : "Empty: drag a replanting plot here",
          "aria-label": seed ? seed.name + ", " + seed.ticks + " ticks left. Plant on the selected plot" : "Empty tray space" });
        slot.append(desk.el("span", { "aria-hidden": "true", text: seed ? "🌱" : "○" }), desk.el("span", { text: seed ? seed.name.split(" ")[0] + " · " + seed.ticks : "empty" }));
        slot.disabled = !seed;
        if (seed) {
          slot.addEventListener("click", () => act("desk_plant_seed", n, selected()));
          slot.addEventListener("pointerdown", (e) => startDrag(e, { slot: n }));
        }
        return slot;
      });
      const store = desk.el("button", { type: "button", class: "secondary", id: "desk-seed-store", "data-slot": "store", text: "Store the selected seedling" });
      store.disabled = !data.can_store;
      store.addEventListener("click", () => act("desk_store_seed", selected()));
      tray.replaceChildren(desk.el("h3", { text: "🌰 Seed Vault tray" }), desk.el("div", { class: "desk-seed-slots" }, ...slots), store, say);
      const again = active !== null && tray.querySelector('[data-slot="' + active + '"]');
      if (again) again.focus({ preventScroll: true });
    }

    function startDrag(e, what) {
      if (e.button !== 0) return;
      swallow = false;
      drag = { ...what, id: e.pointerId, sx: e.clientX, sy: e.clientY, ghost: null };
    }
    desk.grid().addEventListener("pointerdown", (e) => {
      const t = e.target.closest(".plot-replanting:not(.desk-past)");
      if (t) startDrag(e, { plot: desk.indexOf(t) });
    });
    window.addEventListener("pointermove", (e) => {
      if (!drag || e.pointerId !== drag.id) return;
      if (!drag.ghost) {
        if (Math.hypot(e.clientX - drag.sx, e.clientY - drag.sy) < 6) return;
        drag.ghost = desk.el("div", { id: "desk-seed-ghost", "aria-hidden": "true", text: "🌱" });
        document.body.appendChild(drag.ghost);
        document.body.classList.add("desk-carrying", drag.slot === undefined ? "desk-carrying-plot" : "desk-carrying-seed");
        if (desk.card) desk.card.hide();
      }
      drag.ghost.style.left = e.clientX + "px";
      drag.ghost.style.top = e.clientY + "px";
    });
    function endDrag(e, cancelled) {
      if (!drag || e.pointerId !== drag.id) return;
      const done = drag;
      drag = null;
      if (!done.ghost) return;
      done.ghost.remove();
      document.body.classList.remove("desk-carrying", "desk-carrying-plot", "desk-carrying-seed");
      swallow = true;
      setTimeout(() => { swallow = false; }, 0);
      const under = cancelled ? null : document.elementFromPoint(e.clientX, e.clientY);
      if (under && done.slot === undefined && tray.contains(under)) act("desk_store_seed", done.plot);
      else if (under && done.slot !== undefined && desk.indexOf(under) !== null) act("desk_plant_seed", done.slot, desk.indexOf(under));
      else render();
    }
    window.addEventListener("pointerup", (e) => endDrag(e, false));
    window.addEventListener("pointercancel", (e) => endDrag(e, true));
    window.addEventListener("click", (e) => { if (swallow) { swallow = false; e.stopPropagation(); e.preventDefault(); } }, true);
    desk.onRender(render);
  });
})();
