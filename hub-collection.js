/*
 * What the Site Codex (codex.html, QI-42) and the Trophy Room (trophy-room.html, QI-43) know about a
 * player, read from things that already exist. No game needs any edit:
 *   * the game list, names and blurbs: the lobby's own title cards (hub-games.js);
 *   * each game's achievements: games/<slug>/achievements.json (only for slugs in game-manifest.json);
 *   * what is earned: achievements_earned in ANY of the signed-in account's saves (a trophy stays once
 *     earned, even after starting that game again);
 *   * what this browser has seen: last-played:<slug> and play-log:<slug> (shared/last-played.js);
 *   * seasonal badges: event_badges_v1 in this browser, plus event_badges kept in saves.
 * Signed out, or when the saves cannot be read, the browser half still works. Nothing is sent anywhere
 * apart from reading your own saves.
 *
 * window.HubCollection.load() -> { signedIn, saveError, logOff, games: [...], badges: [...] }
 */
(function () {
  "use strict";
  const API_BASE = "https://noyvjgames.fastapicloud.dev";
  const SLUG_RE = /^[a-z0-9-]{1,64}$/;

  function lsGet(key) { try { return localStorage.getItem(key); } catch (e) { return null; } }
  function jsonOf(text) { try { return JSON.parse(text || "null"); } catch (e) { return null; } }
  async function fetchJson(url, options) {
    try {
      const res = await fetch(url, options);
      return res.ok ? await res.json() : null;
    } catch (e) {
      return null;
    }
  }
  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function played(slug) {
    const stamp = Number(lsGet("last-played:" + slug)) || 0;
    const log = jsonOf(lsGet("play-log:" + slug));
    let seconds = 0;
    let opens = 0;
    if (log && log.days && typeof log.days === "object") {
      Object.keys(log.days).forEach((k) => {
        const day = log.days[k];
        if (!day) return;
        seconds += Math.max(0, Number(day.s) || 0);
        opens += Math.max(0, Number(day.n) || 0);
      });
    }
    return { last: stamp, seconds, opened: stamp > 0 || opens > 0 || seconds > 0 };
  }

  function addBadges(into, list) {
    if (!Array.isArray(list)) return;
    list.forEach((b) => {
      if (!b || typeof b.id !== "string" || !SLUG_RE.test(b.id) || into.has(b.id)) return;
      const label = typeof b.label === "string" && b.label.trim() ? b.label.trim().slice(0, 80) : b.id;
      const when = typeof b.earned_at === "string" && /^\d{4}-\d{2}-\d{2}/.test(b.earned_at) ? b.earned_at.slice(0, 10) : "";
      into.set(b.id, { id: b.id, label, when });
    });
  }

  async function load() {
    const [hubGames, manifest] = await Promise.all([
      window.HubGames ? window.HubGames.load() : Promise.resolve([]),
      fetchJson("game-manifest.json"),
    ]);
    const withAchievements = new Set(manifest && Array.isArray(manifest.achievements) ? manifest.achievements : []);
    const list = hubGames.filter((g) => SLUG_RE.test(g.slug));

    const token = typeof hubGetBearerToken === "function" ? hubGetBearerToken() : null;
    const saves = token ? await fetchJson(API_BASE + "/users/me/saves", { headers: { Authorization: "Bearer " + token } }) : null;
    const signedIn = Array.isArray(saves);

    const earned = {};
    const hasSave = new Set();
    const badges = new Map();
    const local = jsonOf(lsGet("event_badges_v1"));
    addBadges(badges, local && local.badges);
    (signedIn ? saves : []).forEach((save) => {
      if (!save || typeof save.game_id !== "string") return;
      hasSave.add(save.game_id);
      const data = save.save_data;
      if (!data || typeof data !== "object") return;
      addBadges(badges, data.event_badges);
      if (!Array.isArray(data.achievements_earned)) return;
      const set = earned[save.game_id] || (earned[save.game_id] = new Set());
      data.achievements_earned.forEach((id) => set.add(id));
    });

    const catalogs = await Promise.all(list.map((g) => (withAchievements.has(g.slug)
      ? fetchJson("games/" + g.slug + "/achievements.json") : Promise.resolve(null))));

    const games = list.map((g, i) => {
      const all = catalogs[i] && Array.isArray(catalogs[i].achievements) ? catalogs[i].achievements : [];
      const mine = earned[g.slug] || new Set();
      const info = played(g.slug);
      return {
        slug: g.slug, name: g.name, blurb: g.blurb, href: g.href,
        achievements: all,
        earned: all.filter((a) => mine.has(a.id)),
        seconds: info.seconds,
        opened: info.opened || hasSave.has(g.slug),
      };
    });

    return {
      signedIn,
      saveError: Boolean(token) && !signedIn,
      logOff: lsGet("play-log:off") === "1",
      games,
      badges: Array.from(badges.values()),
    };
  }

  window.HubCollection = { load, fetchJson, el };
})();
