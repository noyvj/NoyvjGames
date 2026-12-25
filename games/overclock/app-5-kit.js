/* Overclock, part 5: difficulty, sound, the effects (each one can be switched off in Settings) and "Start over". Glue only. */
(function () {
  "use strict";

  var A = window.OverclockApp;
  var $ = A.$, el = A.el;
  var DIFF_GAME = "overclock";
  var DIFF_TEXT = {
    easy: "40 hull, enemies hit 2 softer, and you see five moves ahead. Score counts four fifths.",
    normal: "32 hull. The game as designed.",
    hard: "30 hull and enemies hit 1 harder. Score counts a quarter more."
  };
  var DIFF_NOTE = "It applies from the next sector you start. Every medal and unlock can be earned on every difficulty; enemy health and par never change.";

  A.sendDifficulty = function () {
    if (!window.NoyvjDifficulty) return A.send({ action: "open" });
    A.send({ action: "difficulty", level: window.NoyvjDifficulty.get(DIFF_GAME) });
    return A.send({ action: "open" });
  };

  // ---- effects: a turn of the ring, a shake when hit. The CSS only moves when the matching switch is on and motion is not reduced. ----
  function restart(node, cls) {
    node.classList.remove(cls);
    void node.offsetWidth;
    node.classList.add(cls);
    setTimeout(function () { node.classList.remove(cls); }, 450);
  }
  window.OverclockFx = {
    turned: function (before, after, phase) {
      if (phase === "fight") restart($("ring"), "turned");
      if (before && after && after.hull < before.hull) restart($("mission-panel"), "shaken");
      if (before && after && after.enemy.hp < before.enemy.hp) restart($("mission-panel"), "struck");
    }
  };

  function renderDifficulty() {
    $("difficulty-panel").hidden = A.view.phase !== "map";
  }

  // ---- the opt-in leaderboard (shared/leaderboard.js): the best score of each sector added up ----
  // report() keeps the best in this browser and sends nothing unless the player is signed in and ticked the box.
  function renderLeaderboard() {
    var map = A.view.map;
    if (!window.NoyvjLeaderboard || !map.total_score) return;
    window.NoyvjLeaderboard.report("overclock", "total_score", map.total_score, map.medals + " of " + map.medals_total + " medals");
  }

  // ---- achievements and the collection ----
  A.knownEarned = null;        // ids earned in the last view (null until the first view, so loading never toasts)
  function renderAchievements() {
    var v = A.view, list = $("achievements-list");
    var earned = v.achievements.filter(function (a) { return a.earned; });
    A.rebuild(list, v.achievements.map(function (a) { return a.id + a.have; }).join(), function () {
      v.achievements.forEach(function (a) {
        var li = el("li", a.earned ? "earned" : "");
        li.setAttribute("data-achievement-id", a.id);
        li.appendChild(el("span", "tick", a.earned ? "Earned" : a.have + "/" + a.need));
        var name = el("strong", null, " " + a.label + " ");
        name.setAttribute("data-achievement-label", "");
        li.appendChild(name);
        li.appendChild(el("span", null, a.description));
        list.appendChild(li);
      });
    });
    A.setText($("achievements-count"), earned.length + " of " + v.achievements.length + " achievements earned");
    A.setText($("achievements-toggle-button"), "Achievements (" + earned.length + "/" + v.achievements.length + ")");
    var ids = earned.map(function (a) { return a.id; });
    if (A.knownEarned !== null) {
      earned.filter(function (a) { return A.knownEarned.indexOf(a.id) === -1; }).forEach(function (a) {
        A.showToast("Achievement unlocked: " + a.label + ".");
        A.announce("Achievement unlocked: " + a.label + ".");
      });
    }
    A.knownEarned = ids;
  }

  function renderCollection() {
    var c = A.view.collection;
    A.setText($("collection-summary"), "Collection " + c.percent + "% complete");
    $("collection-fill").style.width = c.percent + "%";
    var holder = $("collection-holder");
    A.rebuild(holder, JSON.stringify(c), function () {
      holder.appendChild(el("p", "note", c.parts.map(function (p) { return p.name + " " + p.have + "/" + p.need; }).join(" · ")));
      holder.appendChild(el("h3", null, "Modules"));
      var modules = el("ul", "cards");
      c.modules.forEach(function (m) {
        var li = el("li", "card kind-" + m.kind + (m.fired ? " got" : ""));
        li.appendChild(A.glyph(m.id));
        li.appendChild(el("strong", null, m.name));
        li.appendChild(el("span", "note", (m.fired ? "★ Fired. " : "☆ Not fired yet. ") + m.text));
        modules.appendChild(li);
      });
      holder.appendChild(modules);
      holder.appendChild(el("h3", null, "Enemies"));
      var enemies = el("ul", "cards");
      c.enemies.forEach(function (e) {
        var li = el("li", "card" + (e.beaten ? " got" : ""));
        li.appendChild(el("strong", null, e.name));
        li.appendChild(el("span", "note", (e.beaten ? "★ Beaten. " : "☆ Not beaten yet. ") + e.text));
        li.appendChild(el("span", "pattern", "Loop: " + e.pattern.join(" → ")));
        enemies.appendChild(li);
      });
      holder.appendChild(enemies);
    });
  }

  // ---- what's new: window.CHANGELOG_JSON (the raw text of changelog.json) is for shared/whats-new-banner.js ----
  function renderChangelog(entries) {
    var holder = $("changelog-entries");
    holder.textContent = "";
    entries.forEach(function (entry) {
      var row = el("article", "changelog-entry");
      row.appendChild(el("div", "changelog-date", entry.date));
      row.appendChild(el("p", "changelog-text", entry.entry));
      holder.appendChild(row);
    });
  }
  A.loadChangelog = function () {
    return fetch("changelog.json").then(function (r) { return r.text(); }).then(function (text) {
      window.CHANGELOG_JSON = text;
      var data = JSON.parse(text);
      var list = Array.isArray(data) ? data : (data && data.changelog) || [];
      renderChangelog(list.slice().sort(function (a, b) { return a.date < b.date ? 1 : -1; }));
    }).catch(function () { renderChangelog([]); });
  };

  // On a narrow screen the forecast and the main buttons sit at the foot of the screen, above the ad bar.
  A.initMobile = function () {
    if (window.MobileDock) window.MobileDock.init("#action-main", { breakpoint: 600 });
  };

  A.wireKit = function () {
    ["achievements", "collection", "changelog"].forEach(function (name) { A.wirePanelToggle(name + "-toggle-button", name + "-panel"); });
    if (window.NoyvjDifficulty) {
      window.NoyvjDifficulty.mount("#difficulty-slot", { game: DIFF_GAME, collapsible: true, descriptions: DIFF_TEXT, note: DIFF_NOTE });
      window.NoyvjDifficulty.onChange(function (d) { if (d.game === DIFF_GAME && A.engine) A.sendDifficulty(); });
    }
    if (window.NoyvjSfx) $("sfx-slot").appendChild(window.NoyvjSfx.control());
    $("reset-button").addEventListener("click", function () {
      A.askThen("overclock-reset", "Start over? Every medal, unlock and score kept in this browser is erased.", "Erase it", function () {
        A.knownEarned = null;
        A.send({ action: "reset" });
        A.sendDifficulty();
      }, false);
    });
  };
  A.renderers.push(renderDifficulty, renderLeaderboard, renderAchievements, renderCollection);
})();
