/*
 * Y-11: "Around the site this week" in the lobby's "More for you". Lines are built here from the server's numbers
 * (GET /activity, app/activity.py): anonymous counts per game, and names only for players who switched that on.
 * Nothing is fetched until "More for you" is opened; on an older or unreachable server the section stays hidden.
 */
(function () {
  "use strict";
  const API = "https://noyvjgames.fastapicloud.dev";
  const box = document.getElementById("more-for-you");
  const section = document.getElementById("activity-section");
  if (!box || !section) return;
  const list = document.getElementById("activity-list");
  const optRow = document.getElementById("activity-opt");
  const check = document.getElementById("activity-show-name");
  const status = document.getElementById("activity-status");
  let started = false;

  const token = () => { try { return localStorage.getItem("hub_bearer_token"); } catch (e) { return null; } };

  function api(path, options) {
    const o = options || {};
    const headers = {};
    if (o.body) headers["Content-Type"] = "application/json";
    if (o.auth) headers.Authorization = "Bearer " + token();
    return fetch(API + path, { method: o.method || "GET", headers, body: o.body ? JSON.stringify(o.body) : undefined })
      .then((res) => (res.ok ? res.json() : null))
      .catch(() => null);
  }

  // Only games on the lobby are named; a line about anything else is dropped.
  function gameNames() {
    const names = {};
    document.querySelectorAll(".title-card").forEach((card) => {
      const widget = card.querySelector(".review-widget");
      const name = card.querySelector(".title-card-name");
      if (widget && name) names[widget.dataset.gameSlug] = name.textContent.trim();
    });
    return names;
  }

  function render(data) {
    const names = gameNames();
    list.textContent = "";
    data.lines.forEach((line) => {
      const game = line && names[line.game];
      if (!game) return;
      const li = document.createElement("li");
      if (line.kind === "saves" && Number.isInteger(line.count)) {
        li.textContent = line.count + " saved games of " + game + " were played.";
      } else if (line.kind === "player" && typeof line.username === "string" && Number.isInteger(line.achievements)) {
        const who = document.createElement(line.profile ? "a" : "span");
        who.textContent = line.username;
        if (line.profile) who.href = "profile.html?u=" + encodeURIComponent(line.username);
        const n = line.achievements;
        li.append(who, " played " + game + " on " + String(line.day).slice(0, 10) + (n ? ", " + n + (n === 1 ? " achievement" : " achievements") + " so far." : "."));
      } else {
        return;
      }
      list.append(li);
    });
    if (!list.children.length) {
      const li = document.createElement("li");
      li.textContent = "Nothing to show yet this week.";
      list.append(li);
    }
  }

  async function refresh() {
    const data = await api("/activity");
    if (!data || !Array.isArray(data.lines)) return false;
    render(data);
    section.hidden = false;
    return true;
  }

  async function start() {
    if (started) return;
    started = true;
    if (!(await refresh())) return;
    if (!token()) return;
    const mine = await api("/users/me/activity", { auth: true });
    if (!mine || typeof mine.show_username !== "boolean") return;
    check.checked = mine.show_username;
    optRow.hidden = false;
  }

  check.addEventListener("change", async () => {
    const wanted = check.checked;
    const saved = await api("/users/me/activity", { method: "PUT", auth: true, body: { show_username: wanted } });
    if (!saved) {
      check.checked = !wanted;
      status.textContent = "That did not save. Try again later.";
      return;
    }
    status.textContent = wanted ? "Your name can now appear here." : "Your name will not appear here.";
    refresh();
  });

  box.addEventListener("toggle", () => { if (box.open) start(); });
  if (box.open) start();
})();
