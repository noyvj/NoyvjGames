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

  window.GridPcPlants = { TYPES, plant, row, hideCard };
})();
