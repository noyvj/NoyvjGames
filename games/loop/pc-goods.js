// Desktop only: a right-click menu on a goods category (Relabel, Pin, Show its chain, Compare with last cycle). The
// chips sit in the side column; the picker and relabel buttons answer a right-click too. Shift+F10 or the menu key
// works from the keyboard, and each chip has a ⋮ button. Pinning is a browser preference.
(function () {
  "use strict";
  const bus = window.LoopBus;
  if (!bus || !bus.pc) return;
  const after = document.getElementById("cycle-note-row");
  if (!after) return;
  const el = bus.el;
  const GOODS = { electronics: "📱", clothing: "👕", furniture: "🪑" };
  const KEY = "loop-goods-pin";
  let pinned = bus.load(KEY, null);
  let state = null;
  let menu = null;
  let opener = null;

  const strip = el("div", { id: "loop-goods-strip", class: "loop-goods-strip", role: "group", "aria-label": "Goods categories" });
  const note = el("p", { class: "loop-goods-note" });
  after.after(el("div", { id: "loop-goods-box", class: "section loop-goods-box" }, strip, note));
  // The Desktop shell moves named elements into its columns when the page has loaded: put the chips in the side one.
  const side = (window.NOYVJ_PC_ZONES || {}).side;
  if (side) side.splice(side.indexOf("#cycle-note-row") + 1, 0, "#loop-goods-box");

  function relabel(category) {
    // Before the first cycle the picker is the real choice; after it, only the words change.
    const id = state && !state.started ? "goods-category-" + category + "-button" : "relabel-" + category + "-button";
    document.getElementById(id).click();
  }

  function close(focusBack) {
    if (!menu) return;
    menu.remove();
    menu = null;
    if (focusBack && opener && document.contains(opener)) opener.focus();
  }

  function place(node, x, y) {
    document.body.append(node);
    const box = node.getBoundingClientRect();
    node.style.left = Math.max(8, Math.min(x, window.innerWidth - box.width - 8)) + "px";
    node.style.top = Math.max(8, Math.min(y, window.innerHeight - box.height - 8)) + "px";
  }

  function card(data, x, y) {
    close(false);
    if (!data) return;
    const body = data.lines
      ? [el("ol", null, ...data.lines.map((line) => el("li", { text: line })))]
      : [data.rows.length
        ? el("table", null, el("thead", null, el("tr", null, ...["", "Last cycle", "Now"].map((t) => el("th", { text: t })))),
          el("tbody", null, ...data.rows.map((row) => el("tr", null, ...row.map((t) => el("td", { text: t }))))))
        : el("p", { text: "No cycle has run yet, so there is nothing to compare." }),
      data.current ? null : el("p", { text: "These are your chain's numbers; it is labelled with another category now." }),
      el("p", { text: "This category: " + data.best + "." })];
    const done = el("button", { type: "button", class: "secondary", text: "Close", onclick: () => close(true) });
    menu = el("div", { class: "loop-pop loop-pop-card", role: "dialog", "aria-label": data.title },
      el("h3", { text: data.title }), ...body, done);
    place(menu, x, y);
    done.focus();
  }

  function openMenu(category, x, y, from) {
    close(false);
    opener = from;
    const item = (text, run) => el("button", { type: "button", role: "menuitem", text, onclick: run });
    menu = el("div", { class: "loop-pop loop-pop-menu", role: "menu", "aria-label": category + " actions" },
      item("Relabel as " + category, () => { close(true); relabel(category); }),
      item(pinned === category ? "Unpin" : "Pin", () => { pinned = pinned === category ? null : category; bus.store(KEY, pinned); close(false); draw(); }),
      item("Show its chain", () => card(bus.read("goods_chain", category), x, y)),
      item("Compare with last cycle", () => card(bus.read("goods_compare", category), x, y)));
    place(menu, x, y);
    menu.firstChild.focus();
  }

  function draw() {
    const order = Object.keys(GOODS).sort((a, b) => Number(b === pinned) - Number(a === pinned));
    const had = document.activeElement && document.activeElement.dataset.chip;
    strip.textContent = "";
    order.forEach((category) => {
      const chosen = state && state.goods === category;
      const chip = el("button", {
        type: "button", class: "secondary loop-chip", "data-chip": category, "data-goods": category, "aria-pressed": String(!!chosen),
        title: "Right-click for more", text: GOODS[category] + " " + category + (chosen ? " ✓" : "") + (pinned === category ? " 📌" : ""),
        onclick: (e) => { const box = e.currentTarget.getBoundingClientRect(); openMenu(category, box.left, box.bottom + 4, e.currentTarget); },
      });
      strip.append(chip);
      if (had === category) chip.focus();
    });
    const data = pinned ? bus.read("goods_compare", pinned) : null;
    note.textContent = data ? "Pinned " + pinned + ": " + data.best + "." : "";
    note.hidden = !data;
  }

  // Right-click (or the menu key / Shift+F10, which send the same event) on any goods button.
  document.addEventListener("contextmenu", (e) => {
    const target = e.target.closest && e.target.closest("[data-goods], [id^='goods-category-'], [id^='relabel-']");
    if (!target) return;
    const found = target.dataset.goods || (/(electronics|clothing|furniture)/.exec(target.id) || [])[1];
    if (!found || !GOODS[found]) return;
    e.preventDefault();
    const box = target.getBoundingClientRect();
    openMenu(found, e.clientX || box.left, e.clientY || box.bottom, target);
  });
  document.addEventListener("pointerdown", (e) => { if (menu && !menu.contains(e.target)) close(false); });
  document.addEventListener("keydown", (e) => {
    if (!menu) return;
    if (e.key === "Escape") {
      e.preventDefault();
      e.__pcMenuOpened = true; // used up: the Desktop Menu stays shut
      e.stopImmediatePropagation();
      close(true);
      return;
    }
    if (!menu.contains(e.target)) return;
    const items = Array.from(menu.querySelectorAll("button"));
    const step = { ArrowDown: 1, ArrowUp: -1 }[e.key];
    if (step) {
      e.preventDefault();
      items[(items.indexOf(document.activeElement) + step + items.length) % items.length].focus();
    }
    e.stopPropagation(); // Space and the digits stay inside the menu
  }, true);

  bus.onRender(() => { state = bus.read("ring_state"); if (state) draw(); });
})();
