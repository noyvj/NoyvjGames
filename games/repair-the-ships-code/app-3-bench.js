/* Repair the Ship's Code, part 3: the repair bench: the editor (typing or tapping words), Run and Reset, and the list of tests. Glue only. */
(function () {
  "use strict";

  var A = window.ShipCodeApp;
  var $ = A.$, el = A.el, setText = A.setText, changed = A.changed;
  var STATUS = { pass: "✓ Pass", fail: "✗ Fail", error: "✗ Error", none: "○ Not run", skipped: "○ Not run" };
  var openTests = {};        // test number -> true while its details are open (for the system on screen)
  var shownLevel = null;
  var picked = null;         // {kind: "token"|"line", key} whose choices are open in tap mode

  function mode() {
    var saved = A.lsGet(A.MODE_KEY);
    if (saved === "type" || saved === "tap") return saved;
    return window.matchMedia && window.matchMedia("(max-width: 640px)").matches ? "tap" : "type";
  }

  function showMode() {
    var tap = mode() === "tap";
    $("type-editor").hidden = tap;
    $("indent-row").hidden = tap;
    $("tap-editor").hidden = !tap;
    $("mode-type-button").setAttribute("aria-pressed", String(!tap));
    $("mode-tap-button").setAttribute("aria-pressed", String(tap));
  }

  function numbers() {
    var box = $("code");
    var count = box.value.split("\n").length;
    var lines = [];
    for (var i = 1; i <= count; i++) lines.push(i);
    setText($("gutter"), lines.join("\n"));
    box.rows = Math.max(7, count + 1);
  }

  function renderCode() {
    var level = A.view.level;
    var box = $("code");
    // While the player is typing, their text is the newer one: only replace it when the engine changed the code itself.
    if (box.value !== level.code && !(A.lastAction === "edit" && document.activeElement === box && box.dataset.level === level.id)) box.value = level.code;
    box.dataset.level = level.id;
    numbers();
    renderTap();
  }

  function renderTap() {
    var level = A.view.level;
    var holder = $("tap-lines");
    var sig = level.id + "|" + level.code + "|" + level.blocks.map(function (b) { return b.line; }).join();
    if (!changed(holder, sig)) return;
    closeChoices(false);
    level.lines.forEach(function (parts, index) {
      var li = el("li", "tap-line");
      li.appendChild(el("span", "tap-number", String(index + 1)));
      var block = level.blocks.filter(function (b) { return b.line === index + 1; })[0];
      var swap = null;
      if (!level.blocks.length) {
        swap = document.createTextNode("");                  // no line on this system can be rewritten: no room is kept for the button
      } else if (block) {
        swap = A.button("line-button", "⇄");
        swap.setAttribute("data-block", String(block.key));
        swap.setAttribute("aria-label", "Other ways to write line " + (index + 1) + (block.count > 1 ? " to " + (index + block.count) : ""));
      } else {
        swap = el("span", "line-gap");
      }
      li.appendChild(swap);
      var code = el("code", "tap-code");
      parts.forEach(function (part) {
        if (part.i === undefined) { code.appendChild(document.createTextNode(part.t)); return; }
        var btn = A.button("word", part.t);
        btn.setAttribute("data-token", String(part.i));
        btn.setAttribute("aria-label", "Change " + part.t + " on line " + (index + 1));
        code.appendChild(btn);
      });
      li.appendChild(code);
      holder.appendChild(li);
    });
  }

  function closeChoices(refocus) {
    var box = $("tap-options");
    var back = picked && refocus ? document.querySelector(picked.selector) : null;
    picked = null;
    box.hidden = true;
    box.textContent = "";
    Array.prototype.forEach.call(document.querySelectorAll(".word.picked, .line-button.picked"), function (n) { n.classList.remove("picked"); });
    if (back) back.focus();
  }

  function openChoices(title, options, selector, choose) {
    closeChoices(false);
    picked = { selector: selector };
    var box = $("tap-options");
    box.setAttribute("aria-label", title);
    box.appendChild(el("p", "note strong", title));
    options.forEach(function (option) {
      var btn = A.button("choice", option === "" ? "(remove it)" : option);
      btn.addEventListener("click", function () {
        picked = null;
        choose(option);
        var again = document.querySelector(selector) || $("run-button");
        again.focus();
      });
      box.appendChild(btn);
    });
    var cancel = A.button("cancel", "Cancel");
    cancel.addEventListener("click", function () { closeChoices(true); });
    box.appendChild(cancel);
    box.hidden = false;
    var target = document.querySelector(selector);
    if (target) target.classList.add("picked");
    box.querySelector("button").focus();
  }

  function onTap(e) {
    var word = e.target.closest("[data-token]");
    var line = e.target.closest("[data-block]");
    var level = A.view.level;
    if (word) {
      var index = Number(word.getAttribute("data-token"));
      var part = null;
      level.lines.forEach(function (parts) { parts.forEach(function (p) { if (p.i === index) part = p; }); });
      openChoices("Change " + part.t + " to:", part.options, '[data-token="' + index + '"]', function (option) {
        A.send({ action: "swap", token: index, option: option });
      });
    } else if (line) {
      var key = Number(line.getAttribute("data-block"));
      var block = level.blocks.filter(function (b) { return b.key === key; })[0];
      openChoices("Rewrite line " + block.line + " as:", block.options, '[data-block="' + key + '"]', function (option) {
        A.send({ action: "line", key: key, option: option });
      });
    }
  }

  function testBody(test) {
    var body = el("div", "test-detail");
    body.appendChild(el("p", null, "Call: " + test.call));
    body.appendChild(el("p", null, "Should give: " + test.expected));
    if (test.error) {
      body.appendChild(el("p", "test-error", "Line " + test.error.line + ": " + test.error.plain));
      var raw = el("details", "raw");
      raw.appendChild(el("summary", null, "Python's own words"));
      raw.appendChild(el("p", null, test.error.raw));
      body.appendChild(raw);
    } else if (test.got !== "") {
      body.appendChild(el("p", null, "Got: " + test.got));
    } else {
      body.appendChild(el("p", "note", test.status === "skipped" ? "Not run: an earlier test had to be stopped." : "Press Run tests to see what it gives."));
    }
    return body;
  }

  function testRow(test, extra) {
    var li = el(extra ? "div" : "li", "test test-" + test.status);
    var head = A.button("test-head");
    head.appendChild(el("span", "test-status", STATUS[test.status]));
    var words = test.call + " should give " + test.expected;
    if (test.status === "fail") words += ": got " + test.got;
    head.appendChild(el("span", "test-words", words));
    var key = extra ? "x" + test.i : String(test.i);
    head.setAttribute("aria-expanded", String(Boolean(openTests[key])));
    head.setAttribute("data-test", String(test.i));
    li.appendChild(head);
    var body = testBody(test);
    body.hidden = !openTests[key];
    li.appendChild(body);
    head.addEventListener("click", function () {
      openTests[key] = !openTests[key];
      body.hidden = !openTests[key];
      head.setAttribute("aria-expanded", String(Boolean(openTests[key])));
      if (openTests[key]) A.send({ action: "read", test: test.i });
    });
    return li;
  }

  function renderTests() {
    var level = A.view.level;
    var list = $("test-list");
    var sig = level.id + JSON.stringify(level.tests) + JSON.stringify(level.hidden);
    if (changed(list, sig)) {
      level.tests.forEach(function (test) { list.appendChild(testRow(test, false)); });
      var extra = $("hidden-fail");
      extra.textContent = "";
      if (level.hidden.first) {
        extra.appendChild(el("p", "note", "Every test above passes, but one extra check does not:"));
        extra.appendChild(testRow(level.hidden.first, true));
      }
    }
    var h = level.hidden;
    setText($("hidden-checks"), h.ran ? "Extra checks: " + h.passed + " of " + h.total + " pass." : h.total + " extra checks run with the tests above.");
  }

  function renderLevel() {
    var level = A.view.level;
    if (shownLevel !== level.id) { openTests = {}; shownLevel = level.id; closeChoices(false); }
    setText($("level-kicker"), level.chapter + " · system " + level.number + " of 6" + (level.fixed ? " · online" : " · broken"));
    setText($("level-title"), level.title);
    setText($("level-system"), level.system);
    $("level-online").hidden = !level.fixed;
    setText($("level-note"), level.note);
    setText($("level-bug"), level.bug ? "Bug kind: " + level.bug : "");
    $("helpers-box").hidden = !level.helpers;
    setText($("helpers-code"), level.helpers);
    var opened = A.lastAction === "open" || ((A.lastAction === "level" || A.lastAction === "next") && A.view.ok);
    var message = opened ? "" : A.view.message;          // opening a system needs no line: its words are already above
    if (A.lastAction !== "read" && A.lastAction !== "edit" && A.lastAction !== "difficulty") setText($("run-message"), message);
    $("stale-note").hidden = !level.stale;
    $("output-box").hidden = !level.output;
    setText($("output"), level.output);
    if (A.lastAction === "run") A.sound(level.fixed && !level.stale ? "success" : "click");
  }

  function indentLine(by) {
    var box = $("code");
    var start = box.value.lastIndexOf("\n", box.selectionStart - 1) + 1;
    var at = box.selectionStart;
    var text = box.value;
    if (by > 0) {
      box.value = text.slice(0, start) + "    " + text.slice(start);
      at += 4;
    } else {
      var spaces = Math.min(4, text.slice(start).length - text.slice(start).replace(/^ +/, "").length);
      box.value = text.slice(0, start) + text.slice(start + spaces);
      at = Math.max(start, at - spaces);
    }
    box.setSelectionRange(at, at);
    typed();
  }

  function typed() {
    numbers();
    A.send({ action: "edit", code: $("code").value });
  }

  function onKey(e) {
    var box = $("code");
    var command = e.ctrlKey || e.metaKey;
    if (command && e.key === "Enter") { e.preventDefault(); run(); return; }
    if (command && (e.key === "]" || e.key === "[")) { e.preventDefault(); indentLine(e.key === "]" ? 1 : -1); return; }
    if (e.key === "Enter" && !command && !e.shiftKey) {
      // Keep the indent of the line above, one step deeper after a colon.
      e.preventDefault();
      var upto = box.value.slice(0, box.selectionStart);
      var line = upto.slice(upto.lastIndexOf("\n") + 1);
      var indent = line.match(/^ */)[0] + (/:\s*$/.test(line) ? "    " : "");
      box.setRangeText("\n" + indent, box.selectionStart, box.selectionEnd, "end");
      typed();
    }
  }

  function run() {
    A.send(mode() === "type" ? { action: "run", code: $("code").value } : { action: "run" });
  }

  A.wireBench = function () {
    showMode();
    $("code").addEventListener("input", typed);
    $("code").addEventListener("keydown", onKey);
    $("code").addEventListener("scroll", function () { $("gutter").scrollTop = $("code").scrollTop; });
    $("indent-button").addEventListener("click", function () { indentLine(1); });
    $("outdent-button").addEventListener("click", function () { indentLine(-1); });
    ["type", "tap"].forEach(function (name) {
      $("mode-" + name + "-button").addEventListener("click", function () {
        A.lsSet(A.MODE_KEY, name);
        closeChoices(false);
        showMode();
        if (A.view) numbers();
      });
    });
    $("tap-lines").addEventListener("click", onTap);
    document.addEventListener("keydown", function (e) { if (e.key === "Escape" && picked) { e.stopPropagation(); closeChoices(true); } }, true);
    $("run-button").addEventListener("click", run);
    $("next-button").addEventListener("click", function () { A.send({ action: "next" }); });
    $("reset-button").addEventListener("click", function () {
      if (!A.view || !A.view.level.changed) { A.send({ action: "reset" }); return; }
      A.askThen("repair-the-ships-code-reset-code", "Put the broken code back? Your changes to this system will be gone.", "Reset the code",
        function () { A.send({ action: "reset" }); });
    });
  };
  A.renderers.push(renderLevel, renderCode, renderTests);
})();
