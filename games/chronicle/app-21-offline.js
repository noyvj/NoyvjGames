/* Chronicle, extra part 21: one button that keeps a set for offline study: the set's text and sources, the game's own
 * files and the Python runtime go into the browser's caches that the site's service worker reads. */
(function () {
  "use strict";

  var A = window.ChronicleApp;
  var $ = A.$, kit = A.kit, announce = A.announce, engineFiles = A.engineFiles, setFiles = A.setFiles,
      pyodideUrl = A.pyodideUrl;
  var RUNTIME_CACHE = "runtime-cdn-cache-v1";      // must match sw.js
  var RUNTIME_FILES = ["pyodide.js", "pyodide.asm.js", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"];
  var busy = false;

  function setId() { return A.view && A.view.set ? A.view.set.id : null; }

  function say(text) { $("offline-message").textContent = text; announce(text); }

  // the page itself, every script and stylesheet it loads from this site, the engine and this set's data
  function pageFiles(folder) {
    var urls = ["./", "index.html", "achievements.json", "changelog.json", "sets/index.json"].concat(engineFiles);
    setFiles.forEach(function (name) { urls.push("sets/" + folder + "/" + name + ".json"); });
    Array.prototype.forEach.call(document.querySelectorAll("script[src], link[rel=stylesheet], link[rel=manifest]"), function (n) {
      urls.push(n.getAttribute("src") || n.getAttribute("href"));
    });
    return urls.map(function (u) { return new URL(u, location.href).href; })
      .filter(function (u, i, all) { return u.indexOf(location.origin) === 0 && all.indexOf(u) === i; });
  }

  function siteCache() {
    return navigator.serviceWorker.register("../../sw.js", { updateViaCache: "none" })
      .then(function () { return navigator.serviceWorker.ready; })
      .then(function () { return caches.keys(); })
      .then(function (names) {
        var live = names.filter(function (n) { return /^site-cache-v\d+$/.test(n); })
          .sort(function (a, b) { return Number(b.slice(12)) - Number(a.slice(12)); })[0];
        if (!live) throw new Error("no site cache");
        return caches.open(live);
      });
  }

  function keep(cache, url) {
    return fetch(url, { cache: "no-cache" }).then(function (r) {
      // the optional set files may not exist; everything else must be there
      if (r.ok) return cache.put(url, r);
      if (r.status !== 404) throw new Error(url + " " + r.status);
      return null;
    });
  }

  function save() {
    if (busy || !setId()) { if (!setId()) say("The archive is still warming up. Try again in a moment."); return; }
    if (!("serviceWorker" in navigator) || !window.caches) { say("This browser cannot keep pages for offline use."); return; }
    busy = true;
    var id = setId();
    say("Saving...");
    siteCache().then(function (cache) {
      var all = pageFiles(id).map(function (u) { return keep(cache, u); });
      return caches.open(RUNTIME_CACHE).then(function (runtime) {
        var base = pyodideUrl.replace(/pyodide\.js$/, "");
        RUNTIME_FILES.forEach(function (name) {
          all.push(runtime.match(base + name).then(function (hit) { return hit || keep(runtime, base + name); }));
        });
        return Promise.all(all);
      });
    }).then(function () {
      busy = false;
      kit.remember("offline:" + id, true);
      draw();
      say("Saved. This set's text and sources now open without a connection on this device.");
    }).catch(function (err) {
      busy = false;
      console.error("chronicle: offline save failed", err);
      say("Not saved. Check the connection and try again.");
    });
  }

  function draw() {
    var button = $("offline-button");
    button.textContent = setId() && kit.recall("offline:" + setId(), false) ? "Saved for offline (save again)" : "Save this set for offline";
  }

  $("offline-button").addEventListener("click", save);
  A.hooks.push(draw);
})();
