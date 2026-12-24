/*
 * resident.html: Ohm's page for the owner. Reads three owner notes (written by resident/sync.py on the owner's Mac)
 * with the owner's session token, the same way ideas.html reads its notes, and shows them as plain text.
 * The only writes are the owner's button answers, into the resident-owner note (which the resident only reads).
 *
 *   GET /owner/notes/resident-state  { moods, biases, memories, history, wish, ... }
 *   GET /owner/notes/resident-diary  { entries: [{ id, date, wake, text, mood }] }
 *   GET /owner/notes/resident-usage  { records: [{ kind, at, mode, calls, moves, seconds, won }] }
 *
 * Everything from the notes is put on the page with textContent (never as HTML). Unknown or malformed fields are
 * ignored, a missing note shows its own plain line, and a note that does not exist yet is the empty state.
 */
(function () {
  "use strict";
  const API = "https://noyvjgames.fastapicloud.dev";
  const TOKEN_KEY = "hub_bearer_token";
  const NOTES = { state: "resident-state", diary: "resident-diary", usage: "resident-usage", dreams: "resident-dreams", wish: "resident-wish", requests: "resident-requests", owner: "resident-owner" };
  const PAGE = 20;
  const MOODS = [
    ["boredom", "Boredom", "how much it wants a change"],
    ["curiosity", "Curiosity", "how much it wants to try something new"],
    ["attachment", "Attachment", "how fond it is of what it plays"],
  ];
  const MODE_WORDS = { daily_easy: "the easy daily", daily_hard: "the hard daily", practice: "a practice puzzle" };

  const $ = (id) => document.getElementById(id);
  let shown = PAGE;
  let diaryEntries = [];
  let wishNote = null;
  let ownerNote = null;
  let requestNote = null;
  let catalogGames = [];

  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
  }
  const isObj = (v) => v !== null && typeof v === "object" && !Array.isArray(v);
  const arr = (v) => (Array.isArray(v) ? v : []);
  const str = (v, max) => (typeof v === "string" ? v.slice(0, max || 4000) : "");
  const num = (v, fallback) => (typeof v === "number" && isFinite(v) ? v : fallback);

  function moodWord(value) {
    if (value < 0.34) return "low";
    if (value > 0.66) return "high";
    return "middling";
  }
  function strengthWord(value) {
    if (value < 0.34) return "mild";
    if (value > 0.66) return "strong";
    return "moderate";
  }

  function token() {
    try { return localStorage.getItem(TOKEN_KEY); } catch (e) { return null; }
  }

  async function loadNote(key, bearer) {
    try {
      const res = await fetch(API + "/owner/notes/" + key, { headers: { Authorization: "Bearer " + bearer }, cache: "no-store" });
      if (!res.ok) return { ok: false, reason: key + " (" + res.status + ")" };
      const body = await res.json();
      return { ok: true, value: isObj(body) && isObj(body.value) ? body.value : null };
    } catch (e) {
      return { ok: false, reason: key + " (offline)" };
    }
  }

  // ---- rendering -----------------------------------------------------------------------------------

  function renderMoods(state) {
    const list = $("moods");
    list.replaceChildren();
    const moods = isObj(state) && isObj(state.moods) ? state.moods : null;
    if (!moods) { list.appendChild(el("li", "muted", "The mood has not been synced yet.")); return; }
    for (const [key, name, meaning] of MOODS) {
      const value = Math.max(0, Math.min(1, num(moods[key], 0)));
      const pct = Math.round(value * 100);
      const li = el("li");
      const head = el("div", "mood-head");
      head.append(el("span", "mood-name", name), el("span", "mood-word", moodWord(value) + ", " + pct + " percent (" + meaning + ")"));
      const track = el("div", "track");
      track.setAttribute("role", "meter");
      track.setAttribute("aria-label", name + ": " + moodWord(value));
      track.setAttribute("aria-valuemin", "0");
      track.setAttribute("aria-valuemax", "100");
      track.setAttribute("aria-valuenow", String(pct));
      track.setAttribute("aria-valuetext", moodWord(value) + ", " + pct + " percent");
      const fill = el("div", "fill");
      fill.style.width = pct + "%";
      track.appendChild(fill);
      li.append(head, track);
      list.appendChild(li);
    }
  }

  function fact(term, content) {
    const row = el("div");
    row.appendChild(el("dt", null, term));
    const dd = el("dd");
    if (typeof content === "string") dd.textContent = content; else dd.appendChild(content);
    row.appendChild(dd);
    return row;
  }

  function renderLikes(state) {
    const box = $("likes");
    box.replaceChildren();
    const biases = isObj(state) && isObj(state.biases) ? state.biases : null;
    if (!biases) { box.appendChild(el("p", "muted", "Nothing synced yet.")); return; }
    const fav = isObj(biases.favourite) ? biases.favourite : null;
    box.appendChild(fact("Favourite", fav && fav.game ? str(fav.game, 60) + " (" + strengthWord(num(fav.strength, 0)) + ")" : "none yet"));
    const grudge = isObj(biases.grudge) ? biases.grudge : null;
    box.appendChild(fact("Grudge", grudge && grudge.label ? str(grudge.label, 160) + " (" + strengthWord(num(grudge.strength, 0)) + ")" : "none"));
    const dislikes = arr(biases.dislikes).filter((d) => isObj(d) && d.label);
    if (!dislikes.length) {
      box.appendChild(fact("Dislikes", "none"));
    } else {
      const ul = el("ul");
      for (const d of dislikes) ul.appendChild(el("li", null, str(d.label, 160) + " (" + strengthWord(num(d.strength, 0)) + ")"));
      box.appendChild(fact("Dislikes", ul));
    }
  }

  function renderUsage(usage) {
    const line = $("usage-line");
    const records = isObj(usage) ? arr(usage.records).filter((r) => isObj(r) && r.kind === "wake") : [];
    if (!records.length) { line.textContent = "No wakes logged yet."; return; }
    let calls = 0, moves = 0, seconds = 0;
    for (const r of records) { calls += num(r.calls, 0); moves += num(r.moves, 0); seconds += num(r.seconds, 0); }
    const last = records[records.length - 1];
    const when = str(last.at, 40).slice(0, 16).replace("T", " ");
    const what = [MODE_WORDS[last.mode] || str(last.mode, 40), last.won === true ? "won" : last.won === false ? "lost" : ""].filter(Boolean).join(", ");
    line.textContent = "Wakes: " + records.length + ". Calls: " + calls + ". Moves: " + moves + ". Seconds: " + (Math.round(seconds * 10) / 10) +
      ". Last wake: " + (when || "unknown") + (when ? " UTC" : "") + (what ? " (" + what + ")" : "") + ".";
  }

  function moodSnapshot(mood) {
    if (!isObj(mood)) return "";
    return "Mood then: " + MOODS.map(([key, name]) => name.toLowerCase() + " " + moodWord(num(mood[key], 0.5))).join(", ") + ".";
  }

  function renderDiary() {
    const box = $("diary");
    box.replaceChildren();
    $("diary-count").textContent = diaryEntries.length ? "(" + diaryEntries.length + (diaryEntries.length === 1 ? " entry" : " entries") + ")" : "";
    if (!diaryEntries.length) { box.appendChild(el("p", "muted", "No diary entries yet.")); $("more-diary").hidden = true; return; }
    for (const e of diaryEntries.slice(0, shown)) {
      const art = el("article", "entry");
      const h = el("h3");
      const time = el("time", null, str(e.date, 10) || "undated");
      if (/^\d{4}-\d{2}-\d{2}$/.test(str(e.date, 10))) time.setAttribute("datetime", e.date);
      h.append(time, document.createTextNode(e.wake ? ", wake " + e.wake : ""));
      art.append(h, el("p", "text", str(e.text, 4000)));
      const mood = moodSnapshot(e.mood);
      if (mood) art.appendChild(el("p", "entry-mood", mood));
      box.appendChild(art);
    }
    const more = $("more-diary");
    const left = diaryEntries.length - shown;
    more.hidden = left <= 0;
    more.textContent = "Show " + Math.min(PAGE, Math.max(left, 0)) + " older " + (Math.min(PAGE, left) === 1 ? "entry" : "entries");
  }

  function renderMemories(state) {
    const list = $("memories");
    list.replaceChildren();
    const memories = isObj(state) ? arr(state.memories).filter((m) => isObj(m) && typeof m.text === "string") : [];
    $("memory-count").textContent = memories.length ? "(" + memories.length + ")" : "";
    if (!memories.length) { list.appendChild(el("li", "muted", "No memories yet.")); return; }
    memories.sort((a, b) => (str(b.created, 40) + str(b.id, 40)).localeCompare(str(a.created, 40) + str(a.id, 40)));
    for (const m of memories) {
      const li = el("li");
      li.appendChild(document.createTextNode(str(m.text, 400)));
      const meta = [str(m.created, 10), str(m.game, 40), m.pinned ? "pinned" : ""].filter(Boolean).join(", ");
      if (meta) li.appendChild(el("span", "meta", meta));
      list.appendChild(li);
    }
  }

  function renderDreams(note) {
    const box = $("dreams");
    box.replaceChildren();
    const dreams = isObj(note) ? arr(note.dreams).filter((d) => isObj(d) && typeof d.text === "string") : [];
    $("dream-count").textContent = dreams.length ? "(" + dreams.length + ")" : "";
    if (!dreams.length) { box.appendChild(el("p", "muted", "No dreams yet.")); return; }
    for (const d of dreams.slice().reverse().slice(0, PAGE)) {
      const art = el("article", "entry");
      art.append(el("h3", null, str(d.date, 10) || "undated"), el("p", "text", str(d.text, 800)));
      const quoted = arr(d.quoted).filter((q) => isObj(q) && typeof q.text === "string");
      if (quoted.length) {
        const ul = el("ul", "quoted");
        for (const q of quoted) ul.appendChild(el("li", null, str(q.id, 12) + ": " + str(q.text, 300)));
        art.appendChild(ul);
      }
      box.appendChild(art);
    }
  }

  // ---- the owner's answers -------------------------------------------------------------------------

  const answerFor = (section, id) => {
    const map = isObj(ownerNote) && isObj(ownerNote[section]) ? ownerNote[section] : {};
    return isObj(map[id]) ? str(map[id].status, 20) : "";
  };

  function say(section, text) { $(section === "requests" ? "request-status" : "answer-status").textContent = text; }

  // Save one answer: read the note again, add this answer, write it back.
  async function sendAnswer(section, id, status, button) {
    const bearer = token();
    if (!bearer) { say(section, "You are not signed in, so the answer was not saved."); return; }
    button.disabled = true;
    say(section, "Saving…");
    try {
      const fresh = await loadNote(NOTES.owner, bearer);
      if (!fresh.ok) throw new Error(fresh.reason);
      const value = isObj(fresh.value) ? fresh.value : {};
      value.version = 1;
      if (!isObj(value[section])) value[section] = {};
      value[section][id] = { status: status, at: new Date().toISOString() };
      const res = await fetch(API + "/owner/notes/" + NOTES.owner, {
        method: "PUT", headers: { Authorization: "Bearer " + bearer, "Content-Type": "application/json" },
        body: JSON.stringify({ value: value }),
      });
      if (!res.ok) throw new Error(String(res.status));
      ownerNote = value;
      if (section === "requests") renderRequests(); else renderWishes();
      say(section, "Answer saved. Ohm reads it at its next wake with --sync.");
    } catch (e) {
      button.disabled = false;
      say(section, "The answer was not saved. Check your connection and try again.");
    }
  }

  function answerButtons(section, id, choices, subject) {
    const row = el("div", "answers");
    for (const [status, label] of choices) {
      const b = el("button", null, label);
      b.type = "button";
      b.setAttribute("aria-label", label + ": " + subject);
      b.addEventListener("click", () => sendAnswer(section, id, status, b));
      row.appendChild(b);
    }
    return row;
  }

  const STATUS_WORDS = { active: "waiting for your answer", done: "done", dismissed: "set aside", open: "waiting for your answer", approved: "approved" };

  function renderWishes() {
    const box = $("wishes-body");
    box.replaceChildren();
    const wishes = isObj(wishNote) ? arr(wishNote.wishes).filter((w) => isObj(w) && typeof w.text === "string" && typeof w.id === "string") : [];
    const current = wishes.find((w) => w.status === "active");
    if (!current) {
      box.appendChild(el("p", "muted", "No wish waiting."));
    } else {
      const art = el("article", "entry");
      art.append(el("h3", null, str(current.label, 120) || "A wish"), el("p", "text", str(current.text, 500)));
      const answered = answerFor("wishes", current.id);
      if (answered) art.appendChild(el("p", "entry-mood", "You answered: " + (STATUS_WORDS[answered] || answered) + ". Ohm has not read it yet."));
      else art.appendChild(answerButtons("wishes", current.id, [["done", "I built it"], ["dismissed", "Set it aside"]], str(current.label, 120)));
      box.appendChild(art);
    }
    const past = wishes.filter((w) => w !== current).reverse();
    if (past.length) {
      const ul = el("ul", "memories");
      for (const w of past.slice(0, PAGE)) {
        const li = el("li", null, str(w.label, 120));
        li.appendChild(el("span", "meta", [str(w.date, 10), STATUS_WORDS[w.status] || ""].filter(Boolean).join(", ")));
        ul.appendChild(li);
      }
      box.appendChild(ul);
    }
  }

  // ---- the catalogue (a public file in the repo, written by scripts/generate-resident-catalog.py) -----

  const catalogKind = (g) => (g.adapter ? "door" : g.built ? "built" : "planned");
  const KIND_WORDS = { door: "Ohm can play it", built: "built, no door yet", planned: "not built yet" };

  function renderCatalog() {
    const list = $("catalog");
    list.replaceChildren();
    const want = $("catalog-filter").value;
    const rows = catalogGames.filter((g) => want === "all" || catalogKind(g) === want);
    $("catalog-count").textContent = catalogGames.length ? "(" + catalogGames.length + ")" : "";
    if (!rows.length) { list.appendChild(el("li", "muted", catalogGames.length ? "No games in this group." : "The catalogue did not load.")); return; }
    for (const g of rows) {
      const li = el("li");
      li.append(el("strong", null, str(g.name, 80)), el("span", "meta", KIND_WORDS[catalogKind(g)]), el("div", null, str(g.pitch, 300)));
      if (g.how && g.how !== g.pitch) li.appendChild(el("div", "how", "How it plays: " + str(g.how, 300)));
      list.appendChild(li);
    }
  }

  async function loadCatalog() {
    try {
      const res = await fetch("resident/catalog.json", { cache: "no-cache" });
      const body = res.ok ? await res.json() : null;
      catalogGames = isObj(body) ? arr(body.games).filter((g) => isObj(g) && typeof g.name === "string") : [];
    } catch (e) {
      catalogGames = [];
    }
    renderCatalog();
  }

  const KIND_LABELS = { access: "Access to a game", new: "Something new", other: "Something else" };

  function renderRequests() {
    const box = $("requests-body");
    box.replaceChildren();
    const all = isObj(requestNote) ? arr(requestNote.requests).filter((r) => isObj(r) && typeof r.text === "string" && typeof r.id === "string") : [];
    const waiting = all.filter((r) => r.status === "open");
    $("request-count").textContent = waiting.length ? "(" + waiting.length + " waiting)" : "";
    if (!waiting.length) box.appendChild(el("p", "muted", "No requests waiting."));
    for (const r of waiting) {
      const art = el("article", "entry");
      const title = (KIND_LABELS[r.kind] || "Request") + (r.game_name ? ": " + str(r.game_name, 80) : "");
      art.append(el("h3", null, title), el("p", "text", str(r.text, 500)));
      const answered = answerFor("requests", r.id);
      if (answered) art.appendChild(el("p", "entry-mood", "You answered: " + (STATUS_WORDS[answered] || answered) + ". Ohm has not read it yet."));
      else art.appendChild(answerButtons("requests", r.id, [["approved", "Approve"], ["dismissed", "Dismiss"]], title));
      box.appendChild(art);
    }
    const past = all.filter((r) => r.status !== "open").reverse();
    if (past.length) {
      const ul = el("ul", "memories");
      for (const r of past.slice(0, PAGE)) {
        const li = el("li", null, str(r.text, 300));
        const what = r.game_name ? str(r.game_name, 80) : KIND_LABELS[r.kind];
        li.appendChild(el("span", "meta", [str(r.date, 10), what, r.status === "approved" ? "approved" : "dismissed"].filter(Boolean).join(", ")));
        ul.appendChild(li);
      }
      box.appendChild(ul);
    }
  }

  function sortedDiary(note) {
    const entries = isObj(note) ? arr(note.entries).filter((e) => isObj(e) && typeof e.text === "string") : [];
    return entries.sort((a, b) => {
      const ka = str(a.date, 10) + String(1000 + num(a.wake, 0)) + str(a.id, 60);
      const kb = str(b.date, 10) + String(1000 + num(b.wake, 0)) + str(b.id, 60);
      return kb.localeCompare(ka);
    });
  }

  function show(which) {
    $("empty").hidden = which !== "empty";
    $("problem").hidden = which !== "problem";
    $("content").hidden = which !== "content";
  }

  function setStatus(text) { $("status").textContent = text; }

  // ---- loading -------------------------------------------------------------------------------------

  async function load() {
    setStatus("Loading Ohm's notes…");
    const bearer = token();
    if (!bearer) {
      $("problem-text").textContent = "You are not signed in. Sign in on the hub as the owner account, then try again.";
      show("problem"); setStatus("");
      return;
    }
    const results = await Promise.all(Object.values(NOTES).map((key) => loadNote(key, bearer)));
    const [state, diary, usage, dreams, wish, requests, owner] = results;
    const failed = results.filter((r) => !r.ok).map((r) => r.reason);
    if (failed.length === results.length) {
      $("problem-text").textContent = "The server did not answer for " + failed.join(", ") + ". Nothing is shown rather than something out of date.";
      show("problem"); setStatus("");
      return;
    }
    const have = results.filter((r) => r.ok && r.value);
    if (!have.length) { show("empty"); setStatus(""); return; }

    const stateValue = state.ok ? state.value : null;
    diaryEntries = sortedDiary(diary.ok ? diary.value : null);
    shown = PAGE;
    renderMoods(stateValue);
    renderLikes(stateValue);
    renderUsage(usage.ok ? usage.value : null);
    wishNote = wish.ok ? wish.value : null;
    ownerNote = owner.ok ? owner.value : null;
    requestNote = requests.ok ? requests.value : null;
    say("wishes", "");
    say("requests", "");
    renderWishes();
    renderRequests();
    renderDreams(dreams.ok ? dreams.value : null);
    renderDiary();
    renderMemories(stateValue);
    show("content");
    const updated = stateValue && typeof stateValue.updated === "string" ? " Last state update: " + stateValue.updated.slice(0, 16).replace("T", " ") + " UTC." : "";
    setStatus(failed.length ? "Some notes could not be loaded: " + failed.join(", ") + "." : "Loaded." + updated);
  }

  function start() {
    $("refresh-btn").addEventListener("click", load);
    $("catalog-filter").addEventListener("change", renderCatalog);
    loadCatalog();
    $("retry-btn").addEventListener("click", load);
    $("more-diary").addEventListener("click", () => {
      shown += PAGE;
      renderDiary();
    });
    // The owner gate (shared/owner-gate.js) keeps the page locked until /users/me names the owner: ask for nothing private before that.
    const root = document.documentElement;
    if (!root.classList.contains("owner-locked")) { load(); return; }
    const watcher = new MutationObserver(() => {
      if (!root.classList.contains("owner-locked")) { watcher.disconnect(); load(); }
    });
    watcher.observe(root, { attributes: true, attributeFilter: ["class"] });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
