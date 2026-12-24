// Desktop command palette (Ctrl+K, or Cmd+K): type a few letters to jump to a phrasebook word, any other word, a
// practice game or a week.
(function () {
  "use strict";
  const api = window.ChampUI;
  const GAMES = ["blitz", "sprint", "racer", "boutique", "cafe", "pairs", "gaps", "listenpick", "wordorder", "amis",
    "liaison", "gg", "remix", "pinball", "semmap"];
  const LIMIT = 12;
  let box = null, input = null, list = null, entries = [], shown = [], at = 0, opener = null;

  // Accent- and case-blind, so "ecole" finds "une école".
  api.fold = (text) => String(text).normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/œ/g, "oe").toLowerCase();

  // Scroll the farm to a plot (or a week) and put the keyboard on it.
  api.jumpToPlot = function (id) {
    const cell = document.getElementById("plot-" + id);
    if (!cell) return;
    if (cell.hidden) {
      const filter = document.getElementById("farm-filter-select");
      filter.value = "all";
      filter.dispatchEvent(new Event("change"));
    }
    const band = cell.closest(".semester-rows");
    if (band && band.hidden) band.previousElementSibling?.querySelector("button")?.click();
    cell.scrollIntoView({ block: "center" });
    cell.focus({ preventScroll: true });
    cell.classList.add("champ-found");
    setTimeout(() => cell.classList.remove("champ-found"), 2500);
  };

  function build() {
    const plots = api.json("desk_plot_index");
    const word = (p, kind) => ({ kind, label: p.fr, detail: p.en, key: api.fold(p.fr + " " + p.en), run: () => api.jumpToPlot(p.id) });
    const mine = plots.filter((p) => p.phrasebook).map((p) => word(p, "Phrasebook"));
    const games = GAMES.map((key) => document.getElementById(key + "-toggle-button")).filter(Boolean).map((button) => {
      const name = button.textContent.replace(/^[^\p{L}]+/u, "").replace(/^Close /, "");
      return { kind: "Game", label: name, detail: "", key: api.fold(name + " game minigame"), run: () => { if (!button.disabled) button.click(); } };
    });
    const weeks = [...new Set(plots.map((p) => p.seq))].map((seq) => ({
      kind: "Week", label: "Week " + seq, detail: (document.getElementById("row-chapter-" + seq) || {}).textContent || "",
      key: api.fold("week " + seq + " " + ((document.getElementById("row-label-" + seq) || {}).textContent || "")),
      run: () => api.jumpToPlot(plots.find((p) => p.seq === seq).id),
    }));
    const rest = plots.filter((p) => !p.phrasebook).map((p) => word(p, "Word"));
    return mine.concat(games, weeks, rest);
  }

  function select(index) {
    at = Math.max(0, Math.min(index, shown.length - 1));
    [...list.children].forEach((node, i) => node.setAttribute("aria-selected", String(i === at)));
    if (list.children[at]) {
      input.setAttribute("aria-activedescendant", list.children[at].id);
      list.children[at].scrollIntoView({ block: "nearest" });
    }
  }

  function draw() {
    const query = api.fold(input.value.trim());
    const starts = [], holds = [];
    entries.forEach((entry) => {
      if (!query) { if (entry.kind !== "Word") starts.push(entry); return; }
      const where = entry.key.indexOf(query);
      if (where === 0 || (where > 0 && entry.key[where - 1] === " ")) starts.push(entry);
      else if (where > 0) holds.push(entry);
    });
    shown = starts.concat(holds).slice(0, LIMIT);
    list.textContent = "";
    shown.forEach((entry, i) => {
      const item = api.el("li", "champ-palette-item");
      item.id = "pc-palette-item-" + i;
      item.setAttribute("role", "option");
      item.appendChild(api.el("span", "champ-palette-kind", entry.kind));
      item.appendChild(api.el("strong", "", entry.label));
      item.appendChild(api.el("span", "champ-palette-detail", entry.detail));
      item.addEventListener("click", () => run(i));
      list.appendChild(item);
    });
    if (!shown.length) list.appendChild(api.el("li", "champ-palette-item", "Nothing matches."));
    select(0);
  }

  function close() {
    if (box.hidden) return;
    box.hidden = true;
    if (opener && opener.isConnected) opener.focus({ preventScroll: true });
  }
  function run(index) {
    const entry = shown[index];
    if (!entry) return;
    box.hidden = true;
    if (api.closeDesk) api.closeDesk();
    document.querySelectorAll(".pc-window-frame:not([hidden]) .pc-window-close").forEach((b) => b.click());
    entry.run();
  }

  api.ready(() => {
    box = api.el("div", "champ-find champ-overlay");
    box.id = "pc-palette";
    box.hidden = true;
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-label", "Jump to a word, game or week");
    input = api.el("input", "champ-find-input");
    input.id = "pc-palette-input";
    input.type = "text";
    input.placeholder = "Jump to a word, game or week…";
    input.setAttribute("role", "combobox");
    input.setAttribute("aria-expanded", "true");
    input.setAttribute("aria-controls", "pc-palette-list");
    input.setAttribute("aria-label", "Jump to a word, game or week");
    input.autocomplete = "off";
    list = api.el("ul", "champ-palette-list");
    list.id = "pc-palette-list";
    list.setAttribute("role", "listbox");
    box.appendChild(input);
    box.appendChild(list);
    document.body.appendChild(box);
    input.addEventListener("input", draw);
    input.addEventListener("keydown", (e) => {
      if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); select(at + (e.key === "ArrowDown" ? 1 : -1)); }
      else if (e.key === "Enter") { e.preventDefault(); run(at); }
      e.stopPropagation();
    });
    document.addEventListener("pointerdown", (e) => { if (!box.hidden && !box.contains(e.target)) close(); }, true);
    window.addEventListener("keydown", (e) => {
      if ((e.ctrlKey || e.metaKey) && !e.altKey && e.key.toLowerCase() === "k") {
        e.preventDefault();
        e.stopPropagation();
        if (!box.hidden) { close(); return; }
        opener = document.activeElement;
        entries = build();
        input.value = "";
        box.hidden = false;
        draw();
        input.focus();
        return;
      }
      if (e.key === "Escape" && !box.hidden) {
        e.preventDefault();
        e.stopPropagation();
        e.__pcMenuOpened = true;
        close();
      }
    }, true);
  });
})();
