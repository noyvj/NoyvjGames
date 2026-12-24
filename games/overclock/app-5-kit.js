/* Overclock, part 5: difficulty, sound, the effects (each one can be switched off in Settings) and "Start over". Glue only. */
(function () {
  "use strict";

  var A = window.OverclockApp;
  var $ = A.$;
  var DIFF_GAME = "overclock";
  var DIFF_TEXT = {
    easy: "40 hull, enemies hit 2 softer, and you see five moves ahead. Score counts four fifths.",
    normal: "32 hull. The game as designed.",
    hard: "30 hull and enemies hit 1 harder. Score counts a quarter more."
  };
  var DIFF_NOTE = "It applies from the next sector you start. Every medal and unlock can be earned on every difficulty; enemy health and par never change.";

  A.sendDifficulty = function () {
    if (!window.NoyvjDifficulty) return A.send({ action: "open" });
    A.send({ action: "difficulty", level: window.NoyvjDifficulty.get(DIFF_GAME) });
    return A.send({ action: "open" });
  };

  // ---- effects: a turn of the ring, a shake when hit. The CSS only moves when the matching switch is on and motion is not reduced. ----
  function restart(node, cls) {
    node.classList.remove(cls);
    void node.offsetWidth;
    node.classList.add(cls);
    setTimeout(function () { node.classList.remove(cls); }, 450);
  }
  window.OverclockFx = {
    turned: function (before, after, phase) {
      if (phase === "fight") restart($("ring"), "turned");
      if (before && after && after.hull < before.hull) restart($("mission-panel"), "shaken");
      if (before && after && after.enemy.hp < before.enemy.hp) restart($("mission-panel"), "struck");
    }
  };

  function renderDifficulty() {
    $("difficulty-panel").hidden = A.view.phase !== "map";
  }

  A.wireKit = function () {
    if (window.NoyvjDifficulty) {
      window.NoyvjDifficulty.mount("#difficulty-slot", { game: DIFF_GAME, collapsible: true, descriptions: DIFF_TEXT, note: DIFF_NOTE });
      window.NoyvjDifficulty.onChange(function (d) { if (d.game === DIFF_GAME && A.engine) A.sendDifficulty(); });
    }
    if (window.NoyvjSfx) $("sfx-slot").appendChild(window.NoyvjSfx.control());
    $("reset-button").addEventListener("click", function () {
      A.askThen("overclock-reset", "Start over? Every medal, unlock and score kept in this browser is erased.", "Erase it", function () {
        A.knownEarned = null;
        A.send({ action: "reset" });
        A.sendDifficulty();
      }, false);
    });
  };
  A.renderers.push(renderDifficulty);
})();
