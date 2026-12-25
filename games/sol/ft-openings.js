// R4-SO-11 (Mars and Venus starts) and R4-PS-9 (Quick start): extra choices on the New Game screen, their layout,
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
      ["mars", "Mars", "New game that begins on Mars"], ["venus", "Venus", "New game that begins on Venus"], ["express", "Quick", "New game with a coach and a faster first research level"],
    ].map(([kind, label, about]) => el("button", {
      type: "button", title: about, "aria-label": about, "data-opening": kind, text: label, onclick: () => { flag(kind); start.click(); },
    })));
    start.after(row);
  }

  const watcher = new MutationObserver(() => {
    const screen = document.getElementById("opening-screen");
    if (screen) addButtons(screen);
  });
  watcher.observe(document.body, { childList: true });
  if (document.getElementById("opening-screen")) addButtons(document.getElementById("opening-screen"));

  // Research, Governor and Travel live on the home world: Mars or Venus in those starts.
  const STARTS = ["Mars", "Venus"];
  let home = null;
  function layout(data) {
    STARTS.forEach((world) => {
      document.getElementById(world.toLowerCase() + "-return-to-earth-button").hidden = data.home === world && !data.earth;
    });
    if (data.home === home) return;
    home = data.home;
    const earthView = document.getElementById("earth-view");
    const target = document.getElementById(home.toLowerCase() + "-view");
    ["research", "governor", "travel"].forEach((id) => {
      const section = document.getElementById(id) || document.querySelector("#pc-" + id + "-panel #" + id);
      if (section && section.closest('[id$="-view"]')) target.appendChild(section);
    });
    let back = document.getElementById("ft-home-button");
    if (home !== "Earth" && !back) {
      back = el("button", { id: "ft-home-button", type: "button", class: "secondary", text: "Home", onclick: () => ui.call("ui_travel", home) });
      earthView.appendChild(back);
    }
    if (back) back.hidden = home === "Earth";
  }

  ui.ready.then(() => {
    const coach = el("p", { id: "ft-coach", class: "section", role: "status", hidden: "" });
    document.getElementById("earth-view").before(coach);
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
