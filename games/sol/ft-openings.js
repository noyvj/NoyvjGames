// R4-SO-11 (Mars start) and R4-PS-9 (Quick start): extra choices on the New Game screen, the Mars start's layout,
// and the express opening's coach line.
(function () {
  "use strict";
  const ft = window.SolFt;
  const ui = window.SolUI;
  const el = ft.el;
  const FLAG = "sol-opening";
  const flag = (value) => {
    try {
      if (value === undefined) return sessionStorage.getItem(FLAG);
      if (value) sessionStorage.setItem(FLAG, value);
      else sessionStorage.removeItem(FLAG);
    } catch (e) { /* an opening is simply not offered without session storage */ }
    return null;
  };

  function addButtons(screen) {
    const start = screen.querySelector('[data-action="new"]');
    if (!start || screen.querySelector(".ft-opening")) return;
    start.addEventListener("click", (e) => { if (e.isTrusted) flag(""); });
    const row = el("div", { class: "opening-row ft-opening" }, [
      ["mars", "Mars", "New game that begins on Mars"], ["express", "Quick", "New game with a coach and a faster first research level"],
    ].map(([kind, label, about]) => el("button", {
      type: "button", title: about, "aria-label": about, "data-opening": kind, text: label + " start", onclick: () => { flag(kind); start.click(); },
    })));
    start.after(row);
  }

  const watcher = new MutationObserver(() => {
    const screen = document.getElementById("opening-screen");
    if (screen) addButtons(screen);
  });
  watcher.observe(document.body, { childList: true });
  if (document.getElementById("opening-screen")) addButtons(document.getElementById("opening-screen"));

  // Research, Governor and Travel live on the home world: Mars in a Mars start.
  let home = null;
  function layout(data) {
    const mars = data.opening === "mars";
    const marsReturn = document.getElementById("mars-return-to-earth-button");
    marsReturn.hidden = mars && !data.earth;
    if (mars === home) return;
    home = mars;
    const earthView = document.getElementById("earth-view");
    const target = document.getElementById(mars ? "mars-view" : "earth-view");
    ["research", "governor", "travel"].forEach((id) => {
      const section = document.getElementById(id) || document.querySelector("#pc-" + id + "-panel #" + id);
      if (section && section.closest('[id$="-view"]')) target.appendChild(section);
    });
    let back = document.getElementById("ft-home-button");
    if (mars && !back) {
      back = el("button", { id: "ft-home-button", type: "button", class: "secondary", text: "Home (Mars)", onclick: () => ui.call("ui_travel", "Mars") });
      earthView.appendChild(back);
    }
    if (back) back.hidden = !mars;
  }

  ui.ready.then(() => {
    const coach = el("p", { id: "ft-coach", class: "section", role: "status", hidden: "" });
    const game = document.getElementById("game");
    game.insertBefore(coach, document.getElementById("earth-view"));
    let dismissed = false;
    coach.addEventListener("click", (e) => { if (e.target.tagName === "BUTTON") { dismissed = true; coach.hidden = true; } });
    const update = () => {
      const data = ft.read("openings");
      layout(data);
      coach.hidden = dismissed || !data.coach;
      if (!coach.hidden && coach.dataset.text !== data.coach) {
        coach.dataset.text = data.coach;
        coach.replaceChildren(data.coach + " ", el("button", { type: "button", class: "secondary ft-why", text: "Hide" }));
      }
    };
    ft.every(update);
    const choice = window.NoyvjOpeningScreen ? window.NoyvjOpeningScreen.choice : Promise.resolve("continue");
    choice.then((picked) => {
      const kind = flag();
      flag("");
      if (picked === "new" && kind) ui.call("ft_action", "openings", "start", kind);
      update();
    });
    update();
  });
})();
