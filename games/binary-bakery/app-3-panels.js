/* Binary Bakery, part 3: the Bake Book, the shop front, the three goals, the hint ladder and the Practice Counter. Glue only. */
(function () {
  "use strict";

  var A = window.BinaryBakeryApp;
  var $ = A.$, el = A.el, setText = A.setText, changed = A.changed;

  function renderBook() {
    var book = A.view.book;
    setText($("book-summary"), book.made + " of " + book.total + " bakes in the book.");
    setText($("shop-summary"), book.shop_label + ".");
    $("shop-bar-fill").style.width = Math.round(100 * book.made / book.total) + "%";
    var art = $("shop-art");
    if (art.dataset.made !== String(book.made)) { art.innerHTML = book.shop; art.dataset.made = String(book.made); }   // engine-built SVG, no user text
    var list = $("book-list");
    if (!changed(list, book.cards.map(function (c) { return c.made ? "1" : "0"; }).join(""))) return;
    book.cards.forEach(function (card) {
      var li = el("li", "book-card" + (card.made ? " made" : ""));
      li.setAttribute("data-bake", card.id);
      var art = el("div");
      art.innerHTML = card.art;   // engine-built SVG
      li.appendChild(art);
      li.appendChild(el("p", "book-name", card.made ? card.name : "Not baked yet"));
      if (card.made) {
        li.appendChild(el("p", "note story-text", card.note));
        li.appendChild(el("p", "note", "Slip " + card.slip));
      } else {
        var go = el("button", null, "Go to slip " + card.slip);
        go.type = "button";
        go.setAttribute("data-go", card.slip_id);
        li.appendChild(go);
      }
      list.appendChild(li);
    });
  }

  function renderGoals() {
    var list = $("goals-list");
    if (!changed(list, "g" + A.view.goals.map(function (g) { return g.id + g.have; }).join(","))) return;
    if (!A.view.goals.length) { list.appendChild(el("li", null, "Every goal is done. The shop is full.")); return; }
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
    var h = A.view.hint;
    var btn = $("hint-button");
    btn.hidden = !h.can_ask;
    setText(btn, h.rung === 0 ? "Would you like a suggestion?" : (h.rung === 1 ? "Another hint" : "Another hint: the answer"));
    [["hint-nudge", "Nudge: ", h.nudge], ["hint-hint", "Hint: ", h.hint], ["hint-answer", "Answer: ", h.answer]].forEach(function (row) {
      $(row[0]).hidden = !row[2];
      setText($(row[0]), row[2] ? row[1] + row[2] : "");
    });
    $("set-answer-button").hidden = !h.answer;
  }

  function renderPractice() {
    var p = A.view.practice;
    var select = $("practice-trays");
    if (changed(select, "c" + p.choices.length)) {
      p.choices.forEach(function (c) {
        var option = el("option", null, c.label);
        option.value = c.trays;
        select.appendChild(option);
      });
    }
    var box = $("practice-seed");
    if (box.dataset.seed !== p.seed) { box.value = p.seed; select.value = p.trays; box.dataset.seed = p.seed; }
    $("practice-stop-button").hidden = !p.on;
    setText($("practice-status"), (p.on ? "You are at the Practice Counter. " : "") + "Practice slips served so far: " + p.served + ".");
    var recent = $("practice-recent");
    if (!changed(recent, p.recent.join())) return;
    if (p.recent.length) recent.appendChild(el("span", "note", "Codes used:"));
    p.recent.forEach(function (code) {
      var btn = el("button", null, code);
      btn.type = "button";
      btn.setAttribute("data-code", code);
      recent.appendChild(btn);
    });
  }

  function newCode() {
    return window.NoyvjSeed ? window.NoyvjSeed.newSeed("binary-bakery") : "BINARYBAKERY-23456";
  }
  function startPractice(code) {
    var result = A.send({ action: "practice_start", seed: code, trays: Number($("practice-trays").value) });
    if (!result) return;
    if (!result.ok) { setText($("practice-status"), result.message); $("practice-seed").focus(); return; }
    if (window.NOYVJ_LAYOUT !== "pc") $("counter-panel").scrollIntoView({ block: "start" });
    var first = $("rows").querySelector(".switch");
    if (first) first.focus({ preventScroll: true });
  }

  function wirePractice() {
    A.wirePanelToggle("practice-toggle-button", "practice-panel");
    $("practice-start-button").addEventListener("click", function () {
      var box = $("practice-seed");
      if (!box.value.trim()) box.value = newCode();
      startPractice(box.value);
    });
    $("practice-new-button").addEventListener("click", function () { $("practice-seed").value = newCode(); });
    $("practice-stop-button").addEventListener("click", function () { A.send({ action: "practice_stop" }); });
    $("practice-recent").addEventListener("click", function (e) {
      var btn = e.target.closest("[data-code]");
      if (btn) { $("practice-seed").value = btn.getAttribute("data-code"); startPractice($("practice-seed").value); }
    });
  }

  A.wirePanels = function () {
    wirePractice();
    A.wirePanelToggle("book-toggle-button", "book-panel");
    A.wirePanelToggle("shop-toggle-button", "shop-panel");
    $("book-list").addEventListener("click", function (e) {
      var go = e.target.closest("[data-go]");
      if (!go) return;
      A.send({ action: "slip", id: go.getAttribute("data-go") });
      if (window.NOYVJ_LAYOUT !== "pc") $("counter-panel").scrollIntoView({ block: "start" });
      var first = $("rows").querySelector(".switch:not([aria-disabled])");
      if (first) first.focus({ preventScroll: true });
    });
    $("hint-button").addEventListener("click", function () {
      var btn = $("hint-button");
      A.send({ action: "hint" });
      if (btn.hidden) $("hint-box").focus();
    });
    $("set-answer-button").addEventListener("click", function () {
      A.send({ action: "set_answer" });
      $("ring-button").focus();
    });
  };
  A.renderers.push(renderBook, renderGoals, renderHints, renderPractice);
})();
