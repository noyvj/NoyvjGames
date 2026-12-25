// Page-side helpers for the harbour panels (the panels themselves are drawn by the tide_*.py modules).
(function () {
  "use strict";

  // R4-PI-3: read the newest Wikipedia summary for a specimen jar, only when asked.
  document.addEventListener("click", async (event) => {
    const button = event.target.closest && event.target.closest("[data-wiki]");
    if (!button) return;
    const out = document.getElementById("jar-live");
    if (!out) return;
    const title = button.getAttribute("data-wiki");
    out.textContent = "Reading Wikipedia...";
    try {
      const response = await fetch("https://en.wikipedia.org/api/rest_v1/page/summary/" + encodeURIComponent(title.replace(/ /g, "_")));
      if (!response.ok) throw new Error(String(response.status));
      const body = await response.json();
      out.textContent = "Latest from Wikipedia (CC BY-SA), read just now: " + body.extract;
    } catch (error) {
      out.textContent = "Could not reach Wikipedia just now; the dated text above still applies.";
    }
  });
})();

// R4-PI-8: read one friend's save by the code they gave you (read only), then hand it to the game.
(function () {
  "use strict";
  const API_BASE = "https://noyvjgames.fastapicloud.dev";

  async function load() {
    const input = document.getElementById("friend-code");
    const status = document.getElementById("friend-status");
    const python = window.pyodide && window.pyodide.globals;
    if (!input || !status || !python) return;
    const code = input.value.trim();
    if (!/^[A-Za-z0-9_-]{4,60}$/.test(code)) { status.textContent = "Type the save code your friend gave you."; return; }
    status.textContent = "Looking for that harbour...";
    try {
      const response = await fetch(API_BASE + "/saves/" + encodeURIComponent(code), { cache: "no-store" });
      if (!response.ok) { status.textContent = response.status === 404 ? "No save has that code." : "The server is busy. Try again shortly."; return; }
      const body = await response.json();
      if (body.game_id !== "tide") { status.textContent = "That code is for a different game."; return; }
      const state = python.get("runstate").state;
      const sentence = python.get("set_friend")(state, JSON.stringify(body.save_data));
      python.get("render")();
      const after = document.getElementById("friend-status");
      if (after) after.textContent = sentence;
    } catch (error) {
      status.textContent = "Could not reach the server.";
    }
  }

  document.addEventListener("click", (event) => {
    if (event.target.closest && event.target.closest("[data-friend-load]")) load();
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && event.target.id === "friend-code") { event.preventDefault(); load(); }
  });
})();
