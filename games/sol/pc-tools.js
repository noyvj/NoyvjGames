// Desktop: a hover (or focus) card on any resource number with income per second by source and a 60-second graph,
// and a right-click menu on a building (also the Menu key or Shift+F10).
(function () {
  "use strict";
  const ui = window.SolUI;
  const { el, byId } = ui;
  const samples = {}; // world key -> the last 60 amounts, one a second
  const NUMBERS = '.resource-count, .pc-readout, [id$="-summary-resource"]';
  const BUILDINGS = { generator: "gen", recycler: "rec", "trade-route": "route", "sky-city": "sky" };

  const fmt = (n) => (Math.abs(n) >= 100 ? Math.round(n).toLocaleString("en-US") : (Math.round(n * 100) / 100).toString());

  // ---- hover card ---------------------------------------------------------------------------------
  const card = el("div", { id: "sol-hover-card", role: "tooltip" });
  card.hidden = true;
  let anchor = null;

  function worldOf(node, worlds) {
    if (node.classList.contains("pc-readout")) {
      const label = node.querySelector(".pc-readout-label").textContent;
      return worlds.find((w) => w.resource === label);
    }
    const id = node.id.replace(/-summary-resource$/, "-resource-count");
    if (id === "resource-count") return worlds[0];
    const parts = id.replace(/-resource-count$/, "").split("-");
    return worlds.find((w) => w.key.toLowerCase() === parts[parts.length - 1]);
  }

  function graph(values) {
    const low = Math.min(...values);
    const span = Math.max(...values) - low || 1;
    const points = values.map((v, i) => (60 - values.length + i) * 4 + "," + (38 - ((v - low) / span) * 36).toFixed(1));
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("viewBox", "0 0 236 40");
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", "Amount over the last " + values.length + " seconds, from " + fmt(values[0]) +
      " to " + fmt(values[values.length - 1]));
    const line = document.createElementNS(ns, "polyline");
    line.setAttribute("points", points.join(" "));
    line.setAttribute("fill", "none");
    line.setAttribute("stroke", "currentColor");
    line.setAttribute("stroke-width", "1.5");
    svg.append(line);
    return svg;
  }

  function fill() {
    const world = anchor && worldOf(anchor, ui.data().worlds);
    if (!world) { hide(); return; }
    card.textContent = "";
    card.append(el("strong", { text: world.resource + " · " + world.name + ": " + Math.floor(world.count).toLocaleString("en-US") }));
    card.append(el("p", { text: "+" + fmt(world.rate) + " per second" }));
    const list = el("ul");
    world.sources.forEach(([label, value]) => list.append(el("li", { text: label + ": " + (value >= 0 ? "+" : "−") + fmt(Math.abs(value)) })));
    if (!world.sources.length) list.append(el("li", { text: "No buildings are producing here yet." }));
    card.append(list, graph(samples[world.key] || [world.count]), el("small", { text: "Last 60 seconds. Hand mining is extra." }));
  }

  function show(node) {
    anchor = node;
    card.hidden = false;
    fill();
    if (card.hidden) return;
    const rect = node.getBoundingClientRect();
    card.style.left = Math.max(8, Math.min(rect.left, window.innerWidth - card.offsetWidth - 8)) + "px";
    card.style.top = (rect.bottom + card.offsetHeight + 8 < window.innerHeight ? rect.bottom + 6 : Math.max(8, rect.top - card.offsetHeight - 6)) + "px";
  }
  function hide() {
    anchor = null;
    card.hidden = true;
  }
  const over = (e) => {
    const node = e.target.closest && e.target.closest(NUMBERS);
    if (node && node !== anchor) show(node);
  };
  const out = (e) => {
    if (anchor && !(e.relatedTarget && anchor.contains(e.relatedTarget))) {
      if (e.target.closest && e.target.closest(NUMBERS) === anchor) hide();
    }
  };
  document.addEventListener("pointerover", over);
  document.addEventListener("pointerout", out);
  document.addEventListener("focusin", over);
  document.addEventListener("focusout", out);
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !card.hidden) hide(); });

  // ---- right-click menu ---------------------------------------------------------------------------
  const menu = el("div", { id: "sol-context-menu", role: "menu" });
  menu.hidden = true;
  let opener = null;
  let chainHits = [];

  function buildingAt(target) {
    const view = target.closest('#pc-stage > [id$="-view"]');
    if (!view) return null;
    const hit = target.closest('[id$="generator-info"], [id$="buy-generator-button"], [id$="recycler-info"], ' +
      '[id$="buy-recycler-button"], [id$="automation"], [id$="ecology"], [id$="trade"], [id$="sky-city"]');
    if (!hit) return null;
    const id = hit.id;
    const type = /recycler|ecology$/.test(id) ? "recycler" : /trade$/.test(id) ? "trade-route" : /sky-city$/.test(id) ? "sky-city" : "generator";
    const world = ui.data().worlds.find((w) => view.id === w.key.toLowerCase() + "-view");
    return world ? { world, type, hit } : null;
  }

  function describe({ world, type }) {
    if (type === "generator") return { name: world.generatorName, owned: world.generators,
      text: world.generatorName + " (" + world.name + "): " + world.generators + " owned, +" + fmt(world.rate) + " " +
        world.resource + " per second, next costs " + world.generatorCost + " " + world.resource };
    if (type === "recycler") return { name: "Recycler", owned: world.recyclers,
      text: "Recycler (" + world.name + "): " + world.recyclers + " owned, +" + fmt(world.recyclers * world.recyclerRate) +
        "% ecology per second, next costs " + world.recyclerCost + " " + world.resource };
    const name = type === "sky-city" ? "Sky City" : "Trade Route";
    const owned = type === "sky-city" ? world.skyCities : world.routes;
    return { name, owned, text: name + " (" + world.name + "): " + owned + " owned" };
  }

  function close(refocus) {
    if (menu.hidden) return;
    menu.hidden = true;
    if (refocus && opener) opener.focus();
  }

  function markChains() {
    const panel = byId("chains-panel");
    panel.querySelectorAll(".chain-card").forEach((node, i) => node.classList.toggle("sol-chain-hit", chainHits.includes(i)));
  }

  function open(building, x, y) {
    const info = describe(building);
    opener = document.activeElement;
    menu.textContent = "";
    menu.setAttribute("aria-label", info.name + " on " + building.world.name);
    const item = (text, run) => menu.append(el("button", { type: "button", role: "menuitem", text, onclick: () => { close(true); run(); } }));
    item("Pin to Build Plan", () => {
      const added = ui.call("ui_plan_step", "Build " + info.name + " on " + building.world.name + " (now " + info.owned + ")");
      ui.toast(added ? "Pinned to the Build Plan" : "Already on the Build Plan, or the plan is full");
    });
    item("Show in Chain Reactions", () => {
      chainHits = JSON.parse(ui.call("ui_chains_for", BUILDINGS[building.type], building.world.key));
      ui.openPanel("chains-toggle-button", "chains-panel");
      markChains();
      ui.toast(chainHits.length ? chainHits.length + " chain(s) use this; they are outlined" : "No chain uses this building");
    });
    item("Copy its numbers", () => {
      const done = () => ui.toast("Copied");
      if (navigator.clipboard) navigator.clipboard.writeText(info.text).then(done, () => ui.toast(info.text));
      else ui.toast(info.text);
    });
    menu.hidden = false;
    menu.style.left = Math.min(x, window.innerWidth - menu.offsetWidth - 8) + "px";
    menu.style.top = Math.min(y, window.innerHeight - menu.offsetHeight - 8) + "px";
    menu.querySelector("button").focus();
  }

  document.addEventListener("contextmenu", (e) => {
    const building = buildingAt(e.target);
    if (!building) { close(false); return; }
    e.preventDefault();
    const rect = building.hit.getBoundingClientRect();
    open(building, e.clientX || rect.left, e.clientY || rect.bottom);
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "ContextMenu" || (e.key === "F10" && e.shiftKey)) {
      const building = buildingAt(e.target);
      if (!building) return;
      e.preventDefault();
      const rect = e.target.getBoundingClientRect();
      open(building, rect.left, rect.bottom);
    }
  });
  menu.addEventListener("keydown", (e) => {
    const items = [...menu.querySelectorAll("button")];
    const at = items.indexOf(document.activeElement);
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      items[(at + (e.key === "ArrowDown" ? 1 : -1) + items.length) % items.length].focus();
    } else if (e.key === "Escape" || e.key === "Tab") {
      e.preventDefault();
      e.stopPropagation();
      e.__pcMenuOpened = true;
      close(true);
    }
  });
  window.addEventListener("keydown", (e) => { // before the shell's own Escape handling
    if (e.key === "Escape" && !menu.hidden) { e.preventDefault(); e.stopImmediatePropagation(); close(true); }
  }, true);
  document.addEventListener("pointerdown", (e) => { if (!menu.contains(e.target)) close(false); });

  ui.ready.then(() => {
    document.body.append(card, menu);
    document.querySelectorAll('#pc-stage .resource-count, .pc-readout, #pc-stage .generator-info, #pc-stage .recycler-info')
      .forEach((node) => node.setAttribute("tabindex", "0"));
    new MutationObserver(markChains).observe(byId("chains-panel"), { childList: true });
    const sample = () => {
      ui.data().worlds.forEach((world) => {
        const list = samples[world.key] || (samples[world.key] = []);
        list.push(world.count);
        if (list.length > 60) list.shift();
      });
      if (!card.hidden) fill();
    };
    sample();
    setInterval(sample, 1000);
  });
})();
