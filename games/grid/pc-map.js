// Desktop page only. R4-GRPC-1: a parts bin and a grid map. Drag a part onto the map to build it, drag a plant off the
// map to retire it; the price shows as you hover. Clicks and keys do the same: pick a part, then the map (Enter); press
// Delete on a plant, or use its Retire button.
(function () {
  "use strict";
  const View = window.GridView;
  const board = document.getElementById("plants");
  if (!View || !View.isPc || !board) return;
  const STORE = "grid-pc-build-view";
  const TILE_LIMIT = 24;
  const money = (value) => View.number(value);
  const plant = (type) => View.data && View.data.plants.find((item) => item.type === type);

  const switcher = View.el("button", "secondary pc-view-switch");
  switcher.type = "button";
  switcher.id = "pc-view-switch";

  const root = View.el("section", "section pc-buildmap");
  root.id = "pc-buildmap";
  root.setAttribute("aria-label", "Parts bin and grid map");
  const bin = View.el("div", "pc-bin");
  bin.setAttribute("role", "group");
  bin.setAttribute("aria-label", "Parts bin");
  const map = View.el("div", "pc-map");
  map.id = "pc-map";
  map.tabIndex = 0;
  map.setAttribute("role", "group");
  map.setAttribute("aria-label", "Grid map. Press Enter to build the picked part here.");
  const status = View.el("p", "comparison-message pc-map-status");
  status.id = "pc-map-status";
  status.setAttribute("role", "status");
  const retire = View.el("button", "secondary", "Retire the picked plant");
  retire.type = "button";
  retire.id = "pc-map-retire";
  root.append(bin, map, status, retire);
  board.before(switcher, root);

  let armed = null; // the bin part picked by click or key
  let chosen = null; // the map plant picked by click or key
  let dragged = null; // {from: "bin" | "map", type}
  const HELP = "Drag a part onto the map to build it. Drag a plant off the map to retire it.";

  function say(text) { status.textContent = text; }
  const buildText = (item) => `${item.label}: build for ${money(item.cost)} (+${item.output} ${item.storage ? "storage" : "supply"}).` + (item.blocked ? ` ${item.blocked}` : item.affordable ? "" : " Not enough funds yet.");
  const retireText = (item) => `${item.label}: retiring one refunds ${money(item.refund)} and removes ${item.output} ${item.storage ? "storage" : "supply"}.`;

  function build(type) {
    const item = plant(type);
    if (View.press(`${type}-build-button`)) say(`Built a ${item.label} plant for ${money(item.cost)}.`);
    else say(buildText(item));
  }

  function retireOne(type) {
    if (!View.press(`${type}-retire-button`)) say("That plant cannot be retired.");
  }

  function arm(type) {
    armed = type;
    chosen = null;
    refresh();
    say(type ? `${buildText(plant(type))} Now click the map, or press Enter on it.` : HELP);
  }

  // One bin tile per plant type, made once so focus survives redraws.
  const binTiles = new Map();
  function binTile(item) {
    const tile = View.el("button", "secondary pc-part");
    tile.type = "button";
    tile.draggable = true;
    tile.dataset.type = item.type;
    tile.append(View.el("span", "pc-part-icon", item.icon), View.el("span", "pc-part-name", item.label), View.el("span", "pc-part-cost"));
    tile.addEventListener("click", () => {
      arm(armed === item.type ? null : item.type);
      if (armed) map.focus({ preventScroll: true });
    });
    const hover = () => say(buildText(plant(item.type)));
    tile.addEventListener("mouseenter", hover);
    tile.addEventListener("focus", hover);
    tile.addEventListener("dragstart", (event) => {
      dragged = { from: "bin", type: item.type };
      event.dataTransfer.setData("text/plain", item.type);
      say(buildText(plant(item.type)));
    });
    tile.addEventListener("dragend", () => { dragged = null; map.classList.remove("pc-map--over"); });
    bin.appendChild(tile);
    return tile;
  }

  function mapTile(item, extra) {
    const tile = View.el("button", "secondary pc-tile", extra ? `${item.icon} +${extra} more ${item.label}` : `${item.icon} ${item.label}`);
    tile.type = "button";
    tile.draggable = true;
    tile.dataset.type = item.type;
    if (item.type === chosen) tile.classList.add("pc-tile--chosen");
    const hover = () => say(retireText(plant(item.type)));
    tile.addEventListener("mouseenter", hover);
    tile.addEventListener("focus", hover);
    tile.addEventListener("click", (event) => {
      event.stopPropagation();
      if (armed) { build(armed); return; }
      chosen = item.type;
      refresh();
      say(`${retireText(plant(item.type))} Press Delete, or the Retire button.`);
      const again = map.querySelector(`.pc-tile[data-type="${item.type}"]`);
      if (again) again.focus({ preventScroll: true });
    });
    tile.addEventListener("keydown", (event) => {
      if (event.key !== "Delete" && event.key !== "Backspace") return;
      event.preventDefault();
      event.stopPropagation();
      if (!event.repeat) retireOne(item.type);
    });
    tile.addEventListener("dragstart", (event) => {
      dragged = { from: "map", type: item.type };
      event.dataTransfer.setData("text/plain", item.type);
      say(`${retireText(plant(item.type))} Drop it off the map to retire it.`);
    });
    // Dropped anywhere outside the map: retire one. Escape ends a drag with no drop, so it retires nothing.
    tile.addEventListener("dragend", () => { dragged = null; });
    return tile;
  }

  function refresh() {
    const data = View.data;
    if (!data) return;
    for (const item of data.plants) {
      let tile = binTiles.get(item.type);
      if (!tile) binTiles.set(item.type, (tile = binTile(item)));
      tile.querySelector(".pc-part-cost").textContent = money(item.cost);
      tile.classList.toggle("pc-part--armed", armed === item.type);
      tile.classList.toggle("pc-part--poor", !item.affordable || !!item.blocked);
      tile.setAttribute("aria-pressed", String(armed === item.type));
      tile.setAttribute("aria-label", buildText(item));
      tile.title = buildText(item);
    }
    const tiles = [];
    for (const item of data.plants) {
      for (let i = 0; i < Math.min(item.count, TILE_LIMIT); i++) tiles.push(mapTile(item));
      if (item.count > TILE_LIMIT) tiles.push(mapTile(item, item.count - TILE_LIMIT));
    }
    map.replaceChildren(...(tiles.length ? tiles : [View.el("p", "pc-map-empty", "The map is empty. Drop a plant here.")]));
    const item = chosen && plant(chosen);
    retire.disabled = !item || !item.count;
    retire.textContent = item && item.count ? `Retire one ${item.label} (refunds ${money(item.refund)})` : "Retire the picked plant";
  }

  map.addEventListener("click", () => { if (armed) build(armed); });
  map.addEventListener("keydown", (event) => {
    if (event.target !== map || (event.key !== "Enter" && event.key !== " ") || !armed) return;
    event.preventDefault();
    event.stopPropagation();
    if (!event.repeat) build(armed);
  });
  retire.addEventListener("click", () => { if (chosen) retireOne(chosen); });

  map.addEventListener("dragover", (event) => {
    if (!dragged) return;
    event.preventDefault();
    map.classList.toggle("pc-map--over", dragged.from === "bin");
  });
  map.addEventListener("dragleave", () => map.classList.remove("pc-map--over"));
  map.addEventListener("drop", (event) => {
    event.preventDefault();
    map.classList.remove("pc-map--over");
    if (dragged && dragged.from === "bin") build(dragged.type);
    dragged = null; // a plant put back on the map stays where it was
  });
  // Anywhere else on the page accepts a plant taken off the map.
  document.addEventListener("dragover", (event) => {
    if (dragged && dragged.from === "map" && !map.contains(event.target)) event.preventDefault();
  });
  document.addEventListener("drop", (event) => {
    if (!dragged || dragged.from !== "map" || map.contains(event.target)) return;
    event.preventDefault();
    const type = dragged.type;
    dragged = null;
    retireOne(type);
  });

  let mapView = false;
  function show(on) {
    mapView = on;
    board.classList.toggle("pc-board-off", on);
    root.hidden = !on;
    switcher.textContent = on ? "📋 Show the plant rows" : "🗺️ Build by drag and drop";
    switcher.setAttribute("aria-pressed", String(on));
    try { localStorage.setItem(STORE, on ? "map" : "rows"); } catch (error) { /* this visit only */ }
  }
  switcher.addEventListener("click", () => {
    show(!mapView);
    say(HELP);
    if (mapView) root.scrollIntoView({ block: "end" }); // the bin and the map on screen together, ready to drag
  });

  let stored = null;
  try { stored = localStorage.getItem(STORE); } catch (error) { stored = null; }
  show(stored === "map");
  say(HELP);
  View.on(refresh);
})();
