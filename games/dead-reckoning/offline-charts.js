/* Dead Reckoning, R4-DEMO-10 (phone layout): downloaded charts that work with no signal. A short list in the Charts panel shows what is
   saved on this device: the game, each downloadable chapter and the Python engine. "Save" fetches the files into the site's own offline
   cache (and starts its service worker, sw.js, if it is not running), so the next visit opens without a network. Loaded after app.js. */
(function () {
  "use strict";
  var app = window.DeadReckoningApp;
  if (window.NOYVJ_LAYOUT === "pc") return;
  var PHONE = window.matchMedia("(max-width: 640px), (orientation: landscape) and (max-height: 500px)");
  var RUNTIME_CACHE = "runtime-cdn-cache-v1";      // the name sw.js keeps the Python engine under
  var RUNTIME_FILES = ["pyodide.js", "pyodide.asm.js", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"];
  var $ = function (id) { return document.getElementById(id); };
  var box = $("offline-box"), list = $("offline-list"), status = $("offline-status");
  var packs = null, busy = false;

  function supported() { return "serviceWorker" in navigator && typeof caches !== "undefined" && window.isSecureContext; }
  function abs(url) { var u = new URL(url, document.baseURI); u.hash = ""; return u.href; }

  function coreFiles() {
    var urls = [abs(window.location.pathname), abs("./"), abs("index.html")];
    Array.prototype.forEach.call(document.querySelectorAll("script[src], link[rel=stylesheet][href]"), function (n) {
      var url = abs(n.getAttribute("src") || n.getAttribute("href"));
      if (url.indexOf(window.location.origin + "/") === 0) urls.push(url);
    });
    app.engineFiles.concat(["game.py", "modules.json", "changelog.json", "achievements.json"]).forEach(function (f) { urls.push(abs(f)); });
    return urls.filter(function (u, i) { return urls.indexOf(u) === i; });
  }
  function runtimeFiles() {
    var tag = document.querySelector("script[src*='pyodide.js']");
    return tag ? RUNTIME_FILES.map(function (f) { return tag.src.replace("pyodide.js", f); }) : [];
  }
  function groups() {
    var out = [{ id: "game", label: "The game and the first chapter", urls: coreFiles() }];
    (packs || []).forEach(function (p) { out.push({ id: p.id, label: p.label, urls: [abs(p.url)] }); });
    out.push({ id: "engine", label: "The Python engine (about 14 MB)", urls: runtimeFiles(), runtime: true });
    return out;
  }

  function held(url) { return caches.match(url, { ignoreSearch: true }).then(Boolean); }
  function count(group) {
    return Promise.all(group.urls.map(held)).then(function (found) { return found.filter(Boolean).length; });
  }

  // The newest site-cache-v<N> is the one the service worker answers from.
  function siteCache() {
    return caches.keys().then(function (names) {
      var best = names.filter(function (n) { return /^site-cache-v\d+$/.test(n); })
        .sort(function (a, b) { return Number(b.split("v").pop()) - Number(a.split("v").pop()); })[0];
      return best || null;
    });
  }
  function worker() {
    return navigator.serviceWorker.register("../../sw.js").then(function () { return navigator.serviceWorker.ready; });
  }

  function keep(cacheName, url) {
    return caches.match(url, { ignoreSearch: true }).then(function (there) {
      if (there) return null;
      return caches.open(cacheName).then(function (cache) {
        return fetch(url).then(function (response) {
          // the bare folder address may not exist on every server: the page itself is saved either way
          if (!response.ok) { if (/\/$/.test(url)) return null; throw new Error(response.status); }
          return cache.put(url, response);
        });
      });
    });
  }

  function save(wanted) {
    if (busy) return;
    busy = true;
    status.textContent = "Saving for offline…";
    paintButtons();
    worker().then(siteCache).then(function (name) {
      if (!name) throw new Error("no cache");
      var chain = Promise.resolve();
      wanted.forEach(function (group) {
        group.urls.forEach(function (url) {
          chain = chain.then(function () { return keep(group.runtime ? RUNTIME_CACHE : name, url); });
        });
      });
      return chain;
    }).then(function () {
      busy = false;
      status.textContent = wanted.length > 1 ? "Everything is saved. The game now opens without a signal." : wanted[0].label + " is saved.";
      render();
    }).catch(function () {
      busy = false;
      status.textContent = "Some files could not be saved. Check your connection and free space, then try again.";
      render();
    });
  }

  function paintButtons() {
    Array.prototype.forEach.call(box.querySelectorAll("button"), function (b) { b.disabled = busy; });
  }

  function render() {
    var panel = $("picker-panel");
    box.hidden = !PHONE.matches;
    if (box.hidden || panel.hidden) return;
    if (!supported()) {
      list.textContent = "";
      $("offline-all-button").hidden = true;
      status.textContent = "This browser cannot keep files for offline use on this address.";
      return;
    }
    if (packs === null) {
      packs = [];
      fetch("modules.json").then(function (r) { return r.json(); }).then(function (data) { packs = data.packs || []; render(); })
        .catch(function () { packs = null; });
    }
    var all = groups();
    Promise.all(all.map(count)).then(function (counts) {
      list.textContent = "";
      all.forEach(function (group, i) {
        var li = document.createElement("li");
        var words = document.createElement("span");
        var total = group.urls.length;
        // the folder address is optional, so one missing file of the game's own list is not a gap
        var saved = counts[i] >= total - (group.id === "game" ? 1 : 0);
        words.textContent = group.label + ": " + (saved ? "✓ saved" : counts[i] ? "partly saved" : "not saved");
        li.appendChild(words);
        if (!saved) {
          var b = document.createElement("button");
          b.type = "button";
          b.textContent = "Save";
          b.setAttribute("aria-label", "Save " + group.label + " for offline");
          b.disabled = busy;
          b.addEventListener("click", function () { save([group]); });
          li.appendChild(b);
        }
        list.appendChild(li);
      });
    });
  }

  $("offline-all-button").addEventListener("click", function () { save(groups()); });
  $("picker-toggle-button").addEventListener("click", function () { setTimeout(render, 0); });
  app.onRender(render);
})();
