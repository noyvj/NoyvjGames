// GH-6: the puzzle levels on the shared level select (shared/level-select.js). Python (loop_puzzles.py) owns the levels
// and the progress and calls window.loopLevels(json) on every render; Play goes back through on_puzzle_start.
(function () {
  "use strict";
  let screen = null;
  let last = "";
  window.loopLevels = function (text) {
    const opener = document.getElementById("levels-open-button");
    if (!opener || !window.NoyvjLevels || text === last) return;
    last = text;
    const data = JSON.parse(text);
    if (screen) { screen.setState(data.state); return; }
    screen = window.NoyvjLevels.create({
      game: "loop", title: "Loop puzzles", levels: data.levels, state: data.state,
      onChange: () => {},
      onStart: (id) => { window.pyodide.globals.get("on_puzzle_start")(id); },
    });
    opener.addEventListener("click", () => screen.open());
  };
})();
