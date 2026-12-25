/* Saboteur Puzzle, part 2: the case on the desk: chapter tabs, the sheet, the crew, the statements, the scratch grid, naming and the result. Glue only. */
(function () {
  "use strict";

  var A = window.SaboteurPuzzleApp;
  var $ = A.$, el = A.el, button = A.button, changed = A.changed, setText = A.setText;
  var openChapter = null, lastCaseId = null;
  var CELL = { "1": "✓", "-1": "✗", "0": "" };
  var CELL_WORD = { "1": "was there", "-1": "was not there", "0": "not marked" };

  function renderChapters() {
    var v = A.view, c = v.case;
    if (c.id !== lastCaseId) { openChapter = c.endless ? openChapter || 1 : c.chapter; }
    var tabs = $("chapter-tabs");
    if (changed(tabs, openChapter + "|" + v.chapters.map(function (ch) { return ch.done; }).join(","))) {
      v.chapters.forEach(function (ch) {
        var b = button("chapter-tab" + (ch.number === openChapter ? " current" : ""), "",
          { "aria-pressed": String(ch.number === openChapter), "data-key": "ch" + ch.number, "data-chapter": ch.number });
        b.appendChild(el("span", "tab-name", ch.name));
        b.appendChild(el("span", "count", ch.done + "/" + ch.total));
        tabs.appendChild(b);
      });
      A.restoreFocus(tabs);
    }
    var row = $("case-row"), chapter = v.chapters[openChapter - 1];
    if (changed(row, openChapter + "|" + chapter.cases.map(function (k) { return k.seal + (k.current ? "*" : ""); }).join(","))) {
      chapter.cases.forEach(function (k) {
        var b = button("case-btn" + (k.closed ? " closed" : "") + (k.current ? " current" : ""), "",
          { "data-key": k.id, "data-case": k.id, "aria-label": "Case " + k.number + ": " + k.title + (k.closed ? ", closed, " + k.seal + " seal" : ", open") });
        if (k.current) b.setAttribute("aria-current", "true");
        b.appendChild(el("span", "case-num", String(k.number)));
        b.appendChild(el("span", "case-state", k.closed ? "✓ " + k.seal : "open"));
        row.appendChild(b);
      });
      A.restoreFocus(row);
    }
    setText($("chapter-intro"), v.chapters[openChapter - 1].number === c.chapter || c.endless ? c.chapter_intro : "");
  }

  function renderHead() {
    var c = A.view.case;
    setText($("case-kicker"), c.endless ? "Endless · code " + c.code : "Chapter " + c.chapter + " · " + c.chapter_name + " · case " + c.number + " of 8");
    setText($("case-title"), c.title);
    setText($("case-opening"), c.opening);
    var fail = $("failure-list");
    if (changed(fail, c.failures.map(function (f) { return f.text; }).join())) {
      c.failures.forEach(function (f) { var li = el("li", null, "✖ " + f.text); fail.appendChild(li); });
    }
    var rules = $("rule-list");
    if (changed(rules, c.rules.join())) c.rules.forEach(function (r) { rules.appendChild(el("li", null, r)); });
    var deck = $("deck-holder");
    if (deck.dataset.sig !== c.deck) { deck.dataset.sig = c.deck; deck.innerHTML = c.deck; }     // drawn by render.py from our own names only
    var log = $("door-log");
    $("door-log-box").hidden = !c.log.length;
    if (changed(log, c.log.join())) c.log.forEach(function (t) { log.appendChild(el("li", null, t)); });
  }

  function markButton(label, pressed, attrs, locked) {
    var b = button("mark-btn", label, attrs);
    b.setAttribute("aria-pressed", String(pressed));
    if (locked) b.setAttribute("aria-disabled", "true");
    return b;
  }

  function renderSheet() {
    var c = A.view.case, holder = $("sheet");
    var sig = c.id + JSON.stringify([c.crew.map(function (p) { return [p.mark, p.bad]; }),
      c.statements.map(function (s) { return [s.mark, s.bad, s.wrong, s.clash]; }), c.solved, c.wrong.length]);
    if (!changed(holder, sig)) return;
    var locked = c.solved > 0;
    c.crew.forEach(function (person) {
      var card = el("article", "crew-card" + (person.bad ? " bad" : ""));
      var head = el("div", "crew-head");
      var bust = el("span", "bust-holder");
      bust.innerHTML = person.bust;                  // drawn by render.py, never from typed text
      head.appendChild(bust);
      var who = el("h3", "crew-name", person.name);
      who.appendChild(el("span", "crew-job", " " + person.job + ", " + person.height + " cm"));
      head.appendChild(who);
      card.appendChild(head);
      var marks = el("div", "mark-row");
      marks.setAttribute("role", "group");
      marks.setAttribute("aria-label", "Your mark for " + person.name);
      [["H", "Honest"], ["L", "Could lie"], ["S", "Saboteur"]].forEach(function (m) {
        marks.appendChild(markButton(m[1], person.mark === m[0], { "data-key": "c" + person.p + m[0], "data-crew": person.p, "data-mark": m[0] }, locked));
      });
      card.appendChild(marks);
      if (person.bad) card.appendChild(el("p", "flag", "⚠ This mark is part of a contradiction."));
      var list = el("ul", "said");
      c.statements.forEach(function (s) {
        if (s.p !== person.p) return;
        var li = el("li", "statement" + (s.bad ? " bad" : "") + (s.wrong ? " wrong" : ""));
        li.setAttribute("data-statement", s.i);
        var words = el("p", "words");
        words.appendChild(el("span", "num", (s.i + 1) + ". "));
        words.appendChild(document.createTextNode("“" + s.text + "”"));
        li.appendChild(words);
        var row = el("div", "mark-row");
        row.setAttribute("role", "group");
        row.setAttribute("aria-label", "Your mark for statement " + (s.i + 1));
        [["T", "True"], ["F", "False"], ["", "Unsure"]].forEach(function (m) {
          row.appendChild(markButton(m[1], s.mark === m[0], { "data-key": "s" + s.i + m[0], "data-say": s.i, "data-mark": m[0] }, locked));
        });
        li.appendChild(row);
        if (s.bad) li.appendChild(el("p", "flag", "⚠ This mark is part of a contradiction."));
        if (s.wrong) li.appendChild(el("p", "flag", "✖ This is one of the statements that does not fit your last name."));
        if (s.clash.length) li.appendChild(el("p", "note", "Cannot be true together with statement " + s.clash.join(" or ") + "."));
        list.appendChild(li);
      });
      card.appendChild(list);
      holder.appendChild(card);
    });
    A.restoreFocus(holder);
  }

  function renderGrid() {
    var c = A.view.case, holder = $("grid-holder");
    if (!changed(holder, c.id + JSON.stringify([c.cells, c.bad_cells, c.solved]))) return;
    for (var s = 0; s < c.shifts; s++) {
      var wrap = el("div", "grid-scroll");
      var table = el("table", "scratch");
      var cap = el("caption", null, c.shifts === 1 ? "Where was everyone?" : "Where was everyone, " + c.shift_names[s] + " shift?");
      table.appendChild(cap);
      var head = el("tr");
      head.appendChild(el("td"));
      c.rooms.forEach(function (room) { var th = el("th", null, room); th.setAttribute("scope", "col"); head.appendChild(th); });
      table.appendChild(head);
      c.crew.forEach(function (person) {
        var tr = el("tr");
        var th = el("th", null, person.name);
        th.setAttribute("scope", "row");
        tr.appendChild(th);
        c.rooms.forEach(function (room, r) {
          var key = person.p + "." + s + "." + r;
          var value = String(c.cells[key] || 0);
          var td = el("td");
          var b = button("cell v" + (value === "-1" ? "no" : value === "1" ? "yes" : "none") + (c.bad_cells.indexOf(key) !== -1 ? " bad" : ""), CELL[value],
            { "data-key": "g" + key, "data-cell": key, "aria-label": person.name + ", " + room + (c.shifts > 1 ? ", " + c.shift_names[s] : "") + ": " +
              CELL_WORD[value] + (c.bad_cells.indexOf(key) !== -1 ? ", part of a contradiction" : "") });
          if (c.solved) b.setAttribute("aria-disabled", "true");
          td.appendChild(b);
          tr.appendChild(td);
        });
        table.appendChild(tr);
      });
      wrap.appendChild(table);
      holder.appendChild(wrap);
    }
    A.restoreFocus(holder);
  }

  function renderNaming() {
    var c = A.view.case, holder = $("name-selects");
    if (changed(holder, c.id)) {
      c.failures.forEach(function (f, k) {
        var label = el("label", "name-pick", "Who " + f.verb + "? ");
        var select = el("select", "name-select");
        select.id = "name-select-" + k;
        var blank = el("option", null, "Choose a name");
        blank.value = "";
        select.appendChild(blank);
        c.crew.forEach(function (p) { var o = el("option", null, p.name); o.value = String(p.p); select.appendChild(o); });
        label.appendChild(select);
        holder.appendChild(label);
      });
    }
    $("name-button").textContent = c.failures.length > 1 ? "Name them" : "Name the saboteur";
    $("naming").hidden = c.solved > 0;
    var status = $("name-status");
    setText(status, c.wrong || "");
    status.classList.toggle("problem", Boolean(c.wrong));
    setText($("tries-line"), c.tries ? "Names given so far: " + c.tries + "." : "");
    setText($("best-line"), c.best ? "Your best seal here: " + c.best + "." : "");
    var card = $("result-card");
    card.hidden = !c.result;
    if (c.result) {
      setText($("result-title"), "✓ Case closed · " + c.seal + " seal");
      setText($("result-names"), c.result.names.join(" "));
      var why = $("result-reasons");
      if (changed(why, c.result.reasons.join())) c.result.reasons.forEach(function (r) { why.appendChild(el("p", "reason", r)); });
      setText($("result-line"), "Pallas log: " + c.result.line);
    }
  }

  function renderCheck() {
    var c = A.view.case;
    var box = $("check-line");
    setText(box, c.check.message);
    box.classList.toggle("problem", c.check.bad.length > 0 || c.check.message.indexOf("cannot") !== -1);
    var toggle = $("check-checkbox");
    if (toggle.checked !== A.view.check_on) toggle.checked = A.view.check_on;
  }

  function render() {
    var c = A.view.case;
    var newCase = c.id !== lastCaseId;
    renderChapters();
    renderHead();
    renderSheet();
    renderGrid();
    renderNaming();
    renderCheck();
    if (newCase && lastCaseId !== null) $("grid-details").open = false;
    lastCaseId = c.id;
    $("intro-card").hidden = !A.view.intro;
  }
  A.renderers.push(render);

  function onClick(event) {
    var t = event.target.closest("button");
    if (!t || t.getAttribute("aria-disabled") === "true") return;
    var d = t.dataset;
    if (d.chapter) { openChapter = Number(d.chapter); A.render(); }
    else if (d.case) A.send({ action: "case", id: d.case });
    else if (d.say !== undefined) A.send({ action: "mark_statement", i: Number(d.say), value: d.mark });
    else if (d.crew !== undefined) {
      var person = A.view.case.crew[Number(d.crew)];
      A.send({ action: "mark_crew", p: person.p, value: person.mark === d.mark ? "" : d.mark });
    } else if (d.cell) {
      var parts = d.cell.split(".").map(Number), now = A.view.case.cells[d.cell] || 0;
      A.send({ action: "mark_cell", p: parts[0], s: parts[1], r: parts[2], value: now === 0 ? 1 : now === 1 ? -1 : 0 });
    }
  }

  A.wireDesk = function () {
    ["chapter-tabs", "case-row", "sheet", "grid-holder"].forEach(function (id) { $(id).addEventListener("click", onClick); });
    $("name-button").addEventListener("click", function () {
      var who = [];
      A.view.case.failures.forEach(function (_f, k) { var value = $("name-select-" + k).value; who.push(value === "" ? -1 : Number(value)); });
      var result = A.send({ action: "name", who: who });
      if (result && result.case.solved) { A.sound("success"); $("result-card").focus(); }
      else if (result && !result.ok) setText($("name-status"), result.case.wrong || result.message);
    });
    $("reopen-button").addEventListener("click", function () { A.send({ action: "reopen" }); $("case-panel").focus(); });
    $("clear-marks-button").addEventListener("click", function () {
      A.askThen("saboteur-puzzle-clear", "Empty the notebook for this case?", "Empty it", function () { A.send({ action: "clear_marks" }); });
    });
    $("check-checkbox").addEventListener("change", function () { A.send({ action: "check", on: $("check-checkbox").checked }); });
    $("prev-button").addEventListener("click", function () { A.send({ action: "step", by: -1 }); });
    $("forward-button").addEventListener("click", function () { A.send({ action: "step", by: 1 }); });
    $("next-button").addEventListener("click", function () { A.send({ action: "next" }); });
    $("intro-close").addEventListener("click", function () { A.send({ action: "dismiss_intro" }); $("case-panel").focus(); });
    document.addEventListener("keydown", function (event) {
      if (event.ctrlKey || event.metaKey || event.altKey || !A.engine) return;
      if (/^(INPUT|SELECT|TEXTAREA)$/.test(event.target.tagName) || document.querySelector("dialog[open], .tutorial-card, .noyvj-opening")) return;
      if (event.key === "[") A.send({ action: "step", by: -1 });
      else if (event.key === "]") A.send({ action: "step", by: 1 });
      else if (event.key === "h") { A.send({ action: "hint" }); $("hint-box").focus(); }
      else if (event.key === "n") { var s = document.getElementById("name-select-0"); if (s && !$("naming").hidden) { event.preventDefault(); s.focus(); } }
    });
  };
})();
