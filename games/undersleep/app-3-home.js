/* Undersleep, part 3: the room, what stands in it, the shop, jobs, seasons, habits and retiring. */
(function () {
  "use strict";

  var A = window.UndersleepApp;
  var $ = A.$, el = A.el, setText = A.setText;

  function send(request) { return A.send(request); }

  function good(key, name, about, label, owned, can, click) {
    var card = el("div", "good" + (owned ? " owned" : ""));
    card.appendChild(el("strong", null, name));
    card.appendChild(el("span", "note", about));
    var b = A.button("", label, key, click);
    if (!can) b.setAttribute("aria-disabled", "true");
    card.appendChild(b);
    return card;
  }

  function renderHome() {
    var v = A.view, shop = v.shop;
    A.svg($("room-holder"), v.room);
    setText($("wallet-line"), shop.open ? "Output " + shop.output + " \u00B7 Goodwill " + shop.goodwill : "Sandbox: everything is free.");
    var things = $("things-row");
    if (A.changed(things, JSON.stringify(v.home))) {
      v.home.things.forEach(function (t) {
        var b = A.button("", (t.on ? "\u2713 " : "") + t.name, "th-" + t.id, function () { send({ action: "place", id: t.id }); });
        b.setAttribute("aria-pressed", String(t.on));
        things.appendChild(b);
      });
      A.restoreFocus(things);
    }
    var goods = $("shop-goods");
    if (A.changed(goods, JSON.stringify(shop.goods))) {
      shop.goods.forEach(function (g) {
        goods.appendChild(good("g-" + g.id, g.name, g.about, g.owned ? "Yours" : "Buy for " + g.price, g.owned, g.owned || g.can,
          function () { if (!g.owned) send({ action: "buy", id: g.id }); }));
      });
      A.restoreFocus(goods);
    }
    var jobs = $("shop-jobs");
    if (A.changed(jobs, JSON.stringify(shop.jobs))) {
      shop.jobs.forEach(function (j) {
        var label = j.on ? "\u2713 Working here" : j.owned ? "Work here" : "Buy for " + j.price;
        jobs.appendChild(good("j-" + j.id, j.name, j.about, label, j.on, j.on || j.can, function () {
          if (!j.on) send({ action: j.owned ? "workplace" : "buy", id: j.id });
        }));
      });
      A.restoreFocus(jobs);
    }
    var seasons = $("season-row");
    if (A.changed(seasons, JSON.stringify(shop.seasons))) {
      shop.seasons.forEach(function (s) {
        var b = A.button("", (s.on ? "\u2713 " : "") + s.name, "se-" + s.id, function () { send({ action: "season", id: s.id }); });
        b.setAttribute("aria-pressed", String(s.on));
        b.title = s.about;
        seasons.appendChild(b);
      });
      A.restoreFocus(seasons);
    }
    setText($("legacy-line"), "Legacy points: " + shop.legacy);
    var habits = $("habit-row");
    if (A.changed(habits, JSON.stringify(shop.habits) + shop.legacy)) {
      shop.habits.forEach(function (h) {
        habits.appendChild(good("h-" + h.id, h.name, h.about, h.on ? "Kept" : "Keep for 1 Legacy", h.on, h.on || shop.legacy > 0,
          function () { if (!h.on) send({ action: "habit", id: h.id }); }));
      });
      A.restoreFocus(habits);
    }
    $("retire-button").setAttribute("aria-disabled", String(!shop.retire_ready));
    setText($("retire-note"), "After " + shop.retire_at + " days a character can retire: they start a fresh first day, you keep the home and gain a Legacy point.");
  }

  A.wireHome = function () {
    $("retire-button").addEventListener("click", function () {
      if ($("retire-button").getAttribute("aria-disabled") === "true") { var r = send({ action: "retire" }); if (r) A.showToast(r.message); return; }
      A.askThen("undersleep-retire", "Retire " + A.view.who.name + "? Their days start again from one. The home and everything bought stays.", "Retire",
        function () { A.selected = null; var r = send({ action: "retire" }); if (r) A.showToast(r.message); });
    });
  };
  A.renderers.push(renderHome);
})();
