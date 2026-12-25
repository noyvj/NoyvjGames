/* Housing Board, part 2: the table: chapters and rounds, the homes, the list of households, placing by click, key or drag, and the stamp line. Glue only:
   what a placement means is the engine's answer. */
(function () {
  "use strict";

  var A = window.HousingBoardApp;
  var $ = A.$, el = A.el, button = A.button, changed = A.changed, setText = A.setText;
  var lastRound = "";

  A.choose = function (id) {
    A.selected = A.selected === id ? "" : id;
    var person = A.view.round.households.filter(function (h) { return h.id === A.selected; })[0];
    A.announce(person ? person.name + " chosen. Now pick a home." : "Choice cleared.");
    A.render();
  };
  A.placeAt = function (homeId, householdId) {
    var who = householdId || A.selected;
    if (!who) return;
    A.selected = "";
    var result = A.send({ action: "place", household: who, home: homeId });
    if (result && result.ok) {
      A.sound(result.round.stamp ? "correct" : "tap");
      focusKey("take:" + homeId);
    }
  };
  A.takeOut = function (homeId) {
    var result = A.send({ action: "remove", home: homeId });
    if (!result) return;
    var back = result.round.households.filter(function (h) { return !h.home; })[0];
    if (back) focusKey("choose:" + back.id);
  };

  function focusKey(key) {
    var node = document.querySelector('[data-focus="' + key + '"]');
    if (node) node.focus({ preventScroll: true });
  }
  // Rebuild a list and keep the keyboard where it was.
  function rebuild(node, sig, build) {
    var held = document.activeElement && node.contains(document.activeElement) && document.activeElement.getAttribute("data-focus");
    if (!changed(node, sig)) return;
    build();
    if (held) focusKey(held);
  }
  function chip(text, cls) { return el("span", "chip" + (cls ? " " + cls : ""), text); }
  function focusable(node, key) { node.setAttribute("data-focus", key); return node; }
  function art(holder, svg) {
    var box = el("div", "hb-art");
    box.innerHTML = svg;     // drawn by art.py
    holder.appendChild(box);
  }

  function renderTabs() {
    var v = A.view, tabs = $("chapter-tabs");
    var sig = v.chapters.map(function (c) { return c.open + ":" + c.done; }).join("|") + "#" + v.round.chapter;
    rebuild(tabs, sig, function () {
      v.chapters.forEach(function (chapter, i) {
        var b = focusable(button("", "chapter-tab" + (i === v.round.chapter ? " current" : "") + (chapter.open ? "" : " shut")), "tab:" + i);
        b.setAttribute("aria-pressed", String(i === v.round.chapter));
        b.setAttribute("data-chapter", i);
        b.appendChild(el("span", null, chapter.name));
        b.appendChild(el("span", "count", chapter.open ? chapter.done + "/" + chapter.total : "Locked"));
        tabs.appendChild(b);
      });
    });
    var row = $("round-row");
    var rounds = v.chapters[v.round.chapter].rounds;
    rebuild(row, v.round.id + rounds.map(function (r) { return r.stamp; }).join(""), function () {
      rounds.forEach(function (r, i) {
        var b = focusable(button("", "round-btn s" + r.stamp + (r.id === v.round.id ? " current" : "")), "round:" + r.id);
        b.setAttribute("data-round", r.id);
        b.setAttribute("aria-pressed", String(r.id === v.round.id));
        b.setAttribute("aria-label", "Round " + (i + 1) + ", " + r.name + ", " + r.stamp_name);
        b.appendChild(el("span", "round-num", String(i + 1)));
        b.appendChild(el("span", "round-badge", r.mark));
        row.appendChild(b);
      });
    });
    setText($("chapter-intro"), v.chapters[v.round.chapter].intro);
  }

  function homeCard(home, round) {
    var card = el("article", "home-card" + (home.who ? " filled" : "") + (home.ghost ? " ghost" : ""));
    card.setAttribute("data-home", home.id);
    card.appendChild(el("h4", "home-name", home.letter + " · " + home.name));
    art(card, home.svg);
    var chips = el("p", "chips");
    chips.appendChild(chip(home.beds + (home.beds === 1 ? " bedroom" : " bedrooms")));
    chips.appendChild(chip(home.step ? "Step-free" : "Has stairs", home.step ? "good" : ""));
    chips.appendChild(chip("Near " + home.near.join(" and ")));
    chips.appendChild(chip(home.rent_word.charAt(0).toUpperCase() + home.rent_word.slice(1) + " (band " + home.rent + ")"));
    if (home.held) chips.appendChild(chip("May be held for later", "held"));
    card.appendChild(chips);
    if (home.ghost) card.appendChild(el("p", "ghost-line", "Suggested: " + home.ghost_name));
    if (home.who) {
      card.appendChild(el("p", "occupant", "Home for: " + home.who_name));
      var take = focusable(button("Take " + home.who_name + " out", "take-button"), "take:" + home.id);
      take.setAttribute("data-take", home.id);
      take.setAttribute("data-testid", "housing-board-take-" + home.letter);
      card.appendChild(take);
    } else {
      card.appendChild(el("p", "note", "Empty."));
    }
    var chosen = round.households.filter(function (h) { return h.id === A.selected; })[0];
    if (chosen && chosen.home !== home.id) {
      var put = focusable(button("Put " + chosen.name + " here", "primary place-button"), "put:" + home.id);
      put.setAttribute("data-put", home.id);
      put.setAttribute("data-testid", "housing-board-put-" + home.letter);
      card.appendChild(put);
    }
    return card;
  }

  function householdCard(person, i) {
    var card = el("article", "household-card" + (person.home ? " housed" : "") + (A.selected === person.id ? " chosen" : "") + " need" + person.need);
    card.setAttribute("data-household", person.id);
    card.draggable = true;
    var head = el("div", "household-head");
    art(head, person.svg);
    var words = el("div", "household-words");
    words.appendChild(el("h4", "household-name", (i + 1) + " · " + person.name));
    words.appendChild(el("p", "note", person.who));
    head.appendChild(words);
    card.appendChild(head);
    var chips = el("p", "chips");
    chips.appendChild(chip(person.need_word, "need need" + person.need));
    chips.appendChild(chip(person.months + (person.months === 1 ? " month waiting" : " months waiting")));
    chips.appendChild(chip("Needs " + person.beds + (person.beds === 1 ? " bedroom" : " bedrooms")));
    if (person.step) chips.appendChild(chip("Needs step-free", "good"));
    chips.appendChild(chip("Life around " + person.anchor_name));
    chips.appendChild(chip("Can pay band " + person.rent + " (" + person.rent_word + ")"));
    card.appendChild(chips);
    var row = el("div", "household-actions");
    var choose = focusable(button(A.selected === person.id ? "Chosen" : (person.home ? "Move" : "Choose"), "choose-button"), "choose:" + person.id);
    choose.setAttribute("aria-pressed", String(A.selected === person.id));
    choose.setAttribute("data-choose", person.id);
    choose.setAttribute("data-testid", "housing-board-choose-" + person.id);
    choose.setAttribute("aria-label", choose.textContent + " " + person.name);
    row.appendChild(choose);
    if (person.home) row.appendChild(el("span", "housed-word", "In home " + person.letter));
    card.appendChild(row);
    return card;
  }

  // With a household chosen, a bar stays at the bottom of the table so a home can be picked without scrolling to it.
  function renderPlaceBar(round) {
    var person = round.households.filter(function (h) { return h.id === A.selected; })[0];
    $("place-bar").hidden = !person;
    if (!person) return;
    setText($("place-who"), person.name + " to home:");
    rebuild($("place-buttons"), round.id + person.id + person.home, function () {
      round.homes.forEach(function (home) {
        if (home.id === person.home) return;
        var b = focusable(button(home.letter, "primary"), "bar:" + home.id);
        b.setAttribute("data-bar-put", home.id);
        b.setAttribute("data-testid", "housing-board-bar-" + home.letter);
        b.setAttribute("aria-label", "Put " + person.name + " in home " + home.letter + ", " + home.name);
        $("place-buttons").appendChild(b);
      });
    });
  }

  function renderTable() {
    var round = A.view.round;
    if (round.id !== lastRound) { A.selected = ""; lastRound = round.id; }
    setText($("round-kicker"), round.chapter_name + " · Round " + round.number + " of " + A.view.totals.total + (round.star ? " · the first idea will not do" : ""));
    setText($("round-title"), round.name);
    var note = round.spare ? "Spare bedrooms in use: " + round.spare.used + ". The budget covers " + round.spare.allowed + "." : "";
    if (round.homes.some(function (h) { return h.held; })) note += (note ? " " : "") + "A home marked May be held can stay empty.";
    setText($("round-note"), note);
    $("round-note").hidden = !note;
    var homeSig = round.id + A.selected + A.view.hint.rung + round.homes.map(function (h) { return h.who + "/" + h.ghost; }).join(",");
    rebuild($("homes-list"), homeSig, function () {
      round.homes.forEach(function (home) { $("homes-list").appendChild(homeCard(home, round)); });
    });
    var listSig = round.id + A.selected + round.households.map(function (h) { return h.home; }).join(",");
    rebuild($("households-list"), listSig, function () {
      round.households.forEach(function (person, i) { $("households-list").appendChild(householdCard(person, i)); });
    });
    renderPlaceBar(round);
    var line = $("stamp-line");
    var text = round.stamp ? round.stamp_mark + " " + round.stamp_name + " with this plan." : "Not settled: someone on the board is Concerned.";
    if (round.best) text += " Best so far here: " + round.best_name + ".";
    setText(line, text);
    line.className = "stamp-line s" + round.stamp;
    var status = $("status");
    setText(status, A.view.message);
    status.classList.toggle("problem", !A.view.ok);
  }

  A.wireBoard = function () {
    $("chapter-tabs").addEventListener("click", function (e) {
      var b = e.target.closest("[data-chapter]");
      if (!b) return;
      var chapter = A.view.chapters[Number(b.getAttribute("data-chapter"))];
      if (!chapter.open) { A.send({ action: "round", id: chapter.rounds[0].id }); return; }
      var first = chapter.rounds.filter(function (r) { return !r.stamp; })[0] || chapter.rounds[0];
      A.send({ action: "round", id: first.id });
    });
    $("round-row").addEventListener("click", function (e) {
      var b = e.target.closest("[data-round]");
      if (b) A.send({ action: "round", id: b.getAttribute("data-round") });
    });
    $("homes-list").addEventListener("click", function (e) {
      var put = e.target.closest("[data-put]"), take = e.target.closest("[data-take]");
      if (put) A.placeAt(put.getAttribute("data-put"));
      else if (take) A.takeOut(take.getAttribute("data-take"));
    });
    $("place-buttons").addEventListener("click", function (e) {
      var b = e.target.closest("[data-bar-put]");
      if (b) A.placeAt(b.getAttribute("data-bar-put"));
    });
    $("place-cancel-button").addEventListener("click", function () { if (A.selected) A.choose(A.selected); });
    $("households-list").addEventListener("click", function (e) {
      var b = e.target.closest("[data-choose]");
      if (b) A.choose(b.getAttribute("data-choose"));
    });
    // Dragging a household card onto a home does the same as choosing and then putting.
    $("households-list").addEventListener("dragstart", function (e) {
      var card = e.target.closest("[data-household]");
      if (!card || !e.dataTransfer) return;
      e.dataTransfer.setData("text/plain", card.getAttribute("data-household"));
      e.dataTransfer.effectAllowed = "move";
    });
    $("homes-list").addEventListener("dragover", function (e) {
      if (e.target.closest("[data-home]")) e.preventDefault();
    });
    $("homes-list").addEventListener("drop", function (e) {
      var home = e.target.closest("[data-home]");
      if (!home || !e.dataTransfer) return;
      e.preventDefault();
      var who = e.dataTransfer.getData("text/plain");
      if (A.view.round.households.some(function (h) { return h.id === who; })) A.placeAt(home.getAttribute("data-home"), who);
    });
    $("undo-button").addEventListener("click", function () { A.send({ action: "undo" }); });
    $("restart-button").addEventListener("click", function () { A.selected = ""; A.send({ action: "restart" }); });
    $("prev-button").addEventListener("click", function () { A.send({ action: "step", by: -1 }); });
    $("forward-button").addEventListener("click", function () { A.send({ action: "step", by: 1 }); });
    $("next-button").addEventListener("click", function () { A.send({ action: "next" }); });
  };

  A.renderers.push(renderTabs, renderTable);
})();
