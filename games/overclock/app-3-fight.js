/* Overclock, part 3: the sector being flown (enemy, intents, hull and heat), the action bar, the last turn's lines and the result screen. Glue only. */
(function () {
  "use strict";

  var A = window.OverclockApp;
  var $ = A.$, el = A.el, setText = A.setText;
  var INTENT_MARKS = { attack: "⚔", flare: "☀", jam: "✕", heal: "✚", guard: "◈", charge: "…", idle: "–" };
  var WHEN = ["Now", "Next", "Then", "Later", "Last"];

  function meter(fill, value, max) { fill.style.width = Math.max(0, Math.min(100, value / max * 100)) + "%"; }

  function renderMission(run) {
    setText($("mission-heading"), run.sector.name + ": fight " + run.fight_no + " of " + run.fight_count);
    setText($("mission-intro"), run.sector.intro);
    setText($("enemy-name"), run.enemy.name);
    var tags = [];
    if (run.enemy.armour) tags.push("armour " + run.enemy.armour);
    if (run.enemy.shield) tags.push("shield " + run.enemy.shield);
    if (run.mark) tags.push("marked +" + run.mark);
    setText($("enemy-tags"), tags.join(" · "));
    setText($("enemy-text"), run.enemy.text);
    meter($("enemy-fill"), run.enemy.hp, run.enemy.hp_max);
    setText($("enemy-num"), run.enemy.hp + "/" + run.enemy.hp_max);
    var list = $("intents");
    var pressable = A.intentsPressable();
    A.rebuild(list, pressable + run.intents.map(function (i) { return i.text; }).join("|"), function () {
      run.intents.forEach(function (intent, k) {
        var li = el("li", "intent intent-" + intent.kind);
        var holder = li;
        if (pressable) {
          holder = A.button("intent-card");
          holder.setAttribute("data-key", "intent-" + k);
          holder.setAttribute("data-intent", String(k));
          holder.setAttribute("aria-label", WHEN[k] + ": " + intent.text + ". " + intent.long);
          li.appendChild(holder);
        } else li.title = intent.long;
        holder.appendChild(el("span", "intent-when", WHEN[k]));
        var mark = el("span", "intent-mark", INTENT_MARKS[intent.kind]);
        mark.setAttribute("aria-hidden", "true");
        holder.appendChild(mark);
        holder.appendChild(el("strong", "intent-text", intent.text));
        list.appendChild(li);
      });
    });
    meter($("hull-fill"), run.hull, run.hull_max);
    setText($("hull-num"), run.hull + "/" + run.hull_max);
    var cells = $("heat-cells");
    A.rebuild(cells, "h" + run.heat, function () {
      for (var k = 1; k <= run.heat_max; k++) cells.appendChild(el("span", "heat-cell" + (k <= run.heat ? " on" : "") + (k === run.cool_limit ? " cool-line" : "")));
    });
    cells.setAttribute("aria-label", "Heat " + run.heat + " of " + run.heat_max + ". Above " + run.heat_max + " the reactor melts down.");
    setText($("heat-num"), run.heat + "/" + run.heat_max);
    var bits = ["Turns " + run.turns + " (par " + run.sector.par + ")"];
    bits.push(run.meltdowns || run.peak_heat > run.cool_limit ? "Cool medal lost this run" : "Cool while heat stays " + run.cool_limit + " or less");
    if (run.shield) bits.push("Shield " + run.shield);
    if (run.decoy) bits.push("Decoy ready");
    setText($("status-line"), bits.join(" · "));
  }

  function renderActions(v) {
    var phase = v.phase, fight = phase === "fight";
    $("action-panel").hidden = phase === "map" || phase === "cleared";
    $("engage-button").hidden = phase !== "refit";
    ["overclock-button", "fire-button", "swap-button", "reset-turn-button"].forEach(function (id) { $(id).hidden = !fight; });
    var retry = $("retry-button");
    retry.hidden = !(fight || phase === "lost");
    $("leave-button").hidden = !v.run;
    // After a loss the one thing to press moves up beside the other main buttons.
    if (phase === "lost" && retry.parentNode !== $("main-row")) $("main-row").appendChild(retry);
    if (phase !== "lost" && retry.parentNode !== $("more-row")) $("more-row").insertBefore(retry, $("leave-button"));
    var main = $("action-main");                       // docked at the foot of a phone screen: hide it with the panel
    main.hidden = $("action-panel").hidden;
    setText($("retry-button"), phase === "lost" ? "Retry fight" : "Restart fight");
    var line = "";
    if (phase === "refit") line = "Refit: change the ring, then engage " + v.run.enemy.name + ".";
    if (phase === "lost") line = "Hull gave out. Retry from the refit: it costs nothing.";
    if (fight) {
      var can = v.run.can_overclock;
      if (!can) A.ui.overclock = false;
      var f = A.ui.overclock ? v.run.forecast.over : v.run.forecast.plain;
      line = "If you fire: " + f.text;
      var oc = $("overclock-button");
      oc.setAttribute("aria-pressed", String(A.ui.overclock));
      oc.setAttribute("aria-disabled", String(!can));
      var cost = can ? " (+" + v.run.overclock_heat + " heat)" : "";
      A.rebuild(oc, (A.ui.overclock ? "on" : "off") + cost, function () {
        oc.appendChild(el("span", null, "Overclock: " + (A.ui.overclock ? "on" : "off")));
        oc.appendChild(el("span", "button-extra", cost));        // left off on a phone: the forecast line says where heat ends
      });
      $("reset-turn-button").setAttribute("aria-disabled", String(!v.run.can_undo));
      var swap = $("swap-button");
      var sel = A.ui.selected, n = v.run.slots.length;
      setText(swap, sel === null ? "Swap ↻" : "Swap " + (sel + 1) + " ↔ " + ((sel + 1) % n + 1));
      swap.setAttribute("aria-disabled", String(sel === null || !v.run.swaps_left));
      $("forecast").classList.toggle("warn", f.melt || f.loses);
      $("forecast").classList.toggle("good", f.wins);
    } else {
      $("forecast").classList.remove("warn", "good");
    }
    setText($("forecast"), line);
  }

  function renderHint(v) {
    var box = $("hint-text");
    var lines = v.hint || [];
    box.hidden = !lines.length;
    A.rebuild(box, lines.join("|"), function () { lines.forEach(function (t) { box.appendChild(el("p", "hint-line", t)); }); });
    var button = $("hint-button");
    button.hidden = !(v.phase === "fight" || v.phase === "refit");
    setText(button, v.phase === "fight" && lines.length === 1 ? "Show a move" : "Suggestion?");
  }

  function renderLog(v) {
    var lines = v.run ? v.run.log : [];
    $("log-panel").hidden = !lines.length || v.phase === "cleared";
    var list = $("log-list");
    var pressable = window.NOYVJ_LAYOUT === "pc";          // Desktop: pressing a line points at what it is about
    A.rebuild(list, lines.join("|"), function () {
      lines.forEach(function (t, k) {
        var li = el("li", null, pressable ? undefined : t);
        if (pressable) {
          var b = A.button("log-line", t);
          b.setAttribute("data-key", "log-" + k);
          b.setAttribute("aria-pressed", "false");
          b.addEventListener("click", function () { A.lightLog(b, v.run.log_targets[k]); });
          li.appendChild(b);
        }
        list.appendChild(li);
      });
    });
  }

  // Ring a line's subject: the enemy, your hull, the heat, the shield line, the enemy's next moves or the module that did it.
  var LOG_PLACES = { enemy: [".enemy-card"], hull: [".meter-hull"], heat: [".meter-heat", "#heat-gauge"], status: ["#status-line"], intent: ["#intents"] };
  A.lightLog = function (button, target) {
    var was = button.getAttribute("aria-pressed") === "true";
    Array.prototype.forEach.call(document.querySelectorAll(".log-lit"), function (n) { n.classList.remove("log-lit"); });
    Array.prototype.forEach.call($("log-list").querySelectorAll("button"), function (n) { n.setAttribute("aria-pressed", "false"); });
    if (was || !target) return;
    button.setAttribute("aria-pressed", "true");
    var places = target.on === "ring" ? ['#ring [data-module="' + target.module + '"]', '#next-three [data-module="' + target.module + '"]'] : LOG_PLACES[target.on];
    places.forEach(function (selector) {
      Array.prototype.forEach.call(document.querySelectorAll(selector), function (n) { n.classList.add("log-lit"); });
    });
  };

  function renderResult(v) {
    var result = v.phase === "cleared" ? v.result : null;
    $("result-panel").hidden = !result;
    if (!result) return;
    setText($("result-log"), result.log);
    setText($("result-score"), "Score " + result.score + (result.new_best ? " (new best)" : "") + " on " + result.difficulty + ", " + result.turns + " turns");
    var lines = $("result-lines");
    A.rebuild(lines, JSON.stringify(result.lines), function () {
      result.lines.forEach(function (row) { lines.appendChild(el("li", null, row.label + ": " + row.points)); });
      if (result.difficulty !== "normal") lines.appendChild(el("li", null, result.difficulty === "hard" ? "Hard: × 1.25" : "Easy: × 0.8"));
    });
    var medals = $("result-medals");
    A.rebuild(medals, JSON.stringify(result.medals), function () {
      result.medals.forEach(function (m) {
        var how = m.id === "quick" ? "par " + result.par + " turns" : m.id === "cool" ? "heat 6 or less" : "win";
        medals.appendChild(el("li", m.earned ? "earned" : "", (m.earned ? "★ " : "☆ ") + m.name + " (" + how + ")" + (m.new ? " new, +1 core" : "")));
      });
    });
    $("next-sector-button").hidden = !v.map.next;
  }

  function render() {
    var v = A.view;
    $("game").setAttribute("data-phase", v.phase);
    var inRun = v.run && v.phase !== "cleared";
    $("mission-panel").hidden = !inRun;
    if (inRun) renderMission(v.run);
    renderActions(v);
    renderHint(v);
    renderLog(v);
    renderResult(v);
  }

  A.fire = function () {
    if (!A.view || A.view.phase !== "fight") return;
    if (A.holdFire && A.holdFire()) return;            // a phone waits for swaps to be locked in
    var overclock = A.ui.overclock && A.view.run.can_overclock;
    A.ui.overclock = false;
    A.ui.selected = null;
    var before = A.view.run;
    var next = A.send({ action: "fire", overclock: overclock });
    if (!next) return;
    var after = next.run;
    if (A.onFired) A.onFired(before, next);
    A.sound(next.phase === "cleared" ? "success" : overclock ? "confirm" : "tap");
    if (window.OverclockFx && after) window.OverclockFx.turned(before, after, next.phase);
    // The Fire button may have gone: keep a keyboard or screen reader player on the next thing to press.
    if (next.phase === "cleared") { $("result-heading").focus(); A.scrollTo("result-panel"); }
    else if (next.phase === "refit") $("engage-button").focus();
    else if (next.phase === "lost") $("retry-button").focus();
  };
  A.toggleOverclock = function () {
    if (!A.view || A.view.phase !== "fight" || !A.view.run.can_overclock) return;
    A.ui.overclock = !A.ui.overclock;
    A.render();
    A.announce((A.ui.overclock ? "Overclock on. " : "Overclock off. ") + $("forecast").textContent);
  };
  A.swapSelected = function () {
    var sel = A.ui.selected;
    if (sel === null || !A.view || A.view.phase !== "fight") return;
    A.swapPair(sel, (sel + 1) % A.view.run.slots.length);
  };

  A.askHint = function () { if (A.view && A.view.run && A.view.phase !== "cleared") A.send({ action: "hint" }); };

  A.wireFight = function () {
    $("hint-button").addEventListener("click", A.askHint);
    $("engage-button").addEventListener("click", function () {
      A.ui.selected = null;
      A.send({ action: "engage" });
      $("fire-button").focus({ preventScroll: true });
      A.scrollTo("mission-panel");
    });
    $("fire-button").addEventListener("click", A.fire);
    $("overclock-button").addEventListener("click", A.toggleOverclock);
    $("swap-button").addEventListener("click", A.swapSelected);
    $("reset-turn-button").addEventListener("click", function () { A.ui.selected = null; A.send({ action: "reset_turn" }); });
    $("retry-button").addEventListener("click", function () {
      var go = function () { A.ui.selected = null; A.ui.overclock = false; A.send({ action: "retry" }); };
      if (A.view.phase === "lost") go();
      else A.askThen("overclock-restart-fight", "Restart this fight from its refit? Your hull goes back to what it was.", "Restart", go);
    });
    $("leave-button").addEventListener("click", function () {
      A.askThen("overclock-leave", "Leave this sector? Medals and unlocks stay; this run's three fights start over.", "Leave", function () {
        A.send({ action: "leave" });
      });
    });
    $("chart-button").addEventListener("click", function () { A.send({ action: "chart" }); });
    $("next-sector-button").addEventListener("click", function () {
      var id = A.view.map.next;
      if (id) A.send({ action: "start", sector: id });
      else A.send({ action: "chart" });
    });
  };

  A.renderers.push(render);
})();
