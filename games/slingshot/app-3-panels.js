/* Slingshot, part 3 of 4: the missions panel, the Moon Atlas and its cards, About and What's New. Glue only; every rule is in the engine. */
(function () {
  "use strict";

  var A = window.SlingshotApp;
  var $ = A.$,
      setText = A.setText,
      el = A.el,
      svgEl = A.svgEl,
      showToast = A.showToast,
      plural = A.plural,
      setPanel = A.setPanel,
      gotoMission = A.gotoMission,
      bodyGlyph = A.bodyGlyph,
      lsGet = A.lsGet,
      askThen = A.askThen,
      send = A.send;

  function renderChapters() {
    var sig = JSON.stringify(A.view.chapters);
    if (sig === A.chaptersSig) return;
    A.chaptersSig = sig;
    var holder = $("chapter-list");
    holder.textContent = "";
    A.view.chapters.forEach(function (ch) {
      var block = el("section", "chapter-block");
      block.setAttribute("aria-label", ch.name);
      block.appendChild(el("h3", null, "Chapter " + ch.id + ": " + ch.name + " - " + ch.done + " of " + ch.total + " done"));
      block.appendChild(el("p", "note blurb", ch.blurb + (ch.suggested ? "" : " Suggested after " + ch.need_total + " finished missions in " + ch.after + (ch.need ? " (" + ch.need + " more)." : "."))));
      var list = el("ul", "mission-list");
      ch.missions.forEach(function (m) {
        var item = el("li");
        var btn = el("button", "mission-btn" + (m.done ? " done" : "") + (m.current ? " current" : ""));
        btn.type = "button";
        btn.setAttribute("data-mission", m.id);
        if (m.current) btn.setAttribute("aria-current", "true");
        btn.appendChild(el("span", "mb-name", (m.done ? "✓ " : "") + ch.id + "." + m.number + " " + m.name));
        btn.appendChild(el("span", "mb-meta", (m.done ? "Done, fuel " + m.fuel.toFixed(2) + " of " + m.budget.toFixed(2) + " km/s" : "To " + m.dest + ", budget " + m.budget.toFixed(2) + " km/s") + ""));
        btn.addEventListener("click", function () {
          gotoMission(m.id);
          setPanel("missions-panel", "missions-toggle-button", false);
        });
        item.appendChild(btn);
        list.appendChild(item);
      });
      block.appendChild(list);
      holder.appendChild(block);
    });
  }

  function renderAtlas() {
    var cols = A.view.atlas.columns;
    var sig = JSON.stringify(cols);
    if (sig === A.atlasSig) return;
    A.atlasSig = sig;
    var svg = $("atlas");
    svg.textContent = "";
    var W = 70 + cols.length * 130, H = 90 + Math.max.apply(null, cols.map(function (c) { return c.marks.length; })) * 54 + 30;
    svg.setAttribute("viewBox", "0 0 " + W + " " + H);
    svg.style.minWidth = Math.min(W, 900) + "px";
    svgEl("rect", { x: 0, y: 0, width: W, height: H, "class": "c-bg" }, svg);
    svgEl("line", { x1: 30, y1: 46, x2: W - 20, y2: 46, "class": "a-axis" }, svg);
    svgEl("text", { x: 30, y: 24, "class": "a-note" }, svg).textContent = "Near the Sun  →  far from the Sun (not to scale)";
    cols.forEach(function (col, ci) {
      var x = 70 + ci * 130;
      var r = col.radius ? 6 + 3.2 * Math.log10(Math.max(1, col.radius)) : 10;
      bodyGlyph(svg, x, 46, Math.min(18, r), col.kind === "space" ? "c-central" : "c-body");
      svgEl("text", { x: x, y: 82, "class": "a-title", "text-anchor": "middle" }, svg).textContent = col.label;
      svgEl("text", { x: x, y: 98, "class": "a-tag", "text-anchor": "middle" }, svg).textContent = col.done + " of " + col.total + " done";
      col.marks.forEach(function (mk, mi) {
        var y = 130 + mi * 54;
        var g = svgEl("g", { "class": "a-mark" + (mk.done ? " done" : "") + (mk.open ? "" : " locked") + (mk.current ? " current" : ""), tabindex: "0", role: "button", "data-mission": mk.id }, svg);
        g.setAttribute("aria-label", "Chapter " + mk.chapter + " mission " + mk.number + ", " + mk.name + (mk.done ? ", done, fuel " + mk.fuel.toFixed(2) + " km/s, " + mk.saved_pct + " percent under budget" : mk.open ? ", not done yet" : ", locked"));
        svgEl("circle", { cx: x, cy: y, r: 17, "class": "a-ring" }, g);
        if (mk.done) svgEl("circle", { cx: x, cy: y, r: 12, "class": "a-ring2" }, g);
        svgEl("text", { x: x, y: y + 5, "class": "a-num", "text-anchor": "middle" }, g).textContent = mk.done ? "✓" : mk.chapter + "." + mk.number;
        svgEl("text", { x: x, y: y + 31, "class": "a-sub", "text-anchor": "middle" }, g).textContent = mk.done ? mk.fuel.toFixed(2) + " km/s" : mk.open ? "to do" : "locked";
        var go = function () {
          if (!mk.open) { showToast("That chapter is not open yet."); return; }
          gotoMission(mk.id);
          setPanel("atlas-panel", "atlas-toggle-button", false);
        };
        g.addEventListener("click", go);
        g.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); go(); } });
      });
    });
    var text = $("atlas-text");
    text.textContent = "";
    cols.forEach(function (col) {
      var p = el("p", null, col.label + ": " + col.done + " of " + col.total + " done. ");
      p.appendChild(document.createTextNode(col.marks.map(function (mk) {
        return mk.chapter + "." + mk.number + " " + mk.name + (mk.done ? " (done, " + mk.fuel.toFixed(2) + " km/s, " + mk.saved_pct + " percent under budget)" : mk.open ? " (to do)" : " (locked)");
      }).join("; ") + "."));
      text.appendChild(p);
    });
  }

  function renderCards() {
    var sig = JSON.stringify(A.view.cards);
    if (sig === A.cardsSig) return;
    A.cardsSig = sig;
    var holder = $("atlas-cards");
    holder.textContent = "";
    $("cards-empty").hidden = A.view.cards.length > 0;
    A.view.cards.forEach(function (c) {
      var d = el("details", "card");
      d.id = "card-" + c.id;
      d.appendChild(el("summary", null, c.label + " - best fuel " + c.best.toFixed(2) + " km/s (" + plural(c.missions, "mission", "missions") + " done)"));
      var dl = el("dl");
      c.lines.forEach(function (row) {
        dl.appendChild(el("dt", null, row.title));
        dl.appendChild(el("dd", null, row.text));
      });
      d.appendChild(dl);
      d.appendChild(el("p", "card-src", "Source: " + c.source));
      var live = el("p", "card-live note", "");
      live.setAttribute("aria-live", "polite");
      d.appendChild(live);
      d.addEventListener("toggle", function () { if (d.open) loadLiveCard(c, live); });
      holder.appendChild(d);
    });
  }

  // ---- About, What's New -------------------------------------------------------------------------------------
  function listFill(id, items) {
    var node = $(id);
    node.textContent = "";
    items.forEach(function (text) { node.appendChild(el("li", null, text)); });
  }
  function renderInfo() {
    var info = A.view.info;
    if (!info) return;
    setText($("info-page-framing"), info.framing);
    setText($("pledge-heading"), info.pledge_heading);
    listFill("pledge-list", info.pledge);
    setText($("how-heading"), info.how_heading);
    listFill("how-list", info.how);
    setText($("model-heading"), info.model_heading);
    listFill("model-list", info.model);
    setText($("facts-heading"), info.facts_heading);
    var list = $("info-page-sources");
    if (list.dataset.drawn) return;
    list.dataset.drawn = "1";
    info.facts.forEach(function (fact) {
      var item = el("li", "info-page-source");
      item.appendChild(el("strong", null, fact.heading));
      item.appendChild(el("p", "info-page-framing", fact.fact));
      item.appendChild(el("p", "info-page-tie-in", fact.tie_in));
      var link = el("a", null, fact.source.title);
      link.href = fact.source.url; link.target = "_blank"; link.rel = "noopener noreferrer";
      var src = el("p", "info-page-source-note");
      src.appendChild(document.createTextNode("Source: "));
      src.appendChild(link);
      src.appendChild(document.createTextNode(", " + fact.source.publisher + ". Read on " + fact.source.date_read + "."));
      item.appendChild(src);
      list.appendChild(item);
    });
  }
  function renderChangelog(entries) {
    var holder = $("changelog-entries");
    holder.textContent = "";
    entries.forEach(function (entry) {
      var row = el("article", "changelog-entry");
      row.appendChild(el("div", "changelog-date", entry.date));
      row.appendChild(el("p", "changelog-text", entry.entry));
      holder.appendChild(row);
    });
    var long = document.querySelector("#changelog-toggle-button .btn-long");
    if (long) long.textContent = "What's New (" + entries.length + ")";
  }
  function loadChangelog() {
    return fetch("changelog.json").then(function (r) { return r.text(); }).then(function (text) {
      window.CHANGELOG_JSON = text;       // shared/whats-new-banner.js reads this to show a returning player only what is new
      var data = JSON.parse(text);
      var list = Array.isArray(data) ? data : (data && data.changelog) || [];
      renderChangelog(list.slice().sort(function (a, b) { return a.date < b.date ? 1 : -1; }));
    }).catch(function () { renderChangelog([]); });
  }

  // ---- the suggestion ladder (the engine decides every rung; this shows what it sent) --------------------------------
  var RUNG_LABELS = { 1: "Nudge", 2: "Hint", 3: "Answer" };
  function renderHints() {
    var ui = A.view.hint_ui;
    var shown = lsGet("slingshot:hints-hidden") !== "1";
    $("hint-box").hidden = !shown || !ui.available;
    $("hints-checkbox").checked = shown;
    var button = $("hint-button");
    button.hidden = ui.next === 0;
    setText(button, ui.label || "Would you like a suggestion?");
    $("hint-use-button").hidden = !ui.can_use;
    var note = "";
    if (ui.next === 1) note = ui.opens_two ? "On Easy this opens the nudge and the hint together. Nothing is shown until you press." : "Nothing is shown until you press.";
    else if (ui.next === 3) note = ui.confirm ? "This shows the whole suggested plan as a dotted guide. It asks first." : "This shows the whole suggested plan as a dotted guide.";
    else if (ui.limit) note = "Hard has no answer step: the nudge and the hint are all the help there is.";
    else if (ui.can_use) note = "Use it puts the suggested plan in your plan as one step; Undo takes it back, and Fly is still yours to press.";
    setText($("hint-note"), note);
    var list = $("hint-list");
    var h = A.view.hint;
    var sig = h ? [A.view.mission.id, h.rung, h.nudge, h.detail, h.answer].join("|") : "";
    if (list.dataset.sig === sig) return;
    list.dataset.sig = sig;
    list.textContent = "";
    list.hidden = !h;
    if (!h) return;
    [[1, h.nudge], [2, h.detail], [3, h.answer]].forEach(function (pair) {
      if (pair[0] > h.rung || !pair[1]) return;
      var li = el("li", "hint-item hint-rung-" + pair[0]);
      li.appendChild(el("span", "hint-label", RUNG_LABELS[pair[0]]));
      li.appendChild(el("span", "hint-text", pair[1]));
      list.appendChild(li);
    });
  }
  function pressHint(confirmed) {
    if (!A.view || A.view.hint_ui.next === 0) return;
    if (A.view.hint_ui.next === 3 && A.view.hint_ui.confirm && !confirmed) {
      askThen("slingshot-hint-answer", "Show the whole suggested plan? It draws the path as a dotted guide, and you can then put it in your plan with one press. Nothing is lost.", "Show it", function () { pressHint(true); });
      return;
    }
    var result = send({ action: "hint", confirm: confirmed === true });
    if (result && result.hint) {
      var items = $("hint-list").querySelectorAll(".hint-item");
      if (items.length) { items[items.length - 1].setAttribute("tabindex", "-1"); items[items.length - 1].focus({ preventScroll: true }); }
    }
  }

  // ---- goals and difficulty ---------------------------------------------------------------------------------------
  var DIFF_GAME = "slingshot";
  var DIFF_TEXT = {
    easy: "The suggestion button opens the nudge and the hint together on its first press, and the answer needs no extra question.",
    normal: "The game as designed: a nudge, then a hint, then (after a question) the whole suggested plan, each only when you press.",
    hard: "No answer step: the nudge and the first-burn hint are all the suggestions there are. Missions, budgets and records are the same."
  };
  function sendDifficulty() {
    if (!A.engine) return null;
    if (!window.NoyvjDifficulty) return send({ action: "open" });
    return send({ action: "difficulty", level: window.NoyvjDifficulty.get(DIFF_GAME) });
  }
  function wireDifficulty() {
    if (!window.NoyvjDifficulty) return;
    window.NoyvjDifficulty.mount("#difficulty-slot", { game: DIFF_GAME, collapsible: true, descriptions: DIFF_TEXT });
    window.NoyvjDifficulty.onChange(function (d) { if (d.game === DIFF_GAME) sendDifficulty(); });
  }
  function wireGoals() {
    if (!window.NoyvjGoals) return;
    A.goalsPanel = window.NoyvjGoals.mount("#goals", { game: "slingshot", title: "Goals", getGoals: function () { return A.view ? A.view.goals : []; } });
    if (A.goalsPanel && window.NoyvjGoals.bindCheckbox) window.NoyvjGoals.bindCheckbox(A.goalsPanel, "#goals-checkbox");
  }

  // ---- live data: named sources, dated on screen, with a dated bundled copy when a live read fails ------------------------
  // The NASA fact sheet and the JPL pages do not let a web page read them (no CORS header), so the page tries them and says so plainly; Wikipedia's
  // article summaries can be read, so each atlas card also reads its destination's summary live when it is opened.
  var JPL_PAGES = [["JPL Planetary Satellite Physical Parameters", "https://ssd.jpl.nasa.gov/sats/phys_par/"], ["JPL Planetary Physical Parameters", "https://ssd.jpl.nasa.gov/planets/phys_par.html"]];
  var liveNumbersDone = false;
  function today() { return new Date().toISOString().slice(0, 10); }
  function firstSentences(text, limit) {
    if (text.length <= limit) return text;
    var cut = text.slice(0, limit);
    var dot = Math.max(cut.lastIndexOf(". "), cut.lastIndexOf("; "));
    return (dot > 80 ? cut.slice(0, dot + 1) : cut.replace(/\s+\S*$/, "") + "...");
  }
  function loadLiveNumbers() {
    if (liveNumbersDone || !A.view || !A.view.info) return;
    liveNumbersDone = true;
    var box = $("info-live");
    var info = A.view.info;
    box.textContent = "";
    box.appendChild(el("p", "note", "Trying the JPL pages that hold the sizes, pull and orbits..."));
    var fallback = function () {
      box.textContent = "";
      box.appendChild(el("p", "note", "The JPL and NASA pages could not be read live just now (web pages are often not allowed to read them), so every number in the game is the bundled copy, " +
        "dated " + info.date_read + ", from " + info.live.sources.join(" and ") + ". The note on each atlas card is read live from Wikipedia when you open it."));
    };
    if (typeof fetch !== "function") { fallback(); return; }
    Promise.all(JPL_PAGES.map(function (p) { return fetch(p[1], { mode: "cors" }).then(function (r) { if (!r.ok) throw new Error("status " + r.status); return r.text(); }); })).then(function (pages) {
      var all = pages.join(" ");
      var have = info.live.checks.filter(function (c) { return all.indexOf(c) !== -1; }).length;
      box.textContent = "";
      box.appendChild(el("p", "note", "Read live on " + today() + " from " + JPL_PAGES.map(function (p) { return p[0]; }).join(" and ") + ": " + have + " of " + info.live.checks.length +
        " radii used in the game appear there unchanged. The game keeps using its dated copy (" + info.date_read + ") so a flight never changes under you."));
    }).catch(fallback);
  }
  function loadLiveCard(card, node) {
    if (node.dataset.state) return;
    node.dataset.state = "loading";
    node.textContent = "Reading the live note...";
    var back = function () {
      node.dataset.state = "";
      node.textContent = "The live note could not be read just now. The numbers above are the bundled copy, dated " + A.view.info.date_read + ".";
    };
    if (typeof fetch !== "function") { back(); return; }
    fetch("https://en.wikipedia.org/api/rest_v1/page/summary/" + encodeURIComponent(card.wiki), { headers: { Accept: "application/json" } }).then(function (r) {
      if (!r.ok) throw new Error("status " + r.status);
      return r.json();
    }).then(function (data) {
      var extract = data && typeof data.extract === "string" ? data.extract.trim() : "";
      if (!extract) throw new Error("empty");
      node.dataset.state = "done";
      node.textContent = "";
      node.appendChild(document.createTextNode(firstSentences(extract, 380) + " Read live on " + today() + " from Wikipedia (text under CC BY-SA)."));
    }).catch(back);
  }

  // ---- achievements (the engine decides what is earned; this lists them and says so once when one is new) ---------------
  function renderAchievements() {
    var list = $("achievements-list");
    var items = A.view.achievements;
    var sig = items.map(function (a) { return a.id + ":" + a.have; }).join(",");
    if (list.dataset.sig !== sig) {
      list.dataset.sig = sig;
      list.textContent = "";
      items.forEach(function (a) {
        var li = el("li", a.earned ? "earned" : "");
        li.setAttribute("data-achievement-id", a.id);
        li.appendChild(el("span", "tick", a.earned ? "Earned" : a.have + " of " + a.need));
        var name = el("strong", null, " " + a.label + " ");
        name.setAttribute("data-achievement-label", "");
        li.appendChild(name);
        li.appendChild(el("span", null, a.description));
        list.appendChild(li);
      });
    }
    var earnedNow = items.filter(function (a) { return a.earned; }).map(function (a) { return a.id; });
    var count = earnedNow.length + " of " + items.length;
    setText($("achievements-count"), count + " achievements earned.");
    var button = $("achievements-toggle-button");
    button.setAttribute("aria-label", "Achievements, " + count + " earned");
    setText(button.querySelector(".btn-long"), "Achievements (" + earnedNow.length + "/" + items.length + ")");
    setText(button.querySelector(".btn-short"), "Trophies " + earnedNow.length + "/" + items.length);
    if (A.knownEarned !== null) {
      var fresh = items.filter(function (a) { return a.earned && A.knownEarned.indexOf(a.id) === -1; });
      if (fresh.length) A.achText = fresh.map(function (a) { return "Achievement unlocked: " + a.label + "."; }).join(" ");     // send() shows and announces it
    }
    A.knownEarned = earnedNow;
  }

  // what the later parts use
  A.renderChapters = renderChapters;
  A.renderAtlas = renderAtlas;
  A.renderCards = renderCards;
  A.listFill = listFill;
  A.renderInfo = renderInfo;
  A.renderChangelog = renderChangelog;
  A.loadChangelog = loadChangelog;
  A.renderAchievements = renderAchievements;
  A.renderHints = renderHints;
  A.pressHint = pressHint;
  A.sendDifficulty = sendDifficulty;
  A.wireDifficulty = wireDifficulty;
  A.wireGoals = wireGoals;
  A.loadLiveNumbers = loadLiveNumbers;
})();
