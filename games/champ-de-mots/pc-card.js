// Desktop plot cards: pointing at (or focusing) a plot shows its word, stage, next review and last three answers.
(function () {
  "use strict";
  const api = window.ChampUI;
  let card = null;
  let shownFor = null; // the plot cell the card belongs to
  let title = "";

  // The same few lines, shared with the word list's detail pane (pc-find.js).
  api.historyText = (history) => history.length ? history.map((ok) => (ok ? "✓ right" : "✗ wrong")).join(", ") : "none yet";
  api.factList = function (info) {
    const list = api.el("dl", "champ-facts");
    const rows = [["Meaning", info.meaning], ["Where", info.week + " · " + info.topic], ["Stage", info.icon + " " + info.stage_label],
      ["Next review", info.next_review], ["Last answers", api.historyText(info.history)]];
    if (info.weeds) rows.push(["Note", "A common mix-up: worth another look"]);
    if (info.note) rows.push(["Your note", info.note]);
    rows.forEach(([name, value]) => { list.appendChild(api.el("dt", "", name)); list.appendChild(api.el("dd", "", value)); });
    return list;
  };

  function hide() {
    if (!shownFor) return;
    if (title) shownFor.title = title; // give the native tooltip back
    shownFor = null;
    card.hidden = true;
  }
  api.hideCard = hide;

  function show(cell) {
    if (!card || cell === shownFor) return;
    hide();
    if (api.blocked() || document.getElementById("pc-plot-menu")?.hidden === false) return;
    const info = api.json("desk_plot_card", cell.id.slice(5));
    if (!info) return;
    shownFor = cell;
    title = cell.title;
    cell.removeAttribute("title"); // two tooltips at once would cover each other; aria-label keeps the text
    card.textContent = "";
    card.appendChild(api.el("p", "champ-card-word", info.word));
    card.appendChild(api.factList(info));
    card.hidden = false;
    const at = cell.getBoundingClientRect();
    const width = card.offsetWidth, height = card.offsetHeight;
    card.style.left = Math.max(6, Math.min(window.innerWidth - width - 6, at.left)) + "px";
    card.style.top = (at.bottom + height + 8 < window.innerHeight ? at.bottom + 6 : Math.max(6, at.top - height - 6)) + "px";
  }

  api.ready(() => {
    card = api.el("div", "champ-card");
    card.id = "pc-plot-card";
    card.setAttribute("role", "tooltip");
    card.hidden = true;
    document.body.appendChild(card);
    const farm = document.getElementById("farm");
    farm.addEventListener("mouseover", (e) => { const cell = e.target.closest(".plot"); if (cell) show(cell); });
    farm.addEventListener("mouseout", (e) => { if (e.target.closest(".plot") === shownFor) hide(); });
    farm.addEventListener("focusin", (e) => { if (e.target.matches(".plot:focus-visible")) show(e.target); });
    farm.addEventListener("focusout", hide);
    farm.addEventListener("click", hide);
    farm.addEventListener("scroll", hide, { passive: true });
    window.addEventListener("keydown", (e) => { if (e.key === "Escape" && shownFor) hide(); }, true);
  });
})();
