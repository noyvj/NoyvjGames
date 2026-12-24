/* Space Museum, part 4: difficulty. Glue only. */
(function () {
  "use strict";

  var A = window.SpaceMuseumApp;

  // ---- difficulty (shared/difficulty.js keeps the choice; the engine is told) ----
  var DIFF_TEXT = {
    easy: "Objects that would help are marked in the tray, and a suggestion opens two steps at once.",
    normal: "The game as designed: each part of a brief shows how far along it is.",
    hard: "Each part of a brief only says met or not yet, with no counts."
  };
  A.sendDifficulty = function () {
    if (!window.NoyvjDifficulty) return A.send({ action: "open" });
    return A.send({ action: "difficulty", level: window.NoyvjDifficulty.get(A.DIFF_GAME) });
  };
  A.wireDifficulty = function () {
    if (!window.NoyvjDifficulty) return;
    window.NoyvjDifficulty.mount("#difficulty-slot", { game: A.DIFF_GAME, collapsible: true, descriptions: DIFF_TEXT });
    window.NoyvjDifficulty.onChange(function (d) { if (d.game === A.DIFF_GAME) A.sendDifficulty(); });
  };
})();
