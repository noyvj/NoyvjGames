/* Undersleep, part 4: goals, suggestions, achievements, About, What's New, sound and the tutorial steps. Glue only. */
(function () {
  "use strict";

  var A = window.UndersleepApp;
  var $ = A.$, el = A.el, setText = A.setText;

  function fill(list, lines) {
    list.textContent = "";
    lines.forEach(function (t) { list.appendChild(el("li", null, t)); });
  }

  function renderInfo() {
    var info = A.view.info, box = $("info-page-framing");
    if (box.dataset.built === "1") return;
    box.dataset.built = "1";
    setText(box, info.framing);
    fill($("how-list"), info.how);
    fill($("pledge-list"), info.pledge);
  }

  function renderModes() {
    var v = A.view, row = $("mode-row");
    var on = v.modes.filter(function (m) { return m.on; })[0];
    setText($("mode-name"), on.name);
    setText($("challenge-line"), v.challenge);
    $("restart-button").hidden = !v.can_restart;
    if (!A.changed(row, JSON.stringify(v.modes))) return;
    v.modes.forEach(function (m) {
      var card = el("div", "good" + (m.on ? " owned" : ""));
      card.appendChild(el("strong", null, m.name));
      card.appendChild(el("span", "note", m.about));
      var b = A.button("", m.on ? "\u2713 Playing" : "Play", "m-" + m.id, function () {
        A.selected = null; A.forgetDebrief(); A.send({ action: "set_mode", id: m.id });
        $("ways-details").open = false;
      });
      b.setAttribute("aria-pressed", String(m.on));
      card.appendChild(b);
      row.appendChild(card);
    });
    A.restoreFocus(row);
  }

  function renderRoster() {
    var v = A.view, row = $("roster-row");
    row.hidden = !(v.mode === "days" || v.mode === "sandbox");
    if (!A.changed(row, JSON.stringify(v.roster.map(function (r) { return [r.id, r.name, r.on, r.day, r.portrait]; })))) return;
    v.roster.forEach(function (r) {
      var b = A.button("person", "", "who-" + r.id, function () { A.selected = null; A.forgetDebrief(); A.send({ action: "set_character", id: r.id }); });
      var face = el("span", "mini-face");
      face.innerHTML = r.portrait;
      face.setAttribute("aria-hidden", "true");
      b.appendChild(face);
      b.appendChild(el("span", null, (r.on ? "\u2713 " : "") + r.name));
      b.appendChild(el("span", "small", "Day " + (r.day + 1)));
      b.setAttribute("aria-pressed", String(r.on));
      b.title = r.blurb;
      row.appendChild(b);
    });
    A.restoreFocus(row);
  }

  function renderGoals() {
    var list = $("goals-list");
    if (!A.changed(list, JSON.stringify(A.view.goals))) return;
    A.view.goals.forEach(function (g) {
      var li = el("li");
      li.appendChild(el("strong", null, g.label + (g.need > 1 ? " " + g.have + "/" + g.need : "")));
      li.appendChild(el("span", "note", g.text));
      list.appendChild(li);
    });
    if (!A.view.goals.length) list.appendChild(el("li", null, "Every achievement is yours. Enjoy the quiet."));
  }

  function renderHint() {
    var h = A.view.hint;
    $("hint-nudge").hidden = !h.nudge;
    setText($("hint-nudge"), h.nudge);
    $("hint-hint").hidden = !h.hint;
    setText($("hint-hint"), h.hint);
    $("hint-apply").hidden = !h.apply;
    setText($("hint-button"), h.rung === 0 ? "Would you like a suggestion?" : h.rung >= 3 ? "That is the whole suggestion" : "A little more, please");
  }

  function renderAchievements() {
    var v = A.view, list = $("achievements-list");
    if (A.changed(list, v.achievements.map(function (a) { return a.id + a.have; }).join(","))) {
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
    var now = v.achievements.filter(function (a) { return a.earned; }).map(function (a) { return a.id; });
    setText($("achievements-count"), v.achievements_summary.text);
    setText($("achievements-toggle-button"), "Achievements (" + now.length + "/" + v.achievements.length + ")");
    if (A.knownEarned !== null && A.knownEarned !== undefined) {
      var fresh = v.achievements.filter(function (a) { return a.earned && A.knownEarned.indexOf(a.id) === -1; });
      if (fresh.length) {
        var text = "Achievement unlocked: " + fresh.map(function (a) { return a.label; }).join(", ") + ".";
        A.showToast(text);
        A.announce(text);
      }
    }
    A.knownEarned = now;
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
    { title: "One small person", text: "Fill their day, run it, and see how it went. Nothing is timed and nothing is lost. Skip any time and reopen this from the Tutorial button." },
    { selector: "#ring-holder", title: "The ring", text: "A whole day, midnight at the top. Press a block to pick it up and drag it round. Press empty ring to add the block you chose." },
    { selector: "#block-list", title: "Or use the list", text: "The same day as buttons. Arrow keys move and resize, Delete removes." },
    { selector: "#rhythm-card", title: "Rhythm", text: "Similar times day after day make the peaks taller. The clock drifts gently toward your routine." },
    { selector: "#run-button", title: "Run the day", text: "You may meet a small question. Either answer is fine." },
    { selector: "#hint-button", title: "Suggestions", text: "Only when you ask, and free." },
    { selector: "#home-panel", title: "Home", text: "What you earn becomes things on the shelf, new kinds of block and new jobs." },
    { title: "You are ready", text: "A day is already laid out. It saves as you go." }
  ];
  A.initTutorial = function () {
    if (window.GameTutorial) window.GameTutorial.init(window.undersleepTutorialSteps ? window.undersleepTutorialSteps(TUTORIAL_STEPS) : TUTORIAL_STEPS, { gameId: "undersleep" });
    if (window.MobileDock) window.MobileDock.init("#run-row");
    if (window.MobileHud) window.MobileHud.init([
      { selector: "#hud-energy", label: "Energy" }, { selector: "#hud-mood", label: "Mood" }, { selector: "#hud-rhythm", label: "Rhythm" }
    ]);
  };

  A.wireKit = function () {
    ["achievements", "changelog", "info-page"].forEach(function (name) { A.wirePanelToggle(name + "-toggle-button", name + "-panel"); });
    $("restart-button").addEventListener("click", function () {
      A.askThen("undersleep-restart", "Start this one again from day one? Only this run is cleared.", "Start again",
        function () { A.selected = null; A.send({ action: "restart" }); });
    });
    $("hint-button").addEventListener("click", function () { A.send({ action: "hint" }); });
    $("hint-apply").addEventListener("click", function () { A.selected = null; var r = A.send({ action: "apply_hint" }); if (r) A.showToast(r.message); });
    if (window.NoyvjSfx) $("sfx-slot").appendChild(window.NoyvjSfx.control());
    document.addEventListener("keydown", function (event) {
      if (event.key === "h" && !event.ctrlKey && !event.metaKey && !event.altKey && !/INPUT|SELECT|TEXTAREA/.test(event.target.tagName) && A.engine) {
        A.send({ action: "hint" });
      }
    });
  };
  A.renderers.push(renderInfo, renderModes, renderRoster, renderGoals, renderHint, renderAchievements);
})();
