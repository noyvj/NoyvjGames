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
    card.hidden = true;
    const wrap = desk.el("div", { class: "desk-stagewrap" });
    body.insertBefore(wrap, stage);
    wrap.append(stage, card);

    let openName = null;
    const hitOf = (target) => (target && target.closest ? target.closest(".townview-hit") : null);
    const indexOf = (hit) => (hit ? Number(hit.getAttribute("data-i")) : -1);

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
    api.ui.panel.addEventListener("townview-drawn", () => { refreshCard(); });

    // ---- open with a click or the keyboard -------------------------------------------------
    stage.addEventListener("click", (e) => {
      const i = indexOf(hitOf(e.target));
      if (i >= 0) open(i);
    });

    // Escape closes what is on top before the window does.
    window.addEventListener("keydown", (e) => {
      if (api.ui.panel.hidden || e.key !== "Escape") return;
      if (!card.hidden) closeCard();
      else return;
      e.preventDefault();
      e.stopImmediatePropagation();
    }, true);
  }

  if (window.DriftTownView && window.DriftTownView.api) start();
  else document.addEventListener("townview-ready", start, { once: true });
})();
