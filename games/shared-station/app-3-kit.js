/* Shared Station, part 3: the Station Card, visiting, the guest shelf, the About panel, What's New, achievements and the tutorial steps. Glue only. */
(function () {
  "use strict";

  var A = window.SharedStationApp;
  var $ = A.$, el = A.el, setText = A.setText, changed = A.changed;

  function today() {
    var d = new Date();
    return d.getFullYear() + String(d.getMonth() + 1).padStart(2, "0") + String(d.getDate()).padStart(2, "0");
  }
  function fillList(list, lines) {
    list.textContent = "";
    lines.forEach(function (t) { list.appendChild(el("li", null, t)); });
  }
  function fillSelect(select, words, chosen) {
    if (!select.options.length) words.forEach(function (w, i) { var o = el("option", null, w); o.value = String(i); select.appendChild(o); });
    select.value = String(chosen);
  }
  function copy(inputId) {
    var input = $(inputId);
    var done = function () { A.showToast("Link copied."); A.announce("Link copied."); };
    var manual = function () { input.focus(); input.select(); A.showToast("The link is selected: copy it."); A.announce("The link is selected. Copy it."); };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(input.value).then(done, manual);
    else manual();
  }

  function renderCard() {
    var v = A.view;
    fillSelect($("name-adjective"), v.names.adjectives, v.names.chosen[0]);
    fillSelect($("name-noun"), v.names.nouns, v.names.chosen[1]);
    $("card-output").hidden = !v.card;
    if (v.card) $("card-link").value = A.linkFor("card", v.card);
  }

  function renderVisitPanel() {
    var v = A.view, crews = $("crew-list");
    if (changed(crews, v.crews.map(function (c) { return String(c.visited); }).join())) {
      v.crews.forEach(function (c) {
        var li = el("li", c.visited ? "visited" : "");
        li.appendChild(el("strong", null, c.title));
        li.appendChild(el("p", "note", c.about + " " + c.lit + " rooms lit." + (c.visited ? " ✓ visited" : "")));
        var b = el("button", null, "Visit " + c.title.replace(/^The /, ""));
        b.type = "button";
        b.setAttribute("data-crew", c.id);
        li.appendChild(b);
        crews.appendChild(li);
      });
    }
    var cards = $("card-list");
    if (changed(cards, "c" + v.cards.map(function (c) { return c.code; }).join())) {
      v.cards.forEach(function (c) {
        var li = el("li");
        var b = el("button", null, "Visit " + c.name + " again");
        b.type = "button";
        b.setAttribute("data-code", c.code);
        li.appendChild(b);
        cards.appendChild(li);
      });
    }
    setText($("visit-problem"), A.lastAction === "visit_card" ? v.problem : "");
  }

  function renderShelf() {
    var v = A.view, list = $("shelf-list");
    setText($("guests-toggle-button"), "Guest shelf (" + v.shelf.length + ")");
    setText($("wave-problem"), A.lastAction === "receive" ? v.problem || v.message : "");
    if (!changed(list, "s" + v.shelf.length)) return;
    v.shelf.slice().reverse().forEach(function (w) {
      var li = el("li");
      li.appendChild(el("strong", null, w.name + ": "));
      li.appendChild(document.createTextNode("“" + w.text + "”"));
      list.appendChild(li);
    });
    if (!v.shelf.length) list.appendChild(el("li", "note", "Nothing yet. Wave at a sample crew and they wave back."));
  }

  function renderInfo() {
    var info = A.view.info, framing = $("info-page-framing");
    if (framing.textContent) return;
    setText(framing, info.framing);
    setText($("how-heading"), info.how_heading);
    setText($("privacy-heading"), info.privacy_heading);
    setText($("pledge-heading"), info.pledge_heading);
    fillList($("how-list"), info.how);
    fillList($("privacy-list"), info.privacy);
    fillList($("pledge-list"), info.pledge);
  }

  function renderAchievements() {
    var v = A.view, list = $("achievements-list");
    var earnedNow = [];
    if (changed(list, v.achievements.map(function (a) { return a.id + a.have; }).join(","))) {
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
    setText($("achievements-count"), v.achievements_summary);
    setText($("achievements-toggle-button"), "Achievements (" + earnedNow.length + "/" + v.achievements.length + ")");
    if (A.knownEarned !== null) {
      var fresh = v.achievements.filter(function (a) { return a.earned && A.knownEarned.indexOf(a.id) === -1; });
      if (fresh.length) {
        // Added after whatever the engine just said, so neither sentence replaces the other (A.send announces A.unlocked with its message).
        A.unlocked = "Achievement unlocked: " + fresh.map(function (a) { return a.label; }).join(", ") + ".";
        A.showToast(($("toast").textContent + " " + A.unlocked).trim());
      }
    }
    A.knownEarned = earnedNow;
  }

  function renderToast() {
    // The engine's sentence is shown for the things the player did elsewhere than the room card.
    if (["scan", "card", "wave", "receive", "visit_crew", "visit_card", "leave", "reset"].indexOf(A.lastAction) !== -1) A.showToast(A.view.problem || A.view.message);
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
    $("changelog-toggle-button").textContent = "What's New (" + entries.length + ")";
  }
  A.loadChangelog = function () {
    return fetch("changelog.json").then(function (r) { return r.text(); }).then(function (text) {
      window.CHANGELOG_JSON = text;
      var data = JSON.parse(text);
      var list = Array.isArray(data) ? data : (data && data.changelog) || [];
      renderChangelog(list.slice().sort(function (a, b) { return a.date < b.date ? 1 : -1; }));
    }).catch(function () { renderChangelog([]); });
  };

  var TUTORIAL_STEPS = [
    { title: "Lantern Ring", text: "This is your station. Finish things in the other games and its rooms light up. Nothing is timed and no light ever goes out. Skip any time and reopen this from the Tutorial button." },
    { selector: "#station-holder", title: "Six rings", text: "Tap a ring to move the camera there, then tap a room. The arrow keys walk from room to room." },
    { selector: "#room-card", title: "One room, one deed", text: "Each room names a game and what lights it. A lit room shows its plaque." },
    { selector: "#goals", title: "Nearest lights", text: "Three rooms you are closest to, in any order." },
    { selector: "#hint-button", title: "Suggestions are free", text: "A nudge, then the deed, then where to start. Only when you press." },
    { selector: "#visit-toggle-button", title: "Visiting", text: "Walk a friend's station from their link, or one of three sample crews. My card makes your own link." },
    { title: "You are ready", text: "Press Look again after playing, and see what arrived." }
  ];
  A.TUTORIAL_STEPS = TUTORIAL_STEPS;
  A.initTutorial = function () {
    if (window.GameTutorial) window.GameTutorial.init(window.sharedStationTutorialSteps ? window.sharedStationTutorialSteps(TUTORIAL_STEPS) : TUTORIAL_STEPS, { gameId: "shared-station" });
  };

  A.wireKit = function () {
    ["card", "visit", "guests", "achievements", "changelog", "info-page"].forEach(function (name) { A.wirePanelToggle(name + "-toggle-button", name + "-panel"); });
    if (window.NoyvjSfx) $("sfx-slot").appendChild(window.NoyvjSfx.control());
    ["name-adjective", "name-noun"].forEach(function (id) {
      $(id).addEventListener("change", function () { A.send({ action: "name", adjective: Number($("name-adjective").value), noun: Number($("name-noun").value) }); });
    });
    $("card-button").addEventListener("click", function () { A.send({ action: "card", date: today() }); });
    $("card-copy-button").addEventListener("click", function () { copy("card-link"); });
    $("reply-copy-button").addEventListener("click", function () { copy("reply-link"); });
    function arrive() {
      // On the Desktop boot the Visit window covers the station and the visit banner, so it closes itself on arrival.
      if (window.NOYVJ_LAYOUT === "pc" && !$("visit-panel").hidden) $("visit-toggle-button").click();
      $("station-panel").scrollIntoView({ block: "start" });
      $("station-panel").focus({ preventScroll: true });
    }
    $("crew-list").addEventListener("click", function (e) {
      var b = e.target.closest("[data-crew]");
      if (b) { A.send({ action: "visit_crew", crew: b.getAttribute("data-crew") }); arrive(); }
    });
    $("card-list").addEventListener("click", function (e) {
      var b = e.target.closest("[data-code]");
      if (b) { A.send({ action: "visit_card", code: b.getAttribute("data-code") }); arrive(); }
    });
    $("visit-button").addEventListener("click", function () {
      var reply = A.send({ action: "visit_card", code: $("visit-input").value });
      if (reply && !reply.problem) { $("visit-input").value = ""; arrive(); }
    });
    $("receive-button").addEventListener("click", function () {
      var reply = A.send({ action: "receive", code: $("wave-input").value });
      if (reply && !reply.problem) $("wave-input").value = "";
    });
    [["visit-input", "visit-button"], ["wave-input", "receive-button"]].forEach(function (pair) {
      $(pair[0]).addEventListener("keydown", function (e) { if (e.key === "Enter") { e.preventDefault(); $(pair[1]).click(); } });
    });
    $("wave-button").addEventListener("click", function () { A.send({ action: "wave", wave: Number($("wave-select").value) }); });
    $("leave-button").addEventListener("click", function () { A.send({ action: "leave" }); $("station-panel").focus({ preventScroll: true }); });
  };

  /* A card or wave link that opened the page (index.html keeps it in window.SHARED_STATION_LINK), or one pasted into the address bar later. */
  A.openLink = function (link) {
    if (!link) return;
    if (link.kind === "wave") {
      A.send({ action: "receive", code: link.code });
      $("guests-panel").hidden = false;
      $("guests-toggle-button").setAttribute("aria-expanded", "true");
      return;
    }
    var reply = A.send({ action: "visit_card", code: link.code });
    if (reply && reply.problem) {
      $("visit-panel").hidden = false;
      $("visit-toggle-button").setAttribute("aria-expanded", "true");
    }
  };
  A.renderers.push(renderCard, renderVisitPanel, renderShelf, renderInfo, renderToast, renderAchievements);
})();
