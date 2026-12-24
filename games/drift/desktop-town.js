/* R4-DRPC 1, 3, 5, 7, 9: working with the buildings of the Town view. Click or Enter opens one (who is there
   and how loaded it is), right-click or Shift+F10 offers its actions, Shift compares it with the neighbouring
   district's matching building, and Ctrl+F finds buildings by name or type. It reads the game and buys only
   through the game's own buttons. */
(function () {
  "use strict";
  const desk = window.DriftDesk;
  if (!desk) return;
  const TYPE = {
    hall: { label: "Reception hall", invest: "housing", words: "reception hall arrival tent waiting" },
    home: { label: "Home", invest: "housing", words: "home house housing" },
    school: { label: "Learning centre", invest: "services", words: "learning centre school services integration" },
    depot: { label: "Works depot", invest: "infrastructure", words: "works depot infrastructure utilities" },
    community: { label: "Community space", invest: null, words: "community space hall" },
  };
  const BUTTON = { housing: "housing-invest-button", services: "services-invest-button", infrastructure: "infrastructure-invest-button" };

  function start() {
    const api = window.DriftTownView && window.DriftTownView.api;
    if (!api) return;
    const stage = api.stage;
    const body = stage.parentNode;
    const card = desk.el("section", { id: "desk-building", class: "desk-card", "aria-live": "polite", "aria-label": "Building details" });
    const menu = desk.el("div", { id: "desk-menu", class: "desk-menu", role: "menu", "aria-label": "Building actions" });
    const compare = desk.el("div", { id: "desk-compare", class: "desk-pop", role: "status" });
    card.hidden = menu.hidden = compare.hidden = true;
    const wrap = desk.el("div", { class: "desk-stagewrap" });
    body.insertBefore(wrap, stage);
    wrap.append(stage, card);
    document.body.append(menu, compare);

    let openName = null, hover = -1, focused = -1, shift = false, mouse = [0, 0];
    const hitOf = (target) => (target && target.closest ? target.closest(".townview-hit") : null);
    const indexOf = (hit) => (hit ? Number(hit.getAttribute("data-i")) : -1);
    const nodeAt = (i) => api.svg.querySelector(`.townview-hit[data-i="${i}"]`);

    // ---- who is there ----------------------------------------------------------------------
    /** The rounds in which the people from place `from` to place `to` (in arrival order) reached the region. */
    function roundsOf(data, from, to) {
      const log = data.arrivals_log, first = data.now.round - log.length;
      let at = data.town.total_arrivals - log.reduce((a, b) => a + b, 0);
      const rounds = from < at ? ["before round 1"] : [];
      let low = null, high = null;
      log.forEach((people, k) => {
        if (to > at && from < at + people) { if (low === null) low = first + k; high = first + k; }
        at += people;
      });
      if (low !== null) rounds.push(low === high ? "round " + low : `rounds ${low} to ${high}`);
      return rounds.join(" and ");
    }

    function lines(b, data) {
      const town = api.shown(), now = data.now;
      const strain = `Region strain: ${Math.round(now.strain * 100)}% (${now.level}).`;
      if (api.isPast()) return [b.detail + ".", `As it stood after round ${town.round - 1}; strain then: ${town.strain}.`];
      if (b.type === "home") {
        const places = Math.round(b.places), people = Math.round(b.people);
        const load = places ? Math.round((people / places) * 100) : 0;
        const out = [`${people} of ${places} places filled: ${load}% loaded, ${load >= 100 ? "full" : "room to spare"}.`];
        if (people > 0) {
          const from = b.index * b.places, to = from + b.people;
          const integrated = Math.round(Math.max(0, Math.min(to, now.integrated) - from));
          out.push(`Housed here: people who arrived ${roundsOf(data, from, to)}. About ${integrated} integrated, ${Math.max(0, people - integrated)} still waiting for services.`);
        } else out.push("Nobody is housed here yet.");
        return out.concat(strain);
      }
      if (b.type === "hall") {
        const waiting = Math.round(b.people);
        return [waiting ? `${waiting} people are beyond the region's capacity and wait here.` : "Nobody is waiting: capacity covers everyone who has arrived.", strain];
      }
      const count = api.buildings().filter((x) => x.type === b.type).length;
      if (b.type === "school") {
        return [`Integration Services: ${Math.round(town.services)} capacity over ${desk.plural(count, "learning centre")}.`,
          `About ${Math.round(data.throughput)} people integrate next round; ${Math.round(now.pending)} are pending.`, strain];
      }
      if (b.type === "depot") {
        return [`Infrastructure: ${Math.round(town.infrastructure)} capacity over ${desk.plural(count, "works depot")}.`,
          "Utilities, transport and healthcare for the whole region.", strain];
      }
      return [`Community spaces: ${Math.round(town.community)} capacity over ${desk.plural(count, "space")}.`, strain];
    }

    function open(i) {
      const b = api.buildings()[i], data = desk.data();
      if (!b || !data) return;
      openName = b.name;
      const close = desk.el("button", { type: "button", class: "secondary", "aria-label": "Close building details", text: "✕" });
      close.addEventListener("click", closeCard);
      card.replaceChildren(desk.el("h3", { text: b.name }), close, ...lines(b, data).map((text) => desk.el("p", { text: text })));
      card.hidden = false;
      api.mark(i);
      api.focus(i);
    }
    function closeCard() {
      card.hidden = true;
      openName = null;
    }
    function refreshCard() {
      if (openName === null) return;
      const i = api.buildings().findIndex((b) => b.name.split(" of ")[0] === openName.split(" of ")[0]);
      const data = desk.data();
      if (i < 0 || !data) { closeCard(); return; }
      const b = api.buildings()[i];
      openName = b.name;
      card.querySelector("h3").textContent = b.name;
      card.querySelectorAll("p").forEach((p) => p.remove());
      card.append(...lines(b, data).map((text) => desk.el("p", { text: text })));
    }
    api.ui.panel.addEventListener("townview-drawn", () => { refreshCard(); mark(); });

    // ---- compare with the neighbour --------------------------------------------------------
    function comparison(b, data) {
      if (!data.neighbor) {
        return data.neighbor_available
          ? "Open the neighbouring district (in the decisions column) to compare with it."
          : "The neighbouring district is not available yet.";
      }
      const other = api.layoutOf(data.neighbor), mine = api.layoutOf(data.town);
      const groups = { home: "homes", school: "schools", depot: "depots", community: "community" };
      if (b.type === "hall") return `Neighbour's reception hall: ${Math.round(other.waiting)} waiting (yours: ${Math.round(mine.waiting)}).`;
      const theirs = other[groups[b.type]], label = TYPE[b.type].label.toLowerCase();
      const match = theirs[b.index];
      const totals = `Neighbour has ${desk.plural(theirs.length, label)} (you have ${mine[groups[b.type]].length}).`;
      if (!match) return `The neighbour has no matching ${label}. ${totals}`;
      if (b.type === "home") {
        return `Neighbour's home ${b.index + 1}: ${Math.round(match.people)} of ${Math.round(other.places)} places filled (yours: ${Math.round(b.people)} of ${Math.round(b.places)}). Their strain: ${data.neighbor.strain}.`;
      }
      const key = { school: "services", depot: "infrastructure", community: "community" }[b.type];
      return `Neighbour's matching ${label}. ${totals} Their capacity: ${Math.round(data.neighbor[key])} (yours: ${Math.round(data.town[key])}).`;
    }
    function showCompare(i, at) {
      const b = api.buildings()[i], data = desk.data();
      if (!b || !data) { compare.hidden = true; return; }
      compare.textContent = `${b.name}. ${comparison(b, data)}`;
      compare.hidden = false;
      place(compare, at);
    }
    function place(node, at) {
      const [x, y] = at;
      node.style.left = Math.max(4, Math.min(window.innerWidth - node.offsetWidth - 4, x + 14)) + "px";
      node.style.top = Math.max(4, Math.min(window.innerHeight - node.offsetHeight - 4, y + 14)) + "px";
    }
    const below = (i) => {
      const r = nodeAt(i).getBoundingClientRect();
      return [r.left, r.bottom - 8];
    };
    function updateCompare() {
      if (!shift) { compare.hidden = true; return; }
      if (hover >= 0) showCompare(hover, mouse);
      else if (focused >= 0 && nodeAt(focused)) showCompare(focused, below(focused));
      else compare.hidden = true;
    }
    stage.addEventListener("pointermove", (e) => {
      const i = indexOf(hitOf(e.target));
      mouse = [e.clientX, e.clientY];
      shift = e.shiftKey;
      if (i !== hover || shift) { hover = i; updateCompare(); }
    });
    stage.addEventListener("pointerleave", () => { hover = -1; updateCompare(); });
    api.svg.addEventListener("focusin", (e) => { focused = indexOf(hitOf(e.target)); updateCompare(); });
    api.svg.addEventListener("focusout", () => { focused = -1; compare.hidden = true; });
    document.addEventListener("keydown", (e) => { if (e.key === "Shift" && !api.ui.panel.hidden) { shift = true; updateCompare(); } });
    document.addEventListener("keyup", (e) => { if (e.key === "Shift") { shift = false; updateCompare(); } });
    window.addEventListener("blur", () => { shift = false; compare.hidden = true; });

    // ---- the right-click menu --------------------------------------------------------------
    let menuFor = -1;
    function closeMenu(refocus) {
      if (menu.hidden) return;
      menu.hidden = true;
      if (refocus) api.focus(menuFor);
    }
    function openMenu(i, at) {
      const b = api.buildings()[i];
      if (!b) return;
      menuFor = i;
      const items = [];
      const kind = TYPE[b.type].invest;
      const button = kind && document.getElementById(BUTTON[kind]);
      if (button) {
        items.push(["invest", "Invest: " + button.textContent.trim(), button.disabled || api.isPast(), () => button.click()]);
      }
      items.push(["people", "Show people housed", false, () => open(i)]);
      items.push(["compare", "Compare with neighbour", false, () => { api.focus(i); showCompare(i, below(i)); }]);
      menu.replaceChildren(desk.el("p", { class: "desk-menu-title", text: b.name }), ...items.map(([id, label, off, run]) => {
        const item = desk.el("button", { type: "button", role: "menuitem", "data-act": id, text: label });
        item.disabled = off;
        item.addEventListener("click", () => { closeMenu(true); run(); });
        return item;
      }));
      menu.hidden = false;
      place(menu, [at[0] - 14, at[1] - 14]);
      const first = menu.querySelector("button:not([disabled])");
      if (first) first.focus();
    }
    stage.addEventListener("contextmenu", (e) => {
      const i = indexOf(hitOf(e.target));
      if (i < 0) return;
      e.preventDefault();
      openMenu(i, [e.clientX, e.clientY]);
    });
    menu.addEventListener("keydown", (e) => {
      const items = [...menu.querySelectorAll("button:not([disabled])")];
      const at = items.indexOf(document.activeElement);
      if (e.key === "ArrowDown" || e.key === "ArrowUp") items[(at + (e.key === "ArrowDown" ? 1 : items.length - 1)) % items.length].focus();
      else if (e.key === "Tab") closeMenu(true);
      else if (e.key !== "Enter" && e.key !== " ") return;
      else return e.stopPropagation();
      e.preventDefault();
      e.stopPropagation();
    });
    document.addEventListener("pointerdown", (e) => { if (!menu.hidden && !menu.contains(e.target)) closeMenu(false); }, true);

    // ---- open with a click or the keyboard -------------------------------------------------
    stage.addEventListener("click", (e) => {
      const i = indexOf(hitOf(e.target));
      if (i >= 0) open(i);
    });
    api.svg.addEventListener("keydown", (e) => {
      const i = indexOf(hitOf(e.target));
      if (i < 0) return;
      if (e.key === "Enter" || e.key === " ") open(i);
      else if (e.key === "ContextMenu" || (e.key === "F10" && e.shiftKey)) openMenu(i, below(i));
      else return;
      e.preventDefault();
      e.stopPropagation();
    });

    // ---- Ctrl+F: find a building -----------------------------------------------------------
    const input = desk.el("input", { type: "search", id: "desk-find-input", placeholder: "home, school, depot, Home 2…", autocomplete: "off" });
    const count = desk.el("span", { class: "desk-find-count", role: "status" });
    const next = desk.el("button", { type: "button", class: "secondary", text: "Next" });
    const done = desk.el("button", { type: "button", class: "secondary", "aria-label": "Close find", text: "✕" });
    const find = desk.el("div", { id: "desk-find" }, desk.el("label", { for: "desk-find-input", text: "Find " }), input, next, count, done);
    find.hidden = true;
    body.insertBefore(find, wrap);
    const opener = desk.el("button", { type: "button", class: "secondary", id: "desk-find-button", text: "🔍 Find (Ctrl+F)" });
    api.bar.appendChild(opener);
    let matches = [], at = -1;

    function search() {
      const q = input.value.trim().toLowerCase();
      matches = [];
      api.buildings().forEach((b, i) => {
        const hay = `${b.name} ${TYPE[b.type].words}`.toLowerCase();
        // "Home 2" means exactly that one, not Home 12 or 20.
        if (q && (/\d$/.test(q) ? b.name.toLowerCase().split(" of ")[0].endsWith(q) : hay.includes(q))) matches.push(i);
      });
      at = -1;
      count.textContent = q ? desk.plural(matches.length, "match", "matches") : "";
      mark();
    }
    function mark() {
      api.svg.querySelectorAll(".townview-hit").forEach((n) => n.classList.toggle("desk-found", !find.hidden && matches.includes(indexOf(n))));
    }
    function step() {
      if (!matches.length) return;
      at = (at + 1) % matches.length;
      api.select(matches[at]);
      count.textContent = `${at + 1} of ${matches.length}: ${api.buildings()[matches[at]].name}`;
    }
    function openFind() {
      find.hidden = false;
      input.focus();
      input.select();
      search();
    }
    function closeFind() {
      find.hidden = true;
      mark();
      stage.focus({ preventScroll: true });
    }
    opener.addEventListener("click", openFind);
    input.addEventListener("input", search);
    input.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); e.stopPropagation(); step(); } });
    next.addEventListener("click", step);
    done.addEventListener("click", closeFind);

    // Ctrl+F while the Town view is open, and Escape for whichever of these is on top (before the window closes).
    window.addEventListener("keydown", (e) => {
      if (api.ui.panel.hidden) return;
      if ((e.ctrlKey || e.metaKey) && !e.altKey && e.key.toLowerCase() === "f") {
        e.preventDefault();
        e.stopPropagation();
        openFind();
        return;
      }
      if (e.key !== "Escape") return;
      if (!menu.hidden) closeMenu(true);
      else if (!find.hidden) closeFind();
      else if (!card.hidden) closeCard();
      else return;
      e.preventDefault();
      e.stopImmediatePropagation();
    }, true);
    new MutationObserver(() => {
      if (!api.ui.panel.hidden) return;
      closeMenu(false);
      compare.hidden = true;
      shift = false;
    }).observe(api.ui.panel, { attributes: true, attributeFilter: ["hidden"] });
  }

  if (window.DriftTownView && window.DriftTownView.api) start();
  else document.addEventListener("townview-ready", start, { once: true });
})();
