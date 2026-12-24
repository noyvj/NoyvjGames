/* Orbit Maths, part 2: the sheet (picture, numbers, question), the number pad and dial, the calculator, the checklist and the Pad View. Glue only. */
(function () {
  "use strict";

  var A = window.OrbitMathsApp;
  var $ = A.$, el = A.el, setText = A.setText, changed = A.changed;
  var PAD_KEYS = ["7", "8", "9", "4", "5", "6", "1", "2", "3", "-", "0", "."];
  var CALC_KEYS = ["7", "8", "9", "\u00f7", "4", "5", "6", "\u00d7", "1", "2", "3", "-", "0", ".", "(", ")", "+"];
  var KEY_NAMES = { "-": "minus", ".": "point", "(": "open bracket", ")": "close bracket", "+": "plus", "\u00d7": "times", "\u00f7": "divided by" };
  var shownSheet = null;

  function setFeedback(text, kind) {
    var box = $("feedback");
    box.textContent = text || "";
    box.className = "feedback" + (kind ? " " + kind : "");
  }
  A.setFeedback = setFeedback;

  function renderSheet() {
    var s = A.view.sheet;
    if (shownSheet !== s.id) {
      shownSheet = s.id;
      $("answer-input").value = "";
      setFeedback("", "");
      $("calc-input").value = "";
      $("calc-output").textContent = "";
    }
    setText($("sheet-label"), s.label);
    setText($("sheet-title"), s.title);
    setText($("sheet-story"), s.story);
    var scene = $("sheet-scene");
    if (scene.dataset.sig !== s.id) { scene.dataset.sig = s.id; scene.innerHTML = s.scene; }
    var list = $("sheet-givens");
    if (changed(list, s.id)) {
      s.givens.forEach(function (g) {
        var li = el("li");
        li.appendChild(el("span", "given-label", g.label));
        li.appendChild(el("strong", "given-value", g.text));
        list.appendChild(li);
      });
    }
    var rem = $("sheet-reminders");
    rem.hidden = !s.reminders.length;
    setText(rem, s.reminders.length ? "Reminder: " + s.reminders.join("; ") + "." : "");
    setText($("sheet-ask"), s.ask);
    var src = $("sheet-sources");
    src.hidden = !s.sources.length;
    if (changed(src, s.id)) {
      if (s.sources.length) src.appendChild(document.createTextNode("Figures from "));
      s.sources.forEach(function (source, i) {
        if (i) src.appendChild(document.createTextNode(" and "));
        var a = el("a", null, source.title + " (" + source.publisher + ")");
        a.href = source.url; a.target = "_blank"; a.rel = "noopener noreferrer";
        src.appendChild(a);
        src.appendChild(document.createTextNode(", read " + source.date_read));
      });
    }
    setText($("unit-word"), s.unit_word);
    var number = s.kind === "number";
    $("answer-form").hidden = s.ticked || !number;
    $("pad-box").hidden = s.ticked || !number;
    $("pick-box").hidden = s.ticked || number;
    var picks = $("pick-box");
    if (changed(picks, s.id)) {
      s.options.forEach(function (label, i) {
        var btn = el("button", "pick", label);
        btn.type = "button";
        btn.setAttribute("data-option", String(i));
        picks.appendChild(btn);
      });
    }
    $("peek-button").hidden = s.ticked || !s.tries || Boolean(s.first_line);
    var first = $("first-line");
    first.hidden = !s.first_line;
    setText(first, s.first_line ? "First line of the method: " + s.first_line : "");
    var method = $("method-box");
    method.hidden = !s.ticked;
    var lines = $("method-list");
    if (changed(lines, s.id + (s.ticked ? "t" : ""))) {
      s.method.forEach(function (t) { lines.appendChild(el("li", null, t)); });
    }
    setText($("ticked-note"), s.ticked ? "\u2713 Ticked: " + s.answer_text : "");
    $("ticked-note").hidden = !s.ticked;
    var next = s.practice ? (s.ticked ? "Next practice sheet" : "Another practice sheet") : (s.ticked ? "Next item" : "Skip to the next item");
    setText($("next-button"), next);
  }

  function renderCalc() {
    var c = A.view.calc;
    if (!c) return;
    setText($("calc-output"), c.result ? "= " + c.result + (c.note ? " (" + c.note + ")" : "") : c.note);
    $("calc-use").hidden = !c.result || A.view.sheet.ticked || A.view.sheet.kind !== "number";
    $("calc-use").setAttribute("data-value", c.result);
  }

  function renderList() {
    var holder = $("stage-list");
    var sig = A.view.stages.map(function (s) { return s.sheets.map(function (x) { return (x.ticked ? "1" : "0") + (x.current ? "c" : ""); }).join(""); }).join("|");
    if (!changed(holder, sig)) return;
    A.view.stages.forEach(function (stage) {
      var box = el("section", "stage-block");
      box.appendChild(el("h3", null, "Stage " + stage.number + " " + stage.name + " (" + stage.done + "/" + stage.total + ")"));
      box.appendChild(el("p", "note story-text", stage.blurb));
      var row = el("div", "sheet-row");
      stage.sheets.forEach(function (sheet) {
        var btn = el("button", "sheet-btn" + (sheet.ticked ? " ticked" : "") + (sheet.current ? " current" : ""), sheet.ticked ? "\u2713" + sheet.number : String(sheet.number));
        btn.type = "button";
        btn.setAttribute("data-sheet", sheet.id);
        btn.setAttribute("aria-label", "Stage " + stage.number + " item " + sheet.number + ", " + sheet.title + (sheet.ticked ? ", ticked" : ", not ticked yet"));
        if (sheet.current) btn.setAttribute("aria-current", "true");
        row.appendChild(btn);
      });
      box.appendChild(row);
      holder.appendChild(box);
    });
  }

  function renderPad() {
    var t = A.view.totals;
    var pad = $("pad-view");
    if (pad.dataset.sig !== A.view.pad) { pad.dataset.sig = A.view.pad; pad.innerHTML = A.view.pad; }
    setText($("pad-summary"), t.ticked + " of " + t.total + " items ticked (" + t.percent + "%).");
    $("pad-bar").style.width = t.percent + "%";
    A.bumpStat("stat-ticked", t.ticked);
    A.bumpStat("stat-stages", t.stages_lit);
    var launch = A.view.launch;
    $("launch-button").hidden = !launch.available;
    setText($("launch-button"), launch.launched ? "Watch the launch again" : "Launch");
    $("launch-note").hidden = !launch.available || launch.launched;
  }

  function sendAnswer(request) {
    var before = A.view.sheet.id;
    var result = A.send(request);
    if (!result) return;
    var ticked = result.sheet.ticked && result.sheet.id === before && result.ok;
    setFeedback(result.message, ticked ? "right" : "not-yet");
    A.sound(ticked ? "success" : "soft_error");
    if (ticked) $("next-button").focus();
  }

  function typeInto(input, key) {
    if (key === "back") input.value = input.value.slice(0, -1);
    else if (key === "clear") input.value = "";
    else input.value += key;
  }

  function dial(step) {
    var input = $("answer-input");
    var places = A.view.sheet.places;
    var now = Number(input.value.replace(/[, ]/g, ""));
    if (!isFinite(now)) now = 0;
    var factor = Math.pow(10, places);
    input.value = String(Math.round((now + Number(step)) * factor) / factor);
    A.announce(input.value);
  }

  function keyButtons(holder, keys, extra) {
    keys.concat(extra).forEach(function (k) {
      var label = k === "back" ? "\u232b" : (k === "clear" ? "C" : k);
      var btn = el("button", "key", label);
      btn.type = "button";
      btn.setAttribute("data-key", k);
      if (KEY_NAMES[k]) btn.setAttribute("aria-label", KEY_NAMES[k]);
      if (k === "back") btn.setAttribute("aria-label", "delete last digit");
      if (k === "clear") btn.setAttribute("aria-label", "clear");
      holder.appendChild(btn);
    });
  }

  A.wireSheet = function () {
    keyButtons($("pad-keys"), PAD_KEYS, ["back", "clear"]);
    keyButtons($("calc-keys"), CALC_KEYS, ["back", "clear"]);
    $("pad-keys").addEventListener("click", function (e) {
      var btn = e.target.closest("[data-key]");
      if (btn) typeInto($("answer-input"), btn.getAttribute("data-key"));
    });
    $("dial-row").addEventListener("click", function (e) {
      var btn = e.target.closest("[data-step]");
      if (btn) dial(btn.getAttribute("data-step"));
    });
    $("answer-form").addEventListener("submit", function (e) {
      e.preventDefault();
      sendAnswer({ action: "answer", text: $("answer-input").value });
    });
    $("pick-box").addEventListener("click", function (e) {
      var btn = e.target.closest("[data-option]");
      if (btn) sendAnswer({ action: "answer", option: Number(btn.getAttribute("data-option")) });
    });
    $("peek-button").addEventListener("click", function () { A.send({ action: "peek" }); });
    $("next-button").addEventListener("click", function () {
      var s = A.view.sheet;
      var result = A.send(s.practice ? { action: "practice_next", stage: s.stage } : { action: "next" });
      if (result && !result.ok) setFeedback(result.message, "");
      else $("sheet-panel").focus();
    });
    $("calc-keys").addEventListener("click", function (e) {
      var btn = e.target.closest("[data-key]");
      if (btn) typeInto($("calc-input"), btn.getAttribute("data-key"));
    });
    $("calc-form").addEventListener("submit", function (e) {
      e.preventDefault();
      A.send({ action: "calc", text: $("calc-input").value });
    });
    $("calc-use").addEventListener("click", function () {
      $("answer-input").value = $("calc-use").getAttribute("data-value");
      $("answer-input").focus();
    });
    $("launch-button").addEventListener("click", function () {
      $("pad-view").dataset.sig = "";      // redraw, so the flight plays again
      var result = A.send({ action: "launch" });
      if (result && result.ok) { setFeedback(result.message, "right"); A.sound("level_complete"); }
    });
    $("practice-list").addEventListener("click", function (e) {
      var btn = e.target.closest("[data-practice]");
      if (!btn) return;
      A.send({ action: "practice", stage: Number(btn.getAttribute("data-practice")) });
      $("sheet-panel").focus();
    });
    $("seed-form").addEventListener("submit", function (e) {
      e.preventDefault();
      var result = A.send({ action: "practice_seed", text: $("seed-input").value });
      if (result) setFeedback(result.message, "");
      if (result && result.ok) $("seed-input").value = "";
    });
    $("seed-new").addEventListener("click", function () {
      var result = A.send({ action: "practice_new" });
      if (result) setFeedback(result.message, "");
    });
    $("real-list").addEventListener("click", function (e) {
      var btn = e.target.closest("[data-sheet]");
      if (!btn) return;
      A.send({ action: "sheet", id: btn.getAttribute("data-sheet") });
      $("sheet-panel").focus();
    });
    $("stage-list").addEventListener("click", function (e) {
      var btn = e.target.closest("[data-sheet]");
      if (!btn) return;
      A.send({ action: "sheet", id: btn.getAttribute("data-sheet") });
      $("sheet-panel").focus();
    });
  };
  function renderPractice() {
    var p = A.view.practice;
    var list = $("practice-list");
    setText($("practice-seed"), "Seed: " + p.seed);
    setText($("practice-summary"), p.solved + " practice " + (p.solved === 1 ? "sheet" : "sheets") + " solved.");
    A.bumpStat("stat-practice", p.solved);
    if (window.NoyvjSeed) window.NoyvjSeed.set(p.seed);
    if (!changed(list, p.stages.map(function (s) { return s.sheet + (s.done ? "d" : "") + (s.current ? "c" : ""); }).join(","))) return;
    p.stages.forEach(function (stage) {
      var btn = el("button", "practice-btn" + (stage.current ? " current" : ""), stage.name + " (sheet " + stage.sheet + (stage.done ? " \u2713" : "") + ")");
      btn.type = "button";
      btn.setAttribute("data-practice", String(stage.number));
      if (stage.current) btn.setAttribute("aria-current", "true");
      list.appendChild(btn);
    });
  }
  function renderReal() {
    var holder = $("real-list");
    if (!changed(holder, A.view.real.map(function (x) { return (x.ticked ? "1" : "0") + (x.current ? "c" : ""); }).join(""))) return;
    A.view.real.forEach(function (sheet) {
      var btn = el("button", "sheet-btn" + (sheet.ticked ? " ticked" : "") + (sheet.current ? " current" : ""), sheet.ticked ? "\u2713" + sheet.number : "R" + sheet.number);
      btn.type = "button";
      btn.setAttribute("data-sheet", sheet.id);
      btn.setAttribute("aria-label", "Real figures sheet " + sheet.number + ", " + sheet.title + (sheet.ticked ? ", ticked" : ", not ticked yet"));
      if (sheet.current) btn.setAttribute("aria-current", "true");
      holder.appendChild(btn);
    });
  }
  A.renderers.push(renderReal, renderSheet, renderCalc, renderList, renderPad, renderPractice);
})();
