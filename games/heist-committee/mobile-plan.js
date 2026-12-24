// R4-HCMO-1: planning on a portrait phone. The timeline shows one crew member's row; swipe up or down (or use the
// two buttons) to change crew member, scroll sideways for the beats, and tap a cell for a bottom sheet of actions.
// Picking from the tray first and then tapping cells still works, and nothing here applies to the Desktop page.
(function () {
  "use strict";
  var HC = window.HC;
  var timeline = document.getElementById("timeline");
  if (!HC || !timeline) return;
  var el = HC.el;
  var phone = window.matchMedia("(max-width: 640px)");
  var wrap = timeline.parentNode;
  var lane = 0, sheet = null, sheetAt = null;

  function active() { return phone.matches && window.NOYVJ_LAYOUT !== "pc"; }
  HC.phoneRows = active;

  function inPlan() { return HC.view && HC.view.phase === "plan"; }

  var back = el("button", { type: "button", "data-testid": "heist-crew-prev", "aria-label": "Previous crew member", text: "▲", onclick: function () { show(lane - 1); } });
  var next = el("button", { type: "button", "data-testid": "heist-crew-next", "aria-label": "Next crew member", text: "▼", onclick: function () { show(lane + 1); } });
  var name = el("span", { "class": "crew-switch-name", "aria-live": "polite" });
  var switcher = el("div", { "class": "crew-switch" }, [back, name, next]);
  wrap.parentNode.insertBefore(switcher, wrap);

  function show(to) {
    if (!inPlan()) return;
    var count = HC.view.crew.length;
    lane = Math.max(0, Math.min(count - 1, to));
    timeline.setAttribute("data-mobile-lane", lane);
    var who = HC.view.crew[lane];
    HC.setText(name, who.short + ", " + who.role_label + " (" + (lane + 1) + " of " + count + ")");
    back.disabled = lane === 0;
    next.disabled = lane === count - 1;
    // the grid's one Tab stop has to be in the row on show
    if (active() && !timeline.querySelector('.cell[data-lane="' + lane + '"][tabindex="0"]')) {
      var first = timeline.querySelector('.cell[data-lane="' + lane + '"]');
      if (first) first.setAttribute("tabindex", "0");
    }
  }

  function refresh() {
    wrap.classList.toggle("crew-swipe", active());
    if (!active()) closeSheet();
    if (inPlan()) show(lane);
  }
  new MutationObserver(function () { if (inPlan()) show(lane); }).observe(timeline, { childList: true });
  HC.onRender.push(refresh);
  if (phone.addEventListener) phone.addEventListener("change", refresh);

  // --- swipe up and down between crew ------------------------------------------------------------
  var from = null;
  wrap.addEventListener("touchstart", function (e) {
    from = active() && e.touches.length === 1 ? { x: e.touches[0].clientX, y: e.touches[0].clientY } : null;
  }, { passive: true });
  wrap.addEventListener("touchend", function (e) {
    if (!from) return;
    var dx = e.changedTouches[0].clientX - from.x, dy = e.changedTouches[0].clientY - from.y;
    from = null;
    if (Math.abs(dy) < 40 || Math.abs(dy) < Math.abs(dx) * 1.5) return;
    if (e.cancelable) e.preventDefault();   // a swipe is not also a tap on the cell it started on
    show(lane + (dy < 0 ? 1 : -1));
  });
  // arrow keys: change the row on show first, so the cell plan.js is about to focus is visible
  document.addEventListener("keydown", function (e) {
    if (!active() || !inPlan() || !e.target.closest || !e.target.closest("#timeline")) return;
    if (e.key === "ArrowUp") show(lane - 1);
    else if (e.key === "ArrowDown") show(lane + 1);
  }, true);

  // --- the bottom sheet --------------------------------------------------------------------------
  function closeSheet() {
    if (!sheet) return;
    sheet.remove();
    sheet = null;
    var cell = sheetAt && timeline.querySelector('.cell[data-lane="' + sheetAt.lane + '"][data-beat="' + sheetAt.beat + '"]');
    if (cell) cell.focus({ preventScroll: true });
  }

  function act(request, beat) {
    var at = sheetAt.lane;
    HC.send(request);
    sheetAt = { lane: at, beat: beat === undefined ? sheetAt.beat : beat };
    closeSheet();
    var c = HC.view.plan.lanes[at][sheetAt.beat];
    HC.announce(HC.view.note || (HC.view.crew[at].short + ", beat " + (sheetAt.beat + 1) + ": " + (c.name || "empty")));
  }

  function openSheet(row, beat) {
    closeSheet();
    var view = HC.view, c = view.plan.lanes[row][beat];
    if (c.role === "cont") { beat = c.of; c = view.plan.lanes[row][beat]; }
    sheetAt = { lane: row, beat: beat };
    var who = view.crew[row];
    var body = [el("h3", { id: "cell-sheet-title", text: who.short + ", beat " + (beat + 1) + ": " + view.beats[beat].name })];
    var filled = c.role === "start";
    if (filled) {
      body.push(el("p", { text: c.icon + " " + c.name + (c.arg_label ? " for " + c.arg_label : "") + (c.span > 1 ? ", " + c.span + " beats" : "") }));
      if (c.odds) {
        body.push(el("p", { text: HC.showOdds() ? "Odds: " + c.odds.label + ". " + c.odds.parts.map(function (p) {
          return p[0] + " " + (p[1] > 0 ? "+" : "") + p[1];
        }).join(", ") + "." : "Odds are hidden on Hard." }));
      }
      var moves = el("div", { "class": "cell-sheet-actions" }, [
        el("button", { type: "button", "data-testid": "heist-sheet-earlier", text: "◀ Move earlier", disabled: beat === 0 ? true : null,
          onclick: function () { act({ action: "move_cell", lane: row, beat: beat, to_lane: row, to_beat: beat - 1 }, beat - 1); } }),
        el("button", { type: "button", "data-testid": "heist-sheet-later", text: "Move later ▶", disabled: beat >= view.beats.length - 1 ? true : null,
          onclick: function () { act({ action: "move_cell", lane: row, beat: beat, to_lane: row, to_beat: beat + 1 }, beat + 1); } }),
        el("button", { type: "button", "data-testid": "heist-sheet-remove", text: "Remove this action",
          onclick: function () { act({ action: "clear", lane: row, beat: beat }); } })]);
      body.push(moves);
    }
    body.push(el("p", { text: filled ? "Or swap it for:" : "Put here:" }));
    var actions = el("div", { "class": "cell-sheet-actions" });
    function choice(id, cell, title, sub) {
      actions.appendChild(el("button", { type: "button", "data-testid": "heist-sheet-" + id,
        onclick: function () { act({ action: "place", lane: row, beat: beat, cell: cell }); } },
      [el("span", { text: title }), el("small", { text: sub })]));
    }
    view.tray.forEach(function (t) {
      if (t.kind === "standby") {
        view.plan.cover.forEach(function (k) {
          choice("standby-" + k.id, "standby:" + k.id, t.icon + " Stand by: " + k.label, k.scouted ? "scouted" : "hold one trouble");
        });
      } else {
        choice(t.id, t.id, t.icon + " " + t.name, t.kind === "improvise" ? "wing it" :
          t.skill + (t.difficulty ? " vs " + t.difficulty : "") + ", " + t.duration + (t.duration > 1 ? " beats" : " beat"));
      }
    });
    body.push(actions);
    var close = el("button", { type: "button", "data-testid": "heist-sheet-close", text: "Close", onclick: closeSheet });
    body.push(close);
    var panel = el("div", { "class": "cell-sheet-panel", role: "dialog", "aria-modal": "true", "aria-labelledby": "cell-sheet-title" }, body);
    sheet = el("div", { "class": "cell-sheet", id: "cell-sheet" }, [panel]);
    sheet.addEventListener("click", function (e) { if (e.target === sheet) closeSheet(); });
    document.body.appendChild(sheet);
    close.focus({ preventScroll: true });
  }

  // While the sheet is open it owns the keyboard: Escape closes it, Tab stays inside, shortcuts wait.
  document.addEventListener("keydown", function (e) {
    if (!sheet) return;
    if (e.key === "Escape") { e.preventDefault(); e.stopImmediatePropagation(); closeSheet(); return; }
    if (e.key === "Tab") {
      var all = Array.prototype.filter.call(sheet.querySelectorAll("button"), function (b) { return !b.disabled; });
      var i = all.indexOf(document.activeElement) + (e.shiftKey ? -1 : 1);
      e.preventDefault();
      all[(i + all.length) % all.length].focus();
    }
    e.stopImmediatePropagation();
  }, true);

  // a tap on a cell with nothing picked up opens the sheet (this runs before the cell's own click handler)
  document.addEventListener("click", function (e) {
    var cell = e.target.closest && e.target.closest("#timeline .cell[data-lane]");
    if (!cell || !active() || !inPlan() || HC.planState().armed) return;
    e.stopPropagation();
    e.preventDefault();
    openSheet(+cell.dataset.lane, +cell.dataset.beat);
  }, true);

  refresh();
})();
