/* R4-CAPC-6: a scrub bar under the forest that replays the last 20 seasons on the grid itself, from the
   snapshots the game already saves at the end of each season. Looking at the past changes nothing. */
(function () {
  "use strict";
  const desk = window.CanopyDesk;
  if (!desk) return;
  const WORDS = { P: "preserved", B: "bare", R: "replanting", C: "recovered" };

  desk.setup(function () {
    const slider = desk.el("input", { type: "range", min: "0", max: "0", step: "1", id: "desk-scrub-range", "aria-label": "Season to look back at" });
    const play = desk.el("button", { type: "button", text: "▶ Replay" });
    const now = desk.el("button", { type: "button", text: "Now" });
    const label = desk.el("span", { id: "desk-scrub-label", "aria-live": "polite" });
    const bar = desk.el("div", { id: "desk-scrub", role: "group", "aria-label": "Seasons time-lapse" },
      desk.el("span", { class: "desk-spots-title", text: "Seasons" }), play, slider, now, label);
    document.getElementById("desk-underbar").appendChild(bar);

    let frames = [], at = null, timer = null, stamp = null; // at: the frame index on screen, null for now

    function paint() {
      const grid = desk.grid();
      grid.classList.toggle("desk-in-past", at !== null);
      [...grid.children].forEach((tile, i) => {
        tile.classList.remove("desk-past", "desk-past-P", "desk-past-B", "desk-past-R", "desk-past-C", "desk-past-X");
        if (at !== null && frames[at]) tile.classList.add("desk-past", "desk-past-" + frames[at].cells[i]);
      });
    }
    function describe() {
      if (at === null) {
        label.textContent = frames.length ? "Showing now (" + frames.length + " saved)" : "The first snapshot is taken at the end of this season";
        return;
      }
      const f = frames[at];
      const counts = Object.entries(WORDS).map(([letter, word]) => [f.cells.split(letter).length - 1, word]).filter(([n]) => n);
      label.textContent = "Looking back at season " + f.n + " (" + f.label + "): " + counts.map(([n, word]) => n + " " + word).join(", ");
    }
    function show(next) {
      at = next === null || next >= frames.length ? null : Math.max(0, next);
      slider.value = String(at === null ? frames.length : at);
      slider.setAttribute("aria-valuetext", at === null ? "Now" : "Season " + frames[at].n + ", " + frames[at].label);
      now.disabled = at === null;
      if (desk.card) desk.card.hide();
      paint();
      describe();
    }
    function stop() {
      clearInterval(timer);
      timer = null;
      play.textContent = "▶ Replay";
    }

    slider.addEventListener("input", () => { stop(); show(Number(slider.value)); });
    now.addEventListener("click", () => { stop(); show(null); });
    play.addEventListener("click", () => {
      if (timer) { stop(); return; }
      if (!frames.length) return;
      let i = at === null ? 0 : at;
      show(i);
      play.textContent = "⏸ Stop";
      timer = setInterval(() => { i += 1; show(i); if (i >= frames.length) stop(); }, 700);
    });
    /* A click or right-click on a past picture only brings the present back; it never acts on the forest. */
    const block = (e) => {
      if (at === null || desk.indexOf(e.target) === null) return;
      e.preventDefault();
      e.stopPropagation();
      stop();
      show(null);
    };
    document.getElementById("desk-viewport").addEventListener("click", block, true);
    document.getElementById("desk-viewport").addEventListener("contextmenu", block, true);
    window.addEventListener("keydown", (e) => {
      if (at === null || desk.typing(e.target) && e.target !== slider) return;
      if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); stop(); show(null); }
      /* Any action key returns to the present first, so it acts on what you then see. */
      else if (/^[a-z]$/i.test(e.key) && !e.ctrlKey && !e.metaKey) { stop(); show(null); }
    }, true);

    desk.onRender(() => {
      const data = desk.json("desk_season_frames_json") || [];
      const next = data.map((f) => f.n + f.cells).join("|");
      if (next !== stamp) {
        const viewing = at !== null && frames[at] ? frames[at].n : null;
        stamp = next;
        frames = data;
        slider.max = String(frames.length);
        slider.disabled = play.disabled = !frames.length;
        const again = frames.findIndex((f) => f.n === viewing);
        show(viewing === null || again < 0 ? null : again);
      } else paint();
    });
  });
})();
