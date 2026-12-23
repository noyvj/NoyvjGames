/* NoyvjClaimReport: sends one "this claim looks wrong" report to the site's server (CH-6, app/routes_claim_reports.py).
 * A game calls send(payload) only from the player's own Send press, with exactly the report it has shown them.
 * No token, no name, no cookie goes with it. It never throws: the answer is {ok, status} (status 0 = unreachable;
 * 404 = the server does not have the route yet). */
(function () {
  "use strict";
  if (window.NoyvjClaimReport) return;
  const URL_ = "https://noyvjgames.fastapicloud.dev/claim-reports";
  function send(payload) {
    try {
      return fetch(URL_, { method: "POST", credentials: "omit", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) })
        .then((res) => ({ ok: res.ok, status: res.status }))
        .catch(() => ({ ok: false, status: 0 }));
    } catch (e) {
      return Promise.resolve({ ok: false, status: 0 });
    }
  }
  window.NoyvjClaimReport = { send };
})();
