/* Space Museum, part 4: the stats, goals, floor plan, signs, suggestion ladder, difficulty, About, What's New and the tutorial. Glue only. */
(function () {
  "use strict";

  var A = window.SpaceMuseumApp;
  var $ = A.$, el = A.el, changed = A.changed, setText = A.setText;

  function renderStats() {
    var t = A.view.totals;
    setText($("stat-lit"), t.lit + "/" + t.rooms);
    setText($("stat-arranged"), t.arranged + "/" + t.arrangements);
    setText($("stat-finds"), t.finds + "/" + t.finds_total);
    setText($("stat-percent"), t.percent + "%");
    $("museum-fill").style.width = t.percent + "%";
    setText($("donations-line"), "Donations shelf (objects from other games, a bonus): " + t.donations + ".");
  }

  function renderGoals() {
    var list = $("goals-list");
    if (!changed(list, "g" + JSON.stringify(A.view.goals))) return;
    if (!A.view.goals.length) { list.appendChild(el("li", null, "Every brief and arrangement is done. The ring is yours.")); return; }
    A.view.goals.forEach(function (g) {
      var li = el("li");
      var b = A.button(g.label, "goal-go");
      b.setAttribute("data-go", g.room);
      li.appendChild(b);
      li.appendChild(el("span", "goal-text", g.description));
      var bar = el("span", "bar");
      bar.setAttribute("aria-hidden", "true");
      var fill = el("span", "bar-fill");
      fill.style.width = Math.round(100 * g.have / g.need) + "%";
      bar.appendChild(fill);
      li.appendChild(bar);
      li.appendChild(el("span", "goal-count", g.have + "/" + g.need));
      list.appendChild(li);
    });
  }

  function renderFloor() {
    var t = A.view.totals;
    setText($("floor-summary"), t.lit + " of " + t.rooms + " lamps lit · " + t.arranged + " of " + t.arrangements + " arrangements · " + t.finds +
      " of " + t.finds_total + " finds · " + t.signs + " signs hung");
    var holder = $("floor-holder");
    if (holder.dataset.sig !== A.view.floor) {
      var active = document.activeElement;
      var had = active && holder.contains(active) ? active.getAttribute("data-go") : null;
      holder.dataset.sig = A.view.floor;
      holder.innerHTML = A.view.floor;          // drawn by render.py
      if (had) holder.querySelector('[data-go="' + had + '"]').focus({ preventScroll: true });
    }
    var d = A.view.donations;
    setText($("donations-summary"), d.count ? d.count + " objects from other games. They never count towards the museum percentage."
      : "Nothing from other games yet. Achievements you earn anywhere on the site can be shown here.");
    var list = $("donations-list");
    if (changed(list, "d" + JSON.stringify(d.by_game))) d.by_game.forEach(function (row) { list.appendChild(el("li", null, row[0] + ": " + row[1])); });
  }

  function options(select, values, chosen, blank) {
    if (changed(select, blank + values.join("|"))) {
      (blank ? [""] : []).concat(values).forEach(function (v, i) {
        var o = el("option", null, v || blank);
        o.value = v;
        select.appendChild(o);
      });
    }
    if (select.dataset.chosen !== chosen) { select.dataset.chosen = chosen; select.value = chosen; }
  }

  function renderLabels() {
    var v = A.view, room = v.room;
    var first = $("sign-first"), second = $("sign-second");
    if (first.dataset.room !== room.id) { first.dataset.room = room.id; first.dataset.chosen = second.dataset.chosen = null; }
    options(first, v.words.sign_first, room.sign[0] || "", "choose");
    options(second, v.words.sign_second, room.sign[1] || "", "choose");
    setText($("sign-line"), room.sign.length ? "The sign says: " + room.sign.join(" ") : "No sign yet. Every third sign brings a find.");
    var row = $("cards-row");
    if (changed(row, room.id + JSON.stringify(room.cases))) {
      room.cases.forEach(function (c) {
        var label = el("label", null, c.name + " card ");
        var select = el("select");
        select.setAttribute("data-card", c.slot);
        [""].concat(v.words.card).forEach(function (w) { var o = el("option", null, w || "no card"); o.value = w; o.disabled = !w && Boolean(c.word); select.appendChild(o); });
        select.value = c.word;
        label.appendChild(select);
        row.appendChild(label);
      });
    }
    $("look-row").hidden = !room.lit;
    var look = $("look-select");
    if (changed(look, v.words.looks.join("|"))) v.words.looks.forEach(function (name, i) { var o = el("option", null, name); o.value = String(i); look.appendChild(o); });
    look.value = String(room.look);
  }

  function renderHints() {
    var h = A.view.hint;
    setText($("hint-target"), h.job ? "For " + h.title + ": " + h.text : h.title);
    var btn = $("hint-button");
    btn.hidden = !h.job || h.rung >= 3;
    setText(btn, h.rung === 0 ? "Would you like a suggestion?" : (h.rung === 1 ? "A hint: two objects" : "Show a whole answer"));
    $("hint-nudge").hidden = !h.nudge;
    setText($("hint-nudge"), h.nudge ? "Nudge: " + h.nudge : "");
    $("hint-hint").hidden = !h.hint;
    setText($("hint-hint"), h.hint ? "Hint: " + h.hint : "");
    $("hint-answer").hidden = !h.answer.length;
    var steps = $("hint-steps");
    if (changed(steps, "s" + h.answer.join("|"))) h.answer.forEach(function (s) { steps.appendChild(el("li", null, s)); });
    $("use-button").hidden = !h.answer.length;
    $("again-button").hidden = !h.rung;
  }

  function goFrom(e) {
    var node = e.target.closest("[data-go]");
    if (!node) return;
    A.send({ action: "room", id: node.getAttribute("data-go") });
    var panel = $("room-panel");
    if (document.documentElement.getAttribute("data-layout") !== "pc") panel.scrollIntoView({ block: "start" });
    panel.focus({ preventScroll: true });
  }

  A.wirePanels = function () {
    A.wirePanelToggle("floor-toggle-button", "floor-panel");
    $("floor-holder").addEventListener("click", goFrom);
    $("floor-holder").addEventListener("keydown", function (e) {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); goFrom(e); }
    });
    $("goals-list").addEventListener("click", goFrom);
    $("sign-button").addEventListener("click", function () { A.send({ action: "sign", first: $("sign-first").value, second: $("sign-second").value }); });
    $("cards-row").addEventListener("change", function (e) {
      var s = e.target.closest("[data-card]");
      if (s && s.value) A.send({ action: "card", slot: s.getAttribute("data-card"), word: s.value });
    });
    $("look-select").addEventListener("change", function () { A.send({ action: "look", value: Number($("look-select").value) }); });
    $("hint-button").addEventListener("click", function () {
      A.send({ action: "hint" });
      if ($("hint-button").hidden && document.activeElement === document.body) $("hint-box").focus();
    });
    $("use-button").addEventListener("click", function () { A.selected = ""; A.send({ action: "use" }); });
    $("again-button").addEventListener("click", function () { A.send({ action: "again" }); $("hint-button").focus(); });
  };

  function renderAchievements() {
    var v = A.view;
    var list = $("achievements-list");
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
    var earnedNow = v.achievements.filter(function (a) { return a.earned; }).map(function (a) { return a.id; });
    setText($("achievements-count"), v.achievements_summary.text);
    setText($("achievements-toggle-button"), "Achievements (" + earnedNow.length + "/" + v.achievements.length + ")");
    if (A.knownEarned !== null) {
      var fresh = v.achievements.filter(function (a) { return a.earned && A.knownEarned.indexOf(a.id) === -1; });
      if (fresh.length) {
        var text = "Achievement unlocked: " + fresh.map(function (a) { return a.label; }).join(", ") + ".";
        A.showToast(($("toast").textContent + " " + text).trim());
        A.announce((v.message + " " + text).trim());
      }
    }
    A.knownEarned = earnedNow;
  }

  // ---- About, What's New and the tutorial ----
  function fillList(list, lines) {
    list.textContent = "";
    lines.forEach(function (t) { list.appendChild(el("li", null, t)); });
  }
  function renderInfo() {
    var info = A.view.info, body = $("info-page-panel");
    if (!info || body.dataset.built === "1") return;
    body.dataset.built = "1";
    setText($("info-page-framing"), info.framing);
    setText($("made-up"), info.made_up);
    setText($("how-heading"), info.how_heading);
    setText($("reads-heading"), info.reads_heading);
    setText($("pledge-heading"), info.pledge_heading);
    fillList($("how-list"), info.how);
    fillList($("reads-list"), info.reads);
    fillList($("pledge-list"), info.pledge);
  }

  // The page sets window.CHANGELOG_JSON (the raw text of changelog.json) for shared/whats-new-banner.js.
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
    { title: "The curator", text: "You arrange a quiet museum. Nothing is timed and nothing is lost. Skip any time and reopen this from the Tutorial button." },
    { selector: "#tray-list", title: "The tray", text: "Pick an object here. Each one has a theme, a size and a source." },
    { selector: "#room-holder", title: "The room", text: "Then choose a place for it. Tap a filled place to pick its object up again." },
    { selector: "#jobs-list", title: "The brief", text: "Meet the brief to light the lamp. The two arrangements are optional, and each brings a find." },
    { selector: "#room-tabs", title: "Twelve rooms", text: "Walk anywhere: every room is open from the start." },
    { selector: "#hint-button", title: "Suggestions are free", text: "A nudge, two objects, then a whole answer. Only when you press." },
    { selector: "#floor-toggle-button", title: "The floor plan", text: "The whole ring, and the Donations shelf of objects from other games." },
    { selector: "#difficulty-slot", title: "Difficulty", text: "Normal is the game as designed. Easy and Hard only change the help you get." },
    { title: "You are ready", text: "Set three things in the Atrium. It saves as you go." }
  ];
  A.initTutorial = function () {
    if (window.GameTutorial) window.GameTutorial.init(window.spaceMuseumTutorialSteps(TUTORIAL_STEPS), { gameId: "space-museum" });
  };
  A.wireKit = function () {
    ["achievements", "changelog", "info-page"].forEach(function (name) { A.wirePanelToggle(name + "-toggle-button", name + "-panel"); });
    if (window.NoyvjSfx) $("sfx-slot").appendChild(window.NoyvjSfx.control());
  };

  A.renderers.push(renderInfo, renderAchievements);
  A.renderers.push(renderStats, renderGoals, renderFloor, renderLabels, renderHints);

  // ---- difficulty (shared/difficulty.js keeps the choice; the engine is told) ----
  var DIFF_TEXT = {
    easy: "Objects that would help are marked in the tray, and a suggestion opens two steps at once.",
    normal: "The game as designed: each part of a brief shows how far along it is.",
    hard: "Each part of a brief only says met or not yet, with no counts."
  };
  A.sendDifficulty = function () {
    if (!window.NoyvjDifficulty) return A.send({ action: "open" });
    return A.send({ action: "difficulty", level: window.NoyvjDifficulty.get(A.DIFF_GAME) });
  };
  A.wireDifficulty = function () {
    if (!window.NoyvjDifficulty) return;
    window.NoyvjDifficulty.mount("#difficulty-slot", { game: A.DIFF_GAME, collapsible: true, descriptions: DIFF_TEXT });
    window.NoyvjDifficulty.onChange(function (d) { if (d.game === A.DIFF_GAME) A.sendDifficulty(); });
  };
})();
