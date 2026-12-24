// Phone layout (700px and narrower): the current world is a full-height card at the top, swipe sideways to the
// next unlocked world (arrow buttons do the same), with big Mine and Buy buttons at the bottom. Swiping only
// changes which world you look at. Turn it off in Settings to get the long page back.
(function () {
  "use strict";
  const ui = window.SolUI;
  const { el, byId } = ui;
  const narrow = window.matchMedia("(max-width: 700px)");
  const root = document.documentElement;
  const SKIP = 'input, textarea, select, #research, #research-node-list, .section[id$="-panel"], #save-widget, .sol-modal, .sol-sheet';
  const on = () => root.dataset.carousel === "on";

  const prev = el("button", { type: "button", id: "sol-prev-world", "aria-label": "Previous world", text: "‹" });
  const next = el("button", { type: "button", id: "sol-next-world", "aria-label": "Next world", text: "›" });
  const name = el("strong", { id: "sol-world-name", role: "status" });
  const dots = el("span", { id: "sol-world-dots", "aria-hidden": "true" });
  const menu = el("button", { type: "button", id: "sol-menu-toggle", "aria-expanded": "false", text: "☰ Menu" });
  const pager = el("nav", { id: "sol-pager", "aria-label": "Worlds" }, [prev, el("span", { class: "sol-pager-middle" }, [name, dots]), next, menu]);
  const mine = el("button", { type: "button", id: "sol-bar-click-button" });
  const gen = el("button", { type: "button", id: "sol-bar-buy-generator-button" });
  const rec = el("button", { type: "button", id: "sol-bar-buy-recycler-button" });
  const bar = el("div", { id: "sol-buy-bar", role: "group", "aria-label": "Mine and buy" }, [mine, gen, rec]);

  const currentWorld = (worlds) => worlds.find((w) => w.current) || worlds[0];
  const realId = (key, suffix) => (key === "Earth" ? "" : key.toLowerCase() + "-") + suffix;

  function refresh() {
    if (!on()) return;
    const worlds = ui.data().worlds;
    const world = currentWorld(worlds);
    const open = worlds.filter((w) => w.unlocked);
    name.textContent = world.name;
    dots.textContent = open.map((w) => (w.current ? "●" : "○")).join("");
    prev.disabled = next.disabled = open.length < 2;
    const real = byId(realId(world.key, "click-button"));
    mine.textContent = real ? real.textContent : "Mine";
    const label = (button, title, cost) => {
      button.textContent = "";
      button.append(el("span", { text: "Buy " + title }), el("small", { text: cost + " " + world.resource }));
      button.classList.toggle("sol-cannot", world.count < cost);
    };
    label(gen, world.generatorName, world.generatorCost);
    label(rec, "Recycler", world.recyclerCost);
  }

  const press = (suffix) => () => {
    const world = currentWorld(ui.data().worlds);
    const real = byId(realId(world.key, suffix));
    if (real) real.click();
    refresh();
  };
  mine.addEventListener("click", press("click-button"));
  gen.addEventListener("click", press("buy-generator-button"));
  rec.addEventListener("click", press("buy-recycler-button"));

  function move(by) {
    const open = ui.data().worlds.filter((w) => w.unlocked);
    if (open.length < 2) { ui.toast("Research opens more worlds"); return; }
    const at = open.findIndex((w) => w.current);
    const target = open[(at + by + open.length) % open.length];
    ui.call("ui_travel", target.key);
    refresh();
    window.scrollTo(0, 0);
    const view = byId(target.key.toLowerCase() + "-view");
    view.classList.remove("sol-slide-next", "sol-slide-prev");
    void view.offsetWidth; // restart the slide
    view.classList.add(by > 0 ? "sol-slide-next" : "sol-slide-prev");
  }
  prev.addEventListener("click", () => move(-1));
  next.addEventListener("click", () => move(1));
  menu.addEventListener("click", () => {
    const open = root.classList.toggle("sol-menu-open");
    menu.setAttribute("aria-expanded", String(open));
    window.scrollTo(0, 0);
  });
  // Choosing something from the raised menu puts it back below the card.
  document.addEventListener("click", (e) => {
    if (!e.target.closest(".game-toolbar button")) return;
    root.classList.remove("sol-menu-open");
    menu.setAttribute("aria-expanded", "false");
  });

  let start = null;
  document.addEventListener("touchstart", (e) => {
    start = null;
    if (!on() || e.touches.length !== 1 || ui.modalOpen()) return;
    const { clientX: x, clientY: y } = e.touches[0];
    // Leave the screen edges to the system's back gesture.
    if (x < 24 || x > window.innerWidth - 24 || !e.target.closest('#game > [id$="-view"], #sol-pager') || e.target.closest(SKIP)) return;
    start = { x, y };
  }, { passive: true });
  document.addEventListener("touchend", (e) => {
    if (!start) return;
    const dx = e.changedTouches[0].clientX - start.x;
    const dy = e.changedTouches[0].clientY - start.y;
    start = null;
    if (Math.abs(dx) > 70 && Math.abs(dx) > 2 * Math.abs(dy)) move(dx < 0 ? 1 : -1);
  }, { passive: true });
  document.addEventListener("touchcancel", () => { start = null; });

  function apply() {
    const want = narrow.matches && ui.get("sol-carousel", true);
    root.dataset.carousel = want ? "on" : "off";
    pager.hidden = bar.hidden = !want;
    if (!want) root.classList.remove("sol-menu-open");
    refresh();
  }

  ui.ready.then(() => {
    const game = byId("game");
    game.append(pager);
    document.body.append(bar);
    ui.addSetting("sol-carousel", "World carousel (phone): swipe sideways between worlds, big buttons at the bottom", true, apply);
    narrow.addEventListener("change", apply);
    apply();
    setInterval(refresh, 500);
  });
})();
