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

  // Called by herd_week.py with this week's best. Nothing is sent or queued unless the player has joined the board.
  window.herdWeekReport = async function (score, detail, weekEndsMs) {
    const board = window.NoyvjLeaderboard;
    if (!board) return;
    const offline = window.NoyvjOffline;
    const sent = await board.report(GAME, BOARD, score, detail);
    if (sent) {
      if (offline) offline.cancel("herd-ranch-week");
      return;
    }
    if (!offline || !board.isOptedIn(GAME, BOARD)) return;
    offline.send({
      path: "/scores",
      body: { game: GAME, board: BOARD, score, detail, opt_in: true, windows: ["weekly"] },
      auth: true,
      optKey: `lb-optin:${GAME}:${BOARD}`, // leaving the board drops the queued score
      key: "herd-ranch-week", // one waiting score, the latest best
      notAfter: weekEndsMs, // a late send would be filed under the next week
    });
  };
})();
