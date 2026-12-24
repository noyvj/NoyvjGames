/* Last Line, part 6: the standard kit pieces of the page: achievements and What's New. Glue only. */
(function () {
  "use strict";

  var A = window.LastLineApp;
  var $ = A.$, el = A.el, setText = A.setText;
  A.knownEarned = null;          // achievement ids earned in the last view (null until the first view, so loading never toasts)

  function renderAchievements() {
    var v = A.view;
    var list = $("achievements-list");
    var earnedNow = [];
    var sig = v.achievements.map(function (a) { return a.id + a.have; }).join(",");
    if (list.dataset.sig !== sig) {
      list.dataset.sig = sig;
      list.textContent = "";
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
    }
    v.achievements.forEach(function (a) { if (a.earned) earnedNow.push(a.id); });
    setText($("achievements-count"), v.achievements_summary.text);
    setText($("achievements-toggle-button"), "Achievements (" + earnedNow.length + "/" + v.achievements.length + ")");
    if (A.knownEarned !== null) {
      var fresh = v.achievements.filter(function (a) { return a.earned && A.knownEarned.indexOf(a.id) === -1; });
      if (fresh.length) {
        var text = "Achievement unlocked: " + fresh.map(function (a) { return a.label; }).join(", ") + ".";
        A.showToast(text);
        A.announce(text);
      }
    }
    A.knownEarned = earnedNow;
  }

  // ---- what's new: the page sets window.CHANGELOG_JSON (the raw text of changelog.json) for shared/whats-new-banner.js ----
  function renderChangelog(entries) {
    var holder = $("changelog-entries");
    holder.textContent = "";
    entries.forEach(function (entry) {
      var row = el("article", "changelog-entry");
      row.appendChild(el("div", "changelog-date", entry.date));
      row.appendChild(el("p", "changelog-text", entry.entry));
      holder.appendChild(row);
    });
    setText($("changelog-toggle-button"), "What's New (" + entries.length + ")");
  }
  A.loadChangelog = function () {
    return fetch("changelog.json", { cache: "no-cache" }).then(function (r) { return r.text(); }).then(function (text) {
      window.CHANGELOG_JSON = text;
      renderChangelog(JSON.parse(text).changelog);
    }).catch(function () { renderChangelog([]); });
  };

  A.wireKit = function () {
    ["achievements", "changelog"].forEach(function (name) { A.wirePanelToggle(name + "-toggle-button", name + "-panel"); });
  };
  A.renderers.push(renderAchievements);
})();
