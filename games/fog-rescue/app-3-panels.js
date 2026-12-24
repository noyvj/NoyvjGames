/* Fog Rescue, part 3: the stats, the three goals, the hint ladder, the Lost and Found board with the forest map, and the Cast book. Glue only. */
(function () {
  "use strict";

  var A = window.FogRescueApp;
  var $ = A.$, el = A.el, changed = A.changed, setText = A.setText;

  function renderStats() {
    var t = A.view.totals;
    setText($("stat-cleared"), t.cleared + "/" + t.total);
    setText($("stat-creatures"), String(t.creatures));
    setText($("stat-travellers"), t.travellers + "/" + t.travellers_total);
    setText($("stat-tags"), String(t.tags));
  }

  function renderGoals() {
    var list = $("goals-list");
    if (!changed(list, "g" + A.view.goals.map(function (g) { return g.id + g.have; }).join(","))) return;
    if (!A.view.goals.length) { list.appendChild(el("li", null, "Every goal is done. Every window in the wood is lit.")); return; }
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
    var wood = A.view.wood, h = wood.hint;
    var btn = $("hint-button");
    btn.hidden = h.rung >= 3 || wood.home;
    setText(btn, h.rung === 0 ? "Would you like a suggestion?" : (h.rung === 1 ? "Another hint: which lantern" : "Show the whole route"));
    $("hint-nudge").hidden = !h.nudge;
    setText($("hint-nudge"), h.nudge ? "Nudge: " + h.nudge : "");
    $("hint-hint").hidden = !h.hint;
    setText($("hint-hint"), h.hint ? "Hint: " + h.hint : "");
    $("hint-answer").hidden = !h.answer;
    setText($("hint-answer"), h.answer ? "Answer: " + h.answer : "");
    $("route-button").hidden = !h.answer;
  }

  function figureChip(kind, name) {
    var chip = el("span", "chip kind-" + kind);
    var mark = el("span", "chip-icon");
    mark.innerHTML = A.view.icons[kind];
    chip.appendChild(mark);
    chip.appendChild(el("span", null, name));
    return chip;
  }

  function renderFound() {
    var t = A.view.totals;
    setText($("found-summary"), t.cleared + " of " + t.total + " woods led home (" + t.percent + "%).");
    setText($("found-toggle-button"), "Lost and Found (" + t.cleared + ")");
    var holder = $("forest-holder");
    if (holder.dataset.sig !== A.view.forest) { holder.dataset.sig = A.view.forest; holder.innerHTML = A.view.forest; }   // drawn by render.py
    var cards = $("found-cards");
    var sig = "f" + A.view.cards.map(function (c) { return c.id + c.used + +c.tag; }).join() + A.view.chapters.map(function (c) { return +c.open; }).join("");
    if (!changed(cards, sig)) return;
    var byId = {};
    A.view.cards.forEach(function (c) { byId[c.id] = c; });
    A.view.chapters.forEach(function (chapter) {
      cards.appendChild(el("h3", null, chapter.name + " (" + chapter.done + "/" + chapter.total + ")"));
      if (!chapter.open) cards.appendChild(el("p", "note", chapter.need));
      var grid = el("div", "card-grid");
      chapter.woods.forEach(function (w) {
        var card = byId[w.id];
        var box = el("article", "card" + (card ? " lit" : ""));
        box.setAttribute("data-card", w.id);
        box.appendChild(el("p", "card-title", w.number + ". " + w.name + (card && card.tag ? " ★" : "")));
        if (card) {
          var row = el("div", "window-row");
          card.home.forEach(function (who) { row.appendChild(figureChip(who.kind, who.name)); });
          box.appendChild(row);
          box.appendChild(el("p", "note", "Home with " + card.used + " lanterns" + (card.tag ? ", flame mark." : ".")));
        } else {
          box.appendChild(el("p", "note", "Still out in the fog."));
        }
        if (w.open) {
          var open = el("button", null, "Walk this wood");
          open.type = "button";
          open.setAttribute("data-open-wood", w.id);
          box.appendChild(open);
        }
        grid.appendChild(box);
      });
      cards.appendChild(grid);
    });
  }

  function renderCast() {
    var cast = A.view.cast;
    var met = cast.kinds.filter(function (k) { return k.count; }).length;
    setText($("cast-summary"), met + " of " + cast.kinds.length + " kinds and " + cast.met + " of " + cast.total + " travellers brought home.");
    setText($("cast-toggle-button"), "Cast book (" + cast.met + "/" + cast.total + ")");
    var kinds = $("cast-kinds");
    if (changed(kinds, "k" + cast.kinds.map(function (k) { return k.count; }).join())) {
      cast.kinds.forEach(function (k) {
        var li = el("li", k.count ? "met" : "");
        li.appendChild(figureChip(k.id, k.label));
        li.appendChild(el("p", "note", k.line));
        li.appendChild(el("p", "note", "Brought home " + k.count + " times."));
        kinds.appendChild(li);
      });
    }
    var people = $("cast-people");
    if (changed(people, "p" + cast.travellers.map(function (p) { return +p.met; }).join(""))) {
      cast.travellers.forEach(function (p) {
        var li = el("li", p.met ? "met" : "");
        li.setAttribute("data-traveller", p.id);
        li.appendChild(figureChip("traveller", p.name));
        li.appendChild(el("p", "note", p.met ? p.line : "Still somewhere in the wood."));
        people.appendChild(li);
      });
    }
  }

  A.wirePanels = function () {
    $("hint-button").addEventListener("click", function () {
      if ($("hint-button").hidden) return;
      A.go({ action: "hint" });
      if ($("hint-button").hidden && document.activeElement === document.body) $("hint-box").focus();
    });
    $("route-button").addEventListener("click", function () {
      var reply = A.go({ action: "route" });
      if (reply && reply.wood.home) { A.sound("success"); A.toWood(); }
    });
    A.wirePanelToggle("found-toggle-button", "found-panel");
    A.wirePanelToggle("cast-toggle-button", "cast-panel");
    $("found-cards").addEventListener("click", function (e) {
      var b = e.target.closest("[data-open-wood]");
      if (!b) return;
      A.go({ action: "wood", id: b.getAttribute("data-open-wood") });
      A.toWood();
    });
  };
  A.renderers.push(renderStats, renderGoals, renderHints, renderFound, renderCast);
})();
