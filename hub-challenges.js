/*
 * The hub's "Challenge news" strip (TODO Z-2), loaded on index.html: the unread "a friend beat your
 * challenge" notes of a signed-in player, from GET /challenges. Signed out, with no notes, or with an
 * older or unreachable server, the strip stays hidden. Names are written with textContent.
 */
(function () {
  "use strict";
  const API_BASE = "https://noyvjgames.fastapicloud.dev";
  const section = document.getElementById("challenge-news-section");
  const list = document.getElementById("challenge-news-list");
  if (!section || !list) return;

  const token = () => { try { return localStorage.getItem("hub_bearer_token"); } catch (e) { return null; } };
  const amount = (n, unit) => n + " " + (n === 1 ? String(unit).replace(/s$/, "") : unit);

  function gameName(slug) {
    const link = document.querySelector('.review-widget[data-game-slug="' + String(slug).replace(/[^a-z0-9-]/g, "") + '"]');
    const card = link && link.closest(".title-card");
    const name = card && card.querySelector(".title-card-name");
    return name ? name.textContent.trim() : String(slug);
  }

  async function markSeen(ids) {
    try {
      await fetch(API_BASE + "/challenges/seen", {
        method: "POST",
        headers: { Authorization: "Bearer " + token(), "Content-Type": "application/json" },
        body: JSON.stringify({ ids }),
      });
    } catch (e) { /* it will show again next visit */ }
  }

  let loads = 0;

  async function load() {
    const mineId = ++loads;
    list.textContent = "";
    section.hidden = true;
    const mine = token();
    if (!mine) return;
    let notes = [];
    try {
      const res = await fetch(API_BASE + "/challenges", { headers: { Authorization: "Bearer " + mine }, cache: "no-store" });
      const data = res.ok ? await res.json() : null;
      notes = data && Array.isArray(data.notes) ? data.notes.slice(0, 5) : [];
    } catch (e) { notes = []; }
    if (token() !== mine || mineId !== loads) return;
    notes.forEach((note) => {
      const li = document.createElement("li");
      const text = document.createElement("span");
      text.textContent = note.from + " beat your " + gameName(note.game) + " challenge: " + amount(note.their_score, note.unit)
        + " to your " + amount(note.your_score, note.unit) + ". ";
      const done = document.createElement("button");
      done.type = "button";
      done.className = "hub-nav-button challenge-news-dismiss";
      done.textContent = "Dismiss";
      done.setAttribute("aria-label", "Dismiss the note from " + note.from);
      done.addEventListener("click", () => {
        li.remove();
        section.hidden = !list.children.length;
        markSeen([note.id]);
      });
      li.append(text, done);
      list.append(li);
    });
    section.hidden = !list.children.length;
  }

  load();
  // Signing in or out on the hub happens without a reload: look again (and so hide) when it does.
  const signedIn = document.getElementById("account-signed-in");
  if (signedIn) new MutationObserver(load).observe(signedIn, { attributes: true, attributeFilter: ["hidden"] });
  window.addEventListener("pageshow", (event) => { if (event.persisted) load(); });
})();
