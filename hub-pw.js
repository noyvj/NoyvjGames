/*
 * The hub's "made for you" pieces (planning/TODO-NEXT.md section PW), loaded on index.html after script.js. It fills
 * #pw-hub (above the games, kept short) and #pw-more (inside its own closed fold) with small optional things, each with its own off switch (here or on corner.html, localStorage
 * "noyvj-extras:pw-*"):
 *   comfort   R4-PW-20: on a first visit, four ticks (text size, motion, contrast, simple words) for every game
 *   host      R4-PW-24: the optional dry-voiced host (shared/pw-host.js; off until chosen on corner.html)
 *   notes     R4-PW-13: preset kind notes from friends, for players who switched them on (corner.html)
 *   greeting  R4-PW-18: a friendly line by the time of day, never about how often or how long you play
 *   shelf     R4-PW-17: the low-energy shelf, one row of games you can play half asleep
 *   picks     R4-PW-7: a three-stop route for a long night (one calm, one thinking, one building)
 *             R4-PW-19: "Would you like a suggestion?", answered only when you press it
 *             R4-PW-8: "How I play" presets (calm, collector, speed) for every game
 * Nothing is timed, nothing counts days, and nothing is sent anywhere.
 */
(function () {
  "use strict";
  const pw = window.NoyvjPW;
  if (!pw || window.HubPW) return;

  const GREETINGS = [
    { from: 0, to: 5, lines: ["Up late? Nothing here needs finishing tonight.", "Quiet hours. Everything keeps until you want it.",
      "Hello, night owl. Take any pace you like, or none."] },
    { from: 5, to: 12, lines: ["Good morning. Whatever pace suits.", "Good morning. There is no hurry on this page."] },
    { from: 12, to: 18, lines: ["Good afternoon.", "Good afternoon. Pick anything that looks nice."] },
    { from: 18, to: 22, lines: ["Good evening.", "Good evening. A small visit is a fine visit."] },
    { from: 22, to: 24, lines: ["Late evening. It is all right to stop whenever you like.", "Nice to see you. No rush tonight."] },
  ];

  // One line for this hour; the same all day, a different one the next day.
  function greetingFor(date) {
    const when = date || new Date();
    const band = GREETINGS.find((g) => when.getHours() >= g.from && when.getHours() < g.to) || GREETINGS[0];
    return band.lines[(when.getDate() + when.getMonth()) % band.lines.length];
  }

  // The longer pieces sit in a closed fold, so the games stay near the top of the page.
  const host = (name) => document.getElementById(name === "picks" || name === "shelf" ? "pw-more" : "pw-hub");
  const sections = {};
  const ORDER = ["comfort", "greeting", "notes", "host", "picks", "shelf"];

  // The kinds of stop on a long-night route. A game only counts if the lobby lists it.
  const THINKING = ["signal", "lexis", "logic-gates", "rule-finder", "mirror-lab", "picture-grid", "constellations",
    "saboteur-puzzle", "evidence-hunt", "station-medic", "query-the-archive", "pattern-match", "repair-the-ships-code",
    "reaction-bench", "radio-decode", "hull-repair", "robot-script", "zero-g-shift", "slingshot", "night-cameras",
    "memory-archivist", "orbit-maths", "keep-talking"];
  const BUILDING = ["sol", "canopy", "grid", "tide", "loop", "continuum", "trade-empire", "herd", "thaw",
    "derelict-garden", "water-works", "housing-board", "circuit-playground", "space-museum", "binary-bakery",
    "shared-station", "food-bank", "pocket-bazaar", "last-line"];

  const playedAt = (slug) => { try { return Number(localStorage.getItem("last-played:" + slug)) || 0; } catch (e) { return 0; } };

  // Games you have not opened here come first, then the ones left longest.
  const freshFirst = (list) => list.slice().sort((a, b) => playedAt(a.slug) - playedAt(b.slug));

  /** Three stops: one calm, one thinking, one building. `turn` steps to another choice of each. */
  function routeFor(list, calm, turn) {
    const used = new Set();
    return [["Calm", calm], ["Thinking", THINKING], ["Building", BUILDING]].map(([kind, slugs]) => {
      const choices = freshFirst(list.filter((g) => slugs.indexOf(g.slug) >= 0 && !used.has(g.slug)));
      if (!choices.length) return null;
      const game = choices[(turn || 0) % choices.length];
      used.add(game.slug);
      return { kind, game };
    }).filter(Boolean);
  }

  let routeTurn = 0;
  let openPick = null;

  function routePanel(area) {
    area.textContent = "";
    const stops = routeFor(cards(), calmSlugs(), routeTurn);
    if (!stops.length) { area.appendChild(pw.el("p", {}, "The game list could not be read just now.")); return; }
    area.appendChild(pw.el("p", { class: "pw-note" }, "A route for a long night. No timers: stay as long as each stop is good."));
    const list = pw.el("ol", { class: "pw-route" });
    stops.forEach((stop) => {
      const item = pw.el("li");
      item.append(pw.el("strong", {}, `${stop.kind}: `), pw.el("a", { href: stop.game.href }, stop.game.name));
      list.appendChild(item);
    });
    area.appendChild(list);
    const another = pw.el("button", { type: "button" }, "Another route");
    another.addEventListener("click", () => { routeTurn += 1; routePanel(area); area.querySelector("button").focus(); });
    area.appendChild(another);
  }

  let suggestTurn = 0;

  function suggestPanel(area) {
    area.textContent = "";
    const list = freshFirst(cards());
    if (!list.length) { area.appendChild(pw.el("p", {}, "The game list could not be read just now.")); return; }
    const game = list[suggestTurn % Math.min(list.length, 12)];
    const text = pw.el("p", { class: "pw-suggestion" }, "How about ");
    text.append(pw.el("a", { href: game.href }, game.name),
      document.createTextNode(playedAt(game.slug) ? "? You have not been back in a while." : "? You have not opened it here yet."));
    const another = pw.el("button", { type: "button" }, "Another");
    another.addEventListener("click", () => { suggestTurn += 1; suggestPanel(area); area.querySelector("button").focus(); });
    area.append(text, another);
  }

  function presetPanel(area) {
    area.textContent = "";
    area.appendChild(pw.el("p", { class: "pw-note" }, "One choice flips the hint, effect and display settings in every game."));
    area.appendChild(pw.presetList(cards().map((g) => g.slug)));
  }

  // The quick-pick buttons. Pressing one opens its answer under the row; pressing it again closes it.
  const PICKS = [["suggest", "Would you like a suggestion?", suggestPanel], ["route", "Plan a long night", routePanel], ["preset", "How I play", presetPanel]];

  function picks() {
    if (!pw.get("picks", true)) return place("picks", null);
    const section = pw.el("div", { class: "pw-picks" });
    const row = pw.el("div", { class: "pw-actions" });
    const area = pw.el("div", { class: "pw-answer", "aria-live": "polite" });
    PICKS.forEach(([name, label, fill]) => {
      const button = pw.el("button", { type: "button", "aria-expanded": "false", "data-pick": name }, label);
      button.addEventListener("click", () => {
        const open = openPick !== name;
        openPick = open ? name : null;
        row.querySelectorAll("button[data-pick]").forEach((other) => other.setAttribute("aria-expanded", String(other === button && open)));
        if (open) fill(area); else area.textContent = "";
      });
      row.appendChild(button);
    });
    const off = pw.el("button", { type: "button", class: "pw-quiet", "aria-label": "Hide these quick picks" }, "Hide");
    off.addEventListener("click", () => { pw.set("picks", false); picks(); });
    row.appendChild(off);
    section.append(row, area);
    openPick = null;
    place("picks", section);
  }

  // Puts a section into the strip (or takes it out), keeping the fixed order.
  function place(name, node) {
    const root = host(name);
    if (!root) return;
    if (sections[name]) sections[name].remove();
    delete sections[name];
    if (node) {
      sections[name] = node;
      const after = ORDER.slice(ORDER.indexOf(name) + 1).find((other) => sections[other] && sections[other].parentNode === root);
      root.insertBefore(node, after ? sections[after] : null);
    }
    root.hidden = !root.children.length;
    if (root.id === "pw-more") root.parentElement.hidden = root.hidden;
  }

  function greeting() {
    if (!pw.get("greeting", true)) return place("greeting", null);
    const row = pw.el("div", { class: "pw-greeting" });
    // R4-PW-6: the robot companion waves you in, once one has been made on corner.html.
    const robot = window.NoyvjRobot && window.NoyvjRobot.config();
    if (robot && robot.show) row.appendChild(window.NoyvjRobot.draw(robot, 48));
    row.appendChild(pw.el("p", { id: "pw-greeting-text" }, greetingFor()));
    const off = pw.el("button", { type: "button", class: "pw-quiet", "aria-label": "Turn off greetings" }, "\u00d7");
    off.addEventListener("click", () => { pw.set("greeting", false); greeting(); });
    row.appendChild(off);
    place("greeting", row);
  }

  // The lobby's own title cards, so there is one game list.
  function cards() {
    return Array.from(document.querySelectorAll(".title-card")).map((card) => {
      const widget = card.querySelector(".review-widget");
      const link = card.querySelector(".title-card-link");
      const name = card.querySelector(".title-card-name");
      return widget && link && name ? { slug: widget.dataset.gameSlug, name: name.textContent.trim(),
        href: link.getAttribute("href"), tags: (card.dataset.tags || "").split(/\s+/).filter(Boolean) } : null;
    }).filter(Boolean);
  }

  const calmSlugs = () => (window.NoyvjCalm && window.NoyvjCalm.CALM_GAMES) || [];

  // A heading, a "hide" button and whatever goes under it.
  function block(className, title, key, rerender) {
    const section = pw.el("section", { class: className, "aria-label": title });
    const head = pw.el("div", { class: "pw-head" });
    head.appendChild(pw.el("h2", {}, title));
    const off = pw.el("button", { type: "button", class: "pw-quiet", "aria-label": `Hide ${title.toLowerCase()}` }, "Hide");
    off.addEventListener("click", () => { pw.set(key, false); rerender(); });
    head.appendChild(off);
    section.appendChild(head);
    return section;
  }

  function shelf() {
    const calm = calmSlugs();
    const list = cards().filter((g) => calm.indexOf(g.slug) >= 0);
    if (!pw.get("shelf", true) || !list.length) return place("shelf", null);
    const section = block("pw-shelf", "Low-energy shelf", "shelf", shelf);
    section.appendChild(pw.el("p", { class: "pw-note" }, "Gentle games you can play half asleep."));
    const row = pw.el("ul", { class: "pw-row" });
    list.forEach((game) => {
      const item = pw.el("li");
      item.appendChild(pw.el("a", { href: game.href }, game.name));
      row.appendChild(item);
    });
    section.appendChild(row);
    place("shelf", section);
  }

  // A first visit: nothing has been played on this device yet.
  const firstVisit = () => { try { return !Object.keys(localStorage).some((k) => k.indexOf("last-played:") === 0); } catch (e) { return false; } };

  function comfort() {
    if (pw.get("comfort-done", false) || !firstVisit()) return place("comfort", null);
    const section = pw.el("section", { class: "pw-comfort", "aria-label": "Comfort settings" });
    section.appendChild(pw.el("h2", {}, "Make the site comfortable"));
    section.appendChild(pw.el("p", { class: "pw-note" }, "Tick anything that helps. It applies to every game, and you can change it later on the Settings page."));
    section.appendChild(pw.comfortList());
    const done = pw.el("button", { type: "button", class: "pw-comfort-done" }, "Done");
    done.addEventListener("click", () => { pw.set("comfort-done", true); comfort(); });
    section.appendChild(done);
    place("comfort", section);
  }

  let hostTurn = 0;

  function host_() {
    const voice = window.NoyvjHost;
    if (!voice || !voice.on()) return place("host", null);
    const totals = pw.totals();
    const section = pw.el("div", { class: "pw-host" });
    const text = pw.el("p", { id: "pw-host-line" }, voice.line(totals, hostTurn));
    const another = pw.el("button", { type: "button" }, "Another remark");
    another.addEventListener("click", () => { hostTurn += 1; text.textContent = voice.line(totals, hostTurn); });
    const mute = pw.el("button", { type: "button", class: "pw-quiet" }, "Mute the host");
    mute.addEventListener("click", () => { voice.setOn(false); host_(); });
    section.append(pw.el("strong", {}, "Host"), text, another, mute);
    place("host", section);
  }

  // R4-PW-13. Nothing is asked unless this device knows notes were switched on.
  async function friendNotes() {
    const token = typeof hubGetBearerToken === "function" ? hubGetBearerToken() : null;
    if (!token || !(pw.get("kind", {}) || {}).accept_notes) return place("notes", null);
    const headers = { Authorization: "Bearer " + token };
    const url = "https://noyvjgames.fastapicloud.dev/users/me/kind";
    let data = null;
    try {
      const res = await fetch(url, { headers, cache: "no-store" });
      if (res.ok) data = await res.json();
    } catch (e) { return; }
    if (!data || !Array.isArray(data.notes) || !data.notes.length) return place("notes", null);
    const box = pw.el("div", { class: "pw-notes" });
    box.appendChild(pw.el("strong", {}, "From your friends"));
    const list = pw.el("ul");
    data.notes.forEach((n) => { if (pw.KIND_NOTES[n.note]) list.appendChild(pw.el("li", {}, "A friend says: " + pw.KIND_NOTES[n.note])); });
    const away = pw.el("button", { type: "button", class: "pw-quiet" }, "Put these away");
    away.addEventListener("click", async () => {
      try { await fetch(url + "/notes", { method: "DELETE", headers }); } catch (e) { /* they stay for next time */ }
      place("notes", null);
    });
    box.append(list, away);
    place("notes", box);
  }

  function render() {
    comfort();
    greeting();
    friendNotes();
    host_();
    picks();
    shelf();
  }

  window.HubPW = { render, place, greetingFor, cards, block, calmSlugs, routeFor };
  pw.ready(render);
})();
