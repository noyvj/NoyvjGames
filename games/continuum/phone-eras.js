/* Continuum, phone layout -- R4-COMO-7: Look Back as a row of era cards to swipe through; tap one to open that era
 * exactly as it was left. The arrow buttons do the same job as a swipe. Opening goes through the same Revisit
 * button the Desktop list uses, and lands on the City tab to show it.
 */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT === "pc" || !window.ContinuumUI || !window.ContinuumPhone) return;
  const UI = window.ContinuumUI;
  const Phone = window.ContinuumPhone;
  let holder = null, rail = null;

  function open(era) {
    const button = document.getElementById("revisit-" + era + "-button");
    if (!button) return;
    button.click();
    Phone.select("city");
  }

  function scrollBy(step) {
    const card = rail.querySelector(".cx-era");
    if (card) rail.scrollBy({ left: step * (card.offsetWidth + 8), behavior: "smooth" });
  }

  function build() {
    const panel = document.getElementById("revisit");
    const list = document.getElementById("revisit-era-list");
    if (!panel || !list) return;
    holder = UI.el("div", "cx-eras");
    holder.id = "cx-eras";
    rail = UI.el("div", "cx-era-rail");
    rail.setAttribute("role", "group");
    rail.setAttribute("aria-label", "Eras, swipe or use the arrows");
    const arrows = UI.el("div", "cx-era-arrows");
    const prev = UI.button("\u2039 Earlier", () => scrollBy(-1));
    const next = UI.button("Later \u203a", () => scrollBy(1));
    arrows.append(prev, next);
    holder.append(rail, arrows);
    panel.insertBefore(holder, list);
  }

  function draw() {
    if (!holder) return;
    holder.hidden = !Phone.active();
    if (holder.hidden) return;
    const cards = UI.json("era_cards") || [];
    const key = JSON.stringify(cards);
    if (rail.dataset.key === key) return;
    rail.dataset.key = key;
    rail.textContent = "";
    cards.forEach((card) => {
      const openable = card.status === "open";
      const node = openable ? UI.button("", () => open(card.era), "cx-era cx-era--open") : UI.el("div", "cx-era cx-era--" + card.status);
      node.dataset.era = card.era;
      node.appendChild(UI.el("strong", null, card.label + " era"));
      const line = card.season === null || card.season === undefined ? "Not reached yet"
        : "Season " + card.season + " \u00b7 " + Math.round(card.population) + " people";
      node.appendChild(UI.el("span", null, line));
      const what = { open: "Tap to open", now: "You are here", looking: "You are looking at it", later: "" }[card.status];
      node.appendChild(UI.el("em", null, what));
      rail.appendChild(node);
    });
    const at = rail.querySelector(".cx-era--now, .cx-era--looking");
    if (at) rail.scrollLeft = at.offsetLeft - rail.offsetLeft - 8;
  }

  UI.ready(() => {
    build();
    UI.onRender(() => { if (rail) delete rail.dataset.key; draw(); });
    Phone.onChange(draw);
    draw();
  });
})();
