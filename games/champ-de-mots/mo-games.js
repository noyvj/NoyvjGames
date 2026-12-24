// Phone minigame lobby: one large card per minigame, each with its best score on this device (games without points show
// how many right answers you have given in them). Fills the Games tab of mo-tabs.js.
(function () {
  "use strict";
  const api = window.ChampUI;
  const KEY = "champ-best-scores";
  const LEDGER = { gg: "gendergarden" }; // panels whose practice-ledger name differs
  const GAMES = [
    ["blitz", "⚡", "Greetings and basics, against the clock"], ["sprint", "🏃", "Passé composé in 60 seconds"],
    ["racer", "🏁", "Race the rival with verbs"], ["boutique", "👗", "Serve clothes and colours"], ["cafe", "☕", "Take café orders"],
    ["pairs", "🧩", "Match French and English"], ["gaps", "🕳️", "Fill the grammar gap"], ["listenpick", "🎧", "Hear it, pick it"],
    ["wordorder", "🔀", "Put the words in order"], ["amis", "🎭", "Spot the false friends"],
    ["gg", "🌷", "Sort nouns into le and la beds"], ["remix", "🔁", "Tutorial formats, your weeks"],
    ["pinball", "🎱", "Send nouns to le, la, les, lui, en, y"],
    ["semmap", "🗺️", "Each week a town, lit by your games"], ["crossword", "✏️", "Today's mots croisés"],
    ["market", "🧺", "Market day"], ["village", "🏘️", "Village requests"], ["voyage", "⛵", "A voyage"],
  ];

  const read = () => { try { return JSON.parse(localStorage.getItem(KEY) || "{}") || {}; } catch (e) { return {}; } };

  function record(game, value) {
    const best = read();
    if (!(value > (best[game] || 0))) return;
    best[game] = value;
    try { localStorage.setItem(KEY, JSON.stringify(best)); } catch (e) { /* this visit only */ }
  }

  // Every timed game writes "Score: N" into its own display; remember the highest.
  function watch() {
    GAMES.forEach(([key]) => {
      const display = document.getElementById(key + "-score-display");
      if (!display) return;
      new MutationObserver(() => {
        const found = /Score:\s*(\d+)/.exec(display.textContent || "");
        if (found) record(key, Number(found[1]));
      }).observe(display, { childList: true, characterData: true, subtree: true });
    });
  }

  function lobby(grid, press) {
    const best = read(), ledger = api.json("desk_ledger");
    GAMES.forEach(([key, icon, what]) => {
      const toggle = document.getElementById(key + "-toggle-button");
      if (!toggle) return;
      const card = api.button("", () => press(toggle.id, key + "-panel"), "champ-game-card");
      card.dataset.for = toggle.id;
      card.disabled = toggle.disabled;
      const picture = api.el("span", "champ-game-icon", icon);
      picture.setAttribute("aria-hidden", "true");
      card.appendChild(picture);
      const words = api.el("span", "champ-game-words");
      const name = toggle.textContent.trim().replace(/^(Hide|Close) /, "").replace(/^[^\p{L}\p{N}]+/u, "");
      words.appendChild(api.el("strong", "", name));
      words.appendChild(api.el("span", "champ-game-what", what));
      const right = (ledger[LEDGER[key] || key] || [0, 0])[0];
      words.appendChild(api.el("span", "champ-game-best",
        key === "semmap" ? "A map, not a score" : best[key] ? "Best score: " + best[key] : right ? right + " right so far" : "Not played yet"));
      card.appendChild(words);
      grid.appendChild(card);
    });
  }

  api.ready(() => {
    watch();
    api.phone.sheetBuilders.games = lobby;
  });
})();
