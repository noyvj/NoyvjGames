/*
 * friends.html (TODO Y-4): the friends list. Data: GET/PUT/POST/DELETE /users/me/friends... for the
 * signed-in player only. Every name is written with textContent. There is no free text between
 * players anywhere. An older server (404) or an unreachable one only shows a short note.
 */
(function () {
  "use strict";
  const API_BASE = "https://noyvjgames.fastapicloud.dev";
  const $ = (id) => document.getElementById(id);
  let games = [];

  const token = () => { try { return typeof hubGetBearerToken === "function" ? hubGetBearerToken() : null; } catch (e) { return null; } };

  async function api(method, path, body) {
    const headers = { Authorization: "Bearer " + token() };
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
    const b = el("button", "fr-button", text);
    b.type = "button";
    if (label) b.setAttribute("aria-label", label);
    b.addEventListener("click", onClick);
    return b;
  }

  function failText(res) {
    if (res.status === 401) return "You have been signed out. Sign in on the hub and try again.";
    if (res.status === 429) return "Too many actions just now. Try again later.";
    if (res.data && typeof res.data.detail === "string" && res.status !== 404) return res.data.detail;
    if (res.status === 404 && res.data && typeof res.data.detail === "string" && res.data.detail !== "Not Found") return res.data.detail;
    return "That did not work (the server may be asleep or not updated yet).";
  }

  async function act(method, path, body, statusEl, okText) {
    const res = await api(method, path, body);
    if (statusEl) statusEl.textContent = res.ok ? okText : failText(res);
    if (res.ok) await load();
    return res;
  }

  function personRow(name, actions) {
    const li = document.createElement("li");
    const row = el("div", "fr-row");
    row.append(el("span", "fr-name", name));
    const box = el("span", "fr-actions");
    actions.forEach((a) => box.append(a));
    row.append(box);
    li.append(row);
    return li;
  }

  function daysText(n) {
    if (!n) return "No run of days at the moment.";
    return n === 1 ? "Played today or yesterday." : "Played " + n + " days in a row.";
  }

  function renderFriend(friend) {
    const path = "/users/me/friends/" + encodeURIComponent(friend.username);
    const li = personRow(friend.username, [button("Remove", "Remove " + friend.username, () => {
      if (window.confirm("Remove " + friend.username + " from your friends?")) act("DELETE", path, null, $("fr-add-status"), "Removed " + friend.username + ".");
    })]);
    if (!friend.shares) {
      li.append(el("p", "fr-line", "Not sharing activity."));
    } else {
      const last = friend.last_played;
      li.append(el("p", "fr-line", last ? "Last played " + gameName(last.game) + " on " + last.date + "." : "Nothing played yet."));
      li.append(el("p", "fr-line", daysText(friend.streak_days)));
    }
    if (friend.profile_visible) {
      const p = el("p", "fr-line");
      const a = el("a", "", "See their profile");
      a.href = "profile.html?u=" + encodeURIComponent(friend.username);
      p.append(a);
      li.append(p);
    }
    if (window.NoyvjFriendChallenges) window.NoyvjFriendChallenges.appendTo(li, friend, gameName);
    return li;
  }

  function render(data) {
    $("fr-accept").checked = Boolean(data.settings.accept_requests);
    $("fr-share").checked = Boolean(data.settings.share_activity);
    $("fr-profile").checked = Boolean(data.settings.profile_friends);

    const incoming = $("fr-incoming");
    incoming.textContent = "";
    (data.incoming || []).forEach((r) => {
      const path = "/users/me/friends/" + encodeURIComponent(r.username);
      incoming.append(personRow(r.username, [
        button("Accept", "Accept " + r.username, () => act("POST", path + "/accept", null, $("fr-add-status"), "You and " + r.username + " are friends.")),
        button("Decline", "Decline " + r.username, () => act("DELETE", path, null, $("fr-add-status"), "Declined.")),
      ]));
    });
    $("fr-incoming-card").hidden = !(data.incoming || []).length;

    const outgoing = $("fr-outgoing");
    outgoing.textContent = "";
    (data.outgoing || []).forEach((r) => {
      outgoing.append(personRow(r.username, [button("Cancel", "Cancel the request to " + r.username, () =>
        act("DELETE", "/users/me/friends/" + encodeURIComponent(r.username), null, $("fr-add-status"), "Request cancelled."))]));
    });
    $("fr-outgoing-card").hidden = !(data.outgoing || []).length;

    const list = $("fr-friends");
    list.textContent = "";
    (data.friends || []).forEach((f) => list.append(renderFriend(f)));
    $("fr-none").hidden = Boolean((data.friends || []).length);
  }

  async function load() {
    const res = await api("GET", "/users/me/friends");
    if (!res.ok || !res.data || !res.data.settings) {
      $("fr-app").hidden = true;
      $("fr-status").hidden = false;
      $("fr-status").textContent = res.status === 401 ? "You have been signed out. Sign in on the hub and try again."
        : res.status === 404 ? "Friends are not available yet: the server has not been updated."
          : "Friends could not be loaded right now. Try again in a moment.";
      return false;
    }
    $("fr-status").hidden = true;
    $("fr-app").hidden = false;
    render(res.data);
    return true;
  }

  async function start() {
    if (!token()) {
      const status = $("fr-status");
      status.textContent = "Friends need an account. ";
      const a = el("a", "", "Sign in on the hub");
      a.href = "index.html#account-section";
      status.append(a);
      return;
    }
    const loaded = window.HubGames ? window.HubGames.load() : Promise.resolve([]);
    games = (await loaded.catch(() => [])) || [];
    if ((await load()) && window.NoyvjFriendChallenges) window.NoyvjFriendChallenges.loadMine(api, gameName);
  }

  [["fr-accept", "accept_requests"], ["fr-share", "share_activity"], ["fr-profile", "profile_friends"]].forEach(([id, key]) => {
    $(id).addEventListener("change", async (event) => {
      const res = await api("PUT", "/users/me/friends/settings", { [key]: event.target.checked });
      $("fr-settings-status").textContent = res.ok ? "Saved." : failText(res);
      if (!res.ok) event.target.checked = !event.target.checked;
    });
  });
  $("fr-add-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const name = $("fr-add-name").value.trim();
    if (!name) return;
    const res = await act("POST", "/users/me/friends", { username: name }, $("fr-add-status"), "Request sent.");
    if (res.ok) {
      if (res.data && res.data.status === "friends") $("fr-add-status").textContent = "You and " + name.toLowerCase() + " are friends.";
      $("fr-add-name").value = "";
    }
  });
  start();
})();
