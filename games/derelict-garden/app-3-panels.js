/* Derelict Garden, part 3: the tally, the three goals, the ship (sections), the beds list, the hint ladder, the Greenhouse Book (with its live GBIF read)
   and the difficulty choice. Glue only. */
(function () {
  "use strict";

  var A = window.DerelictGardenApp;
  var $ = A.$, el = A.el, changed = A.changed, setText = A.setText;
  var DIFF_GAME = "derelict-garden";
  var DIFF_TEXT = {
    easy: "Squares that would help are marked while you hold a piece, and the tidy mark is friendlier.",
    normal: "The garden as designed: the beds say what they still want.",
    hard: "No answer step in the hints, and a tighter tidy mark."
  };
  var liveReads = {};          // card id -> text already read from GBIF in this visit

  function renderStats() {
    var t = A.view.totals;
    setText($("stat-restored"), t.restored + "/" + t.sections);
    setText($("stat-bloom"), t.bloom + "/" + t.bloom_total);
    setText($("stat-cards"), t.cards + "/" + t.cards_total);
    setText($("stat-placed"), String(t.placed));
    setText($("book-toggle-button"), "Greenhouse Book (" + t.cards + "/" + t.cards_total + ")");
  }

  function renderGoals() {
    var list = $("goals-list");
    if (!changed(list, "g" + A.view.goals.map(function (g) { return g.id + g.have; }).join(","))) return;
    if (!A.view.goals.length) { list.appendChild(el("li", null, "Every goal is done. The whole deck is green and quiet.")); return; }
    A.view.goals.forEach(function (g) {
      var li = el("li");
      li.appendChild(el("strong", null, g.label + ": "));
      li.appendChild(document.createTextNode(g.description + " "));
      var bar = el("span", "bar");
      bar.setAttribute("aria-hidden", "true");
      var fill = el("span", "bar-fill");
      fill.style.width = Math.round(100 * g.have / g.need) + "%";
      bar.appendChild(fill);
      li.appendChild(bar);
      li.appendChild(el("span", "goal-count", " " + g.have + "/" + g.need));
      list.appendChild(li);
    });
  }

  function renderShip() {
    var ship = $("ship");
    var had = ship.contains(document.activeElement) && document.activeElement.getAttribute("data-section");
    var sig = A.view.sections.map(function (s) { return [s.id, s.bloom, s.restored, s.tidy, s.current].join(); }).join(";");
    if (!changed(ship, sig)) return;
    A.view.sections.forEach(function (s) {
      var b = el("button", "hold" + (s.restored ? " restored" : "") + (s.current ? " current" : ""));
      b.type = "button";
      b.setAttribute("data-section", s.id);
      if (s.current) b.setAttribute("aria-current", "true");
      var state = s.restored ? "✓ Restored" : s.bloom + " of " + s.beds + " in bloom";
      b.setAttribute("aria-label", "Section " + s.number + ", " + s.name + ", " + s.size + " by " + s.size + ", " + state + (s.tidy ? ", tidy mark" : ""));
      b.appendChild(el("span", "hold-number", String(s.number) + (s.tidy ? " ★" : "")));
      b.appendChild(el("span", "hold-name", s.name));
      b.appendChild(el("span", "hold-state", state));
      ship.appendChild(b);
    });
    if (had) { var again = ship.querySelector('[data-section="' + had + '"]'); if (again) again.focus({ preventScroll: true }); }
  }

  var NEED_ICON = { lamp: "lamp", pipe: "pipe", soil: "soil", vent: "vent", shade: "shade" };
  function renderBeds() {
    var s = A.view.section;
    var list = $("beds-list");
    var had = list.contains(document.activeElement) && document.activeElement.getAttribute("data-bed");
    if (!changed(list, s.id + JSON.stringify(s.beds))) return;
    s.beds.forEach(function (bed) {
      var li = el("li", "bed" + (bed.happy ? " happy" : ""));
      var head = el("button", "bed-head");
      head.type = "button";
      head.setAttribute("data-bed", bed.index);
      if (bed.cell === null) head.disabled = true;
      head.appendChild(el("strong", null, bed.name));
      head.appendChild(el("span", "bed-where", " " + bed.where));
      head.appendChild(el("span", "bed-stage", bed.stage_word + (bed.stage > bed.now ? " (kept)" : "")));
      li.appendChild(head);
      var needs = el("ul", "needs");
      bed.needs.forEach(function (need) {
        var chip = el("li", "need " + (need.met ? "met" : "unmet"));
        chip.title = need.rule;
        if (NEED_ICON[need.kind] && A.view.art[need.kind]) chip.appendChild(A.picture(A.view.art[need.kind], "need-art"));
        var mark = el("span", "mark", need.met ? "✓ " : "✗ ");
        mark.setAttribute("aria-hidden", "true");
        chip.appendChild(mark);
        chip.appendChild(el("span", null, need.word));
        chip.appendChild(el("span", "sr-only", need.met ? ", met" : ", not met"));
        needs.appendChild(chip);
      });
      li.appendChild(needs);
      list.appendChild(li);
    });
    if (had !== false && had !== null) { var b = list.querySelector('[data-bed="' + had + '"]'); if (b) b.focus({ preventScroll: true }); }
  }

  function renderHints() {
    var h = A.view.section.hint;
    var btn = $("hint-button");
    btn.hidden = h.rung >= h.cap;
    setText(btn, h.rung === 0 ? "Would you like a suggestion?" : (h.rung === 1 ? "Another hint: show one piece" : "Show the answer"));
    $("hint-nudge").hidden = !h.nudge;
    setText($("hint-nudge"), h.nudge ? "Nudge: " + h.nudge : "");
    $("hint-hint").hidden = !h.hint;
    setText($("hint-hint"), h.hint ? "Hint: " + h.hint : "");
    $("hint-answer").hidden = !h.answer;
    setText($("hint-answer"), h.answer ? "Answer: " + h.answer : "");
    $("apply-button").hidden = !(h.answer && h.ghosts.length);
  }

  // ---- the Greenhouse Book ------------------------------------------------------------------------------------------------------------------------
  function today() {
    var d = new Date();
    return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
  }
  function readGbif(button, out, card) {
    button.disabled = true;
    setText(out, "Reading GBIF...");
    fetch("https://api.gbif.org/v1/species/" + card.gbif, { headers: { Accept: "application/json" } }).then(function (r) {
      if (!r.ok) throw new Error("status " + r.status);
      return r.json();
    }).then(function (data) {
      if (!data || !data.family) throw new Error("no family");
      liveReads[card.id] = "GBIF today: " + (data.canonicalName || card.latin) + ", family " + data.family + ", order " + data.order + ". Read live on " + today() + ".";
      setText(out, liveReads[card.id]);
    }).catch(function () {
      button.disabled = false;
      setText(out, "GBIF could not be read just now, so the note above stands. It was read on " + A.view.info.date_read + ".");
    });
  }

  function cardNode(card) {
    var li = el("li", "card" + (card.found ? " found" : ""));
    li.setAttribute("data-card", card.id);
    var art = el("div", "pressed");
    if (card.found) art.appendChild(A.picture(card.art, "card-art"));
    else art.appendChild(el("span", "unknown", "?"));
    li.appendChild(art);
    li.appendChild(el("h4", null, card.found ? card.name : "Not yet in bloom: " + card.hint_name));
    if (card.found && card.latin) li.appendChild(el("p", "latin", card.latin));
    li.appendChild(el("p", "note", "In this game it wants: " + card.needs.join(", ") + ". " + card.homes));
    if (!card.found) return li;
    li.appendChild(el("p", "fact", card.fact));
    if (card.nasa) li.appendChild(el("p", "fact", card.nasa));
    if (card.real) {
      var row = el("p", "source");
      var a = el("a", null, "GBIF page");
      a.href = "https://www.gbif.org/species/" + card.gbif; a.target = "_blank"; a.rel = "noopener noreferrer";
      row.appendChild(a);
      row.appendChild(document.createTextNode(", read on " + A.view.info.date_read + ". "));
      var button = el("button", "gbif-button", "Read from GBIF now");
      button.type = "button";
      row.appendChild(button);
      var out = el("p", "note gbif-live", liveReads[card.id] || "");
      out.setAttribute("role", "status");
      button.addEventListener("click", function () { readGbif(button, out, card); });
      li.appendChild(row);
      li.appendChild(out);
    }
    return li;
  }

  var openShelves = {};        // shelf id -> the player's open or closed choice in this visit

  function renderBook() {
    var book = A.view.book;
    if (!book) return;
    var t = A.view.totals;
    setText($("book-summary"), t.cards + " of " + t.cards_total + " cards filled.");
    var holder = $("book-shelves");
    if (!changed(holder, book.map(function (s) { return s.cards.map(function (c) { return c.found ? "1" : "0"; }).join(""); }).join(";"))) return;
    book.forEach(function (shelf) {
      var box = el("details", "shelf");
      box.setAttribute("data-shelf", shelf.id);
      box.open = openShelves[shelf.id] !== undefined ? openShelves[shelf.id] : shelf.found > 0;
      box.appendChild(el("summary", null, shelf.name + " (" + shelf.found + "/" + shelf.total + ")"));
      box.addEventListener("toggle", function () { openShelves[shelf.id] = box.open; });
      var list = el("ul", "cards");
      shelf.cards.forEach(function (card) { list.appendChild(cardNode(card)); });
      box.appendChild(list);
      holder.appendChild(box);
    });
  }

  // ---- difficulty (shared/difficulty.js): the page keeps the choice, the engine applies it and is never told to save it ----------------------------
  A.sendDifficulty = function () {
    if (!window.NoyvjDifficulty) return A.send({ action: "open" });
    return A.send({ action: "difficulty", level: window.NoyvjDifficulty.get(DIFF_GAME) });
  };

  A.wirePanels = function () {
    if (window.NoyvjDifficulty) {
      window.NoyvjDifficulty.mount("#difficulty-slot", { game: DIFF_GAME, collapsible: true, descriptions: DIFF_TEXT });
      window.NoyvjDifficulty.onChange(function (d) { if (d.game === DIFF_GAME && A.engine) A.sendDifficulty(); });
    }
    $("ship").addEventListener("click", function (e) {
      var b = e.target.closest("[data-section]");
      if (!b) return;
      A.send({ action: "section", id: b.getAttribute("data-section") });
      // Classic only: on the Desktop layout the deck is always on screen.
      if (document.documentElement.getAttribute("data-layout") !== "pc") $("deck-panel").scrollIntoView({ block: "start" });
      $("deck-panel").focus({ preventScroll: true });
    });
    $("beds-list").addEventListener("click", function (e) {
      var b = e.target.closest("[data-bed]");
      if (!b) return;
      var bed = A.view.section.beds[Number(b.getAttribute("data-bed"))];
      if (bed && bed.cell !== null) A.focusCell(bed.cell);
    });
    $("hint-button").addEventListener("click", function () {
      A.send({ action: "hint" });
      if ($("hint-button").hidden && document.activeElement === document.body) $("hint-box").focus();
    });
    $("apply-button").addEventListener("click", function () {
      var reply = A.send({ action: "apply" });
      if (reply && reply.message.indexOf("Section restored") !== -1) A.sound("level_complete");
    });
    $("book-toggle-button").addEventListener("click", function () {
      $("book-panel").hidden = !$("book-panel").hidden;
      $("book-toggle-button").setAttribute("aria-expanded", String(!$("book-panel").hidden));
      if (!$("book-panel").hidden) A.send({ action: "book" });
    });
    // The Desktop page opens windows by unhiding panels, so watch the panel too.
    if (window.MutationObserver) new MutationObserver(function () {
      if (!$("book-panel").hidden && A.engine && A.view && !A.view.book) A.send({ action: "book" });
    }).observe($("book-panel"), { attributes: true, attributeFilter: ["hidden"] });
  };
  A.renderers.push(renderStats, renderGoals, renderShip, renderBeds, renderHints, renderBook);
})();
