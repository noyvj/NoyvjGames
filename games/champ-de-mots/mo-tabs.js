// Phone tab bar: Farm, Study, Games and Me, on every screen. Each sheet's buttons press the page's own buttons, so
// nothing behaves differently from the rest of the page.
(function () {
  "use strict";
  const api = window.ChampUI;
  const TABS = [["farm", "🌱", "Farm"], ["study", "📖", "Study"], ["games", "🎮", "Games"], ["me", "🧑‍🌾", "Me"]];
  // [button on the page, the panel to show afterwards]
  const SHEETS = {
    study: [["water-next-button"], ["quick-water-button"], ["review-toggle-button", "review-section"],
      ["water-options-toggle-button", "water-options-panel"], ["phrasebook-toggle-button", "phrasebook-panel"],
      ["planner-toggle-button", "planner-panel"], ["listening-button", "listening-panel"], ["formats-button", "formats-panel"],
      ["sentence-builder-button", "builder-panel"], ["conversation-button", "conversation-panel"],
      ["liaison-toggle-button", "liaison-panel"], ["mockexam-toggle-button", "mockexam-panel"],
      ["detective-toggle-button", "detective-panel"], ["cloze-toggle-button", "cloze-panel"],
      ["matrix-toggle-button", "matrix-panel"], ["placement-button", "placement-panel"], ["next-day-button"]],
    games: [["blitz"], ["sprint"], ["racer"], ["boutique"], ["cafe"], ["pairs"], ["gaps"], ["listenpick"], ["wordorder"], ["amis"],
      ["gg"], ["remix"], ["pinball"], ["semmap"], ["crossword"], ["market"], ["village"], ["voyage"]].map(([key]) => [key + "-toggle-button", key + "-panel"]),
    me: [["dashboard", "📊"], ["achievements"], ["calendar"], ["recap"], ["stickers"], ["shop"], ["legend"], ["settings"],
      ["changelog"], ["report-log"], ["howto"], ["focus"], ["mascot"], ["seasons"], ["layout"], ["visit"], ["hardcore"], ["mine"]]
      .map(([key]) => [key + "-toggle-button", key + "-panel"]).concat([["tutorial-restart-button"]]),
  };
  const TITLES = { study: "Study", games: "Practice games", me: "Me" };
  let bar = null, sheet = null, tab = "farm";

  api.phone = { extraStudy: [], extraMe: [], sheetBuilders: {} };

  const byId = (id) => document.getElementById(id);
  const label = (button) => button.textContent.trim().replace(/^Hide /, "").replace(/^Close /, "");

  // Close whatever is open over or around the farm.
  function closeAll() {
    ["practice-close-button", "review-close-button"].forEach((id) => {
      const panel = byId(id.replace("-close-button", "-panel"));
      if (panel && !panel.hidden) byId(id).click();
    });
    Object.values(SHEETS).flat().forEach(([id, panelId]) => {
      const panel = panelId && byId(panelId);
      if (!panel || panelId === "review-section" || panel.hidden) return;
      const close = panel.querySelector("[id$='-close-button']");
      if (close) close.click(); else if (byId(id)) byId(id).click();
    });
  }

  function mark() {
    [...bar.children].forEach((b) => {
      if (b.dataset.tab === tab) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current");
    });
  }
  function hideSheet() { sheet.hidden = true; }

  function press(id, panelId) {
    hideSheet();
    closeAll();
    const button = byId(id);
    const panel = panelId && byId(panelId);
    if (id === "review-toggle-button") {
      if (byId("review-controls").hidden) button.click();
    } else if (!panel || panel.hidden) {
      button.click();
    }
    if (panel) setTimeout(() => panel.scrollIntoView({ block: "start" }), 50);
  }

  function open(name) {
    sheet.textContent = "";
    sheet.setAttribute("aria-label", TITLES[name]);
    sheet.appendChild(api.el("h2", "", TITLES[name]));
    const grid = api.el("div", "champ-sheet-grid champ-sheet-grid--" + name);
    sheet.appendChild(grid);
    if (api.phone.sheetBuilders[name]) {
      api.phone.sheetBuilders[name](grid, press);
    } else {
      (name === "study" ? api.phone.extraStudy : api.phone.extraMe).forEach((extra) => {
        grid.appendChild(api.button(extra.label, () => { hideSheet(); closeAll(); extra.run(); }, "primary champ-sheet-item"));
      });
      SHEETS[name].forEach(([id, panelId]) => {
        const original = byId(id);
        if (!original) return;
        const item = api.button(label(original), () => press(id, panelId), "secondary champ-sheet-item");
        item.dataset.for = id;
        item.disabled = original.disabled;
        grid.appendChild(item);
      });
    }
    sheet.hidden = false;
    sheet.scrollTop = 0;
    const first = sheet.querySelector("button:not([disabled])");
    if (first) first.focus({ preventScroll: true });
  }

  function choose(name) {
    tab = name;
    mark();
    if (name === "farm") {
      hideSheet();
      closeAll();
      byId("farm").scrollIntoView({ block: "start" });
      return;
    }
    if (!sheet.hidden && sheet.dataset.tab === name) { hideSheet(); tab = "farm"; mark(); return; }
    sheet.dataset.tab = name;
    open(name);
  }
  api.phone.choose = choose;
  api.phone.hideSheet = () => { if (sheet) hideSheet(); };

  // The ad bar stays where it is; the tab bar sits just above it.
  function measure() {
    const ad = document.querySelector(".ad-bar");
    document.documentElement.style.setProperty("--champ-ad", (ad ? ad.offsetHeight : 0) + "px");
  }

  api.ready(() => {
    sheet = api.el("div", "champ-sheet champ-overlay");
    sheet.id = "champ-sheet";
    sheet.hidden = true;
    sheet.setAttribute("role", "dialog");
    bar = api.el("nav", "champ-tabs");
    bar.id = "champ-tabs";
    bar.setAttribute("aria-label", "Main sections");
    TABS.forEach(([name, icon, text]) => {
      const button = api.button("", () => choose(name), "champ-tab");
      button.dataset.tab = name;
      const picture = api.el("span", "champ-tab-icon", icon);
      picture.setAttribute("aria-hidden", "true");
      button.appendChild(picture);
      button.appendChild(api.el("span", "", text));
      bar.appendChild(button);
    });
    document.body.appendChild(sheet);
    document.body.appendChild(bar);
    mark();
    measure();
    window.addEventListener("resize", measure);
    sheet.addEventListener("keydown", (e) => { if (e.key === "Escape") { e.stopPropagation(); choose("farm"); } });
    window.ChampPhone.watch((on) => { if (!on) hideSheet(); measure(); });
  });
})();
