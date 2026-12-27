/*
 * corner.html, "Your corner" (planning/TODO-NEXT.md section PW). Totals come from this device's record
 * (shared/pw-core.js, written while you play) joined with the achievements in your account's saves when you are signed
 * in. Nothing on this page is sent anywhere apart from reading your own saves.
 *
 *   R4-PW-9   your account rank
 *   R4-PW-10  the lifetime counter
 *
 * window.Corner = { load(), section(name, title), model }
 */
(function () {
  "use strict";
  const API_BASE = "https://noyvjgames.fastapicloud.dev";
  const pw = window.NoyvjPW;
  const el = pw.el;
  const $ = (id) => document.getElementById(id);
  const SLUG_RE = /^[a-z0-9-]{1,64}$/;
  const fmt = (n) => Number(n || 0).toLocaleString("en-US");

  async function fetchJson(url, options) {
    try {
      const res = await fetch(url, options);
      return res.ok ? await res.json() : null;
    } catch (e) { return null; }
  }

  // Achievement ids in the account's saves, per game (signed in only).
  async function accountEarned() {
    const token = typeof hubGetBearerToken === "function" ? hubGetBearerToken() : null;
    if (!token) return {};
    const saves = await fetchJson(API_BASE + "/users/me/saves", { headers: { Authorization: "Bearer " + token } });
    const out = {};
    (Array.isArray(saves) ? saves : []).forEach((save) => {
      const data = save && save.save_data;
      if (!save || !SLUG_RE.test(save.game_id) || !data || !Array.isArray(data.achievements_earned)) return;
      const set = out[save.game_id] || (out[save.game_id] = new Set());
      data.achievements_earned.forEach((id) => { if (typeof id === "string") set.add(id); });
    });
    return out;
  }

  async function build() {
    const [games, account] = await Promise.all([window.HubGames.load(), accountEarned()]);
    const list = await Promise.all(games.filter((g) => SLUG_RE.test(g.slug)).map(async (g) => {
      const mine = pw.game(g.slug);
      const earned = new Set(mine.earned);
      (account[g.slug] || []).forEach((id) => earned.add(id));
      let total = mine.total;
      // The size of a game's list is only needed where there is something to compare it with.
      if (earned.size && !total) {
        const data = await fetchJson("games/" + g.slug + "/achievements.json");
        total = data && Array.isArray(data.achievements) ? data.achievements.length : 0;
      }
      return Object.assign({}, g, { earned: Array.from(earned), total, actions: mine.actions, levels: mine.levels });
    }));
    const sum = (key) => list.reduce((n, g) => n + (Array.isArray(g[key]) ? g[key].length : g[key]), 0);
    return { games: list, earned: sum("earned"), actions: sum("actions"), levels: sum("levels") };
  }

  const painters = [];
  // A card on the page. paint(body, model) fills it and may be called again.
  function section(name, title, paint) {
    const card = el("section", { class: "corner-card", id: "corner-" + name, "aria-labelledby": `corner-${name}-h` });
    card.appendChild(el("h2", { id: `corner-${name}-h` }, title));
    const body = el("div", { class: "corner-body" });
    card.appendChild(body);
    painters.push({ card, body, paint });
  }

  // ---- R4-PW-9: account ranks ----------------------------------------------------------------------------------------

  section("rank", "Account rank", (body, model) => {
    const rank = pw.rankFor(model.earned);
    body.appendChild(el("p", { class: "corner-big", id: "corner-rank-title" }, rank.title));
    body.appendChild(el("p", {}, `Level ${rank.level} of ${pw.RANKS.length}, from ${fmt(model.earned)} achievements across all games.`
      + (rank.next ? ` ${fmt(rank.next.need)} more makes you ${rank.next.title}.` : " That is the top rank.")));
    const list = el("ol", { class: "corner-ranks" });
    pw.RANKS.forEach(([at, title], i) => {
      list.appendChild(el("li", {}, `${title}: ${at} achievement${at === 1 ? "" : "s"}${i + 1 <= rank.level ? " \u2713 reached" : ""}`));
    });
    const more = el("details");
    more.append(el("summary", {}, "All the ranks"), list);
    body.appendChild(more);
    body.appendChild(el("p", {}, "Your rank also shows on your profile page. A rank is never taken away."));
  });

  // ---- R4-PW-10: the lifetime counter ------------------------------------------------------------------------------

  section("counter", "Lifetime counter", (body, model) => {
    const total = model.actions + model.levels + model.earned;
    body.appendChild(el("p", { class: "corner-big", id: "corner-total" }, fmt(total)));
    body.appendChild(el("p", {}, "things done across the site: every action you took in a game, every level finished and every achievement."));
    const parts = el("ul");
    [`${fmt(model.actions)} actions`, `${fmt(model.levels)} levels finished`, `${fmt(model.earned)} achievements`]
      .forEach((text) => parts.appendChild(el("li", {}, text)));
    body.appendChild(parts);
    const busiest = model.games.filter((g) => g.actions).sort((a, b) => b.actions - a.actions).slice(0, 5);
    if (busiest.length) {
      body.appendChild(el("h3", {}, "Where you have done the most"));
      const list = el("ol");
      busiest.forEach((g) => list.appendChild(el("li", {}, `${g.name}: ${fmt(g.actions)} actions`)));
      body.appendChild(list);
    }
    const row = el("label", { class: "corner-check" });
    const count = el("input", { type: "checkbox", id: "corner-count" });
    count.checked = pw.get("count", true);
    count.addEventListener("change", () => pw.set("count", count.checked));
    row.append(count, el("span", {}, "Keep counting on this device"));
    body.appendChild(row);
    const clear = el("button", { type: "button", id: "corner-clear" }, "Clear my counts");
    let armed = false;
    clear.addEventListener("click", () => {
      if (!armed) { armed = true; clear.textContent = "Really clear them? Press again"; return; }
      pw.forget();
      load();
    });
    body.appendChild(clear);
  });

  function paintAll() {
    const host = $("corner-sections");
    host.textContent = "";
    painters.forEach((p) => {
      p.body.textContent = "";
      p.paint(p.body, window.Corner.model);
      host.appendChild(p.card);
    });
  }

  async function load() {
    window.Corner.model = await build();
    paintAll();
    $("corner-status").textContent = "";
    document.body.setAttribute("data-corner-ready", "");
  }

  window.Corner = { load, section, paintAll, fmt, fetchJson, model: null };
  pw.ready(load);
})();
