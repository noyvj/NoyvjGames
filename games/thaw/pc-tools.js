// R4-THPC, Desktop only: the right-click menu on a region (THPC-3). Every action is a view choice; nothing is spent.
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
})();
