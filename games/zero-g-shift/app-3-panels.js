/* Zero-G Shift, part 3 of 4: the stats strip, the Bays panel with the Cargo Manifest (every deck, every bay open), the three goals, the hint ladder and the
   tally. Glue only. */
(function () {
  "use strict";

  var A = window.ZeroGShiftApp;
  var $ = A.$, el = A.el, plural = A.plural, send = A.send, bumpStat = A.bumpStat;
  var MEDAL_WORDS = { par: "Par", close: "Par + 3", done: "Done" };

  function renderStats() {
    var v = A.view, t = v.totals;
    bumpStat("stat-cleared", t.cleared + "/" + t.bays);
    bumpStat("stat-par", t.par);
    bumpStat("stat-moves", v.tally.moves);
    bumpStat("stat-decks", t.decks_done + "/" + t.decks);
    bumpStat("stat-back", v.tally.back);
    bumpStat("stat-restarts", v.tally.restarts);
    bumpStat("stat-checks", v.tally.checks);
  }

  function renderManifest() {
    var m = A.view.manifest;
    A.setText($("manifest-summary"), m.text);
    var holder = $("manifest-holder");
    if (holder.dataset.svg !== m.svg) {
      holder.innerHTML = m.svg;
      holder.dataset.svg = m.svg;
    }
  }

  function renderDecks() {
    var body = $("bays-body");
    var sig = A.view.decks.map(function (d) {
      return d.bays.map(function (b) { return b.id + (b.best || "") + (b.current ? "*" : ""); }).join(",");
    }).join(";");
    if (body.dataset.sig === sig) return;
    body.dataset.sig = sig;
    body.textContent = "";
    A.view.decks.forEach(function (deck) {
      var section = el("section", "deck");
      section.appendChild(el("h3", null, "Deck " + deck.number + ": " + deck.name + " (" + deck.cleared + "/" + deck.bays.length + " delivered, " + deck.par + " at par)"));
      section.appendChild(el("p", "note", deck.blurb));
      var ul = el("ul", "bay-grid");
      deck.bays.forEach(function (b) {
        var li = document.createElement("li");
        var btn = el("button", "bay-btn" + (b.cleared ? " cleared" : "") + (b.current ? " current" : "") + (b.medal === "par" ? " par" : ""));
        btn.type = "button";
        btn.setAttribute("data-id", b.id);
        btn.setAttribute("data-testid", "zero-g-shift-bay-" + b.id);
        btn.appendChild(el("span", "bname", b.number + ". " + b.name));
        btn.appendChild(el("span", "bmeta", b.cleared ? "Delivered in " + plural(b.best, "move", "moves") + " - " + MEDAL_WORDS[b.medal] + " medal" : "Not delivered (par " + b.par + ")"));
        li.appendChild(btn);
        ul.appendChild(li);
      });
      section.appendChild(ul);
      body.appendChild(section);
    });
  }

  function renderGoals() {
    var list = $("goals-list");
    var sig = A.view.goals.map(function (g) { return g.id + g.have; }).join(",");
    if (list.dataset.sig === sig) return;
    list.dataset.sig = sig;
    list.textContent = "";
    if (!A.view.goals.length) { list.appendChild(el("li", null, "Every goal is done. Every bay is delivered at par.")); return; }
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

  function renderHints() {
    var h = A.view.bay.hint;
    var btn = $("hint-button");
    btn.hidden = !h.can_ask;
    A.setText(btn, h.rung === 0 ? "Would you like a suggestion?" : (h.rung === 1 ? "Another hint" : "Another hint: the answer"));
    $("hint-limit").hidden = !(h.max < 3 && h.rung >= h.max && !A.view.bay.clear_now);
    $("hint-nudge").hidden = !h.nudge;
    A.setText($("hint-nudge"), h.nudge ? "Nudge: " + h.nudge : "");
    $("hint-hint").hidden = !h.hint;
    A.setText($("hint-hint"), h.hint ? "Hint: " + h.hint : "");
    $("hint-answer").hidden = !h.answer;
    $("play-answer-button").hidden = !h.answer;
    var list = $("hint-answer-list");
    var sig = h.answer_lines.join("|");
    if (list.dataset.sig !== sig) {
      list.dataset.sig = sig;
      list.textContent = "";
      h.answer_lines.forEach(function (t) { list.appendChild(el("li", null, t)); });
    }
  }

  function onPick(e) {
    var node = e.target.closest ? e.target.closest("[data-id]") : null;
    if (!node || node.disabled) return;
    send({ action: "pick", bay: node.getAttribute("data-id") });
    if (window.NOYVJ_LAYOUT !== "pc" && $("bay-panel").scrollIntoView) $("bay-panel").scrollIntoView({ block: "start" });      // the Desktop layout never scrolls the page
  }

  A.wirePanels = function () {
    A.wirePanelToggle("bays-toggle-button", "bays-panel");
    $("bays-body").addEventListener("click", onPick);
    $("manifest-holder").addEventListener("click", onPick);
    $("hint-button").addEventListener("click", function () {
      var btn = $("hint-button");
      send({ action: "hint" });
      if (btn.hidden && document.activeElement === document.body) {
        var next = $("play-answer-button").hidden ? $("hint-box") : $("play-answer-button");
        next.focus();
      }
    });
    $("play-answer-button").addEventListener("click", function () {
      var go = function () { send({ action: "play_answer" }); };
      if (A.view.difficulty !== "easy") A.askThen("zero-g-shift-play-answer", "Play the whole answer from here? It plays every move for you; the moves count and the bay still counts. Step back undoes them one by one.", "Play it", go);
      else go();
    });
    $("manifest-holder").addEventListener("keydown", function (e) {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onPick(e); }
    });
  };
  A.renderers.push(renderStats, renderManifest, renderDecks, renderGoals, renderHints);
})();
