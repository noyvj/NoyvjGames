/* Material Match, part 2: the chapters, the brief on the bench, its parts, the verdict and the workshop floor. Glue only. */
(function () {
  "use strict";

  var A = window.MaterialMatchApp;
  var $ = A.$, el = A.el, setText = A.setText, button = A.button;
  var shownChapter = null;       // the chapter whose briefs are listed (the page's own choice)

  function currentChapter() {
    var list = A.view.chapters;
    var wanted = shownChapter || A.view.brief.chapter;
    return list.filter(function (c) { return c.id === wanted; })[0] || list[0];
  }

  function renderChapters() {
    var tabs = $("chapter-tabs");
    var chapter = currentChapter();
    if (A.changed(tabs, A.view.chapters.map(function (c) { return c.id + c.done; }).join() + chapter.id)) {
      A.view.chapters.forEach(function (c) {
        var b = button("chapter-tab" + (c.id === chapter.id ? " current" : ""), "", function () {
          shownChapter = c.id;
          renderChapters();
        });
        b.setAttribute("aria-pressed", String(c.id === chapter.id));
        b.setAttribute("data-chapter", c.id);
        b.appendChild(el("span", "chapter-name", c.name));
        b.appendChild(el("span", "chapter-count", c.done + " of " + c.total + (c.done === c.total ? " ✓" : "")));
        tabs.appendChild(b);
      });
    }
    setText($("chapter-blurb"), chapter.blurb);
    var list = $("brief-list");
    if (A.changed(list, chapter.briefs.map(function (b) { return b.id + b.cleared + b.current; }).join())) {
      chapter.briefs.forEach(function (brief, i) {
        var b = button("brief-pick" + (brief.cleared ? " cleared" : "") + (brief.current ? " current" : ""),
          (brief.cleared ? "✓ " : "") + (i + 1), function () { A.send({ action: "brief", id: brief.id }); });
        b.setAttribute("data-brief", brief.id);
        b.setAttribute("aria-pressed", String(brief.current));
        b.setAttribute("aria-label", "Brief " + (i + 1) + ": " + brief.title + (brief.cleared ? ", cleared" : "") + (brief.pair ? ", two parts" : ""));
        list.appendChild(b);
      });
    }
  }

  function partCard(part, many) {
    var card = el("div", "part" + (part.active && many ? " active" : ""));
    card.setAttribute("data-part", part.id);
    var top = el("div", "part-top");
    top.appendChild(A.svg(part.svg));
    var head = el("div");
    head.appendChild(el("h3", null, part.name));
    var holds = el("p", "part-holds", part.mid ? part.material : "Nothing on it yet");
    head.appendChild(holds);
    top.appendChild(head);
    card.appendChild(top);
    var needs = el("ul", "needs");
    part.need.forEach(function (n) { needs.appendChild(el("li", null, n)); });
    card.appendChild(needs);
    var row = el("div", "part-buttons");
    if (many) {
      var pick = button("part-choose", part.active ? "Picking for this" : "Pick for this", function () { A.send({ action: "part", id: part.id }); });
      pick.setAttribute("aria-pressed", String(part.active));
      pick.setAttribute("aria-label", "Pick for the " + part.name.toLowerCase());
      row.appendChild(pick);
    }
    if (part.mid) {
      var off = button("part-take", "Take it off", function () { A.send({ action: "take", part: part.id }); });
      off.setAttribute("aria-label", "Take " + part.material + " off the " + part.name.toLowerCase());
      row.appendChild(off);
    }
    card.appendChild(row);
    return card;
  }

  function renderBrief() {
    var b = A.view.brief;
    var chapter = A.view.chapters.filter(function (c) { return c.id === b.chapter; })[0];
    setText($("brief-kind"), chapter.name + " · brief " + b.number + (b.parts.length > 1 ? " · pick two" : "") + (b.cleared ? " · cleared ✓" : ""));
    setText($("brief-heading"), b.title);
    setText($("brief-story"), b.story);
    var pair = $("pair-rules");
    if (A.changed(pair, b.pair.join("|"))) b.pair.forEach(function (t) { pair.appendChild(el("li", null, t)); });
    pair.hidden = !b.pair.length;
    var holder = $("parts");
    var sig = b.id + JSON.stringify(b.parts.map(function (p) { return [p.id, p.mid, p.active]; }));
    if (holder.dataset.sig !== sig) {
      var focused = document.activeElement && holder.contains(document.activeElement) ? document.activeElement.closest(".part").getAttribute("data-part") : null;
      A.changed(holder, sig);
      b.parts.forEach(function (p) { holder.appendChild(partCard(p, b.parts.length > 1)); });
      if (focused) {
        var again = holder.querySelector('[data-part="' + focused + '"] button');
        if (again) again.focus(); else $("brief-panel").focus();
      }
    }
    var names = b.parts.map(function (p) { return p.name + ": " + (p.mid ? p.material : "nothing yet"); }).join("; ");
    setText($("tray-text"), names);
  }

  function renderVerdict() {
    var v = A.view.verdict, box = $("verdict"), b = A.view.brief;
    box.hidden = !v && !b.cleared;
    box.classList.toggle("won", v ? v.cleared : b.cleared);
    var body = $("verdict-body");
    if (!v) {
      setText($("verdict-title"), b.cleared ? "On the wall: made of " + b.made.join(" and ") : "");
      A.changed(body, "made" + b.id);
      return;
    }
    setText($("verdict-title"), v.cleared ? "Cleared. The part is on the wall." : "Not yet. Nothing is lost.");
    if (!A.changed(body, JSON.stringify(v))) return;
    v.parts.forEach(function (part, i) {
      var block = el("div", "verdict-part");
      if (v.parts.length > 1) block.appendChild(el("p", "strong", b.parts[i].name));
      var list = el("ul", "verdict-lines");
      part.lines.forEach(function (line) {
        var li = el("li", line.ok ? "ok" : "miss");
        li.appendChild(el("span", "mark", line.ok ? "Meets" : "Misses"));
        li.appendChild(document.createTextNode(" " + line.text));
        list.appendChild(li);
      });
      block.appendChild(list);
      body.appendChild(block);
    });
    v.pair.forEach(function (line) {
      var p = el("p", "verdict-pair " + (line.ok ? "ok" : "miss"));
      p.appendChild(el("span", "mark", line.ok ? "Meets" : "Misses"));
      p.appendChild(document.createTextNode(" " + line.text));
      body.appendChild(p);
    });
  }

  function renderFloor() {
    var t = A.view.totals;
    setText($("floor-summary"), t.cleared + " of " + t.briefs + " briefs on the wall (" + t.percent + "%).");
    $("floor-bar").style.width = t.percent + "%";
    var holder = $("floor");
    if (!A.changed(holder, A.view.floor.map(function (c) { return c.slots.map(function (s) { return s.label; }).join(); }).join())) return;
    A.view.floor.forEach(function (chapter) {
      var row = el("div", "floor-row");
      row.appendChild(el("p", "floor-name", chapter.name));
      var slots = el("div", "floor-slots");
      chapter.slots.forEach(function (slot) {
        var b = button("slot" + (slot.done ? " done" : ""), "", function () {
          shownChapter = null;
          A.send({ action: "brief", id: slot.id });
          // The Desktop frame never scrolls the page itself: only the side column goes back to the top.
          if (window.NOYVJ_LAYOUT === "pc") $("brief-panel").parentNode.scrollTop = 0;
          else $("brief-panel").scrollIntoView({ block: "start" });
        });
        b.setAttribute("aria-label", slot.label);
        b.title = slot.label;
        b.appendChild(A.svg(slot.svg));
        slots.appendChild(b);
      });
      row.appendChild(slots);
      holder.appendChild(row);
    });
  }

  function renderStats() {
    var t = A.view.totals;
    A.bumpStat("stat-cleared", t.cleared);
    A.bumpStat("stat-parts", t.parts);
    A.bumpStat("stat-known", t.known);
    A.bumpStat("stat-notes", t.notes);
  }

  function check() {
    var r = A.send({ action: "check" });
    if (!r) return;
    if (!r.ok) { A.showToast(r.message); return; }
    A.sound(r.verdict.cleared ? "success" : "soft_error");
    $("verdict").focus();
  }

  A.wireBrief = function () {
    $("check-button").addEventListener("click", check);
    $("tray-check").addEventListener("click", check);
    $("next-button").addEventListener("click", function () {
      shownChapter = null;
      var r = A.send({ action: "next" });
      if (r && !r.ok) A.showToast(r.message);
    });
  };
  A.resetChapter = function () { shownChapter = null; };
  A.renderers.push(renderChapters, renderBrief, renderVerdict, renderFloor, renderStats);
})();
