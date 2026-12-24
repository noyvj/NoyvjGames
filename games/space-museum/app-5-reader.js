/* Space Museum, part 5: gathers what other games have recorded and hands it to the engine. READ ONLY: it reads "<slug>:state" from this browser and,
   when signed in, GETs the account's saves; it never writes to another game's keys and never sends anything about them anywhere. */
(function () {
  "use strict";

  var A = window.SpaceMuseumApp;
  var API = "https://noyvjgames.fastapicloud.dev";
  var account = [];               // the last account answer, cut down to what is needed
  var games = null;
  var fetched = {};

  function today() {
    var d = new Date();
    return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
  }

  async function json(url, options) {
    try {
      var response = await fetch(url, options);
      return response.ok ? await response.json() : null;
    } catch (e) {
      return null;
    }
  }

  async function slugs() {
    if (games) return games;
    var manifest = await json("../../game-manifest.json", { cache: "no-cache" });
    var list = manifest && Array.isArray(manifest.achievements) ? manifest.achievements.filter(function (s) { return /^[a-z0-9-]+$/.test(s); }) : [];
    games = list.concat((A.catalogueSlugs || []).filter(function (s) { return list.indexOf(s) === -1; }));
    return games;
  }

  async function localCopies() {
    var out = {};
    (await slugs()).forEach(function (slug) {
      var value = A.lsGet(slug + ":state");
      if (value) out[slug] = value;
    });
    return out;
  }

  // Achievements newer than catalogue.json: fetch that game's own list and ask the engine to make objects for them.
  async function topUp(unknown) {
    var again = false;
    for (var slug in unknown) {
      if (fetched[slug]) continue;
      fetched[slug] = true;
      var data = await json("../" + slug + "/achievements.json", { cache: "no-cache" });
      var list = data && (Array.isArray(data) ? data : data.achievements);
      if (!list) continue;
      A.send({ action: "extend", game: slug, achievements: list });
      again = true;
    }
    return again;
  }

  async function give() {
    var local = await localCopies();
    var request = { action: "read", account: account, local: local, today: today() };
    var result = A.send(request);
    if (result && await topUp(result.unknown)) A.send(request);
  }

  var busy = false;
  A.readOthers = async function () {
    if (busy || !A.engine) return;
    busy = true;
    try {
      await give();                              // this browser first, so nothing waits on the network
      var token = typeof hubGetBearerToken === "function" ? hubGetBearerToken() : null;
      if (token) {
        var saves = await json(API + "/users/me/saves", { headers: { Authorization: "Bearer " + token } });
        if (Array.isArray(saves)) {
          account = saves.map(function (s) {
            var earned = s && s.save_data && Array.isArray(s.save_data.achievements_earned) ? s.save_data.achievements_earned : [];
            return { game_id: s && s.game_id, save_data: { achievements_earned: earned } };
          }).filter(function (s) { return s.save_data.achievements_earned.length; });
          await give();
        }
      }
    } finally {
      busy = false;
      document.documentElement.setAttribute("data-museum-read", "done");
    }
  };
})();
