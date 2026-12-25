// R4-PS-6 this sitting, R4-PS-8 ask first, R4-PS-13 the goals overlay, R4-PS-20 the rescue plan.
(function () {
  "use strict";
  const ft = window.SolFt;
  const ui = window.SolUI;
  const el = ft.el;
  const small = (label, onclick, about) => {
    const node = el("button", { type: "button", class: "secondary ft-why", text: label, onclick: onclick });
    if (about) node.setAttribute("aria-label", about);
    return node;
  };
  const goalLine = (g) => el("li", { text: (g.done ? "✓ " : "") + g.text + " (" + g.have + " of " + g.need + ")" });

  // PS-13: one key (G) or the Goals button opens the list over the game; either closes it again.
  function goalsOverlay() {
    let box = document.getElementById("ft-goals");
    if (box && !box.hidden) { box.hidden = true; return; }
    if (!box) {
      box = el("div", { id: "ft-goals", class: "sol-modal", role: "dialog", "aria-label": "Current goals", hidden: "" });
      document.body.appendChild(box);
    }
    const data = ft.read("goals");
    const parts = [el("h2", { text: "Goals" }), el("ul", {}, data.next.map(goalLine))];
    if (data.sitting.length) parts.push(el("h3", { text: "This sitting" }), el("ul", {}, data.sitting.map(goalLine)));
    if (data.charter.length) parts.push(el("h3", { text: "Charter" }), el("ul", {}, data.charter.map((t) => el("li", { text: t }))));
    parts.push(small("Close", () => { box.hidden = true; }));
    box.replaceChildren(el("div", { class: "ft-window" }, parts));
    box.hidden = false;
    box.querySelector("button").focus();
  }

  // PS-8: a suggestion only after you say yes to one.
  function ask(box) {
    const no = () => box.replaceChildren(small("Ask", () => ask(box), "Ask the Governor"));
    box.replaceChildren(el("p", { class: "ft-text", text: "Governor: would you like a suggestion?" }),
      small("Yes", () => {
        box.replaceChildren(el("p", { class: "ft-text", text: ft.read("suggest").text }), small("Dismiss", no));
        box.querySelector("button").focus();
      }), small("No", no));
    box.querySelector("button").focus();
  }

  ft.register({
    id: "sitting", title: "Sitting", group: "Goals", about: "Three small goals for this visit",
    render(body, data, act) {
      body.append(ft.para("Pick a size. Any order, no penalty for ignoring them."),
        el("div", { class: "ft-row" }, [
          ft.button("Quick", () => act("start", "quick"), { key: "quick", pressed: data.size === "quick", title: "About 15 minutes" }),
          ft.button("Long", () => act("start", "long"), { key: "long", pressed: data.size === "long", title: "A longer session" }),
        ]),
        el("ul", { class: "ft-log" }, data.goals.map(goalLine)));
      if (data.won) body.append(ft.para("All three done. A good sitting. ★"));
    },
  });

  ui.ready.then(() => {
    const game = document.getElementById("game");
    const earth = document.getElementById("earth-view");

    const governor = document.getElementById("governor");
    const asking = el("div", { class: "ft-ask" });
    governor.appendChild(asking);
    asking.append(small("Ask", () => ask(asking), "Ask the Governor"));

    ft.toolbarButton("goals-toggle-button", "Goals", goalsOverlay);
    document.addEventListener("keydown", (e) => {
      const box = document.getElementById("ft-goals");
      if (e.key === "Escape" && box && !box.hidden) { e.preventDefault(); e.stopImmediatePropagation(); box.hidden = true; return; }
      if ((e.key === "g" || e.key === "G") && !e.ctrlKey && !e.metaKey && !e.altKey && !ui.typing(e.target) && (!ui.modalOpen() || (box && !box.hidden))) goalsOverlay();
    }, true);

    // PS-6: one quiet offer per visit.
    const offer = el("div", { id: "ft-sitting", class: "section", hidden: "" });
    const plan = el("div", { id: "ft-plan", class: "section", role: "region", "aria-label": "Rescue plan", hidden: "" });
    game.insertBefore(plan, earth);
    game.insertBefore(offer, earth);
    let answered = false;
    let won = false;
    const pick = (size) => {
      answered = true;
      if (size) ui.call("ft_action", "sitting", "start", size);
      offer.hidden = true;
      if (size) ui.toast("Three goals set. Press Goals to see them.");
    };
    offer.append(el("p", { class: "ft-text", text: "This sitting: how long have you got?" }),
      small("Quick", () => pick("quick"), "Quick sitting, about 15 minutes"), small("Long", () => pick("long"), "Long sitting"), small("Skip", () => pick("")));
    ui.addSetting("sol-sitting", "Offer three goals at the start of a sitting", true, (on) => { offer.hidden = !on || answered; });
    const choice = window.NoyvjOpeningScreen ? window.NoyvjOpeningScreen.choice : Promise.resolve("continue");
    choice.then((picked) => { offer.hidden = picked === "new" || answered || !ui.get("sol-sitting", true); });

    let shown = "";
    ft.every(() => {
      const sitting = ft.read("sitting");
      if (sitting.won && !won) ui.toast("All three goals for this sitting are done. ★");
      won = sitting.won;
      const data = ft.read("greenshoot").plan;
      const json = JSON.stringify(data);
      if (json === shown) return;
      shown = json;
      plan.hidden = !data;
      if (!data) return;
      plan.replaceChildren(el("p", { class: "ft-text" }, [el("strong", { text: data.name + " for " + data.worldName })]),
        el("ol", { class: "ft-log" }, data.steps.map((s) => el("li", { text: (s.done ? "✓ " : "") + s.text }))),
        small("Go", () => ft.goTo(data.world, "#" + ft.prefix(data.world) + "click-button"), "Go to " + data.worldName));
    });
  });
})();
