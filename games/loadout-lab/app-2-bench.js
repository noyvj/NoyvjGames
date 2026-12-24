/* Loadout Lab, part 2: the job card, the bench (four slots of six parts), the numbers and the challenge picker. Glue only. */
(function () {
  "use strict";

  var A = window.LoadoutLabApp;
  var $ = A.$, el = A.el, button = A.button, changed = A.changed, setText = A.setText;
  var SLOT_KEYS = ["c", "d", "f", "t"];
  var STATS = [["power", "Power"], ["haul", "Haul"], ["speed", "Speed"], ["heat", "Heat"], ["mass", "Mass"]];
  A.slot = 0;                    // the slot the number keys fit into
  A.shownChapter = null;         // the chapter whose challenges are listed (the current job's until another tab is pressed)

  A.go = function (request) {
    var before = A.view && A.view.challenge.id;
    var result = A.send(request);
    if (!result) return null;
    if (result.challenge.id !== before) { A.slot = 0; A.shownChapter = null; A.render(); }
    return result;
  };

  A.fit = function (slot, part) {
    var c = A.view.challenge;
    var next = c.bench[slot] === part ? -1 : part;                 // pressing the fitted part takes it out again
    A.slot = next < 0 ? slot : Math.min(3, slot + 1);
    var reply = A.go({ action: "fit", slot: slot, part: next });
    if (reply && reply.ok) A.sound("click");
    return reply;
  };

  A.run = function () {
    var reply = A.go({ action: "run" });
    if (!reply || !reply.ok) return reply;
    var c = reply.challenge;
    var passed = reply.message.indexOf("Pass") === 0;
    var broke = reply.message.indexOf("BROKEN!") !== -1;
    A.sound(passed || broke ? "success" : "click");
    if (passed || broke) {
      var box = $("art-holder");
      box.classList.remove("spark");
      void box.offsetWidth;                                         // restart the sparkle
      box.classList.add("spark");
    }
    if (c.passed && passed) A.showToast("Passed: " + c.name + ".");
    return reply;
  };

  A.toBench = function () {
    $("bench-panel").focus({ preventScroll: true });
    // The Desktop frame never scrolls as a whole; only the bench inside it does.
    if (document.documentElement.getAttribute("data-layout") === "pc") $("bench-panel").scrollTop = 0;
    else $("bench-panel").scrollIntoView({ block: "start" });
  };

  function renderJob() {
    var c = A.view.challenge;
    setText($("job-kicker"), "Chapter " + c.chapter + ", " + c.chapter_name + " · job " + c.number + " of 8");
    setText($("job-title"), c.name);
    setText($("job-brief"), c.brief);
    setText($("job-rig"), c.rig_name + ": " + c.rig_line);
    var list = $("req-list");
    if (changed(list, c.id + c.req.map(function (r) { return r.have + "," + r.ok; }).join(";"))) {
      c.req.forEach(function (r) {
        var li = el("li", r.ok === null ? "" : (r.ok ? "met" : "unmet"));
        li.appendChild(el("span", "req-mark", r.ok === null ? "◇" : (r.ok ? "✓" : "✗")));
        li.appendChild(el("span", "req-words", r.words));
        li.appendChild(el("span", "req-have", r.ok === null ? "not measured" : (r.ok ? "met, " : "not met, ") + r.have));
        list.appendChild(li);
      });
    }
    var parts = [c.filed + " of " + c.passes + " passing builds filed."];
    if (c.passed) parts.push("Lightest possible pass: Mass " + c.par + (c.best_mass === c.par ? " (you have it)." : " (yours: " + c.best_mass + ")."));
    parts.push(c.stamped ? "Broken stamp: " + c.broken_name + "." : "Broken stamp: not yet.");
    setText($("job-progress"), parts.join(" "));
    $("job-card").classList.toggle("done", c.passed);
  }

  function renderReadout() {
    var c = A.view.challenge;
    var art = $("art-holder");
    if (art.dataset.sig !== c.art) { art.dataset.sig = c.art; art.innerHTML = c.art; }        // drawn by render.py from the game's own data
    var list = $("stat-list");
    if (changed(list, c.id + JSON.stringify(c.stats))) {
      STATS.forEach(function (pair) {
        var key = pair[0];
        var li = el("li", key === c.head ? "head" : "");
        li.setAttribute("data-stat", key);
        li.appendChild(el("span", "stat-name", pair[1] + (key === c.head ? " ★" : "")));
        var bar = el("span", "bar");
        bar.setAttribute("aria-hidden", "true");
        var fill = el("span", "bar-fill");
        fill.style.width = (c.stats ? Math.min(100, c.stats[key]) : 0) + "%";
        bar.appendChild(fill);
        li.appendChild(bar);
        li.appendChild(el("span", "stat-number", c.stats ? String(c.stats[key]) : "?"));
        list.appendChild(li);
      });
    }
    var pairs = c.pairs.map(function (p) { return p.name + " (" + p.parts.join(", ") + ")"; });
    setText($("pair-line"), c.stats ? (pairs.length ? "Pair bonuses on: " + pairs.join("; ") + "." : "No pair bonus on.")
      : (c.complete || c.bench.some(function (n) { return n >= 0; }) ? "Hard: press Run to measure the build." : "Fit some parts to see numbers."));
    var why = $("why-list");
    if (changed(why, c.why.join("|"))) c.why.forEach(function (line) { why.appendChild(el("li", null, line)); });
    var status = $("status");
    if (A.lastAction !== "difficulty" && A.lastAction !== "open") {
      setText(status, A.view.message);
      setText($("remark"), A.view.remark ? "Quill: " + A.view.remark : "");
      status.classList.toggle("refused", !A.view.ok);
    }
    $("run-button").setAttribute("aria-disabled", String(!c.complete));
  }

  function renderSlots() {
    var c = A.view.challenge, holder = $("slots");
    var ghost = c.hint.ghost;
    var sig = c.id + c.code + A.slot + JSON.stringify(c.swaps) + (ghost ? ghost.slot + "," + ghost.part : "") + A.view.difficulty;
    var focused = document.activeElement && document.activeElement.getAttribute("data-fit");
    if (!changed(holder, sig)) return;
    A.view.shelf.forEach(function (group, s) {
      var box = el("fieldset", "slot" + (s === A.slot ? " chosen" : ""));
      var legend = el("legend", null, group.name + " (" + SLOT_KEYS[s].toUpperCase() + ")" + (c.bench[s] < 0 ? ": empty" : ""));
      box.appendChild(legend);
      var grid = el("div", "part-grid");
      group.parts.forEach(function (part, n) {
        var fitted = c.bench[s] === n;
        var isGhost = ghost && ghost.slot === s && ghost.part === n && !fitted;
        var b = button("part" + (fitted ? " fitted" : "") + (isGhost ? " ghost" : ""));
        b.setAttribute("data-fit", s + "-" + n);
        b.setAttribute("data-testid", "loadout-lab-part-" + part.id);
        b.setAttribute("aria-pressed", String(fitted));
        var icon = el("span", "part-icon");
        icon.innerHTML = A.view.icons[part.id];
        b.appendChild(icon);
        b.appendChild(el("span", "part-name", part.name));
        b.appendChild(el("span", "part-numbers", part.numbers));
        if (part.note) b.appendChild(el("span", "part-note", part.note));
        b.appendChild(el("span", "part-tags", part.tags.join(" · ")));
        if (fitted) b.appendChild(el("span", "part-flag", "✓ fitted"));
        if (isGhost) b.appendChild(el("span", "part-flag", "hint"));
        if (c.swaps && !fitted) b.appendChild(el("span", "part-swap", "→ " + c.head_name + " " + c.swaps[s][n]));
        grid.appendChild(b);
      });
      box.appendChild(grid);
      holder.appendChild(box);
    });
    if (focused) {
      var again = holder.querySelector('[data-fit="' + focused + '"]');
      if (again) again.focus({ preventScroll: true });
    }
  }

  function renderChooser() {
    var chapters = A.view.chapters;
    var shown = A.shownChapter === null ? A.view.challenge.chapter : A.shownChapter;
    var tabs = $("chapter-tabs");
    if (changed(tabs, shown + chapters.map(function (c) { return c.done + "," + c.open; }).join(";"))) {
      chapters.forEach(function (chapter) {
        var b = button("chapter-tab" + (chapter.number === shown ? " on" : "") + (chapter.open ? "" : " closed"),
          chapter.number + ". " + chapter.name + " " + (chapter.open ? chapter.done + "/" + chapter.total : "(closed)"));
        b.setAttribute("data-chapter", chapter.number);
        b.setAttribute("aria-pressed", String(chapter.number === shown));
        tabs.appendChild(b);
      });
    }
    var chapter = chapters[shown - 1];
    var row = $("job-row");
    if (changed(row, shown + String(chapter.open) + chapter.challenges.map(function (c) { return c.filed + "," + +c.current + +c.stamped; }).join(";"))) {
      chapter.challenges.forEach(function (c) {
        if (!c.open) return;
        var b = button("job-btn" + (c.passed ? " passed" : "") + (c.current ? " on" : ""), c.number + (c.passed ? " ✓" : "") + (c.stamped ? " ★" : ""));
        b.setAttribute("data-job", c.id);
        b.setAttribute("aria-current", String(c.current));
        b.setAttribute("aria-label", "Job " + c.number + ", " + c.name + (c.passed ? ", passed" : "") + (c.stamped ? ", Broken stamp filed" : ""));
        row.appendChild(b);
      });
      if (!chapter.open) row.appendChild(el("p", "note", chapter.need));
    }
    setText($("chapter-intro"), A.view.shelf && chapter.open ? "✓ passed, ★ Broken stamp." : "");
    var t = A.view.totals;
    setText($("tally"), "Runs: " + t.runs + " · parts swapped: " + t.swaps);
  }

  A.wireBench = function () {
    $("slots").addEventListener("click", function (e) {
      var b = e.target.closest("[data-fit]");
      if (!b) return;
      var at = b.getAttribute("data-fit").split("-");
      A.fit(Number(at[0]), Number(at[1]));
    });
    $("run-button").addEventListener("click", function () { A.run(); });
    $("clear-button").addEventListener("click", function () { A.slot = 0; A.go({ action: "clear" }); });
    $("prev-button").addEventListener("click", function () { A.go({ action: "step", by: -1 }); });
    $("forward-button").addEventListener("click", function () { A.go({ action: "step", by: 1 }); });
    $("next-button").addEventListener("click", function () { A.go({ action: "next" }); });
    $("chapter-tabs").addEventListener("click", function (e) {
      var b = e.target.closest("[data-chapter]");
      if (!b) return;
      A.shownChapter = Number(b.getAttribute("data-chapter"));
      A.render();
    });
    $("job-row").addEventListener("click", function (e) {
      var b = e.target.closest("[data-job]");
      if (!b) return;
      A.go({ action: "challenge", id: b.getAttribute("data-job") });
      A.toBench();
    });
    document.addEventListener("keydown", function (e) {
      if (!A.view || e.ctrlKey || e.metaKey || e.altKey) return;
      var t = e.target;
      if (t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.tagName === "SELECT" || t.isContentEditable)) return;
      if (document.querySelector("[role='dialog']:not([hidden]):not(.pc-window), [role='alertdialog']:not([hidden])")) return;
      var key = e.key.toLowerCase();
      var handled = true;
      if (SLOT_KEYS.indexOf(key) !== -1) { A.slot = SLOT_KEYS.indexOf(key); A.render(); A.announce(A.view.shelf[A.slot].name + " slot chosen."); }
      else if (/^[1-6]$/.test(key)) A.fit(A.slot, Number(key) - 1);
      else if (key === "r") A.run();
      else if (key === "x") $("clear-button").click();
      else if (key === "h") $("hint-button").click();
      else if (key === "[") $("prev-button").click();
      else if (key === "]") $("forward-button").click();
      else if (key === "n") $("next-button").click();
      else handled = false;
      if (handled) e.preventDefault();
    });
  };
  A.renderers.push(renderJob, renderReadout, renderSlots, renderChooser);
})();
