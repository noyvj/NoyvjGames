/* Food Bank, part 2: the week (seasons, weeks, season facts, the days, the storeroom), the households, the box being packed and the shelf. Glue
   only: every need, price and refusal is the engine's answer. */
(function () {
  "use strict";

  var A = window.FoodBankApp;
  var $ = A.$, el = A.el, changed = A.changed, setText = A.setText, money = A.money, send = function (r) { return A.send(r); };
  var BADGE = ["·", "•", "••", "★"];          // the stamp as a shape, never colour alone
  var lastSizes = {};

  function keepFocus(holder, draw) {
    var active = holder.contains(document.activeElement) ? document.activeElement.getAttribute("data-key") : null;
    var had = holder.contains(document.activeElement);
    if (!draw()) return;
    if (!had) return;
    var again = active && holder.querySelector('[data-key="' + active + '"]');
    if (again && !again.disabled) again.focus({ preventScroll: true });
    else if (holder.closest(".panel")) { holder.closest(".panel").setAttribute("tabindex", "-1"); holder.closest(".panel").focus({ preventScroll: true }); }
  }

  function renderSeasons() {
    var v = A.view.week;
    var tabs = $("season-tabs");
    keepFocus(tabs, function () {
      if (!changed(tabs, v.season + ":" + A.view.seasons.map(function (c) { return c.done + (c.open ? "o" : "x"); }).join())) return false;
      A.view.seasons.forEach(function (season) {
        var b = A.button("", "season-tab" + (season.number === v.season ? " current" : "") + (season.open ? "" : " shut"));
        b.setAttribute("data-season", season.number);
        b.setAttribute("data-key", "s" + season.number);
        b.setAttribute("aria-pressed", String(season.number === v.season));
        if (!season.open) b.title = season.lock;       // still pressable: pressing it says when it opens
        b.appendChild(el("span", null, season.name));
        b.appendChild(el("span", "count", season.open ? season.done + "/" + season.total + (season.done === season.total ? " ✓" : "") : "🔒 locked"));
        tabs.appendChild(b);
      });
      return true;
    });
    var shown = A.view.seasons[v.season - 1];
    var row = $("week-row");
    keepFocus(row, function () {
      if (!changed(row, v.season + ":" + shown.weeks.map(function (s) { return [s.stamp, s.current].join(); }).join(";"))) return false;
      shown.weeks.forEach(function (s) {
        var b = A.button("", "week-btn s" + s.stamp + (s.current ? " current" : ""));
        b.setAttribute("data-week", s.id);
        b.setAttribute("data-key", s.id);
        b.setAttribute("aria-label", "Week " + s.number + ", " + s.name + ", " + s.stamp_name);
        if (s.current) b.setAttribute("aria-current", "true");
        b.appendChild(el("span", "week-number", String(s.number)));
        b.appendChild(el("span", "week-badge", BADGE[s.stamp]));
        row.appendChild(b);
      });
      return true;
    });
  }

  function renderFacts() {
    var season = A.view.week.season;
    var list = $("season-facts");
    if (!changed(list, "f" + season)) return;
    A.view.info.facts[season - 1].forEach(function (fact) {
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

  function renderWeek() {
    var v = A.view.week;
    var season = A.view.seasons[v.season - 1];
    setText($("season-intro"), season.intro);
    setText($("week-kicker"), v.season_name + " · week " + v.number + " of " + season.total);
    setText($("week-title"), v.name);
    setText($("volunteer-line"), v.volunteer);
    setText($("money-line"), "Money this week " + money(v.money) + " · spent " + money(v.spent) + " · " + money(v.left) + " left · van " + v.van + " a day");
    var day = v.days[v.day - 1];
    var strip = $("day-strip");
    keepFocus(strip, function () {
      if (!changed(strip, v.id + v.days.map(function (d) { return [d.current, d.booked.length, d.van_used, d.left].join(); }).join(";"))) return false;
      v.days.forEach(function (d) {
        var b = A.button("", "day-btn" + (d.current ? " current" : "") + (d.booked.length ? " booked" : ""));
        b.setAttribute("data-day", d.n);
        b.setAttribute("data-key", "d" + d.n);
        b.setAttribute("aria-pressed", String(d.current));
        b.setAttribute("aria-label", d.name + ": " + (d.money_in ? money(d.money_in) + " arrives, " : "") + d.booked.length + " boxes booked, van "
          + d.van_used + " of " + d.van + (d.arriving.length ? ", donations arrive" : ""));
        b.appendChild(el("span", "day-name", d.short));
        b.appendChild(el("span", "day-money", d.money_in ? "+" + money(d.money_in) : " "));
        b.appendChild(el("span", "day-boxes", d.booked.length ? "▣".repeat(d.booked.length) : (d.arriving.length ? "+food" : " ")));
        strip.appendChild(b);
      });
      return true;
    });
    var bits = [day.name + ": " + money(day.left) + " to spend now.", "Van " + day.van_used + " of " + day.van + "."];
    if (day.booked.length) bits.push("Booked: " + day.booked.join(", ") + ".");
    if (day.arriving.length) bits.push("Donations arriving: " + day.arriving.map(function (a) {
      return a.qty + " " + a.name.toLowerCase() + " (good to " + a.until + ")";
    }).join(", ") + ".");
    setText($("day-line"), bits.join(" "));
    var holder = $("room-holder");
    if (holder.dataset.sig !== A.view.room) { holder.dataset.sig = A.view.room; holder.innerHTML = A.view.room; }     // drawn by render.py from game data only
    var line = "This plan: " + (v.stamp ? BADGE[v.stamp] + " " : "") + v.stamp_name + ".";
    if (v.best > v.stamp) line += " Your best stamp here: " + v.best_name + ".";
    if (v.stamp === 2) line += " Par is " + money(v.par) + ".";
    setText($("stamp-line"), line);
    $("stamp-line").className = "stamp-line s" + v.stamp;
    var quiet = A.lastAction === "open" || A.lastAction === "difficulty";
    setText($("status"), quiet ? "" : A.view.message);
    $("status").classList.toggle("problem", !A.view.ok);
    setText($("box-status"), quiet ? "" : A.view.message);
    $("box-status").classList.toggle("problem", !A.view.ok);
  }

  function renderFamilies() {
    var list = $("families-list");
    var v = A.view;
    var sig = v.week.id + v.selected + v.families.map(function (f) { return [f.status, f.size, f.day, f.status_word].join(); }).join("|");
    keepFocus(list, function () {
      if (!changed(list, sig)) return false;
      v.families.forEach(function (f, i) {
        var li = el("li", "family l" + (f.size ? f.status : "n") + (f.id === v.selected ? " selected" : ""));
        var b = A.button("", "family-btn");
        b.setAttribute("data-family", f.id);
        b.setAttribute("data-key", f.id);
        b.setAttribute("data-testid", "food-bank-family-" + f.id);
        b.setAttribute("aria-pressed", String(f.id === v.selected));
        var head = el("span", "family-head");
        head.appendChild(el("span", "item-key", String(i + 1)));
        head.appendChild(el("strong", null, f.name));
        head.appendChild(el("span", "verdict", f.status_mark + " " + f.status_word));
        b.appendChild(head);
        var about = f.people + (f.people === 1 ? " person" : " people") + (f.marks.length ? " · " + f.marks.join(" · ") : "");
        b.appendChild(el("span", "family-about", about));
        b.appendChild(el("span", "family-when", f.day ? "Box on " + v.week.days[f.day - 1].name
          : "Can have it " + f.days.map(function (d) { return d.name.slice(0, 3); }).join(", ")));
        li.appendChild(b);
        list.appendChild(li);
      });
      return true;
    });
  }

  function chosen() {
    return A.view.families.filter(function (f) { return f.id === A.view.selected; })[0];
  }
  A.chosen = chosen;

  function renderBox() {
    var v = A.view, f = chosen();
    setText($("box-heading"), "Box for " + f.name);
    setText($("box-about"), f.line + (f.marks.length ? " (" + f.marks.join(", ") + ")" : ""));
    var parts = f.needs.map(function (n) { return n.label + " " + n.have + "/" + n.need + (n.met ? " ✓" : ""); })
      .concat(f.wants.map(function (w) { return "Wish: " + w.label + (w.met ? " ✓" : " (not yet)"); }));
    setText($("box-needs"), parts.join("  |  "));
    var days = $("box-days");
    keepFocus(days, function () {
      if (!changed(days, f.id + f.days.map(function (d) { return [d.day, d.chosen, d.full].join(); }).join(";"))) return false;
      f.days.forEach(function (d) {
        var b = A.button(d.name + " · " + d.mode + (d.full ? " (full)" : ""), "box-day" + (d.chosen ? " chosen" : ""));
        b.setAttribute("data-book", d.day);
        b.setAttribute("data-key", "b" + d.day);
        b.setAttribute("aria-pressed", String(d.chosen));
        days.appendChild(b);
      });
      return true;
    });
    var items = $("box-items");
    var sig = v.week.id + f.id + f.box.map(function (i) { return [i.item, i.count, i.donated].join(); }).join(";");
    keepFocus(items, function () {
      if (!changed(items, sig)) return false;
      if (!f.box.length) items.appendChild(el("li", "note", "Empty. Add food from the shelf below."));
      var pop = lastSizes[f.id] !== undefined && f.size > lastSizes[f.id];
      f.box.forEach(function (i) {
        var li = el("li", "box-item" + (pop ? " pop" : ""));
        var words = el("span", "box-words", i.name + " × " + i.count);
        var how = [];
        if (i.donated) how.push(i.donated + " donated");
        if (i.bought) how.push(i.bought + " bought");
        words.appendChild(el("span", "note", " (" + how.join(", ") + ")"));
        li.appendChild(words);
        var minus = A.button("−", "round");
        minus.setAttribute("aria-label", "Take one " + i.name + " out");
        minus.setAttribute("data-take", i.item);
        minus.setAttribute("data-key", "t" + i.item);
        li.appendChild(minus);
        var plus = A.button("+", "round");
        plus.setAttribute("aria-label", "Add one more " + i.name);
        plus.setAttribute("data-add", i.item);
        plus.setAttribute("data-key", "p" + i.item);
        li.appendChild(plus);
        items.appendChild(li);
      });
      return true;
    });
    lastSizes[f.id] = f.size;
    $("clear-button").disabled = !f.day;
    $("clearfrom-button").disabled = !v.week.can_clear;
    setText($("clearfrom-button"), "Clear from " + v.week.days[v.week.day - 1].name + " on");
    $("restart-button").disabled = !v.week.can_clear;
  }

  function renderShelf() {
    var shelf = A.view.shelf;
    var holder = $("shelf");
    var ghost = A.view.hint.ghost && A.view.hint.ghost.family === shelf.family ? A.view.hint.ghost.items : [];
    setText($("shelf-heading"), "Shelf and shop, for " + shelf.day_name);
    var sig = A.view.week.id + shelf.family + shelf.day + ghost.join() + shelf.groups.map(function (g) {
      return g.rows.map(function (r) { return r.id + r.donated; }).join();
    }).join("|");
    keepFocus(holder, function () {
      if (!changed(holder, sig)) return false;
      shelf.groups.forEach(function (group) {
        holder.appendChild(el("h4", null, group.name));
        var grid = el("div", "shelf-grid");
        group.rows.forEach(function (r) {
          var b = A.button("", "food" + (r.blocked ? " blocked" : "") + (r.donated ? " donated" : "") + (ghost.indexOf(r.id) !== -1 ? " ghost" : ""));
          b.setAttribute("data-add", r.id);
          b.setAttribute("data-key", "a" + r.id);
          b.setAttribute("data-testid", "food-bank-add-" + r.id);
          if (r.blocked) b.title = r.blocked;          // still pressable: pressing it says why
          var name = el("span", "food-name", r.name + (r.portions > 1 ? " (" + r.portions + " portions)" : ""));
          b.appendChild(name);
          b.appendChild(el("span", "food-cost", r.blocked ? "✕ Not for them" : (r.donated ? r.donated + " donated, to " + r.until.slice(0, 3) : money(r.price))));
          var tags = r.chips.map(function (c) { return c.shape + " " + c.word; });
          if (r.helps.length) tags.push("♥ " + r.helps.join(", "));
          if (tags.length) b.appendChild(el("span", "food-tags", tags.join("  ")));
          grid.appendChild(b);
        });
        holder.appendChild(grid);
      });
      return true;
    });
  }

  A.wireWeek = function () {
    $("season-tabs").addEventListener("click", function (e) {
      var b = e.target.closest("[data-season]");
      if (!b) return;
      var season = A.view.seasons[Number(b.getAttribute("data-season")) - 1];
      if (!season.open) { A.showToast(season.lock); A.announce(season.lock); return; }
      var waiting = season.weeks.filter(function (w) { return !w.stamp; })[0] || season.weeks[0];
      send({ action: "week", id: waiting.id });
    });
    $("week-row").addEventListener("click", function (e) {
      var b = e.target.closest("[data-week]");
      if (b) send({ action: "week", id: b.getAttribute("data-week") });
    });
    $("day-strip").addEventListener("click", function (e) {
      var b = e.target.closest("[data-day]");
      if (b) send({ action: "day", day: Number(b.getAttribute("data-day")) });
    });
    $("families-list").addEventListener("click", function (e) {
      var b = e.target.closest("[data-family]");
      if (!b) return;
      send({ action: "select", family: b.getAttribute("data-family") });
      A.toPanel("box-panel");
    });
    $("room-holder").addEventListener("click", function (e) {
      var g = e.target.closest("[data-room-family]");
      if (g) send({ action: "select", family: g.getAttribute("data-room-family") });
    });
    $("box-days").addEventListener("click", function (e) {
      var b = e.target.closest("[data-book]");
      if (b) A.sendStamped({ action: "schedule", family: A.view.selected, day: Number(b.getAttribute("data-book")) });
    });
    function pick(e) {
      var add = e.target.closest("[data-add]"), take = e.target.closest("[data-take]");
      if (add) A.sendStamped({ action: "add", family: A.view.selected, item: add.getAttribute("data-add") });
      else if (take) A.sendStamped({ action: "take", family: A.view.selected, item: take.getAttribute("data-take") });
    }
    $("box-items").addEventListener("click", pick);
    $("shelf").addEventListener("click", pick);
    $("undo-button").addEventListener("click", function () { A.sendStamped({ action: "undo" }); });
    $("clear-button").addEventListener("click", function () { A.sendStamped({ action: "clear", family: A.view.selected }); });
    $("clearfrom-button").addEventListener("click", function () { A.sendStamped({ action: "clearfrom", day: A.view.week.day }); });
    $("restart-button").addEventListener("click", function () { A.sendStamped({ action: "restart" }); });
    $("prev-button").addEventListener("click", function () { send({ action: "step", by: -1 }); });
    $("forward-button").addEventListener("click", function () { send({ action: "step", by: 1 }); });
    $("next-button").addEventListener("click", function () { send({ action: "next" }); });
  };

  // A change that may earn a stamp: say so with a sound cue when one is earned.
  A.sendStamped = function (request) {
    var before = A.view.week.best, id = A.view.week.id;
    var result = A.send(request);
    if (result && result.week.id === id && result.week.best > before) A.sound("level");
    return result;
  };

  A.renderers.push(renderSeasons, renderFacts, renderWeek, renderFamilies, renderBox, renderShelf);
})();
