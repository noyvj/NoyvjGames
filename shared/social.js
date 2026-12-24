/*
 * The social cards (TODO QI-46 to QI-49), self-contained. A page asks for them with
 *   <div id="social-mount" data-parts="community,groups"></div>
 *   <script src="shared/hub-auth.js"></script> <script src="shared/social.js"></script>
 *   groups     private board groups joined with an invite code (signed in)
 *   community  one monthly bar everyone who joins fills together (the bar is shown signed out too)
 *   gifts      one keepsake a day to a friend who accepts them, and your shelf (signed in)
 *   nudges     "I am stuck on <game>" for friends, and the one-tap nudge they can send back (signed in)
 * Everything here is opt-in, nothing a player types is ever shown to another player (an invite code is the only
 * thing typed), and every name or line from the server is written with textContent. A card stays hidden when the
 * server cannot answer it (asleep or not updated yet), so the page around it is never broken.
 */
(function () {
  "use strict";
  const API_BASE = "https://noyvjgames.fastapicloud.dev";
  const mount = document.getElementById("social-mount");
  if (!mount) return;
  const wanted = String(mount.dataset.parts || "").split(",").map((p) => p.trim()).filter(Boolean);
  let games = [];

  const token = () => { try { return typeof hubGetBearerToken === "function" ? hubGetBearerToken() : null; } catch (e) { return null; } };

  async function api(method, path, body) {
    const headers = {};
    if (token()) headers.Authorization = "Bearer " + token();
    if (body) headers["Content-Type"] = "application/json";
    try {
      const res = await fetch(API_BASE + path, { method, headers, cache: "no-store", body: body ? JSON.stringify(body) : undefined });
      let data = null;
      try { data = await res.json(); } catch (e) { data = null; }
      return { ok: res.ok, status: res.status, data };
    } catch (e) {
      return { ok: false, status: 0, data: null };
    }
  }

  function failText(res) {
    if (res.status === 401) return "You have been signed out. Sign in on the hub and try again.";
    if (res.data && typeof res.data.detail === "string" && res.data.detail !== "Not Found") return res.data.detail;
    return "That did not work (the server may be asleep or not updated yet).";
  }

  function gameName(slug) {
    const found = games.find((g) => g.slug === slug);
    return found ? found.name : String(slug).replace(/-/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
  }

  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function button(text, label, onClick) {
    const b = el("button", "sc-button", text);
    b.type = "button";
    if (label) b.setAttribute("aria-label", label);
    if (onClick) b.addEventListener("click", onClick);
    return b;
  }

  function tick(text, checked) {
    const label = el("label", "sc-switch");
    const input = document.createElement("input");
    input.type = "checkbox";
    input.checked = Boolean(checked);
    label.append(input, el("span", "", text));
    return { label, input };
  }

  function card(id, title) {
    const section = el("section", "hub-card sc-card");
    section.id = id;
    section.hidden = true;
    const h = el("h2", "", title);
    h.id = id + "-h";
    section.setAttribute("aria-labelledby", h.id);
    section.append(h);
    mount.append(section);
    return section;
  }

  function statusLine() {
    const p = el("p", "settings-status sc-status");
    p.setAttribute("role", "status");
    return p;
  }

  function style() {
    const s = document.createElement("style");
    s.textContent = [
      ".sc-card[hidden], .sc-card [hidden] { display: none !important; }",
      ".sc-button { width: auto; min-height: 44px; padding: 0 1rem; font: inherit; font-size: 0.9rem; color: inherit;",
      "  background: transparent; border: 1px solid rgba(160, 175, 215, 0.55); border-radius: 8px; cursor: pointer; }",
      ".sc-button:hover { border-style: dashed; }",
      ".sc-button:disabled { opacity: 0.55; cursor: default; }",
      ".sc-switch { display: flex; gap: 0.7rem; align-items: flex-start; min-height: 44px; padding: 0.3rem 0; cursor: pointer; }",
      ".sc-switch input { flex: none; width: 1.4rem; height: 1.4rem; margin: 0.1rem 0 0; }",
      ".sc-row { display: flex; flex-wrap: wrap; gap: 0.5rem; align-items: end; margin: 0.4rem 0; }",
      ".sc-row label { display: flex; flex-direction: column; gap: 0.25rem; font-size: 0.85rem; min-width: 0; }",
      ".sc-row input, .sc-row select { min-height: 44px; min-width: 0; max-width: 100%; padding: 0 0.6rem; font: inherit; }",
      ".sc-item { border: 1px solid rgba(160, 175, 215, 0.3); border-radius: 8px; padding: 0.55rem 0.7rem; margin: 0 0 0.5rem; overflow-wrap: anywhere; }",
      ".sc-item h3 { margin: 0 0 0.25rem; font-size: 1rem; }",
      ".sc-list { list-style: none; margin: 0.3rem 0; padding: 0; font-size: 0.9rem; }",
      ".sc-list li { display: flex; flex-wrap: wrap; gap: 0.5rem; align-items: center; padding: 0.2rem 0; overflow-wrap: anywhere; }",
      ".sc-code { font-family: monospace; font-size: 1.05rem; letter-spacing: 0.05em; }",
      ".sc-bar { height: 1.1rem; border: 1px solid rgba(160, 175, 215, 0.55); border-radius: 999px; overflow: hidden; }",
      ".sc-bar > span { display: block; height: 100%; background: linear-gradient(90deg, #6f8fe0, #a9c3ff); }",
    ].join("\n");
    document.head.append(s);
  }

  // ---- QI-46: board groups ----------------------------------------------------------------
  async function groupsPart() {
    if (!token()) return;
    const section = card("sc-groups", "Board groups");
    section.append(el("p", "hub-note", "A private score table for people you give a code to. Members see each other's usernames and the scores each has posted on a game's opt-in board. You can hide your score in any group."));
    const agree = tick("I am happy for members of a group I make or join to see my username and board scores");
    const hide = tick("Hide my score from the other members");
    const make = button("Make a group", "", null);
    const joinForm = el("form", "sc-row");
    const codeLabel = el("label", "", "Invite code ");
    const code = document.createElement("input");
    code.type = "text";
    code.maxLength = 40;
    code.autocomplete = "off";
    code.spellcheck = false;
    code.setAttribute("autocapitalize", "characters");
    codeLabel.append(code);
    const join = button("Join group");
    join.type = "submit";
    joinForm.append(codeLabel, join);
    const status = statusLine();
    const list = el("div", "");
    const makeRow = el("div", "sc-row");
    makeRow.append(make);
    section.append(agree.label, hide.label, makeRow, joinForm, status, list);

    let boards = [];

    async function act(method, path, body, okText) {
      const res = await api(method, path, body);
      status.textContent = res.ok ? okText : failText(res);
      if (res.ok) await load();
      return res;
    }

    function needAgree() {
      if (agree.input.checked) return false;
      status.textContent = "Tick the first box to make or join a group.";
      agree.input.focus();
      return true;
    }

    make.addEventListener("click", () => {
      if (!needAgree()) act("POST", "/users/me/groups", { opt_in: true, hide_score: hide.input.checked }, "Group made. Give the code only to people you trust.");
    });
    joinForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (!code.value.trim() || needAgree()) return;
      const res = await act("POST", "/users/me/groups/join", { code: code.value.trim(), opt_in: true, hide_score: hide.input.checked }, "You are in.");
      if (res.ok) code.value = "";
    });

    function boardPicker(group, box) {
      if (!boards.length) return;
      const row = el("div", "sc-row");
      const label = el("label", "", "Board ");
      const select = document.createElement("select");
      boards.forEach((b, i) => {
        const opt = el("option", "", gameName(b.game_id) + ": " + b.label);
        opt.value = String(i);
        select.append(opt);
      });
      label.append(select);
      const rows = el("ol", "sc-table");
      const note = el("p", "hub-note");
      row.append(label, button("Show table", "Show the table for " + group.name, async () => {
        const b = boards[Number(select.value)];
        const res = await api("GET", "/users/me/groups/" + encodeURIComponent(group.id) + "/board/" + b.game_id + "/" + b.board);
        rows.textContent = "";
        if (!res.ok || !res.data || !Array.isArray(res.data.entries)) { note.textContent = failText(res); return; }
        res.data.entries.forEach((e) => {
          const li = el("li", "", e.username + (e.you ? " (you)" : "") + ": " + Math.round(e.score * 100) / 100 + (res.data.unit ? " " + res.data.unit : ""));
          li.value = e.rank;
          rows.append(li);
        });
        note.textContent = (res.data.entries.length ? "All members who have posted a score (" + res.data.window + ")." : "No scores here yet. A score appears once a member joins that board inside the game.")
          + (res.data.hidden ? " Your score is hidden from the others." : "");
      }));
      box.append(row, note, rows);
    }

    function renderGroup(group) {
      const base = "/users/me/groups/" + encodeURIComponent(group.id);
      const box = el("div", "sc-item");
      box.append(el("h3", "", group.name));
      if (group.owner && group.code) {
        const p = el("p", "", "Invite code: ");
        p.append(el("span", "sc-code", group.code));
        box.append(p);
      }
      const members = el("ul", "sc-list");
      group.members.forEach((m) => {
        const li = el("li", "", m.username + (m.you ? " (you)" : "") + (m.owner ? ", runs the group" : ""));
        if (group.owner && !m.you) {
          li.append(button("Remove", "Remove " + m.username + " from " + group.name, () => {
            if (window.confirm("Remove " + m.username + "? The invite code will change.")) act("DELETE", base + "/members/" + encodeURIComponent(m.username), null, "Removed. The code has changed.");
          }));
        }
        members.append(li);
      });
      box.append(members);
      const mine = tick("Hide my score in this group", group.hide_score);
      mine.input.addEventListener("change", () => act("PUT", base, { hide_score: mine.input.checked }, "Saved."));
      box.append(mine.label);
      const actions = el("div", "sc-row");
      if (group.owner) actions.append(button("New code", "New invite code for " + group.name, () => act("POST", base + "/code", null, "New code made. The old one no longer works.")));
      actions.append(button("Leave group", "Leave " + group.name, () => {
        if (window.confirm("Leave " + group.name + "?")) act("DELETE", base, null, "You left the group.");
      }));
      box.append(actions);
      boardPicker(group, box);
      return box;
    }

    async function load() {
      const res = await api("GET", "/users/me/groups");
      if (!res.ok || !res.data || !Array.isArray(res.data.groups)) return false;
      section.hidden = false;
      list.textContent = "";
      res.data.groups.forEach((g) => list.append(renderGroup(g)));
      return true;
    }

    const registry = await api("GET", "/leaderboard");
    boards = registry.ok && registry.data && Array.isArray(registry.data.boards) ? registry.data.boards : [];
    await load();
  }

  function gameSelect(labelText) {
    const label = el("label", "", labelText + " ");
    const select = document.createElement("select");
    games.forEach((g) => {
      const opt = el("option", "", g.name);
      opt.value = g.slug;
      select.append(opt);
    });
    label.append(select);
    return { label, select };
  }

  // ---- QI-47: hint nudges -----------------------------------------------------------------
  async function nudgesPart() {
    if (!token()) return;
    const section = card("sc-nudges", "Hint nudges");
    section.append(el("p", "hub-note", "Stuck on a puzzle? Say which game, and your friends can each send one nudge: a friendly tap with no words. Your friends see the game you pick, for a week."));
    const pick = gameSelect("I am stuck on");
    const ask = button("Ask my friends for a nudge");
    const row = el("div", "sc-row");
    row.append(pick.label, ask);
    const status = statusLine();
    const mine = el("ul", "sc-list");
    mine.setAttribute("aria-label", "Your requests");
    const theirs = el("ul", "sc-list");
    theirs.setAttribute("aria-label", "Friends asking for a nudge");
    section.append(row, status, mine, el("p", "hub-note", "Friends asking:"), theirs);

    async function act(method, path, body, okText) {
      const res = await api(method, path, body);
      status.textContent = res.ok ? okText : failText(res);
      if (res.ok) await load();
    }
    ask.addEventListener("click", () => act("PUT", "/users/me/nudges/wishes/" + encodeURIComponent(pick.select.value), { opt_in: true }, "Asked."));

    async function load() {
      const res = await api("GET", "/users/me/nudges");
      if (!res.ok || !res.data || !Array.isArray(res.data.wishes) || !Array.isArray(res.data.friends)) return;
      section.hidden = false;
      mine.textContent = "";
      res.data.wishes.forEach((w) => {
        const text = w.from.length
          ? gameName(w.game) + ": " + w.from.join(", ") + " sent you a nudge. Have another go, and take one step on the game's hint button if it has one."
          : gameName(w.game) + ": waiting for a nudge.";
        const li = el("li", "", text);
        li.append(button("Remove", "Remove your request for " + gameName(w.game), () => act("DELETE", "/users/me/nudges/wishes/" + encodeURIComponent(w.game), null, "Removed.")));
        mine.append(li);
      });
      theirs.textContent = "";
      res.data.friends.forEach((f) => {
        const li = el("li", "", f.username + " is stuck on " + gameName(f.game) + ".");
        const send = button(f.sent ? "Nudge sent" : "Send a nudge", "Send " + f.username + " a nudge for " + gameName(f.game), () =>
          act("POST", "/users/me/nudges", { username: f.username, game: f.game }, "Nudge sent."));
        send.disabled = Boolean(f.sent);
        li.append(send);
        theirs.append(li);
      });
      if (!res.data.friends.length) theirs.append(el("li", "", "Nobody at the moment."));
    }
    await load();
  }

  // ---- QI-48: keepsake gifts --------------------------------------------------------------
  async function giftsPart() {
    if (!token()) return;
    const section = card("sc-gifts", "Keepsakes");
    section.append(el("p", "hub-note", "Each game where you have earned something gives you its keepsake. You can give one a day to a friend who accepts them. It is only a memento: you keep yours, it unlocks nothing and nobody ever needs one."));
    const accept = tick("Let friends send me keepsakes");
    const form = el("form", "sc-row");
    const whoLabel = el("label", "", "Friend ");
    const who = document.createElement("select");
    whoLabel.append(who);
    const whatLabel = el("label", "", "Keepsake ");
    const what = document.createElement("select");
    whatLabel.append(what);
    const give = button("Give it");
    give.type = "submit";
    form.append(whoLabel, whatLabel, give);
    const note = el("p", "hub-note");
    const status = statusLine();
    const shelf = el("ul", "sc-list");
    shelf.setAttribute("aria-label", "Keepsakes you were given");
    section.append(accept.label, form, note, status, shelf);

    function render(data) {
      accept.input.checked = Boolean(data.accept_gifts);
      who.textContent = "";
      data.friends.forEach((name) => { const o = el("option", "", name); o.value = name; who.append(o); });
      what.textContent = "";
      data.keepsakes.forEach((k) => { const o = el("option", "", gameName(k.game) + ": " + k.keepsake); o.value = k.game; what.append(o); });
      form.hidden = !data.friends.length || !data.keepsakes.length || data.sent_today;
      note.textContent = data.sent_today ? "You have given today's keepsake. Another one tomorrow (UTC)."
        : !data.keepsakes.length ? "Earn something in a game and save it to your account to collect its keepsake."
          : !data.friends.length ? "None of your friends accept keepsakes yet." : "";
      shelf.textContent = "";
      data.received.forEach((g) => {
        const li = el("li", "", g.keepsake + " (" + gameName(g.game) + ") from " + g.from + ", " + g.date);
        li.append(button("Put away", "Put away " + g.keepsake + " from " + g.from, () => act("DELETE", "/users/me/gifts/" + encodeURIComponent(g.id), null, "Put away.")));
        shelf.append(li);
      });
    }

    async function act(method, path, body, okText) {
      const res = await api(method, path, body);
      status.textContent = res.ok ? okText : failText(res);
      if (res.ok && res.data && Array.isArray(res.data.received)) render(res.data);
      return res;
    }
    accept.input.addEventListener("change", async () => {
      const res = await act("PUT", "/users/me/gifts/settings", { accept_gifts: accept.input.checked }, "Saved.");
      if (!res.ok) accept.input.checked = !accept.input.checked;
    });
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      if (who.value && what.value) act("POST", "/users/me/gifts", { username: who.value, game: what.value }, "Given.");
    });

    const res = await api("GET", "/users/me/gifts");
    if (!res.ok || !res.data || !Array.isArray(res.data.received)) return;
    section.hidden = false;
    render(res.data);
  }

  // ---- QI-49: community bar ---------------------------------------------------------------
  async function communityPart() {
    const section = card("sc-community", "Community bar");
    section.append(el("p", "hub-note", "One bar for the whole site. Each day a player who joined plays a game adds one step (up to three games a day). Only the total is ever shown: no names and no ranking."));
    const text = el("p", "sc-total");
    const bar = el("div", "sc-bar");
    bar.setAttribute("role", "progressbar");
    bar.setAttribute("aria-label", "This month's community goal");
    bar.setAttribute("aria-valuemin", "0");
    const fill = el("span");
    bar.append(fill);
    const last = el("p", "hub-note");
    section.append(text, bar, last);

    async function loadBar() {
      const res = await api("GET", "/community");
      const d = res.data;
      if (!res.ok || !d || typeof d.total !== "number" || typeof d.goal !== "number") return false;
      text.textContent = d.total + " of " + d.goal + " this month." + (d.reached ? " The goal is reached. Thank you, everyone." : "");
      bar.setAttribute("aria-valuemax", String(d.goal));
      bar.setAttribute("aria-valuenow", String(Math.min(d.total, d.goal)));
      fill.style.width = Math.max(0, Math.min(100, Number(d.percent) || 0)) + "%";
      last.textContent = d.last_month && d.last_month.total ? "Last month: " + d.last_month.total + (d.last_month.reached ? ", goal reached." : ".") : "";
      section.hidden = false;
      return true;
    }
    if (!(await loadBar()) || !token()) return;

    const join = tick("Add my play days to the bar");
    const own = el("p", "hub-note");
    const status = statusLine();
    section.append(join.label, own, status);
    const show = (d) => {
      join.input.checked = Boolean(d.joined);
      own.textContent = d.joined ? "You have added " + d.mine_this_month + " this month. Only you see this number. Unticking removes what you added." : "";
    };
    const res = await api("GET", "/users/me/community");
    if (!res.ok || !res.data || typeof res.data.joined !== "boolean") { join.label.hidden = true; return; }
    show(res.data);
    join.input.addEventListener("change", async () => {
      const out = await api("PUT", "/users/me/community", { joined: join.input.checked });
      status.textContent = out.ok ? "Saved." : failText(out);
      if (out.ok && out.data) { show(out.data); loadBar(); } else join.input.checked = !join.input.checked;
    });
  }

  const PARTS = { community: communityPart, groups: groupsPart, nudges: nudgesPart, gifts: giftsPart };

  async function start() {
    style();
    const loaded = window.HubGames ? window.HubGames.load() : Promise.resolve([]);
    games = (await loaded.catch(() => [])) || [];
    for (const name of wanted) {
      if (PARTS[name]) await PARTS[name]().catch(() => {});
    }
  }
  start();
})();
