// Desktop right-click menu on a plot: Water now, Add a note, Flag a mistake, Show cultural note. The keyboard's menu
// key (or Shift+F10) opens it on the focused plot; arrows move through it; Escape closes it.
(function () {
  "use strict";
  const api = window.ChampUI;
  let menu = null;
  let cell = null;

  function close(refocus) {
    if (!menu || menu.hidden) return;
    menu.hidden = true;
    if (refocus && cell && cell.isConnected) cell.focus({ preventScroll: true });
  }

  function place(x, y) {
    menu.hidden = false;
    menu.style.left = Math.max(6, Math.min(x, window.innerWidth - menu.offsetWidth - 6)) + "px";
    menu.style.top = Math.max(6, Math.min(y, window.innerHeight - menu.offsetHeight - 6)) + "px";
  }

  function message(text) {
    let line = menu.querySelector(".champ-menu-message");
    if (!line) { line = api.el("p", "champ-menu-message"); line.setAttribute("role", "status"); menu.appendChild(line); }
    line.textContent = text;
  }

  function noteForm(info) {
    menu.textContent = "";
    menu.setAttribute("role", "dialog");
    menu.appendChild(api.el("p", "champ-card-word", "Note for " + info.word));
    const input = api.el("input");
    input.id = "pc-note-input";
    input.type = "text";
    input.maxLength = 140;
    input.value = info.note;
    input.setAttribute("aria-label", "Your note for " + info.word);
    const save = () => {
      const ok = api.py("desk_set_note", info.id, input.value);
      if (ok) close(true); else message("The note book is full: remove an old note first.");
    };
    input.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); save(); } });
    menu.appendChild(input);
    const row = api.el("div", "champ-menu-row");
    row.appendChild(api.button("Save note", save));
    row.appendChild(api.button("Cancel", () => close(true)));
    menu.appendChild(row);
    input.focus();
  }

  function cultureView(info) {
    menu.textContent = "";
    menu.setAttribute("role", "dialog");
    menu.appendChild(api.el("p", "champ-card-word", "Cultural note · " + info.week));
    menu.appendChild(api.el("p", "champ-menu-text", info.culture || "There is no cultural note for this week."));
    const done = api.button("Close", () => close(true));
    menu.appendChild(done);
    done.focus();
  }

  function open(target, x, y) {
    cell = target;
    const info = api.json("desk_plot_card", cell.id.slice(5));
    if (!info) return;
    if (api.hideCard) api.hideCard();
    menu.textContent = "";
    menu.setAttribute("role", "menu");
    menu.appendChild(api.el("p", "champ-card-word", info.word));
    const item = (text, action) => {
      const node = api.button(text, action, "champ-menu-item");
      node.setAttribute("role", "menuitem");
      menu.appendChild(node);
      return node;
    };
    const first = item("💧 Water now", () => { close(false); api.py("desk_water", info.id); });
    item("📝 Add a note", () => noteForm(info));
    const flag = item(info.flagged ? "🚩 Flag sent" : "🚩 Flag a mistake", () => {
      if (api.py("desk_flag", info.id)) { flag.textContent = "🚩 Flag sent"; flag.disabled = true; message("Flag sent. Thank you."); }
    });
    flag.disabled = info.flagged;
    item("🌍 Show cultural note", () => cultureView(info));
    place(x, y);
    first.focus();
  }

  api.ready(() => {
    menu = api.el("div", "champ-menu");
    menu.id = "pc-plot-menu";
    menu.hidden = true;
    menu.setAttribute("aria-label", "Plot actions");
    document.body.appendChild(menu);
    document.getElementById("farm").addEventListener("contextmenu", (e) => {
      const target = e.target.closest(".plot");
      if (!target) return;
      e.preventDefault();
      // The menu key reports no pointer position: hang the menu under the plot instead.
      const at = target.getBoundingClientRect();
      const fromKeys = !e.clientX && !e.clientY;
      open(target, fromKeys ? at.left : e.clientX, fromKeys ? at.bottom : e.clientY);
    });
    document.addEventListener("pointerdown", (e) => { if (!menu.contains(e.target)) close(false); }, true);
    window.addEventListener("keydown", (e) => {
      if (menu.hidden) return;
      if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); e.__pcMenuOpened = true; close(true); return; }
      if (!menu.contains(e.target)) return;
      const items = [...menu.querySelectorAll("[role=menuitem]:not([disabled])")];
      const at = items.indexOf(document.activeElement);
      if (at >= 0 && (e.key === "ArrowDown" || e.key === "ArrowUp")) {
        items[(at + (e.key === "ArrowDown" ? 1 : items.length - 1)) % items.length].focus();
        e.preventDefault();
      }
    }, true);
    menu.addEventListener("keydown", (e) => e.stopPropagation()); // the page's own keys stay out of the menu
  });
})();
