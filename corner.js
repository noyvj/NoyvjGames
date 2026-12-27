/*
 * corner.html, "Your corner" (planning/TODO-NEXT.md section PW). Totals come from this device's record
 * (shared/pw-core.js, written while you play) joined with the achievements in your account's saves when you are signed
 * in. Nothing on this page is sent anywhere apart from reading your own saves.
 *
 *   R4-PW-4   finds: unusual ways of playing (shared/pw-finds.js)
 *   R4-PW-6   the robot companion designer (shared/pw-robot.js)
 *   R4-PW-9   your account rank
 *   R4-PW-10  the lifetime counter
 *   R4-PW-28  your doodle (doodle.html) as your icon
 *   R4-PW-13  preset kind notes between friends      R4-PW-5   "played together" badges
 *   R4-PW-24  the switch for the hub's host voice
 *   R4-PW-27  people helped, counted from the care, relief and rescue games (shared/pw-care.js)
 *   R4-PW-16  completion perks: a pin for each game you are half way or all the way through, and card frames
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
    if (!token) return { earned: {}, care: {} };
    const saves = await fetchJson(API_BASE + "/users/me/saves", { headers: { Authorization: "Bearer " + token } });
    const out = { earned: {}, care: {} };
    (Array.isArray(saves) ? saves : []).forEach((save) => {
      const data = save && save.save_data;
      if (!save || !SLUG_RE.test(save.game_id) || !data) return;
      const rule = window.NoyvjCare.RULES[save.game_id];
      window.NoyvjFinds.keep(save.game_id, window.NoyvjFinds.check(save.game_id, data));      // R4-PW-4
      if (rule) out.care[save.game_id] = Math.max(out.care[save.game_id] || 0, window.NoyvjCare.count(rule, data));
      if (!Array.isArray(data.achievements_earned)) return;
      const set = out.earned[save.game_id] || (out.earned[save.game_id] = new Set());
      data.achievements_earned.forEach((id) => { if (typeof id === "string") set.add(id); });
    });
    return out;
  }

  async function build() {
    const [games, account] = await Promise.all([window.HubGames.load(), accountEarned()]);
    const list = await Promise.all(games.filter((g) => SLUG_RE.test(g.slug)).map(async (g) => {
      const mine = pw.game(g.slug);
      const earned = new Set(mine.earned);
      (account.earned[g.slug] || []).forEach((id) => earned.add(id));
      let total = mine.total;
      // The size of a game's list is only needed where there is something to compare it with.
      if (earned.size && !total) {
        const data = await fetchJson("games/" + g.slug + "/achievements.json");
        total = data && Array.isArray(data.achievements) ? data.achievements.length : 0;
      }
      const rule = window.NoyvjCare.RULES[g.slug];
      const helped = rule ? Math.max(Number(mine.care[rule.key]) || 0, account.care[g.slug] || 0) : 0;
      return Object.assign({}, g, { earned: Array.from(earned), total, actions: mine.actions, levels: mine.levels, helped });
    }));
    const sum = (key) => list.reduce((n, g) => n + (Array.isArray(g[key]) ? g[key].length : g[key]), 0);
    return { games: list, earned: sum("earned"), actions: sum("actions"), levels: sum("levels"), helped: sum("helped") };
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
    const total = model.actions + model.levels + model.earned + model.helped;
    body.appendChild(el("p", { class: "corner-big", id: "corner-total" }, fmt(total)));
    body.appendChild(el("p", {}, "things done across the site: every action you took in a game, every level finished, every achievement and every bit of help."));
    const parts = el("ul");
    [`${fmt(model.actions)} actions`, `${fmt(model.levels)} levels finished`, `${fmt(model.earned)} achievements`, `${fmt(model.helped)} acts of help`]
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

  // ---- R4-PW-4: finds ------------------------------------------------------------------------------------------------

  section("finds", "Finds", (body, model) => {
    const finds = window.NoyvjFinds;
    body.appendChild(el("p", {}, "Unusual ways of playing that some games notice, such as closing a loop without trading. They score nothing."));
    const names = Object.fromEntries(model.games.map((g) => [g.slug, g.name]));
    const list = el("ul");
    Object.entries(finds.RULES).forEach(([slug, rules]) => {
      const mine = finds.found(slug);
      const got = rules.filter((r) => mine.indexOf(r.id) >= 0);
      const item = el("li", { "data-finds": slug }, `${names[slug] || slug}: ${got.length} of ${rules.length}`);
      if (got.length) item.appendChild(el("span", {}, `. ${got.map((r) => `${r.name} (${r.what.replace(/\.$/, "")})`).join(", ")}.`));
      list.appendChild(item);
    });
    body.appendChild(list);
  });

  // ---- R4-PW-6: robot companion --------------------------------------------------------------------------------------

  const SLOT_NAMES = { head: "Head", eyes: "Eyes", top: "On top", feet: "Feet", colour: "Colour" };
  section("robot", "Robot companion", (body, model) => {
    const robot = window.NoyvjRobot;
    const saved = robot.config();
    body.appendChild(el("p", {}, "Build a small robot. It waves you back on the hub and sits on the note you leave yourself. New parts open as you collect achievements."));
    const current = saved || { show: true, head: "box", eyes: "dots", top: "aerial", feet: "wheels", colour: "teal" };
    const preview = el("div", { id: "corner-robot-preview" });
    preview.appendChild(robot.draw(current, 120));
    body.appendChild(preview);
    const row = el("div", { class: "corner-row" });
    Object.entries(robot.PARTS).forEach(([slot, parts]) => {
      const label = el("label", {}, SLOT_NAMES[slot] + " ");
      const select = el("select", { "data-slot": slot });
      parts.forEach(([id, name, need]) => {
        const option = el("option", { value: id }, model.earned >= need ? name : `${name} (${need} achievements)`);
        option.disabled = model.earned < need && current[slot] !== id;
        select.appendChild(option);
      });
      select.value = current[slot];
      select.addEventListener("change", () => {
        robot.save(Object.assign({}, current, { [slot]: select.value }));
        paintAll();
        $("corner-robot").querySelector(`[data-slot="${slot}"]`).focus();
      });
      label.appendChild(select);
      row.appendChild(label);
    });
    body.appendChild(row);
    const show = el("label", { class: "corner-check" });
    const box = el("input", { type: "checkbox", id: "corner-robot-show" });
    box.checked = Boolean(saved && saved.show);
    box.addEventListener("change", () => { robot.save(Object.assign({}, current, { show: box.checked })); paintAll(); $("corner-robot-show").focus(); });
    show.append(box, el("span", {}, "Show my robot around the site"));
    body.appendChild(show);
  });

  // ---- R4-PW-23: factions --------------------------------------------------------------------------------------------

  const FACTIONS = [
    { id: "gridkeepers", name: "Gridkeepers", mark: "GK", about: "keep the power and the circuits running",
      games: ["grid", "overclock", "hull-repair", "logic-gates", "circuit-playground", "mirror-lab", "sawmill-belt"] },
    { id: "tidewatch", name: "Tidewatch", mark: "TW", about: "watch the water, the weather and the light",
      games: ["tide", "thaw", "water-works", "lighthouse", "dead-reckoning", "aftermath", "drift"] },
    { id: "greenhands", name: "Greenhands", mark: "GH", about: "grow things and mend what was used up",
      games: ["canopy", "herd", "loop", "derelict-garden", "champ-de-mots", "salvage-yard", "sawmill-replant"] },
    { id: "archivists", name: "Archivists", mark: "AR", about: "read the files and work out what happened",
      games: ["memory-archivist", "query-the-archive", "terminal-logs", "anomaly-catalogue", "radio-decode", "lexis", "saboteur-puzzle", "evidence-hunt"] },
    { id: "starfarers", name: "Starfarers", mark: "SF", about: "fly the long routes",
      games: ["sol", "slingshot", "orbit-maths", "constellations", "zero-g-shift", "shared-station", "signal"] },
    { id: "hearth", name: "Hearth", mark: "HE", about: "look after people",
      games: ["food-bank", "station-medic", "fog-rescue", "housing-board", "robot-repair-shop", "stranded", "night-cameras"] },
  ];
  const TIERS = [[0, "Newcomer"], [5, "Member"], [20, "Trusted"], [50, "Elder"]];

  function standing(faction, model) {
    const points = model.games.filter((g) => faction.games.indexOf(g.slug) >= 0).reduce((n, g) => n + g.earned.length, 0);
    const tier = TIERS.filter(([at]) => points >= at).pop();
    return { points, tier: tier[1], next: TIERS.find(([at]) => at > points) || null };
  }

  section("factions", "Factions", (body, model) => {
    body.appendChild(el("p", {}, "Wear a faction if you like. Achievements in its games raise your standing there. Standing is counted for every faction all the time, so switching loses nothing."));
    const chosen = pw.get("faction", null);
    const names = Object.fromEntries(model.games.map((g) => [g.slug, g.name]));
    FACTIONS.forEach((faction) => {
      const mine = standing(faction, model);
      const joined = chosen === faction.id;
      const box = el("details", { "data-faction": faction.id });
      if (joined) box.open = true;
      box.appendChild(el("summary", {}, `${faction.name}${joined ? " (yours)" : ""}: ${mine.tier}, ${fmt(mine.points)} standing`));
      box.appendChild(el("p", {}, `They ${faction.about}. `
        + (mine.next ? `${mine.next[0] - mine.points} more for ${mine.next[1]}.` : "Top standing.")));
      box.appendChild(el("p", {}, "Games: " + faction.games.map((slug) => names[slug] || slug).join(", ")));
      const row = el("div", { class: "corner-row" });
      const join = el("button", { type: "button", "data-join": faction.id, "aria-pressed": String(joined) }, joined ? "Leave" : "Join");
      join.addEventListener("click", () => {
        pw.set("faction", joined ? null : faction.id);
        paintAll();
        $("corner-factions").querySelector(`[data-join="${faction.id}"]`).focus();
      });
      row.appendChild(join);
      if (joined) {
        const wear = el("button", { type: "button", "data-wear": faction.id }, "Wear its pin");
        wear.disabled = mine.points < TIERS[1][0];
        if (wear.disabled) wear.textContent = `Wear its pin (${TIERS[1][1]} standing)`;
        wear.addEventListener("click", () => {
          pw.set("pin", { slug: "faction:" + faction.id, text: faction.mark, gold: mine.points >= TIERS[3][0] });
          paintAll();
        });
        row.appendChild(wear);
      }
      box.appendChild(row);
      body.appendChild(box);
    });
  });

  // ---- R4-PW-27: people helped ----------------------------------------------------------------------------------------

  section("helped", "People helped", (body, model) => {
    body.appendChild(el("p", { class: "corner-big", id: "corner-helped-total" }, fmt(model.helped)));
    body.appendChild(el("p", {}, "Boxes packed, homes given, people led home and the like, across the games where you look after someone. It only goes up."));
    const list = el("ul");
    model.games.filter((g) => g.helped).forEach((g) => list.appendChild(el("li", {}, `${g.name}: ${fmt(g.helped)} ${window.NoyvjCare.RULES[g.slug].label}`)));
    if (list.children.length) body.appendChild(list);
    else body.appendChild(el("p", {}, "Nothing yet. Food Bank, Station Medic, Fog Rescue, the repair shop and others count here as you play."));
  });

  // ---- R4-PW-24: the host --------------------------------------------------------------------------------------------

  let hostTurn = 0;
  section("host", "The host", (body, model) => {
    body.appendChild(el("p", {}, "An optional voice on the hub that makes dry remarks about your totals. Off unless you switch it on. It never comments on you, only on the numbers."));
    const row = el("label", { class: "corner-check" });
    const box = el("input", { type: "checkbox", id: "corner-host-on" });
    box.checked = window.NoyvjHost.on();
    const sample = el("p", { id: "corner-host-line" });
    const say = () => { sample.textContent = box.checked ? window.NoyvjHost.line(model, hostTurn) : ""; };
    box.addEventListener("change", () => { window.NoyvjHost.setOn(box.checked); hostTurn += 1; say(); });
    row.append(box, el("span", {}, "Let the host talk"));
    say();
    body.append(row, sample);
  });

  // ---- R4-PW-16: completion perks ----------------------------------------------------------------------------------

  const percent = (g) => (g.total ? Math.min(100, Math.floor((g.earned.length / g.total) * 100)) : 0);
  const initials = (name) => name.replace(/[^A-Za-z0-9 ]/g, "").split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0].toUpperCase()).join("");
  const FRAME_RULES = [
    ["plain", "Plain", () => true, "always yours"],
    ["dotted", "Dotted", (half) => half >= 1, "reach half of one game"],
    ["double", "Double line", (half) => half >= 3, "reach half of three games"],
    ["gold", "Gold", (half, full) => full >= 1, "finish one game completely"],
  ];

  function perks(model) {
    const half = model.games.filter((g) => percent(g) >= 50);
    const full = model.games.filter((g) => percent(g) >= 100);
    return { half, full, frames: FRAME_RULES.filter(([, , ok]) => ok(half.length, full.length)).map(([id]) => id) };
  }

  section("perks", "Completion perks", (body, model) => {
    const mine = perks(model);
    body.appendChild(el("p", {}, `${mine.half.length} games half way or more, ${mine.full.length} finished. Half a game earns its pin, the whole game turns it gold. Wear one pin and one frame on your welcome cards.`));
    body.appendChild(el("h3", {}, "Frame"));
    const frames = el("div", { class: "corner-row", role: "group", "aria-label": "Card frame" });
    FRAME_RULES.forEach(([id, label, , how]) => {
      const open = mine.frames.indexOf(id) >= 0;
      const button = el("button", { type: "button", "data-frame-pick": id, "aria-pressed": String(pw.frame() === id) },
        open ? label : `${label} (${how})`);
      button.disabled = !open;
      button.addEventListener("click", () => { pw.set("frame", id); paintAll(); $("corner-perks").querySelector(`[data-frame-pick="${id}"]`).focus(); });
      frames.appendChild(button);
    });
    body.appendChild(frames);
    body.appendChild(el("h3", {}, "Pins"));
    if (!mine.half.length) {
      body.appendChild(el("p", {}, "No pins yet. A game gives one when you have half of its achievements."));
      return;
    }
    const pins = el("div", { class: "corner-row", role: "group", "aria-label": "Pin" });
    const worn = pw.get("pin", null);
    const wear = (pin) => { pw.set("pin", pin); paintAll(); };
    const none = el("button", { type: "button", "data-pin": "", "aria-pressed": String(!worn) }, "No pin");
    none.addEventListener("click", () => wear(null));
    pins.appendChild(none);
    mine.half.forEach((g) => {
      const gold = percent(g) >= 100;
      const button = el("button", { type: "button", "data-pin": g.slug, "aria-pressed": String(Boolean(worn && worn.slug === g.slug)) },
        `${initials(g.name)} ${g.name}${gold ? " \u2605 finished" : ""}`);
      button.addEventListener("click", () => wear({ slug: g.slug, text: initials(g.name), gold }));
      pins.appendChild(button);
    });
    body.appendChild(pins);
  });

  // R4-PW-28: your own doodle as your icon.
  function icon() {
    const png = pw.get("icon", null);
    let image = $("corner-icon");
    if (image) image.remove();
    if (typeof png !== "string" || png.indexOf("data:image/png") !== 0) return;
    image = el("img", { id: "corner-icon", src: png, alt: "Your icon", width: "72", height: "72" });
    image.style.background = "#fff";
    image.style.borderRadius = "12px";
    document.querySelector("#hub-header h1").before(image);
  }

  // ---- R4-PW-13 and R4-PW-5: friends ---------------------------------------------------------------------------------

  async function kindApi(method, path, body) {
    const token = typeof hubGetBearerToken === "function" ? hubGetBearerToken() : null;
    if (!token) return null;
    return fetchJson(API_BASE + "/users/me/kind" + path, { method, cache: "no-store",
      headers: { Authorization: "Bearer " + token, "Content-Type": "application/json" }, body: body ? JSON.stringify(body) : undefined });
  }

  let kind = null;          // the server's answer, or null when signed out or unreachable
  function keepKind(data) {
    if (!data || !data.settings) return false;
    kind = data;
    pw.set("kind", data.settings);      // games and the hub only ask the server when a switch is on
    return true;
  }

  section("friends", "Friends: kind notes and played together", (body, model) => {
    body.appendChild(el("p", {}, "Both are off until you switch them on, and both work only with accepted friends. A note is one of six set phrases, and it does not say who sent it. Nobody is ranked."));
    if (!kind) {
      const p = el("p", {}, "Sign in and add friends to use these. ");
      p.appendChild(el("a", { href: "friends.html" }, "Open the friends page"));
      body.appendChild(p);
      return;
    }
    const change = async (method, path, payload, message) => {
      const ok = keepKind(await kindApi(method, path, payload));
      if (ok) paintAll();
      $("corner-kind-status").textContent = ok ? message : "That did not work just now.";
    };
    [["accept_notes", "Take kind notes from friends"], ["play_together", "Played together: a badge when a friend and I play the same game on the same day"]]
      .forEach(([key, label]) => {
        const row = el("label", { class: "corner-check" });
        const box = el("input", { type: "checkbox", id: "corner-" + key.replace("_", "-") });
        box.checked = Boolean(kind.settings[key]);
        box.addEventListener("change", () => change("PUT", "/settings", { [key]: box.checked }, "Saved."));
        row.append(box, el("span", {}, label));
        body.appendChild(row);
      });
    body.appendChild(el("h3", {}, "Send a note"));
    if (!kind.friends.length) body.appendChild(el("p", {}, "No friend is taking notes yet."));
    kind.friends.forEach((friend) => {
      const row = el("div", { class: "corner-row", "data-friend": friend.username });
      const select = el("select", { "aria-label": "Note for " + friend.username });
      Object.entries(pw.KIND_NOTES).forEach(([id, text]) => select.appendChild(el("option", { value: id }, text)));
      const send = el("button", { type: "button" }, "Send");
      send.addEventListener("click", async () => {
        const res = await kindApi("POST", "/notes", { username: friend.username, note: select.value });
        $("corner-kind-status").textContent = res && res.sent ? `Sent to ${friend.username}.` : "That did not work just now.";
      });
      row.append(el("span", {}, friend.username), select, send);
      body.appendChild(row);
    });
    if (kind.notes.length) {
      body.appendChild(el("h3", {}, "Notes for you"));
      const list = el("ul", { id: "corner-notes" });
      kind.notes.forEach((n) => list.appendChild(el("li", {}, `A friend says: ${pw.KIND_NOTES[n.note] || ""}`)));
      const away = el("button", { type: "button", id: "corner-notes-away" }, "Put these away");
      away.addEventListener("click", () => change("DELETE", "/notes", null, "Put away."));
      body.append(list, away);
    }
    body.appendChild(el("h3", {}, "Played together badges"));
    if (!kind.badges.length) body.appendChild(el("p", {}, "None yet."));
    else {
      const list = el("ul", { id: "corner-together" });
      const names = Object.fromEntries(model.games.map((g) => [g.slug, g.name]));
      kind.badges.forEach((b) => list.appendChild(el("li", {}, `\u2665 ${names[b.game] || b.game}`)));
      body.appendChild(list);
    }
    body.appendChild(el("p", { role: "status", id: "corner-kind-status" }));
  });

  function paintAll() {
    icon();
    const host = $("corner-sections");
    host.textContent = "";
    painters.forEach((p) => {
      p.body.textContent = "";
      p.paint(p.body, window.Corner.model);
      host.appendChild(p.card);
    });
  }

  async function load() {
    const [model, friendly] = await Promise.all([build(), kindApi("GET", "")]);
    keepKind(friendly);
    window.Corner.model = model;
    paintAll();
    $("corner-status").textContent = "";
    document.body.setAttribute("data-corner-ready", "");
  }

  window.Corner = { load, section, paintAll, fmt, fetchJson, FACTIONS, model: null };
  pw.ready(load);
})();
