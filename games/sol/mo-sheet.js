// Phone layout: long-press a building (or tap its Details button) for a bottom sheet with its numbers and Buy.
(function () {
  "use strict";
  const ui = window.SolUI;
  const { el, byId } = ui;
  const narrow = window.matchMedia("(max-width: 700px)");
  const LINES = '#game .generator-info, #game .recycler-info, #game [id$="sky-city-info"]';
  let open = null; // { key, type }
  let back = null;

  const title = el("h2", { id: "sol-sheet-title" });
  const facts = el("div", { id: "sol-sheet-facts" });
  const buy = el("button", { type: "button", id: "sol-sheet-buy" });
  const shut = el("button", { type: "button", id: "sol-sheet-close", text: "Close" });
  const sheet = el("div", { id: "sol-sheet", class: "sol-modal sol-sheet", role: "dialog", "aria-modal": "true", "aria-labelledby": "sol-sheet-title" },
    [el("div", { class: "sol-sheet-card" }, [title, facts, buy, shut])]);
  sheet.hidden = true;

  const typeOf = (node) => (/trade-route/.test(node.id) ? "trade" : /sky-city/.test(node.id) ? "sky" : node.classList.contains("recycler-info") ? "recycler" : "generator");
  const prefix = (key) => (key === "Earth" ? "" : key.toLowerCase() + "-");
  const BUTTON = { generator: "buy-generator-button", recycler: "buy-recycler-button", trade: "buy-trade-route-button", sky: "buy-sky-city-button" };
  const round = (n) => Math.round(n * 100) / 100;

  function refresh() {
    if (!open) return;
    const world = ui.data().worlds.find((w) => w.key === open.key);
    const real = byId(prefix(open.key) + BUTTON[open.type]);
    let name;
    let lines;
    if (open.type === "generator") {
      name = world.generatorName;
      lines = ["Owned: " + world.generators, "Each mines " + world.generatorRate + " " + world.resource + " a second",
        "Income here: +" + round(world.rate) + " a second", "Next one costs " + world.generatorCost + " " + world.resource];
    } else if (open.type === "recycler") {
      name = "Recycler";
      lines = ["Owned: " + world.recyclers, "Each restores " + world.recyclerRate + "% ecology a second",
        "Ecology now: " + Math.round(world.ecology) + "%", "Next one costs " + world.recyclerCost + " " + world.resource];
    } else {
      name = open.type === "trade" ? "Trade Route" : "Sky City";
      const info = byId(prefix(open.key) + (open.type === "trade" ? "trade-route-label" : "sky-city-info"));
      const copy = info.cloneNode(true);
      copy.querySelectorAll("details, button").forEach((n) => n.remove());
      lines = [copy.textContent.replace(/\s+/g, " ").trim()];
    }
    lines.push("You have " + Math.floor(world.count) + " " + world.resource);
    title.textContent = name + " · " + world.name;
    facts.textContent = "";
    lines.forEach((line) => facts.append(el("p", { text: line })));
    buy.textContent = real ? real.textContent : "Buy";
    buy.disabled = !real || real.disabled;
  }

  function show(line) {
    const view = line.closest('#game > [id$="-view"]');
    const world = ui.data().worlds.find((w) => view && view.id === w.key.toLowerCase() + "-view");
    if (!world) return;
    back = document.activeElement;
    open = { key: world.key, type: typeOf(line) };
    sheet.hidden = false;
    refresh();
    shut.focus();
  }
  function close() {
    open = null;
    sheet.hidden = true;
    if (back && back.focus) back.focus();
  }
  buy.addEventListener("click", () => { byId(prefix(open.key) + BUTTON[open.type]).click(); refresh(); });
  shut.addEventListener("click", close);
  sheet.addEventListener("click", (e) => { if (e.target === sheet) close(); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !sheet.hidden) { e.preventDefault(); close(); } });

  // The line under the finger: the info line itself, or a card section that holds exactly one.
  const lineAt = (target) => {
    if (target.closest("button, a, summary, input, select")) return null;
    const direct = target.closest(LINES + ', #game [id$="trade-route-label"]');
    if (direct) return direct;
    const section = target.closest('#game > [id$="-view"] > [id$="automation"], #game > [id$="-view"] > [id$="trade"], #game > [id$="-view"] > [id$="sky-city"]');
    return section && section.querySelector(LINES + ', [id$="trade-route-label"]');
  };

  let timer = null;
  let from = null;
  let fired = false;
  const cancel = () => { clearTimeout(timer); timer = null; };
  document.addEventListener("touchstart", (e) => {
    cancel();
    fired = false;
    if (!narrow.matches || e.touches.length !== 1 || ui.modalOpen()) return;
    const line = lineAt(e.target);
    if (!line) return;
    from = [e.touches[0].clientX, e.touches[0].clientY];
    timer = setTimeout(() => { fired = true; show(line); }, 500);
  }, { passive: true });
  document.addEventListener("touchmove", (e) => {
    if (timer && Math.hypot(e.touches[0].clientX - from[0], e.touches[0].clientY - from[1]) > 10) cancel();
  }, { passive: true });
  // The finger lifting after a long press must not also tap whatever the sheet put under it.
  document.addEventListener("touchend", (e) => { cancel(); if (fired && e.cancelable) e.preventDefault(); fired = false; }, { passive: false });
  document.addEventListener("touchcancel", cancel);
  document.addEventListener("contextmenu", (e) => { if (narrow.matches && lineAt(e.target)) e.preventDefault(); });

  ui.ready.then(() => {
    document.body.append(sheet);
    document.querySelectorAll(LINES + ', #game [id$="trade-route-label"]').forEach((line) => {
      line.classList.add("sol-holdable");
      const what = { generator: "automation", recycler: "Recycler", trade: "trade route", sky: "Sky City" }[typeOf(line)];
      // Python rewrites the numbers inside these lines, never the line itself, so the button stays.
      line.append(" ", el("button", { type: "button", class: "sol-details", "aria-label": "Details of the " + what, text: "Details",
        onclick: () => show(line) }));
    });
    setInterval(() => { if (!sheet.hidden) refresh(); }, 500);
  });
})();
