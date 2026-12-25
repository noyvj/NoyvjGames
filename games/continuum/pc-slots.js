/* Continuum, Desktop page only -- R4-COPC-8: a PC-style load menu. Six save slots kept in this browser, each shown
 * with its settlement's name, era, season, population and a small picture of the 3D city. They sit beside the
 * account saves (the save widget), which are untouched. Overwrite, load and delete ask first.
 */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT !== "pc" || !window.ContinuumUI) return;
  const UI = window.ContinuumUI;
  const COUNT = 6;
  const keyOf = (n) => "continuum-pc-slot-" + n;
  let win = null;

  function read(n) {
    try {
      const slot = JSON.parse(localStorage.getItem(keyOf(n)) || "null");
      return slot && typeof slot === "object" && slot.data ? slot : null;
    } catch (err) { return null; }
  }

  function ask(id, message, confirmLabel, onConfirm) {
    if (window.ConfirmDialog) window.ConfirmDialog.ask({ id, message, confirmLabel, allowSkip: false, onConfirm });
    else if (window.confirm(message)) onConfirm();
  }

  function store(n) {
    const slot = UI.json("slot_json");
    if (!slot) return;
    const visual = window.ContinuumVisual;
    slot.thumb = (visual && visual.capture && visual.capture(220, 0.6)) || "";
    slot.saved = new Date().toISOString();
    try {
      localStorage.setItem(keyOf(n), JSON.stringify(slot));
      UI.toast("Saved to slot " + n + ".");
    } catch (err) {
      UI.toast("This browser would not keep the slot (storage is full or blocked).");
    }
    draw();
  }

  function load(n, slot) {
    const widget = window.NoyvjSaveWidget;
    if (widget && widget.snapshotNow) widget.snapshotNow("before loading a local slot");
    const problem = UI.call("slot_load", JSON.stringify(slot.data));
    UI.toast(problem || "Loaded slot " + n + ".");
    if (!problem) win.close();
  }

  function draw() {
    win.body.textContent = "";
    win.body.appendChild(UI.el("p", "cx-dim", "Kept in this browser only. Your account saves are separate."));
    const list = UI.el("ul", "cx-slots");
    for (let n = 1; n <= COUNT; n++) {
      const slot = read(n);
      const li = UI.el("li", "cx-slot");
      if (slot && /^data:image\//.test(slot.thumb || "")) {
        const img = document.createElement("img");
        img.src = slot.thumb;
        img.alt = "The settlement in slot " + n;
        li.appendChild(img);
      } else {
        li.appendChild(UI.el("span", "cx-slot-blank", slot ? "No picture" : "Empty"));
      }
      const info = UI.el("div", "cx-slot-info");
      info.appendChild(UI.el("strong", null, "Slot " + n + (slot ? " \u00b7 " + (slot.name || "Unnamed settlement") : "")));
      if (slot) {
        const when = new Date(slot.saved);
        info.appendChild(UI.el("span", null, slot.era_label + " era \u00b7 season " + slot.season + " \u00b7 " + slot.population + " people"));
        info.appendChild(UI.el("span", "cx-dim", isNaN(when) ? "" : "Saved " + when.toLocaleString()));
      }
      li.appendChild(info);
      const actions = UI.el("div", "cx-slot-actions");
      const save = UI.button(slot ? "Overwrite" : "Save here", () => {
        if (slot) ask("continuum-slot-save", "Overwrite slot " + n + " with the settlement you are playing?", "Overwrite", () => store(n));
        else store(n);
      });
      save.setAttribute("aria-label", save.textContent + " slot " + n);
      actions.appendChild(save);
      if (slot) {
        const open = UI.button("Load", () => ask("continuum-slot-load",
          "Load slot " + n + "? Anything not saved in the settlement you are playing is lost.", "Load", () => load(n, slot)), "");
        const drop = UI.button("Delete", () => ask("continuum-slot-delete", "Delete slot " + n + "? This cannot be undone.", "Delete", () => {
          try { localStorage.removeItem(keyOf(n)); } catch (err) { /* blocked */ }
          draw();
        }));
        open.setAttribute("aria-label", "Load slot " + n);
        drop.setAttribute("aria-label", "Delete slot " + n);
        actions.append(open, drop);
      }
      li.appendChild(actions);
      list.appendChild(li);
    }
    win.body.appendChild(list);
  }

  function open() {
    if (!window.pyodide) return;
    win = UI.dialog({ id: "cx-slots", title: "Saved settlements" });
    draw();
    win.open();
  }

  UI.ready(() => {
    const bar = document.querySelector(".game-toolbar");
    if (!bar) return;
    const button = UI.button("\ud83d\udcbe", open, "secondary");
    button.id = "pc-slots-button";
    button.title = "Saved settlements (local slots)";
    button.setAttribute("aria-label", "Saved settlements: six local save slots");
    bar.appendChild(button);
  });
  window.ContinuumSlots = { open };
})();
