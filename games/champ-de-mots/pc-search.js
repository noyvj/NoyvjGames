// Desktop word search (Ctrl+F): filter the farm by word, tag or growth stage; matches are highlighted on the farm and
// listed. Pressing Ctrl+F again inside the window leaves it to the browser's own find.
(function () {
  "use strict";
  const api = window.ChampUI;
  const TAGS = [["", "Any tag"], ["vocab", "Vocabulary"], ["phrase", "Phrases"], ["grammar", "Grammar"],
    ["phonetic", "Sounds and letters"], ["phrasebook", "In my phrasebook"], ["due", "Ready for water"],
    ["wilting", "Drooping"], ["weeds", "Weeds (mix-ups)"]];
  const STAGES = [["", "Any stage"], ["seed", "Seed"], ["sprout", "Sprout"], ["budding", "Budding"],
    ["blooming", "Blooming"], ["automated", "Automated"]];
  const LISTED = 30;
  let box = null, input = null, tag = null, stage = null, list = null, count = null, opener = null;
  let matches = null; // Set of plot ids while a search is on

  function paint() {
    document.querySelectorAll("#farm .plot").forEach((cell) => {
      const id = cell.id.slice(5);
      cell.classList.toggle("champ-match", !!matches && matches.has(id));
      cell.classList.toggle("champ-dim", !!matches && !matches.has(id));
    });
  }

  function search() {
    const query = api.fold(input.value.trim());
    list.textContent = "";
    if (!query && !tag.value && !stage.value) {
      matches = null;
      count.textContent = "Type a word, or pick a tag or stage.";
      paint();
      return;
    }
    const found = api.json("desk_plot_index").filter((p) =>
      (!query || api.fold(p.search).includes(query)) &&
      (!stage.value || p.stage === stage.value) &&
      (!tag.value || (["vocab", "phrase", "grammar", "phonetic"].includes(tag.value) ? p.type === tag.value : !!p[tag.value])));
    matches = new Set(found.map((p) => p.id));
    count.textContent = found.length + " plot" + (found.length === 1 ? "" : "s") + " match" + (found.length === 1 ? "es" : "") +
      (found.length > LISTED ? " (first " + LISTED + " listed; all are highlighted)" : "");
    found.slice(0, LISTED).forEach((p) => {
      const item = api.el("li");
      item.appendChild(api.button(p.fr + (p.en ? " · " + p.en : ""), () => api.jumpToPlot(p.id), "champ-search-hit"));
      list.appendChild(item);
    });
    paint();
    const first = document.querySelector("#farm .plot.champ-match");
    if (first) first.scrollIntoView({ block: "nearest" });
  }

  function close() {
    if (box.hidden) return;
    box.hidden = true;
    matches = null;
    paint();
    if (opener && opener.isConnected) opener.focus({ preventScroll: true });
  }

  function select(options, label) {
    const node = api.el("select");
    node.setAttribute("aria-label", label);
    options.forEach(([value, text]) => { const o = api.el("option", "", text); o.value = value; node.appendChild(o); });
    node.addEventListener("change", search);
    return node;
  }

  api.ready(() => {
    box = api.el("div", "champ-search champ-overlay");
    box.id = "pc-search";
    box.hidden = true;
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-label", "Search the farm");
    input = api.el("input", "champ-find-input");
    input.id = "pc-search-input";
    input.type = "text";
    input.placeholder = "Word in French or English…";
    input.setAttribute("aria-label", "Search by word");
    input.autocomplete = "off";
    input.addEventListener("input", search);
    input.addEventListener("keydown", (e) => {
      if (e.key === "Enter") { const hit = list.querySelector("button"); if (hit) hit.click(); }
    });
    tag = select(TAGS, "Tag");
    stage = select(STAGES, "Growth stage");
    const row = api.el("div", "champ-search-row");
    row.appendChild(tag);
    row.appendChild(stage);
    row.appendChild(api.button("Close", close));
    count = api.el("p", "champ-search-count");
    count.setAttribute("role", "status");
    list = api.el("ul", "champ-search-list");
    [input, row, count, list].forEach((node) => box.appendChild(node));
    document.body.appendChild(box);
    box.addEventListener("keydown", (e) => { if (!((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "f")) e.stopPropagation(); });
    api.onRender(() => { if (matches) paint(); });

    window.addEventListener("keydown", (e) => {
      if ((e.ctrlKey || e.metaKey) && !e.altKey && !e.shiftKey && e.key.toLowerCase() === "f") {
        if (!box.hidden && box.contains(e.target)) return; // the second press is the browser's find
        e.preventDefault();
        e.stopPropagation();
        if (box.hidden) {
          opener = document.activeElement;
          if (api.closeDesk) api.closeDesk();
          document.querySelectorAll(".pc-window-frame:not([hidden]) .pc-window-close").forEach((b) => b.click());
          box.hidden = false;
          search();
        }
        input.focus();
        input.select();
        return;
      }
      if (e.key === "Escape" && !box.hidden && !document.querySelector(".pc-window-frame:not([hidden])")) {
        e.preventDefault();
        e.stopPropagation();
        e.__pcMenuOpened = true;
        close();
      }
    }, true);
  });
})();
