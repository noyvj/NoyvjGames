// Desktop page only: tools on the plant board. R4-GRPC-2: a hover (or keyboard focus) card per plant.
(function () {
  "use strict";
  const View = window.GridView;
  const board = document.getElementById("plants");
  if (!View || !View.isPc || !board) return;
  const TYPES = ["coal", "gas", "nuclear", "solar", "wind", "hydro", "battery"];
  const plant = (type) => View.data && View.data.plants.find((item) => item.type === type);
  const row = (type) => document.getElementById(`${type}-row`);
  const money = (value) => View.number(value);

  // ---- R4-GRPC-2 hover card ------------------------------------------------------------------------------------
  const card = View.el("div", "pc-plant-card");
  card.id = "pc-plant-card";
  card.setAttribute("role", "tooltip");
  card.hidden = true;
  document.body.appendChild(card);
  let cardType = null;

  function cardLines(item) {
    const change = Math.round(item.next_cost - item.cost);
    return [
      ["Output", item.storage ? `${item.output} storage (no power of its own)` : `${item.output} per round each`],
      ["Standing", `${item.count} unit${item.count === 1 ? "" : "s"}, ${money(item.count * item.output)} total`],
      ["Build now", money(item.cost)],
      ["Price after next build", change < 0 ? `${money(item.next_cost)} (${change}, learning curve)` : `${money(item.next_cost)} (no change)`],
      ["Emissions", item.emissions ? `${money(item.emissions)} per unit per round` : "none"],
      ["Maintain", money(item.maintain_cost)],
    ].concat(item.count ? [["Wear", `${item.wear}%`]] : [], item.blocked ? [["Blocked", item.blocked]] : []);
  }

  function fillCard() {
    const item = plant(cardType);
    if (!item) return;
    const list = View.el("dl");
    for (const [term, value] of cardLines(item)) list.append(View.el("dt", null, term), View.el("dd", null, value));
    card.replaceChildren(View.el("strong", null, `${item.icon} ${item.label}`), list);
  }

  function showCard(type) {
    cardType = type;
    if (!plant(type)) return;
    fillCard();
    card.hidden = false;
    const anchor = row(type).querySelector(".plant-row-top").getBoundingClientRect();
    const below = anchor.bottom + 6;
    card.style.left = `${Math.max(8, Math.min(anchor.left, window.innerWidth - card.offsetWidth - 8))}px`;
    card.style.top = `${below + card.offsetHeight > window.innerHeight - 8 ? Math.max(8, anchor.top - card.offsetHeight - 6) : below}px`;
    row(type).setAttribute("aria-describedby", card.id);
  }

  function hideCard() {
    if (cardType) row(cardType).removeAttribute("aria-describedby");
    card.hidden = true;
    cardType = null;
  }

  for (const type of TYPES) {
    const top = row(type).querySelector(".plant-row-top");
    top.tabIndex = 0;
    top.addEventListener("mouseenter", () => showCard(type));
    top.addEventListener("mouseleave", hideCard);
    row(type).addEventListener("focusin", (event) => { if (event.target.matches(":focus-visible")) showCard(type); });
    row(type).addEventListener("focusout", hideCard);
  }
  document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape" || card.hidden) return;
    hideCard();
    event.__pcMenuOpened = true; // consumed: do not also open the Menu
    event.stopPropagation();
  }, true);
  board.closest("#pc-stage, #game").addEventListener("scroll", hideCard);
  View.on(() => { if (cardType) fillCard(); });

  // ---- R4-GRPC-3 right-click menu on a plant -------------------------------------------------------------------
  const PIN_KEY = "grid-plan-pins";
  let pins = [];
  try { pins = (JSON.parse(localStorage.getItem(PIN_KEY)) || []).filter((type) => TYPES.includes(type)); } catch (error) { pins = []; }

  const menu = View.el("div", "pc-plant-menu");
  menu.id = "pc-plant-menu";
  menu.setAttribute("role", "menu");
  menu.hidden = true;
  document.body.appendChild(menu);
  let opener = null;

  function closeMenu(restore) {
    if (menu.hidden) return;
    menu.hidden = true;
    if (restore && opener && opener.focus) opener.focus({ preventScroll: true });
  }

  function upgradeEntry(type) {
    const research = document.getElementById(`rnd-${type}-button`);
    if (research) return { label: `Upgrade: ${research.textContent}`, id: research.id };
    const maintain = document.getElementById(`${type}-maintain-button`);
    return { label: `Upgrade: refurbish the fleet, ${maintain.textContent}`, id: maintain.id };
  }

  function menuEntries(type) {
    const upgrade = upgradeEntry(type);
    return [
      { label: upgrade.label, run: () => View.press(upgrade.id), off: document.getElementById(upgrade.id).disabled },
      { label: "Retire one", run: () => View.press(`${type}-retire-button`), off: document.getElementById(`${type}-retire-button`).disabled },
      { label: pins.includes(type) ? "Unpin from the plan" : "Pin to the plan", run: () => togglePin(type) },
      { label: "Show in the weather log", run: () => showInWeatherLog(type) },
    ];
  }

  function openMenu(type, x, y) {
    hideCard();
    opener = document.activeElement;
    menu.setAttribute("aria-label", `${plant(type).label} actions`);
    menu.replaceChildren(...menuEntries(type).map((entry) => {
      const button = View.el("button", "secondary", entry.label);
      button.type = "button";
      button.setAttribute("role", "menuitem");
      button.disabled = !!entry.off;
      button.addEventListener("click", () => { closeMenu(true); entry.run(); });
      return button;
    }));
    menu.hidden = false;
    menu.style.left = `${Math.max(8, Math.min(x, window.innerWidth - menu.offsetWidth - 8))}px`;
    menu.style.top = `${Math.max(8, Math.min(y, window.innerHeight - menu.offsetHeight - 8))}px`;
    const first = menu.querySelector("button:not([disabled])");
    if (first) first.focus({ preventScroll: true });
  }

  menu.addEventListener("keydown", (event) => {
    const items = [...menu.querySelectorAll("button:not([disabled])")];
    const at = items.indexOf(document.activeElement);
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      items[(at + (event.key === "ArrowDown" ? 1 : items.length - 1)) % items.length].focus();
    } else if (event.key === "Tab") {
      closeMenu(true);
    }
  });
  document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape" || menu.hidden) return;
    closeMenu(true);
    event.__pcMenuOpened = true;
    event.stopPropagation();
  }, true);
  document.addEventListener("pointerdown", (event) => { if (!menu.contains(event.target)) closeMenu(false); });

  for (const type of TYPES) {
    // Right-click, or the keyboard's Menu key / Shift+F10, which the browser reports the same way.
    row(type).addEventListener("contextmenu", (event) => {
      if (event.target.closest("select")) return;
      event.preventDefault();
      const box = row(type).getBoundingClientRect();
      const byKeyboard = !event.clientX && !event.clientY;
      openMenu(type, byKeyboard ? box.left + 40 : event.clientX, byKeyboard ? box.bottom : event.clientY);
    });
    // The click alternative: a small button on every row.
    const more = View.el("button", "secondary pc-row-more", "⋯");
    more.type = "button";
    more.id = `${type}-more-button`;
    more.title = "More actions (or right-click the plant)";
    more.setAttribute("aria-label", `More actions for this plant`);
    more.setAttribute("aria-haspopup", "menu");
    more.addEventListener("click", () => {
      const box = more.getBoundingClientRect();
      openMenu(type, box.left, box.bottom + 4);
    });
    row(type).querySelector(".plant-row-actions").insertBefore(more, row(type).querySelector(".maintenance-schedule-label"));
  }

  // Pinned plants are marked on the board and listed first in the plan table.
  function sortPlanTable() {
    const body = document.getElementById("plan-body");
    if (!body) return;
    const rows = [...body.querySelectorAll("tr")];
    const pinned = (item) => {
      const button = item.querySelector("[data-plant]");
      return !!button && pins.includes(button.getAttribute("data-plant"));
    };
    rows.forEach((item) => item.classList.toggle("pc-pinned", pinned(item)));
    const wanted = rows.filter(pinned).concat(rows.filter((item) => !pinned(item)));
    if (wanted.some((item, index) => item !== rows[index])) body.append(...wanted);
  }

  function markPins() {
    for (const type of TYPES) row(type).classList.toggle("pc-pinned", pins.includes(type));
    sortPlanTable();
  }

  function togglePin(type) {
    pins = pins.includes(type) ? pins.filter((item) => item !== type) : pins.concat(type);
    try { localStorage.setItem(PIN_KEY, JSON.stringify(pins)); } catch (error) { /* this visit only */ }
    markPins();
  }

  const planBody = document.getElementById("plan-body");
  if (planBody) new MutationObserver(sortPlanTable).observe(planBody, { childList: true });
  markPins();

  // The weather log window, with this plant's own swing in every round weather variability was on.
  const note = View.el("div", "pc-weather-plant");
  note.id = "pc-weather-plant";
  let noteType = null;

  function fillWeatherNote() {
    const item = plant(noteType);
    if (!item) return;
    const lines = [];
    if (item.storage) lines.push("Batteries do not generate. In a bad-weather round they cover part of the renewable shortfall.");
    else if (!item.renewable) lines.push(`${item.label} is dispatchable: the weather does not change its output.`);
    else {
      for (const entry of View.data.rounds.slice().reverse()) {
        const swing = entry.weather[noteType];
        if (swing !== undefined) lines.push(`Round ${entry.round}: ${item.label} output ${swing >= 0 ? "+" : "−"}${Math.abs(swing)}% against nameplate.`);
      }
      if (!lines.length) lines.push(`No weather recorded for ${item.label} yet. Turn on Weather Variability and advance a round.`);
    }
    note.replaceChildren(View.el("strong", null, `${item.icon} ${item.label} in the weather log`), ...lines.map((line) => View.el("p", null, line)));
  }

  function showInWeatherLog(type) {
    const panel = document.getElementById("weather-log-panel");
    if (panel.hidden) View.press("weather-log-toggle-button");
    noteType = type;
    panel.parentNode.insertBefore(note, panel);
    fillWeatherNote();
    new MutationObserver((changes, watcher) => {
      if (!panel.hidden) return;
      note.remove();
      noteType = null;
      watcher.disconnect();
    }).observe(panel, { attributes: true, attributeFilter: ["hidden"] });
  }
  View.on(() => { if (noteType) fillWeatherNote(); });

  // ---- R4-GRPC-5 number keys pick a plant, Enter builds it, Backspace retires one ------------------------------
  let selected = null;
  const announcer = View.el("div", "sr-only");
  announcer.id = "pc-select-announcer";
  announcer.setAttribute("aria-live", "polite");
  document.body.appendChild(announcer);

  function select(type) {
    if (selected) {
      row(selected).classList.remove("pc-selected");
      row(selected).removeAttribute("aria-current");
    }
    selected = type;
    if (!type) return;
    const item = plant(type);
    row(type).classList.add("pc-selected");
    row(type).setAttribute("aria-current", "true");
    row(type).tabIndex = -1;
    row(type).focus({ preventScroll: true });
    row(type).scrollIntoView({ block: "nearest" });
    announcer.textContent = item ? `${item.label} selected, costs ${money(item.cost)}. Enter builds, Backspace retires.` : "";
  }

  // True when a key press belongs to something else: a text box, a window, a dialog or the menu above.
  function busy(event) {
    const target = event.target;
    if (event.ctrlKey || event.metaKey || event.altKey || event.defaultPrevented) return true;
    if (target.closest && target.closest("input, textarea, select, [contenteditable], .pc-window-frame, .pc-plant-menu")) return true;
    if (!menu.hidden) return true;
    if (document.querySelector('[aria-modal="true"]:not([hidden]), #confirm-dialog-overlay:not([hidden])')) return true;
    const backdrop = document.getElementById("pc-backdrop");
    return !!backdrop && !backdrop.hidden && !document.documentElement.dataset.gridLayout;
  }

  document.addEventListener("keydown", (event) => {
    if (busy(event)) return;
    const number = Number(event.key);
    if (Number.isInteger(number) && number >= 1 && number <= TYPES.length) {
      event.preventDefault();
      select(TYPES[number - 1]);
      return;
    }
    if (!selected) return;
    if (event.key === "Enter") {
      // A focused button, link or disclosure keeps its own Enter.
      if (event.target.closest("button, a, summary")) return;
      event.preventDefault();
      if (!event.repeat) View.press(`${selected}-build-button`);
    } else if (event.key === "Backspace") {
      event.preventDefault();
      if (!event.repeat) View.press(`${selected}-retire-button`);
    } else if (event.key === "Escape") {
      select(null);
      event.__pcMenuOpened = true;
      event.stopPropagation();
    }
  }, true);
  TYPES.forEach((type, index) => {
    const badge = View.el("kbd", "pc-row-key", String(index + 1));
    badge.title = `Press ${index + 1} to pick this plant`;
    row(type).querySelector(".plant-row-top").prepend(badge);
    // Clicking a row's name area picks it too, so Enter and Backspace follow the mouse.
    row(type).querySelector(".plant-row-top").addEventListener("click", () => select(type));
  });

  window.GridPcPlants = { TYPES, plant, row, hideCard, showInWeatherLog, togglePin, select, get selected() { return selected; } };
})();
