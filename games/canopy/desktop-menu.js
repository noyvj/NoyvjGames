/* R4-CAPC-3: a right-click menu on a plot (also Shift+F10 or the Menu key on a focused plot) with each
   action's hotkey, plus the two keys it introduces: A adopts the selected plot and I inspects it. */
(function () {
  "use strict";
  const desk = window.CanopyDesk;
  if (!desk) return;

  const ITEMS = [
    ["tend", "Tend", "t"], ["golden", "Golden seedling", "g"], ["clear", "Clear", "c"],
    ["replant", "Replant", "r"], ["adopt", "Adopt", "a"], ["inspect", "Inspect", "i"],
  ];
  const keyName = (key) => (window.CanopyKeys ? window.CanopyKeys.label(key) : key.toUpperCase());

  desk.setup(function () {
    const menu = desk.el("div", { id: "desk-menu", role: "menu", "aria-label": "Plot actions" });
    const inspect = desk.el("div", { id: "desk-inspect", role: "dialog", "aria-label": "Plot details" });
    menu.hidden = inspect.hidden = true;
    document.body.append(menu, inspect);
    let target = null, inspected = null;

    function selected() {
      const t = desk.grid().querySelector(".plot-selected");
      return t ? desk.indexOf(t) : null;
    }

    function closeMenu(refocus) {
      if (menu.hidden) return;
      menu.hidden = true;
      const t = refocus && desk.tile(target);
      if (t) t.focus({ preventScroll: true });
    }

    function act(action, index) {
      if (action === "inspect") { openInspect(index); return; }
      if (!desk.call("desk_select", index)) return;
      if (action === "tend") desk.call("tend_plot", index);
      else if (action === "golden") desk.call("collect_golden_seedling", index);
      else if (action === "clear") desk.call("on_clear");
      else if (action === "replant") desk.call("on_replant");
      else if (action === "adopt") desk.call("on_adopt_plot");
      desk.redraw();
    }

    function openMenu(index, x, y) {
      const state = desk.json("desk_menu_json", index);
      if (!state) return;
      target = index;
      if (desk.card) desk.card.hide();
      menu.replaceChildren(desk.el("p", { class: "desk-menu-title", text: "Plot " + state.label }));
      ITEMS.forEach(([action, label, key]) => {
        const text = action === "adopt" && state.adopted ? "Release plot" : label;
        const item = desk.el("button", { type: "button", role: "menuitem", "data-action": action, "aria-keyshortcuts": keyName(key) },
          desk.el("span", { text }), desk.el("kbd", { text: keyName(key) }));
        item.disabled = state[action] === false;
        item.addEventListener("click", () => { closeMenu(true); act(action, index); });
        menu.appendChild(item);
      });
      menu.hidden = false;
      menu.style.left = Math.max(4, Math.min(x, window.innerWidth - menu.offsetWidth - 4)) + "px";
      menu.style.top = Math.max(4, Math.min(y, window.innerHeight - menu.offsetHeight - 4)) + "px";
      const first = menu.querySelector("button:not(:disabled)");
      if (first) first.focus({ preventScroll: true });
    }

    /* Capture phase on the document, so the game's own right-click (jump to the note box) does not also run. */
    document.addEventListener("contextmenu", (e) => {
      const index = desk.indexOf(e.target);
      if (index === null) { closeMenu(false); return; }
      e.preventDefault();
      e.stopPropagation();
      let x = e.clientX, y = e.clientY;
      if (!x && !y) { const r = desk.tile(index).getBoundingClientRect(); x = r.right; y = r.top; }
      openMenu(index, x, y);
    }, true);
    document.addEventListener("pointerdown", (e) => { if (!menu.contains(e.target)) closeMenu(false); }, true);
    window.addEventListener("resize", () => closeMenu(false));

    function renderInspect() {
      const data = desk.json("desk_plot_card_json", inspected);
      const t = desk.tile(inspected);
      if (!data || !t) { closeInspect(); return; }
      const lines = (t.getAttribute("data-tooltip") || "").split(/\n| · /);
      inspect.querySelector("h3").textContent = "Plot " + data.label + ": " + data.state;
      inspect.querySelector("ul").replaceChildren(
        ...[data.stage, data.gain, ...lines.slice(1), data.note ? "Note: " + data.note : ""]
          .filter((v, i, all) => v && all.indexOf(v) === i)
          .map((text) => desk.el("li", { text })));
    }
    function closeInspect() {
      if (inspect.hidden) return;
      const index = inspected;
      inspect.hidden = true;
      inspected = null;
      const t = desk.tile(index);
      if (t) t.focus({ preventScroll: true });
    }
    function openInspect(index) {
      if (!desk.call("desk_select", index)) return;
      desk.redraw();
      inspected = index;
      const close = desk.el("button", { type: "button", class: "secondary", text: "Close (Esc)" });
      close.addEventListener("click", closeInspect);
      const note = desk.el("button", { type: "button", class: "secondary", text: "Edit note" });
      note.addEventListener("click", () => {
        inspect.hidden = true;
        inspected = null;
        document.getElementById("plot-note-input").focus();
      });
      inspect.replaceChildren(desk.el("h3", {}), desk.el("ul", {}), desk.el("div", { class: "desk-inspect-buttons" }, note, close));
      inspect.hidden = false;
      renderInspect();
      if (desk.card) desk.card.hide();
      close.focus({ preventScroll: true });
    }
    desk.onRender(() => { if (!inspect.hidden) renderInspect(); });

    /* Window capture: these run before the game's and the Desktop shell's own keys (Esc would open the Menu). */
    window.addEventListener("keydown", (e) => {
      if (!menu.hidden) {
        const items = [...menu.querySelectorAll("button:not(:disabled)")];
        const at = items.indexOf(document.activeElement);
        if (e.key === "Escape" || e.key === "Tab") closeMenu(true);
        else if (e.key === "ArrowDown") items[(at + 1) % items.length].focus();
        else if (e.key === "ArrowUp") items[(at - 1 + items.length) % items.length].focus();
        else return;
        e.preventDefault();
        e.stopPropagation();
      } else if (!inspect.hidden && e.key === "Escape") {
        e.preventDefault();
        e.stopPropagation();
        closeInspect();
      } else if ((e.key === "ContextMenu" || (e.key === "F10" && e.shiftKey)) && desk.indexOf(e.target) !== null) {
        /* Not every browser turns these keys into a contextmenu event, so open it here. */
        e.preventDefault();
        const r = e.target.getBoundingClientRect();
        openMenu(desk.indexOf(e.target), r.right, r.top);
      }
    }, true);

    document.addEventListener("keydown", (e) => {
      if (e.ctrlKey || e.metaKey || e.altKey || desk.typing(e.target) || desk.modalOpen()) return;
      const key = String((window.CanopyKeys ? window.CanopyKeys.canonical(e) : e.key) || "").toLowerCase();
      if (key !== "a" && key !== "i") return;
      const hovered = desk.grid().querySelector(".plot-tile:hover");
      const index = key === "i" && hovered ? desk.indexOf(hovered) : selected();
      if (index === null) return;
      e.preventDefault();
      act(key === "a" ? "adopt" : "inspect", index);
    });
  });
})();
