// Phone layout only. R4-GRMO-1: the plant list as large cards, each showing how its price moves. Swiping a card to the
// right builds one, only when the player has turned that on (a swipe that spends is never on by default); the Build
// button does the same with a tap.
(function () {
  "use strict";
  const View = window.GridView;
  const board = document.getElementById("plants");
  if (!View || View.isPc || !board) return;
  const phone = window.matchMedia("(max-width: 640px)");
  const SWIPE_KEY = "grid-swipe-build";
  const DISTANCE = 90;
  const EDGE = 24; // a swipe starting at the screen edge is the browser's "back", not ours
  let swipeOn = false;
  try { swipeOn = localStorage.getItem(SWIPE_KEY) === "1"; } catch (error) { swipeOn = false; }

  // The switch, above the cards.
  const bar = View.el("div", "m-swipe-bar m-only");
  const toggle = View.el("button", "secondary");
  toggle.type = "button";
  toggle.id = "m-swipe-toggle";
  bar.appendChild(toggle);
  const first = board.querySelector(".plant-row");
  board.insertBefore(bar, first);

  function setSwipe(on) {
    swipeOn = on;
    toggle.textContent = on ? "Swipe right to build: on" : "Swipe right to build: off";
    toggle.setAttribute("aria-pressed", String(on));
    board.classList.toggle("m-swipe-on", on);
    try { localStorage.setItem(SWIPE_KEY, on ? "1" : "0"); } catch (error) { /* this visit only */ }
  }
  toggle.addEventListener("click", () => setSwipe(!swipeOn));
  setSwipe(swipeOn);

  const cards = new Map();
  for (const card of board.querySelectorAll(".plant-row")) {
    const type = card.dataset.plant;
    const price = View.el("p", "m-price m-only");
    price.id = `m-price-${type}`;
    card.querySelector(".plant-row-top").after(price);
    cards.set(type, { card, price });

    let start = null;
    const settle = () => {
      start = null;
      card.style.transform = "";
      card.classList.remove("m-swiping", "m-swipe-ready");
    };
    card.addEventListener("pointerdown", (event) => {
      if (!swipeOn || !phone.matches || event.pointerType === "mouse" || !event.isPrimary) return;
      if (event.clientX < EDGE || event.target.closest("button, select, summary, input, a")) return;
      start = { x: event.clientX, y: event.clientY, id: event.pointerId, moved: false };
    });
    card.addEventListener("pointermove", (event) => {
      if (!start || event.pointerId !== start.id) return;
      const dx = event.clientX - start.x;
      const dy = event.clientY - start.y;
      if (!start.moved) {
        if (Math.abs(dy) > 12 && Math.abs(dy) > Math.abs(dx)) { settle(); return; } // a scroll
        if (dx < 12 || dx < Math.abs(dy) * 2) return;
        start.moved = true;
        try { card.setPointerCapture(start.id); } catch (error) { /* synthetic events have no active pointer */ }
        card.classList.add("m-swiping");
      }
      card.style.transform = `translateX(${Math.max(0, Math.min(dx, DISTANCE + 30))}px)`;
      card.classList.toggle("m-swipe-ready", dx >= DISTANCE);
    });
    card.addEventListener("pointerup", (event) => {
      if (!start || event.pointerId !== start.id) return;
      const build = start.moved && event.clientX - start.x >= DISTANCE;
      settle();
      if (build) View.press(`${type}-build-button`);
    });
    card.addEventListener("pointercancel", settle);
  }

  View.on((data) => {
    for (const plant of data.plants) {
      const entry = cards.get(plant.type);
      if (!entry) continue;
      const since = Math.round(plant.cost - plant.base_cost);
      const after = Math.round(plant.next_cost - plant.cost);
      const signed = (value) => (value < 0 ? `▼${-value}` : value > 0 ? `▲${value}` : "no change");
      entry.price.textContent = `Price ${View.number(plant.cost)}: ${since ? `${signed(since)} from the start` : "same as at the start"}; after this build ${after ? `${View.number(plant.next_cost)} (${signed(after)})` : "it stays the same"}.`;
    }
  });
})();

// R4-GRMO-5: how big the plant cards are, chosen in Settings (phone layout). A browser preference, never part of a save.
(function () {
  "use strict";
  const View = window.GridView;
  const panel = document.getElementById("settings-panel");
  if (!View || View.isPc || !panel) return;
  const KEY = "grid-card-density";
  const CHOICES = [["compact", "Compact"], ["normal", "Normal"], ["roomy", "Roomy"]];

  const row = View.el("div", "settings-row m-density-row m-only");
  const label = View.el("label", "settings-label", "Plant card size");
  label.htmlFor = "pref-card-density";
  const select = View.el("select");
  select.id = "pref-card-density";
  for (const [value, text] of CHOICES) {
    const option = View.el("option", null, text);
    option.value = value;
    select.appendChild(option);
  }
  row.append(label, select);
  const reset = document.getElementById("settings-reset-button");
  panel.insertBefore(row, reset ? reset.closest(".settings-row") : null);

  function apply(value) {
    const chosen = CHOICES.some(([key]) => key === value) ? value : "normal";
    select.value = chosen;
    document.documentElement.dataset.cardDensity = chosen;
    try { localStorage.setItem(KEY, chosen); } catch (error) { /* this visit only */ }
  }

  let stored = null;
  try { stored = localStorage.getItem(KEY); } catch (error) { stored = null; }
  apply(stored);
  select.addEventListener("change", () => apply(select.value));
  if (reset) reset.addEventListener("click", () => apply("normal"));
})();
