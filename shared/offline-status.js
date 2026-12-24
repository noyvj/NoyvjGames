/*
 * Offline-first polish (planning/TODO.md F-12). One tag on the page:
 *
 *   <script src="../../shared/offline-status.js" data-game-id="herd"></script>
 *
 * It does three things and nothing else (no sign-in token is ever kept):
 *   1. A small pill, "Offline: community stats paused", while the browser says it is offline.
 *   2. An outbox: NoyvjOffline.submit(url, body) sends a JSON POST now, or, when the network is not there, keeps it
 *      on this device and sends it when the connection comes back (or on the next visit). Only the site's own
 *      anonymous feedback addresses (ratings, site feedback, answer reports) are ever queued, at most MAX_QUEUE entries, and only what the player pressed Submit on.
 *   3. After the game has loaded once online, it asks the browser cache to keep the Python runtime files the page
 *      just used (the same cache the service worker reads), so the game also starts offline after one visit.
 *      The files are already in the browser's own cache, so this is not a second download.
 */
(function () {
  "use strict";
  if (window.NoyvjOffline) return;

  var API_ORIGIN = "https://noyvjgames.fastapicloud.dev";
  var QUEUE_KEY = "noyvj-outbox-v1";
  var QUEUEABLE = [API_ORIGIN + "/ratings", API_ORIGIN + "/feedback", API_ORIGIN + "/answer-reports"];
  var MAX_QUEUE = 20;
  var MAX_BODY = 4000;
  var RUNTIME_CACHE = "runtime-cdn-cache-v1";            // must match sw.js
  var RUNTIME_RE = /^https:\/\/cdn\.jsdelivr\.net\/pyodide\/v\d+(?:\.\d+)+\/full\/[A-Za-z0-9._+-]+$/;
  var PILL_ID = "noyvj-offline-pill";

  function read() {
    try {
      var raw = JSON.parse(localStorage.getItem(QUEUE_KEY) || "[]");
      return Array.isArray(raw) ? raw.filter(valid).slice(-MAX_QUEUE) : [];
    } catch (e) { return []; }
  }
  function write(list) {
    try {
      if (list.length) localStorage.setItem(QUEUE_KEY, JSON.stringify(list));
      else localStorage.removeItem(QUEUE_KEY);
      return true;
    } catch (e) { return false; }
  }
  function valid(item) {
    return Boolean(item) && QUEUEABLE.indexOf(item.url) >= 0 && typeof item.body === "string" && item.body.length <= MAX_BODY;
  }

  function online() { return navigator.onLine !== false; }

  function post(url, body) {
    return fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: body });
  }

  /**
   * Resolves to "sent" or "queued". Rejects when the server refused it, or when it could not be kept: the caller
   * then says it failed, exactly as before.
   */
  function submit(url, data) {
    var item = { url: url, body: JSON.stringify(data) };
    function keep(error) {
      if (!valid(item)) throw error;
      var list = read();
      list.push(item);
      if (!write(list.slice(-MAX_QUEUE))) throw error;
      return "queued";
    }
    if (!online()) return Promise.resolve().then(function () { return keep(new Error("offline")); });
    return post(item.url, item.body).then(function (res) {
      if (!res.ok) throw Object.assign(new Error("status " + res.status), { refused: true });
      return "sent";
    }).catch(function (error) {
      if (error && error.refused) throw error;   // the server answered: keeping it would only be refused again
      return keep(error);
    });
  }

  var flushing = null;

  /** Sends what is waiting, oldest first; stops at the first network failure. Resolves to the number sent. */
  function flush() {
    if (flushing) return flushing;
    var sent = 0;
    function next() {
      var list = read();
      if (!list.length || !online()) return Promise.resolve(sent);
      var item = list[0];
      return post(item.url, item.body).then(function (res) {
        if (res.status >= 500 || res.status === 429) return sent;   // try again another time
        write(read().slice(1));                                     // delivered, or refused for good
        if (res.ok) sent += 1;
        return next();
      }).catch(function () { return sent; });
    }
    flushing = next().then(function (n) {
      flushing = null;
      if (n) document.dispatchEvent(new CustomEvent("noyvj-outbox-sent", { detail: { count: n } }));
      return n;
    });
    return flushing;
  }

  function pill() {
    var node = document.getElementById(PILL_ID);
    if (node) return node;
    node = document.createElement("p");
    node.id = PILL_ID;
    node.setAttribute("role", "status");
    node.setAttribute("aria-live", "polite");
    node.hidden = true;
    node.style.cssText = "position:fixed;left:8px;top:8px;z-index:60;margin:0;padding:4px 10px;border-radius:999px;" +
      "font:600 12px/1.4 system-ui,sans-serif;background:#2b2f45;color:#fff;border:1px solid #c9d2ff;pointer-events:none;max-width:70vw;";
    document.body.appendChild(node);
    return node;
  }

  function showState() {
    if (document.getElementById("offline-banner")) return;   // the hub has its own offline banner
    var node = pill();
    var off = !online();
    node.textContent = off ? "Offline: community stats paused" : "";
    node.hidden = !off;
  }

  function runtimeFiles() {
    if (!window.performance || !performance.getEntriesByType) return [];
    return performance.getEntriesByType("resource").map(function (e) { return e.name; }).filter(function (name) { return RUNTIME_RE.test(name); });
  }

  /** Keeps the runtime files this page used. Resolves to how many are now kept. */
  function keepRuntime() {
    var files = runtimeFiles();
    if (!files.length || !window.caches || !online()) return Promise.resolve(0);
    return caches.open(RUNTIME_CACHE).then(function (cache) {
      return Promise.all(files.map(function (url) {
        return cache.match(url).then(function (hit) {
          return hit ? 1 : cache.add(url).then(function () { return 1; }).catch(function () { return 0; });
        });
      }));
    }).then(function (done) { return done.reduce(function (a, b) { return a + b; }, 0); }).catch(function () { return 0; });
  }

  // Pyodide loads well after the page: wait for the game's "ready" (window.pyodide) before keeping the files.
  function keepWhenLoaded(triesLeft) {
    if (window.pyodide && window.CHANGELOG_JSON !== undefined) { keepRuntime(); return; }
    if (triesLeft > 0) setTimeout(function () { keepWhenLoaded(triesLeft - 1); }, 1000);
  }

  function start() {
    showState();
    flush();
    keepWhenLoaded(60);
  }

  window.addEventListener("online", function () { showState(); flush(); });
  window.addEventListener("offline", showState);
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();

  window.NoyvjOffline = {
    submit: submit,
    flush: flush,
    keepRuntime: keepRuntime,
    pending: function () { return read().length; },
  };
})();
