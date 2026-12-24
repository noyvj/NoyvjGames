/*
 * Site Codex (codex.html, QI-42): one notebook, one chapter per game, that fills as you play.
 *
 * A chapter's entries are only things already written down elsewhere on the site, never new claims:
 *   1. the game itself (its name and one-line description from the lobby), then
 *   2. one entry per line of games/<slug>/sources.json under "research" (facts and data the game
 *      used) and "inspiration" (what its ideas grew from). Tool credits ("other") are left out.
 *
 * Filling rule (also printed on the page):
 *   * a chapter opens the first time you play the game;
 *   * then one more entry for every 5 minutes of play this browser has counted, or, signed in, the same
 *     share of the chapter as the share of that game's achievements you have earned, whichever is more.
 * A filled entry never empties again: the count per game is remembered in localStorage["codex-filled:v1"].
 */
(function () {
  "use strict";
  const SECONDS_PER_ENTRY = 300;
  const STORE_KEY = "codex-filled:v1";
  const KINDS = { game: "The game", research: "Fact source", inspiration: "Inspiration" };
  const el = window.HubCollection.el;

  const summaryEl = document.getElementById("codex-summary");
  const meterEl = document.getElementById("codex-meter");
  const noteEl = document.getElementById("codex-note");
  const controlsEl = document.getElementById("codex-controls");
  const listEl = document.getElementById("codex-chapters");
  let chapters = [];
  let show = "all";

  function str(v) { return typeof v === "string" ? v.trim() : ""; }
  function httpsUrl(v) {
    try {
      const u = new URL(str(v));
      return u.protocol === "https:" ? u.href : "";
    } catch (e) { return ""; }
  }

  function entriesFor(game, sources) {
    const out = [{ kind: "game", title: game.name, note: game.blurb }];
    ["research", "inspiration"].forEach((kind) => {
      const items = sources && Array.isArray(sources[kind]) ? sources[kind] : [];
      items.forEach((item) => {
        if (!item || !str(item.title)) return;
        out.push({ kind, title: str(item.title), by: str(item.by), note: str(item.note), url: httpsUrl(item.url) });
      });
    });
    return out;
  }

  // How many of a chapter's entries today's record earns (before what is already remembered).
  function earnedEntries(game, total) {
    if (!game.opened) return 0;
    const extra = total - 1;
    const byTime = Math.floor(game.seconds / SECONDS_PER_ENTRY);
    const share = game.achievements.length ? game.earned.length / game.achievements.length : 0;
    const byAchievements = Math.ceil(extra * share - 1e-9);
    return 1 + Math.min(extra, Math.max(byTime, byAchievements));
  }

  function readStore() {
    try {
      const parsed = JSON.parse(localStorage.getItem(STORE_KEY) || "null");
      return parsed && typeof parsed === "object" && !Array.isArray(parsed) ? parsed : {};
    } catch (e) { return {}; }
  }
  function writeStore(store) {
    try { localStorage.setItem(STORE_KEY, JSON.stringify(store)); } catch (e) { /* kept for this visit only */ }
  }

  async function recordsPlay(slug) {
    try {
      const res = await fetch("games/" + slug + "/index.html");
      return !res.ok || (await res.text()).indexOf("shared/last-played.js") >= 0;
    } catch (e) { return true; }
  }

  // What the next locked entry needs, in words.
  function nextHint(chapter, data, records) {
    const game = chapter.game;
    if (chapter.filled === 0) {
      return records ? "Play " + game.name + " once to open this chapter."
        : "This game does not record play yet: sign in and save it once to open this chapter.";
    }
    const extra = chapter.entries.length - 1;
    const wanted = chapter.filled; // the next one is the wanted-th entry after the first
    const ways = [];
    if (!data.logOff && records) {
      const minutes = Math.max(1, Math.ceil((wanted * SECONDS_PER_ENTRY - game.seconds) / 60));
      ways.push("about " + minutes + " more minute" + (minutes === 1 ? "" : "s") + " of play");
    }
    const total = game.achievements.length;
    if (total) {
      const needed = Math.floor((wanted - 1) * total / extra + 1e-9) + 1 - game.earned.length;
      if (needed > 0) ways.push(needed + " more achievement" + (needed === 1 ? "" : "s") + (data.signedIn ? "" : " (signed in)"));
    }
    return ways.length ? "Next entry: " + ways.join(", or ") + "." : "";
  }

  function bar(filled, total) {
    const wrap = el("span", "col-bar");
    wrap.setAttribute("aria-hidden", "true");
    const fill = el("span", "col-bar-fill");
    fill.style.width = (total ? filled / total * 100 : 0) + "%";
    wrap.appendChild(fill);
    return wrap;
  }

  function renderChapter(chapter, data) {
    const { game, entries, filled } = chapter;
    const li = el("li");
    const details = el("details", "codex-chapter");
    details.id = game.slug;
    details.dataset.filled = String(filled);
    details.dataset.total = String(entries.length);
    const summary = el("summary");
    summary.appendChild(el("span", "codex-chapter-name", game.name));
    summary.appendChild(el("span", "codex-chapter-count", filled === entries.length
      ? "Full: " + filled + " of " + entries.length : filled + " of " + entries.length + " entries"));
    summary.appendChild(bar(filled, entries.length));
    details.appendChild(summary);

    // The body is built when the chapter is first opened: fifty chapters of text are a lot of page.
    let built = false;
    details.addEventListener("toggle", () => {
      if (!details.open || built) return;
      built = true;
      const list = el("ul", "codex-entries");
      entries.slice(0, filled).forEach((entry) => {
        const item = el("li", "codex-entry codex-entry--" + entry.kind);
        item.appendChild(el("span", "codex-kind", KINDS[entry.kind]));
        item.appendChild(el("strong", "codex-title", entry.title));
        if (entry.by) item.appendChild(el("span", "codex-by", entry.by));
        if (entry.note) item.appendChild(el("p", "codex-text", entry.note));
        if (entry.url) {
          const link = el("a", "codex-link", "Read the source");
          link.href = entry.url;
          link.target = "_blank";
          link.rel = "noopener noreferrer";
          link.setAttribute("aria-label", "Read the source: " + entry.title + " (opens in a new tab)");
          item.appendChild(link);
        }
        list.appendChild(item);
      });
      if (filled) details.appendChild(list);
      const left = entries.length - filled;
      if (left) {
        const locked = el("p", "codex-locked");
        const count = left + (left === 1 ? " entry" : " entries") + " still to fill. ";
        locked.textContent = count;
        details.appendChild(locked);
        // Only the game's own page can say whether its play time is recorded, so it is asked before a hint
        // promises that more minutes will help.
        recordsPlay(game.slug).then((records) => { locked.textContent = count + nextHint(chapter, data, records); });
      }
      const links = el("p", "codex-links");
      const play = el("a", "", "Open " + game.name);
      play.href = game.href;
      const sources = el("a", "", "All its sources");
      sources.href = "sources.html?game=" + game.slug;
      sources.setAttribute("aria-label", "All sources for " + game.name);
      links.append(play, sources);
      details.appendChild(links);
    });
    li.appendChild(details);
    return li;
  }

  function render(data) {
    const open = new Set(Array.from(listEl.querySelectorAll("details[open]")).map((d) => d.id));
    listEl.textContent = "";
    const visible = chapters.filter((c) => show === "all" || (show === "started" ? c.filled > 0 : c.filled === 0));
    visible.forEach((c) => {
      const li = renderChapter(c, data);
      listEl.appendChild(li);
      if (open.has(c.game.slug)) li.firstChild.open = true;
    });
    if (!visible.length) {
      listEl.appendChild(el("li", "col-empty", show === "started"
        ? "No chapter is open yet. Play any game and its chapter opens here."
        : "Every chapter is open."));
    }
    controlsEl.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.show === show)));
  }

  async function main() {
    const data = await window.HubCollection.load();
    if (!data.games.length) {
      summaryEl.textContent = "The list of games could not be read right now. Try again in a moment.";
      return;
    }
    const sources = await Promise.all(data.games.map((g) => window.HubCollection.fetchJson("games/" + g.slug + "/sources.json")));
    const store = readStore();
    chapters = data.games.map((game, i) => {
      const entries = entriesFor(game, sources[i]);
      const remembered = Math.max(0, Math.floor(Number(store[game.slug]) || 0));
      const filled = Math.min(entries.length, Math.max(remembered, earnedEntries(game, entries.length)));
      if (filled) store[game.slug] = Math.max(remembered, filled);
      return { game, entries, filled, order: i };
    });
    writeStore(store);
    chapters.sort((a, b) => ((b.filled > 0) - (a.filled > 0)) || a.order - b.order);

    const filled = chapters.reduce((s, c) => s + c.filled, 0);
    const total = chapters.reduce((s, c) => s + c.entries.length, 0);
    const started = chapters.filter((c) => c.filled > 0).length;
    const pct = Math.floor(filled / total * 100);
    const pctText = filled && !pct ? "less than 1%" : pct + "%";
    summaryEl.textContent = filled + " of " + total + " entries filled (" + pctText + "), " + started + " of " + chapters.length + " chapters open.";
    meterEl.hidden = false;
    meterEl.setAttribute("aria-valuenow", String(pct));
    meterEl.setAttribute("aria-valuetext", filled + " of " + total + " entries");
    meterEl.firstElementChild.style.width = (filled / total * 100) + "%";

    let note = "A chapter opens the first time you play its game. After that it gains one entry for every 5 minutes you play, " +
      "or keeps pace with your achievements in that game, whichever is further on.";
    if (data.saveError) note += " Your saves could not be read just now, so only this browser's record counts.";
    else if (!data.signedIn) note += " You are not signed in, so only this browser's record counts.";
    if (data.logOff) note += " Play time is switched off on My Stats, so minutes are not being counted.";
    noteEl.textContent = note;
    controlsEl.hidden = false;
    render(data);
    controlsEl.querySelectorAll("button").forEach((b) => {
      b.addEventListener("click", () => { show = b.dataset.show; render(data); });
    });
    if (location.hash) {
      const target = document.getElementById(location.hash.slice(1));
      if (target && target.tagName === "DETAILS") { target.open = true; target.scrollIntoView(); }
    }
  }

  main();
})();
