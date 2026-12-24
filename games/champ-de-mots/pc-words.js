// Desktop split phrasebook: the word list on the left, the selected word's full detail on the right; arrow keys browse.
// "All words" turns it into a dictionary of the whole farm.
(function () {
  "use strict";
  const api = window.ChampPC;
  const LIMIT = 200;
  let split = null, list = null, detail = null, filter = null, all = false, chosen = "", rows = [], shownKey = "";

  const panel = () => document.getElementById("phrasebook-panel");

  function show(id, focus) {
    chosen = id;
    [...list.children].forEach((node) => {
      const mine = node.dataset.id === id;
      node.setAttribute("aria-selected", String(mine));
      node.tabIndex = mine ? 0 : -1;
      if (mine && focus) node.focus();
    });
    detail.textContent = "";
    const info = id && api.json("desk_plot_card", id);
    if (!info) { detail.appendChild(api.el("p", "", "Pick a word to read about it.")); return; }
    detail.appendChild(api.el("h3", "", info.word));
    detail.appendChild(api.factList(info));
    if (info.culture) detail.appendChild(api.el("p", "champ-words-culture", "Cultural note: " + info.culture));
    const row = api.el("div", "champ-menu-row");
    row.appendChild(api.button("💧 Water now", () => api.py("desk_water", info.id)));
    row.appendChild(api.button(info.phrasebook ? "★ Remove from phrasebook" : "☆ Save to phrasebook", () => api.py("desk_toggle_phrasebook", info.id)));
    detail.appendChild(row);
  }

  function draw() {
    const box = panel();
    if (box.hidden) { shownKey = ""; return; }
    const query = api.fold(filter.value.trim());
    const plots = api.json("desk_plot_index").filter((p) => (all || p.phrasebook) && (!query || api.fold(p.search).includes(query)));
    rows = plots.slice(0, LIMIT);
    // The list is rebuilt only when what it shows changes, so browsing is not interrupted by other redraws.
    const key = rows.map((p) => p.id).join() + "|" + plots.length;
    if (!rows.some((p) => p.id === chosen)) chosen = rows.length ? rows[0].id : "";
    const hadFocus = list.contains(document.activeElement);
    if (key !== shownKey) {
      shownKey = key;
      list.textContent = "";
      rows.forEach((p) => {
        const item = api.el("li", "champ-words-item", p.fr);
        item.dataset.id = p.id;
        item.setAttribute("role", "option");
        item.addEventListener("click", () => show(p.id, true));
        list.appendChild(item);
      });
      if (!rows.length) {
        const empty = api.el("li", "champ-words-empty", all ? "No word matches." : "Your phrasebook is empty. Star a word, or show all words.");
        list.appendChild(empty);
      } else if (plots.length > LIMIT) {
        list.appendChild(api.el("li", "champ-words-empty", "Type to narrow " + plots.length + " words."));
      }
    }
    show(chosen, hadFocus);
  }

  api.ready(() => {
    const box = panel();
    split = api.el("div", "champ-words");
    split.id = "pc-words";
    const bar = api.el("div", "champ-words-bar");
    filter = api.el("input");
    filter.type = "text";
    filter.id = "pc-words-filter";
    filter.placeholder = "Filter words…";
    filter.setAttribute("aria-label", "Filter the word list");
    filter.addEventListener("input", draw);
    filter.addEventListener("keydown", (e) => {
      if (e.key === "ArrowDown" && rows.length) { e.preventDefault(); show(chosen || rows[0].id, true); }
    });
    bar.appendChild(filter);
    const toggle = api.button("Show all words", () => {
      all = !all;
      toggle.textContent = all ? "Show my phrasebook" : "Show all words";
      toggle.setAttribute("aria-pressed", String(all));
      draw();
    });
    toggle.setAttribute("aria-pressed", "false");
    bar.appendChild(toggle);
    const columns = api.el("div", "champ-words-columns");
    list = api.el("ul", "champ-words-list");
    list.setAttribute("role", "listbox");
    list.setAttribute("aria-label", "Words");
    detail = api.el("div", "champ-words-detail");
    detail.setAttribute("aria-live", "polite");
    columns.appendChild(list);
    columns.appendChild(detail);
    split.appendChild(bar);
    split.appendChild(columns);
    box.appendChild(split);
    box.classList.add("champ-split"); // the plain list is replaced by the two panes
    list.addEventListener("keydown", (e) => {
      const at = rows.findIndex((p) => p.id === chosen);
      const step = { ArrowDown: 1, ArrowUp: -1, PageDown: 10, PageUp: -10, Home: -LIMIT, End: LIMIT }[e.key];
      if (!step || at < 0) return;
      e.preventDefault();
      show(rows[Math.max(0, Math.min(rows.length - 1, at + step))].id, true);
    });
    api.onRender(draw);
    new MutationObserver(draw).observe(box, { attributes: true, attributeFilter: ["hidden"] });
    draw();
  });
})();
