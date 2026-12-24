/*
 * Offline-first helpers (planning/TODO.md F-12). One include per page, after shared/hub-auth.js when it is used there.
 *
 *  - A small "Offline, community stats paused" pill while the device is offline (and "N waiting to send" while something
 *    is queued).
 *  - A queue for feedback and score posts that could not be sent: window.NoyvjOffline.send(item) sends now or keeps the
 *    item in this browser and sends it when the connection returns (on "online", on the next visit, on returning to the
 *    tab). item = { path: "/ratings" | "/scores" | "/feedback", body, auth?, optKey?, key?, notAfter? }.
 *      auth     send the signed-in account's token (read at send time, never stored); dropped if the account changed
 *      optKey   localStorage key that must still be "true" when sending (leaving a board cancels its queued score)
 *      key      a newer item with the same key replaces the older one
 *      notAfter time in ms after which the item is dropped
 *    send() resolves "sent", "queued" or "failed" (the server refused it; retrying would not help).
 *  - After the game has loaded, asks sw.js to keep a copy of the files this page used (the Python runtime included), so
 *    the game also opens offline after a single visit.
 */
(function () {
  "use strict";
  if (window.NoyvjOffline) return;

  const API_BASE = "https://noyvjgames.fastapicloud.dev";
  const KEY = "noyvj-offline-queue-v1";
  const PATHS = ["/ratings", "/scores", "/feedback"];
  const MAX_ITEMS = 20;
  const MAX_BODY = 4000;
  const MAX_AGE_MS = 14 * 86400000;
  const RETRY_MS = 60000;

  let flushing = false;
  let serial = 0;
  let pill = null;

  function online() { return navigator.onLine !== false; }

  function read() {
    try {
      const list = JSON.parse(localStorage.getItem(KEY) || "[]");
      return Array.isArray(list) ? list.filter((i) => i && PATHS.includes(i.path) && i.body && typeof i.id === "string") : [];
    } catch (e) { return []; }
  }
  function write(list) {
    try {
      localStorage.setItem(KEY, JSON.stringify(list.slice(-MAX_ITEMS)));
      return true;
    } catch (e) { return false; }
    finally { paint(); }
  }
  function remove(id) { write(read().filter((i) => i.id !== id)); }
  function cancel(key) { write(read().filter((i) => i.key !== key)); }

  function authHeader() {
    try { return typeof hubAuthHeaders === "function" ? hubAuthHeaders().Authorization || "" : ""; } catch (e) { return ""; }
  }
  // A short fingerprint of the signed-in session (not the token itself), so a queued score is never sent for someone else.
  function fingerprint(text) {
    let h = 2166136261;
    for (let i = 0; i < text.length; i += 1) h = Math.imul(h ^ text.charCodeAt(i), 16777619);
    return (h >>> 0).toString(36);
  }

  function expired(item, now) {
    return (typeof item.notAfter === "number" && now >= item.notAfter) || now - (item.at || 0) > MAX_AGE_MS;
  }
  function withdrawn(item) {
    if (!item.optKey) return false;
    try { return localStorage.getItem(item.optKey) !== "true"; } catch (e) { return true; }
  }

  async function post(item, authorization) {
    const headers = { "Content-Type": "application/json" };
    if (authorization) headers.Authorization = authorization;
    const res = await fetch(API_BASE + item.path, { method: "POST", headers, body: JSON.stringify(item.body) });
    if (res.ok) return "sent";
    return res.status === 429 || res.status >= 500 ? "later" : "refused";
  }

  function queue(item) {
    if (!item || !PATHS.includes(item.path) || !item.body || JSON.stringify(item.body).length > MAX_BODY) return false;
    const who = item.auth ? authHeader() : "";
    if (item.auth && !who) return false;
    serial += 1;
    const entry = {
      id: `${Date.now().toString(36)}-${serial}-${Math.random().toString(36).slice(2, 8)}`,
      at: Date.now(), path: item.path, body: item.body, auth: !!item.auth, who: who ? fingerprint(who) : "",
      optKey: item.optKey || "", key: item.key || "", notAfter: typeof item.notAfter === "number" ? item.notAfter : null,
    };
    return write(read().filter((i) => !entry.key || i.key !== entry.key).concat(entry));
  }

  async function send(item) {
    if (!item || !PATHS.includes(item.path) || !item.body) return "failed";
    const authorization = item.auth ? authHeader() : "";
    if (item.auth && !authorization) return "failed";
    if (online()) {
      try {
        const result = await post(item, authorization);
        if (result !== "later") {
          if (item.key) cancel(item.key);
          return result === "sent" ? "sent" : "failed";
        }
      } catch (e) { /* no connection after all: queue it */ }
    }
    return queue(item) ? "queued" : "failed";
  }

  async function drain() {
    for (const item of read()) {
      if (!online()) return;
      if (!read().some((i) => i.id === item.id)) continue;
      if (expired(item, Date.now()) || withdrawn(item)) { remove(item.id); continue; }
      let authorization = "";
      if (item.auth) {
        authorization = authHeader();
        if (!authorization) continue; // waits for the player to sign in again
        if (fingerprint(authorization) !== item.who) { remove(item.id); continue; }
      }
      try {
        if ((await post(item, authorization)) !== "later") remove(item.id);
      } catch (e) { return; }
    }
  }
  async function flush() {
    if (flushing || !online() || !read().length) return;
    flushing = true;
    try {
      // Two open tabs must not send the same item twice.
      if (navigator.locks && navigator.locks.request) await navigator.locks.request(KEY, drain);
      else await drain();
    } finally {
      flushing = false;
      paint();
    }
  }

  // ---- the pill ----------------------------------------------------------------------------------

  function paint() {
    if (!pill) return;
    const waiting = read().length;
    const parts = [];
    if (!online()) parts.push("Offline, community stats paused");
    if (waiting) parts.push(`${waiting} waiting to send`);
    const words = parts.join(" · ");
    if (pill.textContent !== words) pill.textContent = words;
    pill.classList.toggle("noyvj-offline-on", !!words);
  }
  function mountPill() {
    const style = document.createElement("style");
    style.textContent =
      "#noyvj-offline-pill{position:fixed;left:50%;transform:translateX(-50%);top:calc(env(safe-area-inset-top,0px) + 6px);" +
      "z-index:595;pointer-events:none;max-width:calc(100vw - 24px);box-sizing:border-box;padding:0;margin:0;opacity:0;" +
      "font:600 0.8rem/1.4 system-ui,-apple-system,sans-serif;text-align:center;color:#fff3d6;background:#4a3a12;" +
      "border:1px solid #d9a93a;border-radius:999px;overflow:hidden;height:0;border-width:0}" +
      "#noyvj-offline-pill.noyvj-offline-on{opacity:1;height:auto;border-width:1px;padding:3px 12px}" +
      "@media print{#noyvj-offline-pill{display:none}}";
    document.head.appendChild(style);
    pill = document.createElement("p");
    pill.id = "noyvj-offline-pill";
    pill.setAttribute("role", "status");
    document.body.appendChild(pill);
    paint();
  }

  // ---- keep this page's files for offline use ----------------------------------------------------

  function pageFiles() {
    const urls = [location.href.split("#")[0]];
    performance.getEntriesByType("resource").forEach((entry) => {
      const url = entry.name;
      if (url.startsWith(location.origin + "/") || url.startsWith("https://cdn.jsdelivr.net/")) urls.push(url);
    });
    return Array.from(new Set(urls));
  }
  function warm() {
    if (!("serviceWorker" in navigator) || !online()) return Promise.resolve(false);
    return navigator.serviceWorker.ready.then((registration) => {
      if (!registration.active) return false;
      registration.active.postMessage({ type: "warm-cache", urls: pageFiles() });
      return true;
    }).catch(() => false);
  }
  // Waits until the page has stopped fetching (and Python has started, on a Python game), then warms once.
  function warmWhenSettled() {
    let last = -1;
    let still = 0;
    let checks = 0;
    const timer = setInterval(() => {
      checks += 1;
      const count = performance.getEntriesByType("resource").length;
      still = count === last ? still + 1 : 0;
      last = count;
      const booting = typeof window.loadPyodide === "function" && !window.pyodide;
      if ((still >= 2 && !booting) || checks >= 60) {
        clearInterval(timer);
        warm();
      }
    }, 2000);
  }

  function start() {
    mountPill();
    flush();
    warmWhenSettled();
    window.addEventListener("online", () => { paint(); flush(); });
    window.addEventListener("offline", paint);
    window.addEventListener("storage", (event) => { if (event.key === KEY) paint(); });
    document.addEventListener("visibilitychange", () => { if (!document.hidden) flush(); });
    setInterval(flush, RETRY_MS);
  }

  window.NoyvjOffline = { KEY, online, send, queue, cancel, flush, warm, pageFiles, pending: () => read().length };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
