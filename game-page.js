/*
 * The live half of a per-game info page (game/<slug>/, TODO Y-6): the average rating, your own progress from your
 * account's newest save of this game, and the achievements most players have earned. Everything else on the page is
 * already in the HTML, so with no backend it still reads well and each box says what it could not load.
 */
(function () {
  "use strict";
  const API = "https://noyvjgames.fastapicloud.dev";
  const dataEl = document.getElementById("game-data");
  if (!dataEl) return;
  const data = JSON.parse(dataEl.textContent);
  const byId = new Map(data.achievements.map((a) => [a.id, a]));
  const $ = (id) => document.getElementById(id);
  let mine = null;      // Set of the ids this visitor has earned, when known
  let rarity = null;    // {id: {earned_pct}} from the community stats, when there are enough saves

  async function getJson(path, options) {
    const res = await fetch(API + path, options);
    if (!res.ok) throw new Error("status " + res.status);
    return res.json();
  }

  async function loadRating() {
    const out = $("game-rating");
    try {
      const body = await getJson("/ratings-summary");
      const entry = body && body.games && body.games[data.slug];
      const count = entry ? Number(entry.count) : 0;
      out.textContent = count > 0
        ? "★ " + Number(entry.average).toFixed(1) + " out of 5, from " + count + (count === 1 ? " rating." : " ratings.")
        : "No ratings yet. You could be the first.";
    } catch (e) {
      out.textContent = "The rating is not available right now.";
    }
  }

  function renderTop() {
    const list = $("game-top");
    const note = $("game-top-note");
    let ids = data.achievements.map((a) => a.id);
    if (rarity) {
      const known = ids.filter((id) => rarity[id]);
      if (known.length) {
        known.sort((a, b) => rarity[b].earned_pct - rarity[a].earned_pct);
        ids = known.concat(ids.filter((id) => !rarity[id]));
        note.textContent = "Most earned first, across players' saves.";
      }
    }
    list.textContent = "";
    ids.slice(0, data.top).forEach((id) => {
      const a = byId.get(id);
      const li = document.createElement("li");
      li.setAttribute("data-achievement-id", id);
      const add = (tag, cls, text) => {
        const node = document.createElement(tag);
        if (cls) node.className = cls;
        node.textContent = text;
        li.appendChild(node);
      };
      add("strong", "", a.label);
      add("span", "", a.description);
      if (rarity && rarity[id]) add("span", "game-page-rarity", Math.round(rarity[id].earned_pct) + "% of saves have this");
      if (mine && mine.has(id)) add("span", "game-page-earned", "✓ You have this");
      list.appendChild(li);
    });
  }

  async function loadRarity() {
    try {
      const body = await getJson("/stats/games/" + encodeURIComponent(data.slug));
      if (body && !body.suppressed && body.achievements) {
        rarity = body.achievements;
        renderTop();
      } else {
        $("game-top-note").textContent = "Not enough saves yet to say which are earned most.";
      }
    } catch (e) {
      $("game-top-note").textContent = "How many players earned each one is not available right now.";
    }
  }

  async function loadProgress() {
    let token = null;
    try { token = typeof hubGetBearerToken === "function" ? hubGetBearerToken() : null; } catch (e) { token = null; }
    if (!token) return;
    const out = $("game-progress");
    out.textContent = "Loading your progress…";
    try {
      const saves = await getJson("/users/me/saves", { headers: hubAuthHeaders() });
      let newest = null;
      let when = -1;
      (Array.isArray(saves) ? saves : []).forEach((save) => {
        if (!save || save.game_id !== data.slug) return;
        const list = save.save_data && save.save_data.achievements_earned;
        if (!Array.isArray(list)) return;
        const time = new Date(save.updated_at || save.created_at).getTime() || 0;
        if (time > when) { when = time; newest = list; }
      });
      mine = new Set((newest || []).filter((id) => byId.has(id)));
      const total = data.achievements.length;
      const percent = total ? Math.floor((100 * mine.size) / total) : 0;
      out.textContent = newest
        ? "You have completed " + percent + "%: " + mine.size + " of " + total + " achievements."
        : "Your account has no save of this game yet.";
      const bar = $("game-progress-bar");
      bar.value = mine.size;
      bar.hidden = !newest;
      bar.setAttribute("aria-label", out.textContent);
      renderTop();
    } catch (e) {
      out.textContent = "Your progress is not available right now.";
    }
  }

  loadRating();
  loadRarity();
  loadProgress();
})();
