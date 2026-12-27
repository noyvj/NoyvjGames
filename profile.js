/*
 * profile.html (TODO Y-1): a player's public profile, and for its owner the one switch that makes it
 * public (off by default), the favourite-game picker and a share link.
 *
 *   profile.html?u=name   public view of "name" (only exists while its owner has it switched on)
 *   profile.html          your own page when signed in
 *
 * Data: GET /profiles/{name} (public, 404 for "no such player" and "not public" alike, so the page can
 * never tell a visitor whether an account exists) and, for the signed-in owner, GET/PUT
 * /users/me/profile. Everything is written with textContent. Nothing here counts or records visitors.
 */
(function () {
  "use strict";
  const API_BASE = "https://noyvjgames.fastapicloud.dev";
  const $ = (id) => document.getElementById(id);

  const FALLBACK_NAMES = {
    sol: "SOL", canopy: "Canopy", grid: "Grid", tide: "Tide", aftermath: "Aftermath", herd: "Herd",
    thaw: "Thaw", loop: "Loop", drift: "Drift", "trade-empire": "Trade Empire", continuum: "Continuum",
    "champ-de-mots": "Le Champ de Mots", signal: "Signal", lexis: "Lexis",
    "heist-committee": "Heist Committee",
    "lighthouse": "Lighthouse",
    "pocket-bazaar": "Pocket Bazaar",
    "dead-reckoning": "Dead Reckoning",
    "logic-gates": "Logic Gates",
    "robot-script": "Robot Script",
    "hull-repair": "Hull Repair",
    "station-medic": "Station Medic",
    "stranded": "Stranded",
    "evidence-hunt": "Evidence Hunt",
    "reaction-bench": "Reaction Bench",
    "rule-finder": "Rule Finder",
    "constellations": "Constellations",
    "mirror-lab": "Mirror Lab",
    "picture-grid": "Picture Grid",
    "teach-the-machine": "Teach the Machine",
    "zero-g-shift": "Zero-G Shift",
    "slingshot": "Slingshot",
    "radio-decode": "Radio Decode",
    "robot-repair-shop": "Robot Repair Shop",
    "ai-mistakes": "AI Mistakes",
    "binary-bakery": "Binary Bakery",
    "circuit-playground": "Circuit Playground",
    "last-line": "Last Line",
    "material-match": "Material Match",
    "orbit-maths": "Orbit Maths",
    "overclock": "Overclock",
    "pattern-match": "Pattern Match",
    "query-the-archive": "Query the Archive",
    "repair-the-ships-code": "Repair the Ship's Code",
    "fog-rescue": "Fog Rescue",
    "water-works": "Water Works",
    "derelict-garden": "Derelict Garden",
    "memory-archivist": "Memory Archivist",
    "anomaly-catalogue": "Anomaly Catalogue",
    "food-bank": "Food Bank",
    "housing-board": "Housing Board",
    "shared-station": "Shared Station",
    "saboteur-puzzle": "Saboteur Puzzle",
    "keep-talking": "Tern Locker",
    "undersleep": "Undersleep",
    "terminal-logs": "Terminal Logs",
    "loadout-lab": "Loadout Lab",
    "glitch-hunter": "Glitch Hunter",
    "space-museum": "Space Museum",
    "the-quiet-program": "The Quiet Program",
    "night-cameras": "Night Cameras",
    "three-sides-of-the-story": "Three Sides of the Story",
    "airlock-sorter": "Airlock Sorter",
    "salvage-yard": "Salvage Yard",
    "sonar-archive": "Sonar Archive",
    "fogwalk": "Fogwalk",
    "assembly-line": "Assembly Line",
    "orbital-postmaster": "Orbital Postmaster",
  };
  let games = [];                       // [{slug, name, href}] from the lobby page
  let ownData = null;                   // the owner's own profile data, when viewing it
  let shown = null;                     // the data on screen
  let friendSettings = null;            // the owner's friend switches, null until (unless) the server has them

  const token = () => { try { return typeof hubGetBearerToken === "function" ? hubGetBearerToken() : null; } catch (e) { return null; } };
  const authHeaders = () => (token() ? { Authorization: "Bearer " + token() } : {});

  function gameName(slug) {
    const found = games.find((g) => g.slug === slug);
    if (found) return found.name;
    if (FALLBACK_NAMES[slug]) return FALLBACK_NAMES[slug];
    return slug.replace(/-/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
  }
  function gameHref(slug) {
    const found = games.find((g) => g.slug === slug);
    return found ? found.href : "games/" + encodeURIComponent(slug) + "/index.html";
  }

  async function api(path, options) {
    try {
      const res = await fetch(API_BASE + path, Object.assign({ cache: "no-store" }, options || {}));
      let body = null;
      try { body = await res.json(); } catch (e) { body = null; }
      return { ok: res.ok, status: res.status, body };
    } catch (e) {
      return { ok: false, status: 0, body: null };
    }
  }

  function setStatus(text) { const el = $("pf-status"); el.textContent = text; el.hidden = !text; }

  function showMessage(heading, text, actions) {
    $("pf-card").hidden = true;
    $("pf-owner").hidden = true;
    $("pf-ownerbar").hidden = true;
    $("pf-message").hidden = false;
    $("pf-message-h").textContent = heading;
    $("pf-message-text").textContent = text;
    const box = $("pf-message-actions");
    box.textContent = "";
    (actions || []).forEach((a, i) => {
      if (i) box.append(" ");
      const link = document.createElement("a");
      link.href = a.href;
      link.textContent = a.label;
      box.append(link);
    });
    setStatus("");
  }

  function memberSince(iso) {
    if (!iso) return "not known";
    const date = new Date(iso + "T00:00:00Z");
    if (Number.isNaN(date.getTime())) return "not known";
    return date.toLocaleDateString(undefined, { month: "long", year: "numeric", timeZone: "UTC" });
  }

  function timeText(seconds, gameCount) {
    if (!seconds) return "none recorded yet";
    const minutes = Math.round(seconds / 60);
    const span = minutes < 90 ? minutes + " minute" + (minutes === 1 ? "" : "s")
      : "about " + Math.round(seconds / 3600) + " hour" + (Math.round(seconds / 3600) === 1 ? "" : "s");
    return span + " across " + gameCount + " game" + (gameCount === 1 ? "" : "s");
  }

  function listItem(glyph, title, sub, count, extraClass) {
    const li = document.createElement("li");
    if (extraClass) li.className = extraClass;
    const g = document.createElement("span");
    g.className = "pf-glyph";
    g.setAttribute("aria-hidden", "true");
    g.textContent = glyph;
    const main = document.createElement("span");
    main.append(title);
    if (sub) {
      const s = document.createElement("span");
      s.className = "pf-sub";
      s.textContent = sub;
      main.append(s);
    }
    li.append(g, main);
    if (count) {
      const c = document.createElement("span");
      c.className = "pf-count";
      c.textContent = count;
      li.append(c);
    }
    return li;
  }

  function emptyItem(text) {
    const li = document.createElement("li");
    li.className = "pf-empty";
    li.textContent = text;
    return li;
  }

  // AN-16: the account-wide title under the name, and the shelf of every title. An older server may
  // send no `titles`; then both stay hidden rather than showing something half-empty.
  function renderTitles(data) {
    const titles = Array.isArray(data.titles) ? data.titles.filter((t) => t && typeof t.label === "string") : [];
    const line = $("pf-title");
    const wrap = $("pf-titles-wrap");
    const shelf = $("pf-titles");
    shelf.textContent = "";
    const current = data.title && typeof data.title.label === "string" ? data.title : null;
    line.hidden = !current;
    line.textContent = current ? "Title: " + current.label : "";
    wrap.hidden = !titles.length;
    titles.forEach((t) => {
      const isCurrent = Boolean(current) && current.id === t.id;
      const sub = t.earned
        ? (isCurrent ? "Current title. " : "") + (t.detail || "")
        : "How to earn it: " + (t.detail || "");
      shelf.append(listItem(t.earned ? "✓" : "○", t.label, sub, t.earned ? "Earned" : "Not yet",
        (t.earned ? "pf-title-earned" : "pf-title-off") + (isCurrent ? " pf-title-current" : "")));
    });
  }

  // R4-PW-9: the account rank rises with the achievements across all games (shared/pw-core.js).
  const achievementTotal = (data) => (typeof data.total_achievements === "number" ? data.total_achievements
    : ((data && data.games) || []).reduce((sum, g) => sum + (Number(g.achievements) || 0), 0));
  function renderRank(data) {
    const line = $("pf-rank");
    if (!line || !window.NoyvjPW) return;
    const rank = window.NoyvjPW.rankFor(achievementTotal(data));
    line.hidden = false;
    line.textContent = `Account rank: ${rank.title} (level ${rank.level} of ${window.NoyvjPW.RANKS.length})`;
  }

  // R4-PW-28: your doodle icon, on your own page on this device only (it is never uploaded).
  function renderIcon(isOwner) {
    const old = $("pf-icon");
    if (old) old.remove();
    const png = window.NoyvjPW ? window.NoyvjPW.get("icon", null) : null;
    if (!isOwner || typeof png !== "string" || png.indexOf("data:image/png") !== 0) return;
    const image = document.createElement("img");
    image.id = "pf-icon";
    image.src = png;
    image.alt = "Your doodle icon (only you see it)";
    image.width = image.height = 72;
    image.style.background = "#fff";
    image.style.borderRadius = "12px";
    $("pf-name").before(image);
  }

  // Y-28: a progress bar per game. The total comes from the game's own achievements.json; without it
  // the row keeps just its count. The bar is drawn with borders, so it survives printing.
  async function addProgressBar(li, g) {
    if (!/^[a-z0-9-]+$/.test(g.game)) return;
    let total = 0;
    try {
      const res = await fetch("games/" + g.game + "/achievements.json");
      const data = res.ok ? await res.json() : null;
      total = data && Array.isArray(data.achievements) ? data.achievements.length : 0;
    } catch (e) { total = 0; }
    if (!total || !li.isConnected) return;
    const have = Math.max(0, Math.min(total, Number(g.achievements) || 0));
    const percent = Math.round((have / total) * 100);
    li.classList.add("pf-has-bar");
    const note = document.createElement("span");
    note.className = "pf-sub";
    note.textContent = percent + "% of the " + total + " in this game";
    const bar = document.createElement("span");
    bar.className = "pf-bar";
    bar.setAttribute("aria-hidden", "true");   // the line above says the same in words
    const fill = document.createElement("span");
    fill.className = "pf-bar-fill";
    fill.style.width = percent + "%";
    bar.append(fill);
    li.children[1].append(note, bar);
  }

  // Y-17: the owner sees the games they follow; a visitor never does.
  let followedShown = false;
  async function showFollowed(isOwner) {
    if (!isOwner) { $("pf-pins").hidden = true; followedShown = false; return; }
    if (followedShown || !window.NoyvjUpdatePins) return;
    followedShown = true;
    $("pf-pins").hidden = !(await window.NoyvjUpdatePins.renderSummary($("pf-pins-body")));
  }

  function renderCard(data, isOwner) {
    shown = data;
    $("pf-card").hidden = false;
    $("pf-message").hidden = true;
    $("pf-name").textContent = data.username;
    $("pf-what-others-see").hidden = !isOwner;
    $("pf-since").textContent = memberSince(data.member_since);
    const fav = $("pf-fav");
    if (data.favourite_game) {
      fav.textContent = "";
      const link = document.createElement("a");
      link.href = gameHref(data.favourite_game);
      link.textContent = gameName(data.favourite_game);
      fav.append(link, data.favourite_is_most_played ? " (the one played most)" : "");
    } else {
      fav.textContent = "not chosen yet";
    }
    $("pf-time").textContent = timeText(data.total_seconds, data.games_played || (data.games || []).length);
    $("pf-copy-stats").hidden = !isOwner;
    $("pf-tools-status").textContent = "";

    renderTitles(data);
    renderRank(data);
    renderIcon(isOwner);
    showFollowed(isOwner);

    const badges = $("pf-badges");
    badges.textContent = "";
    if (!data.badges.length) {
      badges.append(emptyItem(isOwner ? "No badges yet. They appear as you earn achievements, try games and play on." : "No badges yet."));
    }
    data.badges.forEach((b) => {
      const event = b.kind === "event";
      badges.append(listItem(event ? "✦" : "★", b.label, (event ? "Seasonal badge. " : "") + (b.kind === "event" ? "" : b.detail || ""), "",
        event ? "pf-badge-event" : ""));
    });

    const list = $("pf-games");
    list.textContent = "";
    if (!data.games.length) {
      list.append(emptyItem(isOwner
        ? "Nothing recorded yet. Achievement counts appear here after you play a game while signed in and it saves."
        : "No achievements recorded yet."));
    }
    data.games.forEach((g) => {
      const li = listItem("▶", "", "", g.achievements + " achievement" + (g.achievements === 1 ? "" : "s"));
      const link = document.createElement("a");
      link.href = gameHref(g.game);
      link.textContent = gameName(g.game);
      li.children[1].append(link);
      list.append(li);
      addProgressBar(li, g);
    });

    const streaks = $("pf-streaks");
    streaks.textContent = "";
    $("pf-streaks-wrap").hidden = !data.streaks.length;
    data.streaks.forEach((s) => {
      streaks.append(listItem("→", gameName(s.game), s.label.replace(/_/g, " "), String(s.value)));
    });
  }

  // ---- owner controls -----------------------------------------------------------------------
  function shareLink(username) {
    return new URL("profile.html?u=" + encodeURIComponent(username), location.href).href;
  }

  // Who can see the page. "Friends only" is private here plus a switch on the friends list, so it is
  // offered only when that list answers (an older server has none: the option stays off).
  function renderVisibility(isPublic) {
    const friendsOnly = !isPublic && friendSettings !== null && Boolean(friendSettings.profile_friends);
    $("pf-vis-public").checked = isPublic;
    $("pf-vis-private").checked = !isPublic && !friendsOnly;
    $("pf-vis-friends").checked = friendsOnly;
    $("pf-vis-friends").disabled = friendSettings === null;
    $("pf-vis-friends").parentElement.classList.toggle("pf-vis-off", friendSettings === null);
    if (friendSettings !== null) {
      $("pf-vis-friends-note").textContent = "Only players on your friends list, signed in, can open the page. Manage the list on the Friends page.";
    }
    $("pf-vis-badge").textContent = isPublic ? "Visible to anyone with your link"
      : friendsOnly ? "Visible to your friends" : "Private: only you can see this page";
    $("pf-state").textContent = isPublic ? "Your profile is public. Anyone with the link can see it."
      : friendsOnly ? "Your profile is visible to your friends only." : "Your profile is private. Only you can see this page.";
    $("pf-private-note").hidden = isPublic || friendsOnly;
    $("pf-share").hidden = !(isPublic || friendsOnly);
  }

  async function loadFriendSettings() {
    const res = await api("/users/me/friends", { headers: authHeaders() });
    friendSettings = res.ok && res.body && res.body.settings ? res.body.settings : null;
    if (ownData) renderVisibility(Boolean(ownData.is_public));
  }

  async function chooseVisibility(value) {
    if (friendSettings !== null && Boolean(friendSettings.profile_friends) !== (value === "friends")) {
      const res = await api("/users/me/friends/settings", {
        method: "PUT",
        headers: Object.assign({ "Content-Type": "application/json" }, authHeaders()),
        body: JSON.stringify({ profile_friends: value === "friends" }),
      });
      if (!res.ok || !res.body) {
        $("pf-owner-status").textContent = "That did not save (the server may be asleep). Nothing changed; try again in a moment.";
        renderOwner(ownData);
        return;
      }
      friendSettings = res.body.settings;
    }
    await putProfile({ is_public: value === "public" });
  }

  function renderOwner(data) {
    ownData = data;
    // GN-10: the owner sees their page like anyone else's, plus a "Profile settings" button that opens the controls.
    $("pf-ownerbar").hidden = false;
    $("pf-owner").hidden = $("pf-settings-toggle").getAttribute("aria-expanded") !== "true";
    const isPublic = Boolean(data.is_public);
    renderVisibility(isPublic);
    $("pf-link").value = shareLink(data.username);
    const select = $("pf-favourite");
    select.textContent = "";
    const auto = document.createElement("option");
    auto.value = "";
    auto.textContent = "The one I play most (automatic)";
    select.append(auto);
    const slugs = games.length ? games.map((g) => g.slug) : Object.keys(FALLBACK_NAMES);
    slugs.forEach((slug) => {
      const o = document.createElement("option");
      o.value = slug;
      o.textContent = gameName(slug);
      select.append(o);
    });
    if (data.favourite_game_choice && !slugs.includes(data.favourite_game_choice)) {
      const o = document.createElement("option");
      o.value = data.favourite_game_choice;
      o.textContent = gameName(data.favourite_game_choice);
      select.append(o);
    }
    select.value = data.favourite_game_choice || "";
    renderCard(data, true);
  }

  async function putProfile(body) {
    const status = $("pf-owner-status");
    status.textContent = "Saving…";
    const res = await api("/users/me/profile", {
      method: "PUT",
      headers: Object.assign({ "Content-Type": "application/json" }, authHeaders()),
      body: JSON.stringify(body),
    });
    if (!res.ok || !res.body) {
      status.textContent = res.status === 401
        ? "You have been signed out. Sign in on the hub and try again."
        : "That did not save (the server may be asleep). Nothing changed; try again in a moment.";
      renderOwner(ownData);                      // put the controls back to what is really stored
      return;
    }
    status.textContent = "Saved.";
    renderOwner(res.body);
  }

  function copyLink() {
    const input = $("pf-link");
    const status = $("pf-owner-status");
    const done = () => { status.textContent = "Link copied."; };
    const fallback = () => {
      input.focus();
      input.select();
      let ok = false;
      try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
      status.textContent = ok ? "Link copied." : "Press Ctrl or Cmd + C to copy the selected link.";
    };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(input.value).then(done, fallback);
    else fallback();
  }

  // Y-20: one plain line about the whole account, e.g. "12 games, 87 achievements, joined March 2026".
  function statsLine(data) {
    const games = (data && data.games) || [];
    const played = typeof data.games_played === "number" ? data.games_played : games.length;
    const total = typeof data.total_achievements === "number" ? data.total_achievements
      : games.reduce((sum, g) => sum + (Number(g.achievements) || 0), 0);
    const parts = [played + " game" + (played === 1 ? "" : "s"), total + " achievement" + (total === 1 ? "" : "s")];
    const since = memberSince(data.member_since);
    if (since !== "not known") parts.push("joined " + since);
    return parts.join(", ");
  }

  function copyStats() {
    if (!shown) return;
    const line = statsLine(shown);
    const status = $("pf-tools-status");
    const done = () => { status.textContent = "Copied: " + line; };
    const fallback = () => { status.textContent = "Copy this line: " + line; };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(line).then(done, fallback);
    else fallback();
  }

  // GN-7: raise the profile from the saves already on the account. Runs by itself once per device for a
  // signed-in owner (so games played before profiles existed show up) and on the button.
  async function backfill(manual) {
    const status = $("pf-owner-status");
    if (manual) status.textContent = "Looking at your saves…";
    const res = await api("/users/me/profile/backfill", { method: "POST", headers: authHeaders() });
    if (!res.ok || !res.body) {
      if (manual) status.textContent = res.status === 429 ? "Too many updates just now. Try again later." : "That did not work (the server may be asleep). Nothing changed.";
      return false;
    }
    try { localStorage.setItem("pf-backfilled:" + res.body.profile.username, "1"); } catch (e) { /* convenience */ }
    const n = (res.body.updated || []).length;
    if (n || manual) status.textContent = n
      ? "Updated " + n + " game" + (n === 1 ? "" : "s") + " from your saves."
      : "Your profile already matches your saves.";
    if (n) renderOwner(res.body.profile);
    return true;
  }

  // ---- start --------------------------------------------------------------------------------
  async function start() {
    const params = new URLSearchParams(location.search);
    const wanted = (params.get("u") || "").trim();
    const loadedGames = window.HubGames ? window.HubGames.load() : Promise.resolve([]);
    games = (await loadedGames.catch(() => [])) || [];

    let own = null;
    if (token()) {
      const res = await api("/users/me/profile", { headers: authHeaders() });
      if (res.ok && res.body) own = res.body;
    }
    if (!wanted && own) {
      try { history.replaceState(null, "", "profile.html?u=" + encodeURIComponent(own.username)); } catch (e) { /* cosmetic */ }
    }
    if (own && (!wanted || wanted.toLowerCase() === own.username.toLowerCase())) {
      setStatus("");
      document.title = own.username + " — Profile — NoyvjGames";
      renderOwner(own);
      loadFriendSettings();
      let done = null;
      try { done = localStorage.getItem("pf-backfilled:" + own.username); } catch (e) { done = null; }
      if (!done) backfill(false);
      return;
    }
    if (!wanted) {
      showMessage("Whose profile?", token()
        ? "Your profile could not be loaded right now. Try again in a moment."
        : "A profile address looks like profile.html?u=name. Sign in on the hub to see and share your own.",
        [{ href: "index.html#account-section", label: "Go to the hub to sign in" }]);
      return;
    }
    const res = await api("/profiles/" + encodeURIComponent(wanted), { headers: authHeaders() });   // signed in: friends-only pages open
    if (res.ok && res.body) {
      setStatus("");
      document.title = res.body.username + " — Profile — NoyvjGames";
      renderCard(res.body, false);
      return;
    }
    if (res.status === 404) {
      showMessage("No public profile here",
        "There is no public profile with that name. Either the player has not switched theirs on (it is private by default) or the name is wrong.",
        [{ href: "index.html", label: "Back to the games" }]);
    } else if (res.status === 429) {
      showMessage("Too many looks", "Please wait a little and try again.", []);
    } else {
      showMessage("The profile could not be loaded", "The server did not answer (it may be asleep or you may be offline). Try again in a moment.",
        [{ href: location.href, label: "Try again" }]);
    }
  }

  document.querySelectorAll('input[name="pf-vis"]').forEach((radio) => {
    radio.addEventListener("change", (event) => { if (event.target.checked) chooseVisibility(event.target.value); });
  });
  $("pf-settings-toggle").addEventListener("click", () => {
    const open = $("pf-settings-toggle").getAttribute("aria-expanded") !== "true";
    $("pf-settings-toggle").setAttribute("aria-expanded", open ? "true" : "false");
    $("pf-owner").hidden = !open;
    if (open) $("pf-owner").scrollIntoView({ block: "nearest" });
  });
  $("pf-backfill").addEventListener("click", () => backfill(true));
  $("pf-favourite").addEventListener("change", (event) => putProfile({ favourite_game: event.target.value || null }));
  $("pf-copy").addEventListener("click", copyLink);
  $("pf-copy-stats").addEventListener("click", copyStats);
  $("pf-print").addEventListener("click", () => window.print());
  start();
})();
