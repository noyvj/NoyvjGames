/*
 * "Tell me when this game updates" (TODO Y-17), for signed-in players only. No push and no email: the
 * followed games live on the account (GET/PUT /users/me/pins) and the pages work out what is new from
 * each game's own changelog.json, the same file and "newest date seen" idea as whats-new-banner.js.
 *
 * Include on a hub page after shared/hub-auth.js. What appears depends on what the page holds:
 *   <span id="pins-badge"> / <span id="pins-nav-badge">  a count beside the What's New link (index.html)
 *   <div data-update-pins="picker">   follow and unfollow games, with what is new (whats-new.html; looking
 *                                     here counts as having seen it). Needs hub-games.js for the names.
 *   NoyvjUpdatePins.renderSummary(element)   the followed games with NEW marks (the profile page)
 *
 * A game counts as updated when its newest changelog date is later than the day it was followed, the
 * newest entry the game's own banner showed (whats-new-seen:<slug>) and the last time it was seen here
 * (update-pin-seen:<slug>). Signed out, or with an older server, nothing appears. textContent only.
 */
(function () {
  "use strict";
  if (window.NoyvjUpdatePins) return;

  const API_BASE = "https://noyvjgames.fastapicloud.dev";
  const SLUG_RE = /^[a-z0-9][a-z0-9-]{0,63}$/;
  const ROOT_URL = new URL("../", (document.currentScript && document.currentScript.src) || location.href).href;

  const token = () => { try { return localStorage.getItem("hub_bearer_token"); } catch (e) { return null; } };
  const lsGet = (key) => { try { return localStorage.getItem(key) || ""; } catch (e) { return ""; } };
  const lsSet = (key, value) => { try { localStorage.setItem(key, value); } catch (e) { /* convenience only */ } };

  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  async function api(method, body) {
    const mine = token();
    if (!mine) return null;
    const headers = { Authorization: "Bearer " + mine };
    if (body) headers["Content-Type"] = "application/json";
    try {
      const res = await fetch(API_BASE + "/users/me/pins", { method, headers, cache: "no-store", body: body ? JSON.stringify(body) : undefined });
      const data = res.ok ? await res.json() : null;
      return data && data.pins && typeof data.pins === "object" && token() === mine ? data.pins : null;
    } catch (e) {
      return null;
    }
  }

  async function newestEntry(slug) {
    try {
      const res = await fetch(ROOT_URL + "games/" + slug + "/changelog.json");
      const data = res.ok ? await res.json() : null;
      const list = Array.isArray(data) ? data : (data && Array.isArray(data.changelog) ? data.changelog : []);
      return list.reduce((newest, item) => (item && typeof item.date === "string" && item.date > newest ? item.date : newest), "");
    } catch (e) {
      return "";
    }
  }

  // [{slug, newest, fresh}] for the followed games, updated ones first.
  async function status(pins) {
    const slugs = Object.keys(pins).filter((slug) => SLUG_RE.test(slug));
    const rows = await Promise.all(slugs.map(async (slug) => {
      const newest = await newestEntry(slug);
      const seen = [pins[slug], lsGet("whats-new-seen:" + slug), lsGet("update-pin-seen:" + slug)].sort().pop();
      return { slug, newest, fresh: Boolean(newest) && newest > seen };
    }));
    return rows.sort((a, b) => (Number(b.fresh) - Number(a.fresh)) || a.slug.localeCompare(b.slug));
  }

  function markSeen(row) { if (row.newest) lsSet("update-pin-seen:" + row.slug, row.newest); }

  async function names() {
    const games = window.HubGames ? await window.HubGames.load().catch(() => []) : [];
    return games || [];
  }

  function nameOf(games, slug) {
    const found = games.find((g) => g.slug === slug);
    if (found) return found.name;
    return slug.split("-").map((w) => w.charAt(0).toUpperCase() + w.slice(1)).join(" ");
  }

  function gameLink(row, games) {
    const a = el("a", "", nameOf(games, row.slug));
    a.href = ROOT_URL + "games/" + row.slug + "/index.html";
    a.addEventListener("click", () => markSeen(row));
    return a;
  }

  function rowLine(row, games) {
    const li = el("li");
    li.append(gameLink(row, games));
    if (row.fresh) li.append(" ", el("strong", "nav-badge", "New"), " updated " + row.newest);
    else if (row.newest) li.append(" last updated " + row.newest);
    return li;
  }

  async function renderSummary(container) {
    container.textContent = "";
    const pins = await api("GET");
    if (!pins) return false;
    const rows = await status(pins);
    const games = await names();
    const list = el("ul", "update-pins-list");
    rows.forEach((row) => list.append(rowLine(row, games)));
    if (!rows.length) container.append(el("p", "hub-note", "You are not following any game yet."));
    else container.append(list);
    const manage = el("a", "", "Choose games on What's New");
    manage.href = ROOT_URL + "whats-new.html#followed";
    const p = el("p");
    p.append(manage);
    container.append(p);
    return true;
  }

  async function renderPicker(container) {
    let pins = await api("GET");
    if (!pins) return;
    const games = await names();
    const host = container.closest("[data-update-pins-card]") || container;

    async function draw(message) {
      const rows = await status(pins);
      container.textContent = "";
      if (rows.length) {
        const list = el("ul", "update-pins-list");
        rows.forEach((row) => list.append(rowLine(row, games)));
        container.append(list);
        rows.forEach(markSeen);          // looking here is seeing it
      } else {
        container.append(el("p", "hub-note", "Follow a game and a mark appears here and beside the What's New link when it changes. No emails and no notifications."));
      }
      const details = el("details");
      details.append(el("summary", "", "Choose games to follow"));
      details.open = Boolean(message);
      const box = el("div", "update-pins-grid");
      games.filter((g) => SLUG_RE.test(g.slug)).forEach((g) => {
        const label = el("label", "update-pins-choice");
        const input = el("input");
        input.type = "checkbox";
        input.value = g.slug;
        input.checked = Object.prototype.hasOwnProperty.call(pins, g.slug);
        input.addEventListener("change", async () => {
          input.disabled = true;
          const next = await api("PUT", { game: g.slug, pinned: input.checked });
          if (!next) {
            input.disabled = false;
            input.checked = !input.checked;
            status_.textContent = "Could not save that just now.";
            return;
          }
          pins = next;
          if (input.checked) markSeen({ slug: g.slug, newest: await newestEntry(g.slug) });   // only later changes count
          await draw((input.checked ? "Following " : "No longer following ") + g.name + ".");
          const again = container.querySelector('input[value="' + g.slug + '"]');
          if (again) again.focus();
        });
        label.append(input, el("span", "", g.name));
        box.append(label);
      });
      const status_ = el("p", "settings-status", message || "");
      status_.setAttribute("role", "status");
      details.append(box);
      container.append(details, status_);
    }

    await draw("");
    host.hidden = false;
    if (location.hash === "#followed") host.scrollIntoView();
  }

  async function paintBadges(badges) {
    const pins = await api("GET");
    const count = pins ? (await status(pins)).filter((row) => row.fresh).length : 0;
    badges.forEach((badge) => {
      badge.textContent = "";
      badge.hidden = !count;
      if (!count) return;
      const label = count + " followed game" + (count === 1 ? "" : "s") + " updated";
      badge.title = label;
      const short = el("span", "", "★" + count);
      short.setAttribute("aria-hidden", "true");
      badge.append(short, el("span", "visually-hidden", ", " + label));
    });
  }

  function start() {
    const badges = ["pins-badge", "pins-nav-badge"].map((id) => document.getElementById(id)).filter(Boolean);
    if (badges.length) {
      paintBadges(badges);
      // Signing in or out on the hub happens without a reload.
      const signedIn = document.getElementById("account-signed-in");
      if (signedIn) new MutationObserver(() => paintBadges(badges)).observe(signedIn, { attributes: true, attributeFilter: ["hidden"] });
    }
    const picker = document.querySelector('[data-update-pins="picker"]');
    if (picker) renderPicker(picker);
  }

  window.NoyvjUpdatePins = { renderSummary, status };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
