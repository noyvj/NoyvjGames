/* Binary Bakery, part 3: the Bake Book, the shop front, the three goals and the hint ladder. Glue only. */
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

  A.wirePanels = function () {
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
  A.renderers.push(renderBook, renderGoals, renderHints);
})();
