/* R4-CAPC-4: four named cursor spots. Ctrl+1 to Ctrl+4 save the cursor's plot, 1 to 4 jump back to it; the
   chips under the forest do the same with the mouse or Tab. Kept in this browser, per grid size. */
(function () {
  "use strict";
  const desk = window.CanopyDesk;
  if (!desk) return;
  const KEY = "canopy-cursor-spots-v1", SLOTS = 4, NAME_MAX = 24;

  desk.setup(function () {
    let all = {};
    try { all = JSON.parse(localStorage.getItem(KEY) || "{}") || {}; } catch (e) { all = {}; }
    const save = () => { try { localStorage.setItem(KEY, JSON.stringify(all)); } catch (e) { /* convenience only */ } };

    function spots() {
      const raw = Array.isArray(all[desk.cols()]) ? all[desk.cols()] : [];
      return Array.from({ length: SLOTS }, (_, n) => {
        const s = raw[n];
        return s && Number.isInteger(s.i) && s.i >= 0 && typeof s.name === "string" ? { i: s.i, name: s.name.slice(0, NAME_MAX) } : null;
      });
    }
    function put(n, value) {
      const list = spots();
      list[n] = value;
      all[desk.cols()] = list;
      save();
    }

    const bar = desk.el("div", { id: "desk-spots", role: "group", "aria-label": "Cursor spots" });
    const underbar = desk.el("div", { id: "desk-underbar" }, bar);
    document.getElementById("desk-viewport").after(underbar);
    const say = desk.el("span", { class: "desk-sr", role: "status" });
    bar.appendChild(say);
    let editing = null, shown = "", rebuilding = false;

    /* The plot the keyboard or pointer is on: the focused tile, else the selected one, else the last used. */
    let last = null;
    desk.grid().addEventListener("focusin", (e) => { const i = desk.indexOf(e.target); if (i !== null) last = i; });
    desk.cursor = () => {
      const focused = desk.indexOf(document.activeElement);
      if (focused !== null) return focused;
      const sel = desk.grid().querySelector(".plot-selected");
      return sel ? desk.indexOf(sel) : last;
    };

    const plotName = (i) => {
      const data = desk.json("desk_plot_card_json", i);
      return data ? data.label : "?";
    };

    function render() {
      const list = spots();
      const stamp = JSON.stringify([desk.cols(), list, editing]);
      if (stamp === shown) return;
      shown = stamp;
      const chips = [desk.el("span", { class: "desk-spots-title", text: "Spots" })];
      list.forEach((spot, n) => {
        if (editing === n && !spot) editing = null; // the grid changed under the name box
        if (editing === n) {
          const input = desk.el("input", { type: "text", maxlength: String(NAME_MAX), "aria-label": "Name of spot " + (n + 1) });
          input.value = spot.name;
          const done = (keep) => {
            if (editing !== n) return;
            editing = null;
            if (keep) put(n, { i: spot.i, name: input.value.trim().slice(0, NAME_MAX) || "Spot " + (n + 1) });
            render();
            const t = desk.tile(spot.i);
            if (t && document.activeElement === document.body) t.focus({ preventScroll: true });
          };
          input.addEventListener("keydown", (e) => {
            if (e.key !== "Enter" && e.key !== "Escape") return;
            e.preventDefault();
            e.stopPropagation();
            done(e.key === "Enter");
          });
          input.addEventListener("blur", () => { if (!rebuilding) done(true); });
          chips.push(desk.el("span", { class: "desk-spot" }, desk.el("kbd", { text: String(n + 1) }), input));
          return;
        }
        const go = desk.el("button", { type: "button", class: "desk-spot-go",
          title: spot ? "Jump to plot " + plotName(spot.i) + " (key " + (n + 1) + ")" : "Empty: Ctrl+" + (n + 1) + " saves the cursor here" });
        go.append(desk.el("kbd", { text: String(n + 1) }), desk.el("span", { text: spot ? spot.name : "empty" }));
        go.disabled = !spot;
        go.addEventListener("click", () => jump(n));
        const edit = desk.el("button", { type: "button", class: "desk-spot-edit", text: spot ? "✎" : "+",
          "aria-label": spot ? "Rename spot " + (n + 1) : "Save the cursor plot as spot " + (n + 1) });
        edit.addEventListener("click", () => { if (spot) startEdit(n); else store(n); });
        chips.push(desk.el("span", { class: "desk-spot" }, go, edit));
      });
      chips.push(say);
      // Replacing a focused name box fires its blur, which would save and redraw in the middle of this redraw.
      rebuilding = true;
      bar.replaceChildren(...chips);
      rebuilding = false;
    }
    function startEdit(n) {
      editing = n;
      render();
      const input = bar.querySelector("input");
      if (input) { input.focus(); input.select(); }
    }
    function store(n) {
      const i = desk.cursor();
      if (i === null) { say.textContent = "Move the cursor to a plot first."; return; }
      const old = spots()[n];
      put(n, { i, name: old ? old.name : "Spot " + (n + 1) });
      say.textContent = "Saved plot " + plotName(i) + " as spot " + (n + 1) + ".";
      startEdit(n);
    }
    function jump(n) {
      const spot = spots()[n];
      if (!spot || !desk.goTo(spot.i)) { say.textContent = "Spot " + (n + 1) + " is empty."; return; }
      say.textContent = spot.name + ": plot " + plotName(spot.i) + ".";
    }

    document.addEventListener("keydown", (e) => {
      if (e.altKey || e.metaKey || e.shiftKey || desk.typing(e.target) || desk.modalOpen()) return;
      const m = /^(?:Digit|Numpad)([1-4])$/.exec(e.code || "");
      if (!m) return;
      e.preventDefault();
      if (e.ctrlKey) store(Number(m[1]) - 1);
      else jump(Number(m[1]) - 1);
    });
    desk.onRender(render);
  });
})();
