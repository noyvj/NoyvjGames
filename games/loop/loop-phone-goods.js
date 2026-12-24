// Phone layout only: a card for each goods category on the Chain tab. Swipe a card left to relabel the chain with it
// (it asks first, so a stray swipe changes nothing), or press its Relabel button.
(function () {
  "use strict";
  const bus = window.LoopBus;
  const tools = window.LoopPhone;
  const before = document.getElementById("relabel-goods-panel");
  if (!bus || !tools || !before) return;
  const el = bus.el;
  const GOODS = { electronics: "📱 Electronics", clothing: "👕 Clothing", furniture: "🪑 Furniture" };
  const box = el("div", { id: "loop-goods-cards", class: "section loop-goods-cards", role: "group", "aria-label": "Goods cards", "data-loop-tab": "chain" });
  before.before(box);
  let asking = null;

  const word = (state) => (state.started ? "Relabel" : "Pick");

  function relabel(category) {
    const state = tools.state();
    // Before the first cycle the picker is the real choice; after it, only the words change.
    const id = state && !state.started ? "goods-category-" + category + "-button" : "relabel-" + category + "-button";
    asking = null;
    document.getElementById(id).click();
    draw(tools.state());
  }

  function ask(category) {
    asking = category;
    draw(tools.state());
    const yes = box.querySelector(".loop-goods-yes");
    if (yes) yes.focus({ preventScroll: true });
  }

  function card(category, state) {
    const current = state.goods === category;
    const body = [el("span", { class: "loop-goods-name", text: GOODS[category] + (current ? " ✓ in use" : "") })];
    if (!current && asking === category) {
      body.push(el("span", { class: "loop-goods-ask", role: "status", text: word(state) + " as " + category + "?" }),
        el("button", { type: "button", class: "primary loop-goods-yes", text: "Yes", onclick: () => relabel(category) }),
        el("button", { type: "button", class: "secondary", text: "No", onclick: () => { asking = null; draw(state); } }));
    } else if (!current) {
      body.push(el("button", { type: "button", class: "secondary loop-goods-relabel", text: word(state),
        "aria-label": word(state) + " as " + category, onclick: () => relabel(category) }));
    }
    const node = el("div", { class: "loop-goods-card" + (current ? " loop-goods-card--current" : ""), "data-goods": category, "data-loop-gesture": "" }, ...body);
    bus.swipe(node, (direction) => {
      if (direction < 0 && !current) ask(category);
      else if (direction > 0 && asking) { asking = null; draw(state); }
    });
    return node;
  }

  function draw(state) {
    if (!state) return;
    box.textContent = "";
    box.append(el("h2", { text: "Goods" }),
      el("p", { class: "loop-goods-hint", text: "Swipe a card left, or use its button. Only the words change once the chain is running." }),
      ...Object.keys(GOODS).map((category) => card(category, state)));
  }

  tools.drawn.push(draw);
})();
