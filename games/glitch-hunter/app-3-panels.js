/* Glitch Hunter, part 3: the stats, goals, hint ladder, room picker, Defect Wall, difficulty choice and the Glitch Log. */
(function () {
  "use strict";

  var A = window.GlitchHunterApp;
  var $ = A.$, el = A.el, setText = A.setText;

  /* Bring the room into view on the long Classic page. The Desktop frame never scrolls as a whole, so it only takes the focus there. */
  A.showRoom = function () {
    if (document.documentElement.getAttribute("data-layout") !== "pc") $("room-panel").scrollIntoView({ block: "start" });
    $("room-panel").focus({ preventScroll: true });
  };

  function renderStats() {
    var s = A.view.stats;
    setText($("stat-rooms"), s.rooms);
    setText($("stat-found"), s.found);
    setText($("stat-quirks"), s.quirks);
    setText($("stat-decoys"), s.decoys);
    var list = $("goals-list");
    if (A.changed(list, A.view.goals.map(function (g) { return g.id + g.have; }).join(","))) {
      if (!A.view.goals.length) list.appendChild(el("li", null, "Every goal is done."));
      A.view.goals.forEach(function (g) {
        var li = el("li");
        li.appendChild(el("span", "goal-name", g.label));
        li.appendChild(el("span", "note", " " + g.description + " " + g.have + "/" + g.need));
        var bar = el("progress");
        bar.max = g.need; bar.value = g.have;
        bar.setAttribute("aria-label", g.label + ": " + g.have + " of " + g.need);
        li.appendChild(bar);
        list.appendChild(li);
      });
    }
  }

  function renderHints() {
    var h = A.view.hints;
    var ids = ["hint-nudge", "hint-hint", "hint-answer"];
    ids.forEach(function (id, i) {
      $(id).hidden = !h.lines[i];
      setText($(id), h.lines[i] || "");
    });
    setText($("hint-button"), h.button);
    $("hint-button").disabled = !h.more;
    $("play-button").hidden = !h.can_play;
    var clip = $("hint-clip");
    if (A.lastAction === "room" || A.lastAction === "newgame") { if (clip.stopClip) clip.stopClip(); clip.hidden = true; clip.textContent = ""; }
    if (A.lastAction === "play" && A.view.frames) A.clip(clip, A.view.frames, "The answer, played");
  }

  function renderPicker() {
    var v = A.view, holder = $("room-picker");
    var sig = v.chapters.map(function (c) { return c.rooms.map(function (r) { return r.mark + r.current; }).join(); }).join();
    if (!A.changed(holder, sig)) return;
    v.chapters.forEach(function (chapter, c) {
      var group = el("div", "chapter");
      group.appendChild(el("h3", null, (c + 1) + ". " + chapter.name));
      group.appendChild(el("p", "note", chapter.blurb));
      var row = el("div", "room-row");
      chapter.rooms.forEach(function (r) {
        var b = el("button", "room-button" + (r.current ? " current" : "") + (r.found ? " found" : "") + (r.checked ? " checked" : ""));
        b.type = "button";
        b.setAttribute("data-room", r.id);
        b.setAttribute("aria-label", "Room " + r.number + ", " + r.name + ", " + r.mark);
        if (r.current) b.setAttribute("aria-current", "true");
        b.appendChild(el("span", "room-number", String(r.number)));
        b.appendChild(el("span", "room-mark", r.checked ? "✓" : r.found ? "!" + r.found : r.left ? "out" : "·"));
        b.addEventListener("click", function () {
          A.send({ action: "room", id: r.id });
          A.showRoom();
        });
        row.appendChild(b);
      });
      group.appendChild(row);
      holder.appendChild(group);
    });
    holder.appendChild(el("p", "note", "· not tried   !2 two logged   out left cleanly   ✓ signed off"));
  }

  function renderWall() {
    var list = $("wall-list");
    if (!A.changed(list, A.view.wall.map(function (w) { return w.id + w.rooms; }).join())) return;
    A.view.wall.forEach(function (poster) {
      var li = el("li", "poster" + (poster.known ? " known" : ""));
      li.appendChild(el("strong", null, poster.known ? poster.name : "?????"));
      li.appendChild(el("span", null, poster.text));
      if (poster.known) li.appendChild(el("span", "note", "Caught in " + poster.rooms + " room" + (poster.rooms === 1 ? "" : "s") + "."));
      list.appendChild(li);
    });
  }

  function logPage(page) {
    var li = el("li", "log-page" + (page.found ? " found" : ""));
    var where = page.number ? "Room " + page.number + (page.room_name ? ", " + page.room_name : "") : "";
    li.appendChild(el("strong", null, page.found ? page.name : page.rule));
    if (!page.found) {
      li.appendChild(el("span", "note", " Not yet." + (where ? " (" + where + ")" : "")));
      return li;
    }
    li.appendChild(el("p", "note", where + ". Broke: " + page.rule));
    li.appendChild(el("p", "note", page.quirk + ". " + page.cause));
    li.appendChild(el("p", "tester-note", page.note));
    li.appendChild(el("p", "log-moves", "Your " + page.count + " moves: " + page.moves + ". Fewest possible: " + page.par + "."));
    var row = el("div", "nav-row");
    var watch = el("button", null, "Watch it"), go = el("button", null, "Go to the room");
    watch.type = "button"; go.type = "button";
    var clip = el("div", "clip");
    clip.hidden = true;
    watch.addEventListener("click", function () {
      var out = A.send({ action: "replay", room: page.room, event: page.event });
      if (out && out.frames) A.clip(clip, out.frames, "Replay of " + page.name);
    });
    go.addEventListener("click", function () {
      A.send({ action: "room", id: page.room });
      if (!$("log-panel").hidden) $("log-toggle-button").click();
      A.showRoom();
    });
    row.appendChild(watch); row.appendChild(go);
    li.appendChild(row);
    li.appendChild(clip);
    return li;
  }

  function renderLog() {
    var log = A.view.log;
    if (!log) return;
    var holder = $("log-chapters");
    var open = Array.prototype.map.call(holder.querySelectorAll("details"), function (d) { return d.open; });
    holder.textContent = "";
    var found = 0, total = 0;
    log.chapters.forEach(function (chapter, c) {
      found += chapter.found; total += chapter.total;
      var fold = el("details");
      fold.open = open.length ? Boolean(open[c]) : c === A.view.room.chapter;
      fold.appendChild(el("summary", null, chapter.name + ": " + chapter.found + " of " + chapter.total));
      var list = el("ul", "log-list");
      chapter.pages.forEach(function (page) { list.appendChild(logPage(page)); });
      fold.appendChild(list);
      holder.appendChild(fold);
    });
    var text = found + " of " + total + " pages filled.";
    if (log.checked.length) text += " No glitch here, checked: " + log.checked.map(function (r) { return "Room " + r.number; }).join(", ") + ".";
    setText($("log-summary"), text);
  }

  var DESCRIPTIONS = {
    easy: "The rule card marks which rule looks thin, and blank log pages name their room.",
    normal: "Blank log pages name the rule. Hints are there when you ask.",
    hard: "Blank log pages say nothing, and the hint ladder stops before the answer."
  };

  A.sendDifficulty = function () {
    var level = window.NoyvjDifficulty ? window.NoyvjDifficulty.get("glitch-hunter") : "normal";
    A.send({ action: "difficulty", level: level });
    if (!$("log-panel").hidden) A.send({ action: "log" });
  };

  A.wirePanels = function () {
    $("hint-button").addEventListener("click", function () { A.send({ action: "hint" }); });
    $("play-button").addEventListener("click", function () {
      var out = A.send({ action: "play" });
      if (out && out.stamp.some(function (s) { return s.new; })) document.dispatchEvent(new CustomEvent("noyvj-level-complete"));
    });
    A.wirePanelToggle("log-toggle-button", "log-panel");
    if (window.NoyvjDifficulty) {
      window.NoyvjDifficulty.mount("#difficulty-slot", { game: "glitch-hunter", descriptions: DESCRIPTIONS, collapsible: true });
      window.NoyvjDifficulty.onChange(function (change) { if (change.game === "glitch-hunter") A.sendDifficulty(); });
    }
  };
  A.renderers.push(renderStats, renderHints, renderPicker, renderWall, renderLog);
})();
