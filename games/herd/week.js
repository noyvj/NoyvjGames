// GF-6 Ranch of the Week, the page side (the challenge itself is herd_week.py): the opt-in weekly board and sending the
// week's best score, later if this device is offline. The board's panel shows "ahead of about X% of other players".
(function () {
  const GAME = "herd";
  const BOARD = "ranch_week";
  if (window.NoyvjLeaderboard) {
    NoyvjLeaderboard.addBoard({
      game: GAME, board: BOARD, title: "Ranch of the Week", unit: "points", order: "desc",
      windows: ["weekly"], mount: "#week-board",
    });
  }

  // main's outbox (shared/offline-status.js) keeps feedback only, so an unsent week score is remembered here and
  // reported again when the connection returns or on the next visit.
  const UNSENT = "herd-week-unsent-v1";

  async function send(item) {
    const board = window.NoyvjLeaderboard;
    if (!board) return;
    try { localStorage.removeItem(`lb2-best:${GAME}:${BOARD}`); } catch (e) { /* report() then decides */ }
    const sent = await board.report(GAME, BOARD, item.score, item.detail);
    try {
      if (sent || !board.isOptedIn(GAME, BOARD)) localStorage.removeItem(UNSENT);
      else localStorage.setItem(UNSENT, JSON.stringify(item));
    } catch (e) { /* storage blocked: no retry */ }
  }

  function retry() {
    let item = null;
    try { item = JSON.parse(localStorage.getItem(UNSENT)); } catch (e) { return; }
    if (!item || !window.NoyvjLeaderboard) return;
    // A late send would be filed under the next week, and leaving the board cancels it.
    if (Date.now() >= item.ends || !window.NoyvjLeaderboard.isOptedIn(GAME, BOARD)) localStorage.removeItem(UNSENT);
    else if (navigator.onLine !== false) send(item);
  }

  // Called by herd_week.py with this week's best. Nothing is sent or kept unless the player has joined the board.
  window.herdWeekReport = (score, detail, ends) => send({ score, detail, ends });
  window.addEventListener("online", retry);
  retry();
})();
