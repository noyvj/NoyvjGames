/* Undersleep, Desktop layout only: the week of seven small rings, with copy and paste between them. Glue only. */
(function () {
  "use strict";

  if (window.NOYVJ_LAYOUT !== "pc") return;
  var A = window.UndersleepApp;
  var $ = A.$, el = A.el, setText = A.setText;

  var panel = $("week-panel");
  var picked = {};            // "day:block index" -> true
  var clipboard = [];

  A.wirePanelToggle("week-toggle-button", "week-panel");
  new MutationObserver(function () {
    A.want.week = !panel.hidden;
    if (!panel.hidden && A.engine) A.send({ action: "open" });
  }).observe(panel, { attributes: true, attributeFilter: ["hidden"] });

  function say(text) { setText($("week-status"), text); A.announce(text); }
  function dayData(d) { return A.view.week.days[d]; }

  function copy(d, j) {
    var day = dayData(d);
    var chosen = day.blocks.filter(function (b) { return picked[d + ":" + b.j]; });
    if (!chosen.length) chosen = day.blocks.filter(function (b) { return j === undefined || b.j === j; });
    clipboard = chosen.map(function (b) { return b.block; });
    say(clipboard.length ? "Copied " + clipboard.length + (clipboard.length === 1 ? " block" : " blocks") + " from " + day.name + "."
      : day.name + " has nothing to copy.");
  }
  function paste(d) {
    if (!clipboard.length) return say("Copy something first.");
    picked = {};
    var result = A.send({ action: "week_paste", day: d, blocks: clipboard });
    if (result) say(result.message);
  }
  function removePicked(d, j) {
    var list = dayData(d).blocks.filter(function (b) { return picked[d + ":" + b.j]; }).map(function (b) { return b.j; });
    if (!list.length && j !== undefined) list = [j];
    picked = {};
    var result = null;
    list.sort(function (a, b) { return b - a; }).forEach(function (index) { result = A.send({ action: "week_remove", day: d, j: index }); });
    if (result) say(result.message);
  }

  function render() {
    var week = A.view.week, box = $("week-days");
    $("week-off-button").hidden = !(week && week.routine);
    if (!week) return;
    if (!A.changed(box, JSON.stringify(week) + JSON.stringify(picked))) return;
    week.days.forEach(function (day) {
      var card = el("div", "week-day" + (day.today ? " today" : ""));
      card.tabIndex = 0;
      card.setAttribute("role", "group");
      card.setAttribute("aria-label", day.name + (day.today ? ", today" : "") + ", " + day.blocks.length + " blocks");
      card.dataset.d = String(day.d);
      card.setAttribute("data-key", "wd-" + day.d);
      card.appendChild(el("strong", null, day.name + (day.today ? " (today)" : "")));
      var ring = el("div", "week-ring");
      ring.innerHTML = day.ring;
      card.appendChild(ring);
      day.blocks.forEach(function (b) {
        var key = day.d + ":" + b.j;
        var button = A.button("week-block", (b.pinned ? "\uD83D\uDCCC " : "") + b.label, "wb-" + key, function () {
          if (picked[key]) delete picked[key]; else picked[key] = true;
          render();
        });
        button.setAttribute("aria-pressed", String(Boolean(picked[key])));
        button.dataset.j = String(b.j);
        button.title = b.lasting;
        card.appendChild(button);
      });
      var row = el("div", "week-tools");
      row.appendChild(A.button("", "Copy", "wc-" + day.d, function () { copy(day.d); }));
      row.appendChild(A.button("", "Paste", "wp-" + day.d, function () { paste(day.d); }));
      card.appendChild(row);
      box.appendChild(card);
    });
    A.restoreFocus(box);
  }
  A.renderers.push(render);

  panel.addEventListener("keydown", function (event) {
    var card = event.target.closest ? event.target.closest(".week-day") : null;
    if (!card || !A.view.week) return;
    var d = Number(card.dataset.d);
    var j = event.target.dataset.j === undefined ? undefined : Number(event.target.dataset.j);
    var mod = event.ctrlKey || event.metaKey;
    var key = event.key.toLowerCase();
    if (mod && key === "c") copy(d, j);
    else if (mod && key === "v") paste(d);
    else if (event.key === "Delete" || event.key === "Backspace") removePicked(d, j);
    else if (event.target === card && (event.key === "ArrowRight" || event.key === "ArrowLeft")) {
      var next = card.parentNode.children[(d + (event.key === "ArrowRight" ? 1 : 6)) % 7];
      if (next) next.focus();
    } else return;
    event.preventDefault();
    event.stopPropagation();
  });
  $("week-off-button").addEventListener("click", function () {
    A.askThen("undersleep-week-off", "Turn the weekly routine off? Today's ring stays and carries over; the other six rings are dropped.",
      "Turn it off", function () { picked = {}; var r = A.send({ action: "week_off" }); if (r) say(r.message); });
  });
})();
