/*
 * L-12: the only network code for classmate farm visits. champ_visit.py asks through window.champFarmApi,
 * which always resolves (never rejects) with a JSON string {"ok", "status", "data"}; status 0 means the server
 * could not be reached. Nothing here runs until the Farm visits panel is used.
 */
(function () {
  var API_BASE = "https://noyvjgames.fastapicloud.dev";
  var TIMEOUT_MS = 12000;

  function token() {
    try { return localStorage.getItem("hub_bearer_token"); } catch (e) { return null; }
  }

  window.champSignedIn = function () {
    return !!token();
  };

  window.champFarmApi = function (method, path, body) {
    var headers = {};
    if (token()) headers.Authorization = "Bearer " + token();
    if (body) headers["Content-Type"] = "application/json";
    var abort = typeof AbortController === "function" ? new AbortController() : null;
    var timer = abort ? setTimeout(function () { abort.abort(); }, TIMEOUT_MS) : null;
    var finish = function (ok, status, data) {
      if (timer) clearTimeout(timer);
      return JSON.stringify({ ok: ok, status: status, data: data });
    };
    return Promise.resolve()
      .then(function () {
        return fetch(API_BASE + path, {
          method: method, headers: headers, body: body || undefined, cache: "no-store",
          signal: abort ? abort.signal : undefined,
        });
      })
      .then(function (response) {
        return response.json().catch(function () { return null; }).then(function (data) {
          return finish(response.ok, response.status, data);
        });
      })
      .catch(function () { return finish(false, 0, null); });
  };
})();
