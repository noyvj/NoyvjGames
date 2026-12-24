// R4-THPC, Desktop only: the region menu (THPC-3: view choices only) and typed funding (THPC-4: spends only after a confirmation).
(function () {
  "use strict";
  const desk = window.ThawDesk;
  if (!desk) return;
  const { el } = desk;

  const REGIONS = { a: ["status", "Region A"], b: ["b-region-card", "Region B"], c: ["c-region-card", "Region C"] };
  const PIN_KEY = "thaw-desk-pinned";
  let menu = null, current = null, focused = null;
  const homes = {}; // key -> a comment left where a pinned card came from
  let pinned = desk.load(PIN_KEY, []).filter((k) => REGIONS[k]);
  const cardOf = (key) => document.getElementById(REGIONS[key][0]);

  const showAll = el("button", { type: "button", id: "desk-show-all", class: "secondary", text: "Show all regions", onclick: () => focus(null) });
  showAll.hidden = true;

  function focus(key) {
    focused = key;
    Object.keys(REGIONS).forEach((k) => {
      const card = cardOf(k);
      if (card) card.toggleAttribute("data-desk-dimmed", key !== null && k !== key);
    });
    const comparison = document.getElementById("region-comparison");
    if (comparison) comparison.toggleAttribute("data-desk-dimmed", key === "a" && pinned.indexOf("b") < 0 && pinned.indexOf("c") < 0);
    const stage = document.getElementById("pc-stage");
    if (stage) {
      if (key) stage.setAttribute("data-desk-focus", pinned.indexOf(key) >= 0 ? "side" : key);
      else stage.removeAttribute("data-desk-focus");
      if (showAll.parentNode !== stage) stage.prepend(showAll);
    }
    showAll.hidden = key === null;
  }

  function place(key) {
    const card = cardOf(key), side = document.getElementById("pc-side");
    if (!card || !side) return;
    const want = pinned.indexOf(key) >= 0;
    if (want && !homes[key]) {
      homes[key] = document.createComment("desk-home-" + key);
      card.parentNode.insertBefore(homes[key], card);
      card.setAttribute("data-desk-pinned", "");
      const advance = document.getElementById("advance-round-button");
      side.insertBefore(card, advance ? advance.nextSibling : side.firstChild);
    } else if (!want && homes[key]) {
      homes[key].parentNode.insertBefore(card, homes[key]);
      homes[key].remove();
      delete homes[key];
      card.removeAttribute("data-desk-pinned");
    }
  }

  function pin(key) {
    const at = pinned.indexOf(key);
    if (at >= 0) pinned.splice(at, 1); else pinned.push(key);
    desk.store(PIN_KEY, pinned);
    // B and C keep their order when they go home: put them back in the order A, B, C.
    Object.keys(REGIONS).forEach(place);
    focus(focused);
  }

  function hide(refocus) {
    if (!menu || menu.hidden) return;
    menu.hidden = true;
    if (refocus && current) {
      const button = cardOf(current).querySelector(".desk-region-menu-button");
      if (button) button.focus();
    }
  }

  function open(key, x, y) {
    if (!menu) {
      menu = el("div", { id: "desk-region-menu", class: "desk-menu", role: "menu" });
      menu.addEventListener("click", (e) => {
        const button = e.target.closest("button[data-act]");
        if (!button) return;
        const k = current, act = button.getAttribute("data-act");
        hide(act !== "log");
        if (act === "focus") focus(focused === k ? null : k);
        else if (act === "pin") pin(k);
        else if (desk.openLog) desk.openLog(k.toUpperCase());
      });
      menu.addEventListener("keydown", (e) => {
        const items = [...menu.querySelectorAll("button")];
        const at = items.indexOf(document.activeElement);
        const to = { ArrowDown: at + 1, ArrowUp: at - 1, Home: 0, End: items.length - 1 }[e.key];
        if (to === undefined) return;
        e.preventDefault();
        items[(to + items.length) % items.length].focus();
      });
      document.body.append(menu);
    }
    current = key;
    menu.textContent = "";
    menu.setAttribute("aria-label", REGIONS[key][1]);
    [["focus", focused === key ? "Show all regions" : "Focus (hide the others)"],
      ["pin", pinned.indexOf(key) >= 0 ? "Unpin from the side column" : "Pin to the side column"],
      ["log", "Show its science log"]].forEach(([act, text]) =>
      menu.append(el("button", { type: "button", role: "menuitem", "data-act": act, text })));
    menu.hidden = false;
    menu.style.left = Math.max(4, Math.min(x, window.innerWidth - menu.offsetWidth - 4)) + "px";
    menu.style.top = Math.max(4, Math.min(y, window.innerHeight - menu.offsetHeight - 4)) + "px";
    menu.querySelector("button").focus();
  }

  function keyOf(target) {
    return Object.keys(REGIONS).find((k) => { const card = cardOf(k); return card && card.contains(target); });
  }
  document.addEventListener("contextmenu", (e) => {
    if (e.target.closest("input, textarea, select, a")) return;
    const key = keyOf(e.target);
    if (!key) return;
    e.preventDefault();
    const box = e.target.getBoundingClientRect();
    open(key, e.clientX || box.left, e.clientY || box.bottom); // the Menu key or Shift+F10 gives no pointer
  });
  document.addEventListener("click", (e) => { if (menu && !menu.hidden && !menu.contains(e.target) && !e.target.closest(".desk-region-menu-button")) hide(false); });
  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape") return;
    if (menu && !menu.hidden) { e.__pcMenuOpened = true; hide(true); }
  }, true);
  window.addEventListener("resize", () => hide(false));
  window.addEventListener("blur", () => hide(false));

  // The visible way in (and the keyboard one): a small button on each card. The shell has built the page by "load".
  window.addEventListener("load", () => {
    Object.entries(REGIONS).forEach(([key, [, name]]) => {
      const card = cardOf(key);
      if (!card) return;
      const button = el("button", {
        type: "button", class: "secondary desk-region-menu-button", text: "\u22EF", title: name + " menu (or right-click)",
        "aria-label": name + " menu", "aria-haspopup": "menu",
      });
      button.addEventListener("click", () => {
        const box = button.getBoundingClientRect();
        open(key, box.left, box.bottom + 2);
      });
      card.prepend(button);
    });
    Object.keys(REGIONS).forEach(place);
  });

  // --- THPC-4: type how much to spend -------------------------------------------------------------------------------
  // Click (or press Enter on) a unit count, type an amount, and confirm. Buying presses the game's own Invest button,
  // one unit at a time, so every rule and achievement is the game's own.
  const CATS = { output: "Output", preserve: "Preservation", monitor: "Monitoring" };
  const SLOTS = [["", "a", "Region A"], ["b-", "b", "Region B"], ["c-", "c", "Region C"]];
  let editor = null, target = null;

  function closeEditor(refocus) {
    if (!editor || editor.hidden) return;
    editor.hidden = true;
    if (refocus && target) target.count.focus();
  }

  function buildEditor() {
    const title = el("p", { class: "desk-fund-title" });
    const input = el("input", { type: "number", min: "0", inputmode: "numeric", "aria-label": "Funds to spend" });
    const note = el("p", { class: "desk-hint", role: "status" });
    const spend = el("button", { type: "button", class: "secondary", text: "Invest\u2026" });
    const cancel = el("button", { type: "button", class: "secondary", text: "Cancel", onclick: () => closeEditor(true) });
    editor = el("div", { id: "desk-fund", class: "desk-menu desk-fund", role: "dialog", "aria-label": "Set funding" },
      title, el("label", null, "Funds to spend ", input), note, el("div", { class: "desk-tools" }, spend, cancel));
    editor.hidden = true;
    document.body.append(editor);
    Object.assign(editor, { title_: title, input, note, spend });
    input.addEventListener("input", preview);
    input.addEventListener("keydown", (e) => {
      if (e.key === "Enter") { e.preventDefault(); invest(); return; }
      if (e.key !== "ArrowUp" && e.key !== "ArrowDown") return;
      e.preventDefault(); // Arrow: one unit. Shift+Arrow: five.
      const d = desk.data();
      if (!d) return;
      const step = d.cost[target.category] * (e.shiftKey ? 5 : 1) * (e.key === "ArrowUp" ? 1 : -1);
      input.value = String(Math.max(0, Math.min(Number(input.max), (Number(input.value) || 0) + step)));
      preview();
    });
    spend.addEventListener("click", invest);
  }

  function plan() {
    const d = desk.data();
    if (!d) return null;
    const cost = d.cost[target.category], funds = d.regions[target.key].funds;
    const units = Math.max(0, Math.min(Math.floor(funds / cost), Math.floor((Number(editor.input.value) || 0) / cost)));
    return { cost, funds, units, over: d.runOver };
  }

  function preview() {
    const p = plan();
    if (!p) return;
    editor.spend.disabled = !p.units || p.over;
    editor.note.textContent = p.over ? "The run is over, so nothing more can be bought."
      : `${p.units} unit${p.units === 1 ? "" : "s"} for ${p.units * p.cost} of ${Math.floor(p.funds)} funds (one costs ${p.cost}). `
        + "Arrow keys change by one unit, Shift and arrows by five.";
  }

  function invest() {
    const p = plan();
    if (!p || !p.units || p.over) return;
    const { button, category, region, count } = target;
    const act = () => {
      for (let i = 0; i < p.units && !button.disabled; i++) button.click();
      count.focus();
    };
    closeEditor(true);
    const message = `Spend ${p.units * p.cost} funds on ${p.units} ${CATS[category]} unit${p.units === 1 ? "" : "s"} in ${region}?`;
    if (window.ConfirmDialog) window.ConfirmDialog.ask({ id: "thaw-desk-fund", message, confirmLabel: "Spend", onConfirm: act });
    else act();
  }

  function openEditor(prefix, key, region, category, count) {
    if (!editor) buildEditor();
    const button = document.getElementById(prefix + category + "-invest-button");
    target = { key, region, category, count, button };
    const d = desk.data();
    if (!d) return;
    editor.title_.textContent = `${region}: ${CATS[category]}`;
    editor.input.step = String(d.cost[category]);
    editor.input.max = String(Math.floor(d.regions[key].funds / d.cost[category]) * d.cost[category]);
    editor.input.value = "";
    editor.hidden = false;
    const box = count.getBoundingClientRect();
    editor.style.left = Math.max(4, Math.min(box.left - editor.offsetWidth / 2, window.innerWidth - editor.offsetWidth - 4)) + "px";
    editor.style.top = Math.max(4, Math.min(box.bottom + 4, window.innerHeight - editor.offsetHeight - 4)) + "px";
    preview();
    editor.input.focus();
  }

  SLOTS.forEach(([prefix, key, region]) => Object.keys(CATS).forEach((category) => {
    const count = document.getElementById(prefix + category + "-count");
    if (!count) return;
    count.classList.add("desk-count");
    count.setAttribute("tabindex", "0");
    count.setAttribute("role", "button");
    count.title = `Type how much to spend on ${CATS[category]} in ${region}`;
    count.addEventListener("click", () => openEditor(prefix, key, region, category, count));
    count.addEventListener("keydown", (e) => {
      if (e.key !== "Enter" && e.key !== " ") return;
      e.preventDefault();
      openEditor(prefix, key, region, category, count);
    });
  }));
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && editor && !editor.hidden) { e.__pcMenuOpened = true; e.preventDefault(); closeEditor(true); }
  }, true);
  document.addEventListener("pointerdown", (e) => {
    if (editor && !editor.hidden && !editor.contains(e.target) && !(target && target.count.contains(e.target))) closeEditor(false);
  });
})();
