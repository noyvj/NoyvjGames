/* Water Works, part 2: the table (chapters, valleys, chapter facts, the map and the year switch) and the Works list. Glue only. */
(function () {
  "use strict";

  var A = window.WaterWorksApp;
  var $ = A.$, el = A.el, changed = A.changed, setText = A.setText;
  var BADGE = ["·", "○", "◐", "★"];          // the stamp as a shape, never colour alone

  function renderChapters() {
    var v = A.view.valley;
    var tabs = $("chapter-tabs");
    var tabHadFocus = tabs.contains(document.activeElement);      // a rebuild must not drop a keyboard player back to the top of the page
    if (changed(tabs, v.chapter + ":" + A.view.chapters.map(function (c) { return c.done + (c.open ? "o" : "x"); }).join())) {
      A.view.chapters.forEach(function (chapter) {
        var b = A.button("", "chapter-tab" + (chapter.number === v.chapter ? " current" : "") + (chapter.open ? "" : " shut"));
        b.setAttribute("data-chapter", chapter.number);
        b.setAttribute("aria-pressed", String(chapter.number === v.chapter));
        if (!chapter.open) b.setAttribute("aria-disabled", "true");
        b.appendChild(el("span", null, chapter.name));
        b.appendChild(el("span", "count", chapter.open ? chapter.done + "/" + chapter.total + (chapter.done === chapter.total ? " ✓" : "") : "🔒 locked"));
        if (!chapter.open) b.title = chapter.lock;
        tabs.appendChild(b);
      });
      if (tabHadFocus && tabs.querySelector(".current")) tabs.querySelector(".current").focus({ preventScroll: true });
    }
    var shown = A.view.chapters[v.chapter - 1];
    var row = $("valley-row");
    var rowHadFocus = row.contains(document.activeElement);
    if (!changed(row, v.chapter + ":" + shown.valleys.map(function (s) { return [s.stamp, s.current].join(); }).join(";"))) return;
    shown.valleys.forEach(function (s) {
      var b = A.button("", "valley-btn s" + s.stamp + (s.current ? " current" : ""));
      b.setAttribute("data-valley", s.id);
      b.setAttribute("aria-label", "Valley " + s.number + ", " + s.name + ", " + s.stamp_name);
      if (s.current) b.setAttribute("aria-current", "true");
      b.appendChild(el("span", "valley-number", String(s.number)));
      b.appendChild(el("span", "valley-badge", BADGE[s.stamp]));
      row.appendChild(b);
    });
    if (rowHadFocus && row.querySelector(".current")) row.querySelector(".current").focus({ preventScroll: true });
  }

  function renderFacts() {
    var chapter = A.view.valley.chapter;
    var list = $("chapter-facts");
    if (!changed(list, "f" + chapter)) return;
    A.view.info.facts[chapter - 1].forEach(function (fact) {
      var li = el("li");
      li.appendChild(el("p", "fact", fact.fact));
      var src = el("p", "note");
      var a = el("a", null, fact.source.publisher);
      a.href = fact.source.url; a.target = "_blank"; a.rel = "noopener noreferrer";
      src.appendChild(a);
      src.appendChild(document.createTextNode(", " + fact.source.title + ". Read on " + fact.source.date_read + "."));
      li.appendChild(src);
      list.appendChild(li);
    });
  }

  function renderTable() {
    var v = A.view.valley;
    var chapter = A.view.chapters[v.chapter - 1];
    setText($("chapter-intro"), chapter.intro);
    setText($("valley-kicker"), v.chapter_name + " · valley " + v.number + " of " + chapter.total);
    setText($("valley-title"), v.name);
    var dry = v.year === "dry";
    $("year-normal-button").setAttribute("aria-pressed", String(!dry));
    $("year-dry-button").setAttribute("aria-pressed", String(dry));
    setText($("year-note"), "Spring gives " + A.units(dry ? v.dry : v.supply) + (dry ? " (a normal year: " + v.supply + ")" : " (a dry year: " + v.dry + ")"));
    var holder = $("map-holder");
    if (holder.dataset.sig !== A.view.map) { holder.dataset.sig = A.view.map; holder.innerHTML = A.view.map; }     // drawn by render.py from game data only
    var line = "This plan: " + BADGE[v.stamp] + " " + v.stamp_name + ".";
    if (v.best > v.stamp) line += " Your best stamp here: " + v.best_name + ".";
    setText($("stamp-line"), line);
    $("stamp-line").className = "stamp-line s" + v.stamp;
    setText($("status"), A.lastAction === "open" || A.lastAction === "difficulty" ? "" : A.view.message);
    $("status").classList.toggle("problem", !A.view.ok);
  }

  // ---- the Works list: one row per thing that can be bought, built once per valley so a slider keeps focus while it moves ----
  function buildItems(list, items) {
    items.forEach(function (item, index) {
      var li = el("li", "item");
      li.setAttribute("data-row", item.id);
      var head = el("div", "item-head");
      var name = el("span", "item-name");
      name.appendChild(el("span", "item-key", String(index + 1)));
      name.appendChild(document.createTextNode(" " + item.label));
      head.appendChild(name);
      var buy = A.button("", "buy-button");
      buy.setAttribute("data-buy", item.id);
      buy.setAttribute("data-testid", "water-works-buy-" + item.id);
      head.appendChild(buy);
      li.appendChild(head);
      li.appendChild(el("p", "note item-detail", item.detail));
      if (item.kind === "channel") {
        var row = el("div", "dial-row");
        var less = A.button("−10", "dial-step");
        less.setAttribute("data-dial", item.id); less.setAttribute("data-by", "-10");
        less.setAttribute("aria-label", "Give " + item.label + " 10 percent less");
        var slider = el("input", "dial");
        slider.type = "range"; slider.min = "0"; slider.max = "100"; slider.step = "10";
        slider.setAttribute("data-slider", item.id);
        slider.setAttribute("aria-label", "Share of the water for " + item.label);
        var more = A.button("+10", "dial-step");
        more.setAttribute("data-dial", item.id); more.setAttribute("data-by", "10");
        more.setAttribute("aria-label", "Give " + item.label + " 10 percent more");
        row.appendChild(less); row.appendChild(slider); row.appendChild(more);
        li.appendChild(row);
        li.appendChild(el("p", "dial-words"));
      }
      list.appendChild(li);
    });
  }

  function renderItems() {
    var v = A.view.valley;
    var list = $("items-list");
    if (changed(list, v.id)) buildItems(list, v.items);
    var over = v.cost > v.budget;
    setText($("budget-line"), "Spent " + v.cost + " of " + v.budget + (over ? " (over budget by " + (v.cost - v.budget) + ")" : "") + ". The clerk likes " +
      v.spare + " left over.");
    $("budget-line").classList.toggle("over", over);
    v.items.forEach(function (item) {
      var li = list.querySelector('[data-row="' + item.id + '"]');
      li.classList.toggle("bought", item.bought);
      li.classList.toggle("ghost", item.ghost);
      var buy = li.querySelector("[data-buy]");
      setText(buy, item.bought ? "Remove (+" + item.cost + ")" : "Buy (" + item.cost + ")");
      buy.setAttribute("aria-label", (item.bought ? "Remove " : "Buy ") + item.label + ", " + item.cost + (item.ghost ? ", suggested" : ""));
      buy.disabled = !item.can_buy;
      buy.title = item.can_buy ? "" : "The clerk will not lend that much. Remove something first.";
      if (!item.can_buy) setText(buy, "Too dear (" + item.cost + ")");
      if (item.kind !== "channel") return;
      var row = li.querySelector(".dial-row");
      row.hidden = !item.bought;
      li.querySelector(".dial-words").hidden = !item.bought;
      var slider = li.querySelector("[data-slider]");
      if (Number(slider.value) !== item.dial) slider.value = String(item.dial);
      slider.setAttribute("aria-valuetext", item.dial + " percent, " + A.units(item.water));
      setText(li.querySelector(".dial-words"), "Takes " + item.dial + "% = " + A.units(item.water) + (item.full ? " (the channel is full)" : "") + ".");
    });
    $("restart-button").disabled = !v.bought;
  }

  A.sendStamped = function (request) {
    var before = A.view ? A.view.valley.best : 0;
    var id = A.view && A.view.valley.id;
    var reply = A.send(request);
    if (reply && reply.valley.id === id && reply.valley.best > before) A.sound("success");
    else if (reply && reply.ok) A.sound("tap");
    return reply;
  };

  A.wireMap = function () {
    $("chapter-tabs").addEventListener("click", function (e) {
      var b = e.target.closest("[data-chapter]");
      if (!b) return;
      var chapter = A.view.chapters[Number(b.getAttribute("data-chapter")) - 1];
      var first = chapter.valleys.filter(function (v) { return v.stamp === 0; })[0] || chapter.valleys[0];
      var reply = A.send({ action: "valley", id: first.id });
      if (reply && !reply.ok) A.showToast(reply.message);
    });
    $("valley-row").addEventListener("click", function (e) {
      var b = e.target.closest("[data-valley]");
      if (b) A.send({ action: "valley", id: b.getAttribute("data-valley") });
    });
    $("year-normal-button").addEventListener("click", function () { A.send({ action: "year", year: "normal" }); });
    $("year-dry-button").addEventListener("click", function () { A.send({ action: "year", year: "dry" }); });
    $("prev-button").addEventListener("click", function () { A.send({ action: "step", by: -1 }); });
    $("forward-button").addEventListener("click", function () { A.send({ action: "step", by: 1 }); });
    $("next-button").addEventListener("click", function () { var r = A.send({ action: "next" }); if (r && !r.ok) A.showToast(r.message); });
    $("map-holder").addEventListener("click", function (e) {
      var g = e.target.closest("[data-item]");
      if (g) A.toggleItem(g.getAttribute("data-item"));
    });
    $("items-list").addEventListener("click", function (e) {
      var buy = e.target.closest("[data-buy]");
      if (buy) { A.toggleItem(buy.getAttribute("data-buy")); return; }
      var step = e.target.closest("[data-dial]");
      if (step) A.sendStamped({ action: "dial", channel: step.getAttribute("data-dial"), by: Number(step.getAttribute("data-by")) });
    });
    $("items-list").addEventListener("input", function (e) {
      var slider = e.target.closest("[data-slider]");
      if (!slider) return;
      A.sendStamped({ action: "dial", channel: slider.getAttribute("data-slider"), value: Number(slider.value) });
      // the engine may have trimmed the share so the fork stays at 100 percent
      var item = A.view.valley.items.filter(function (i) { return i.id === slider.getAttribute("data-slider"); })[0];
      if (item) slider.value = String(item.dial);
    });
    $("undo-button").addEventListener("click", function () { var r = A.send({ action: "undo" }); if (r && !r.ok) A.showToast(r.message); });
    $("restart-button").addEventListener("click", function () {
      A.askThen("water-works-restart", "Empty this valley's map? Every purchase comes back in full, and stamps you earned stay.", "Empty it", function () {
        A.send({ action: "restart" });
      });
    });
  };

  A.toggleItem = function (id) {
    var item = A.view.valley.items.filter(function (i) { return i.id === id; })[0];
    if (!item) return;
    A.sendStamped({ action: item.bought ? "remove" : "buy", item: id });
  };

  A.renderers.push(renderChapters, renderFacts, renderTable, renderItems);
})();
