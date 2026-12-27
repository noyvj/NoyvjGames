/* Chronicle, extra part 10: two passages of Whose account? side by side, scrolling together, with a highlighter for the
 * phrases that show a point of view. Select words and press Highlight (or H), or type the phrase. On a phone held
 * sideways it opens by itself. */
(function () {
  "use strict";

  var A = window.ChronicleApp;
  var $ = A.$, el = A.el, clear = A.clear, act = A.act, announce = A.announce, kit = A.kit,
      currentMode = A.currentMode;
  var picks = [0, 1], choice = null;          // null: closed on a computer, open on a phone held sideways

  function board() { return A.view && A.view.account && !A.view.account.locked ? A.view.account : null; }
  function sideways() { return kit.isPhone() && window.matchMedia("(orientation: landscape)").matches; }
  function available() { return (kit.isPC() || sideways()) && !!board(); }
  function isOpen() { return choice === null ? sideways() : choice; }
  function passageKey(p) { return board().account + "/" + p.id; }

  // the passage as text nodes and <mark>s; offsets always count characters of the passage itself
  function textWithMarks(passage) {
    var box = el("p", "compare-text");
    var key = passageKey(passage);
    var at = 0;
    ((A.view.marks || {})[key] || []).forEach(function (r, i) {
      box.appendChild(document.createTextNode(passage.text.slice(at, r[0])));
      var m = el("mark", "hl", passage.text.slice(r[0], r[1]));
      m.setAttribute("tabindex", "0");
      m.setAttribute("title", "Highlighted. Press Delete, or click, to remove it.");
      var remove = function () { if (String(window.getSelection())) return; var res = act({ action: "mark_remove", passage: key, n: i }); if (res && res.ok) announce("Highlight removed."); };
      m.addEventListener("click", remove);
      m.addEventListener("keydown", function (ev) { if (ev.key === "Delete" || ev.key === "Backspace" || ev.key === "Enter") { ev.preventDefault(); ev.stopPropagation(); remove(); } });
      box.appendChild(m);
      at = r[1];
    });
    box.appendChild(document.createTextNode(passage.text.slice(at)));
    return box;
  }

  function markRange(passage, start, end) {
    var res = act({ action: "mark_add", passage: passageKey(passage), start: start, end: end });
    if (res && res.ok) announce("Highlighted: " + passage.text.slice(start, end));
    else if (res) say(res.error);
  }

  function say(text) { $("compare-message").textContent = text; announce(text); }

  function highlightSelection() {
    var sel = window.getSelection();
    if (!sel || !sel.rangeCount || sel.isCollapsed) { say("Select some words in a passage first, or type them in the box."); return; }
    var range = sel.getRangeAt(0);
    var done = false;
    Array.prototype.forEach.call(document.querySelectorAll("#compare-view .compare-text"), function (p, i) {
      if (done || !p.contains(range.startContainer) || !p.contains(range.endContainer)) return;
      var before = document.createRange();
      before.selectNodeContents(p);
      before.setEnd(range.startContainer, range.startOffset);
      var start = before.toString().length;
      var end = start + range.toString().length;
      done = true;
      sel.removeAllRanges();
      markRange(board().passages[picks[i]], start, end);
    });
    if (!done) say("Keep the selection inside one passage.");
  }

  function column(side) {
    var passages = board().passages;
    var col = el("div", "compare-col");
    var label = el("label", null, side ? "Right passage " : "Left passage ");
    var select = el("select");
    select.setAttribute("data-fk", "compare-select-" + side);
    passages.forEach(function (p, i) {
      var o = el("option", null, "Passage " + p.letter + (p.nation ? " (" + p.nation + ")" : "") + (p.focus ? " \u25c6 asked about" : ""));
      o.value = String(i);
      select.appendChild(o);
    });
    select.value = String(picks[side]);
    select.addEventListener("change", function () { picks[side] = parseInt(select.value, 10); draw(); });
    label.appendChild(select);
    col.appendChild(label);
    var scroller = el("div", "compare-scroll");
    scroller.setAttribute("tabindex", "0");
    scroller.setAttribute("aria-label", "Passage " + passages[picks[side]].letter);
    scroller.appendChild(textWithMarks(passages[picks[side]]));
    col.appendChild(scroller);
    var form = el("div", "settings-row");
    var input = el("input");
    input.type = "text";
    input.setAttribute("aria-label", "Phrase to highlight in this passage");
    input.placeholder = "Phrase to highlight";
    var go = el("button", "small-btn", "Highlight phrase");
    go.type = "button";
    function byPhrase() {
      var p = passages[picks[side]];
      var at = input.value ? p.text.toLowerCase().indexOf(input.value.toLowerCase()) : -1;
      if (at < 0) { say("Those words are not in this passage."); return; }
      markRange(p, at, at + input.value.length);
    }
    go.addEventListener("click", byPhrase);
    input.addEventListener("keydown", function (ev) { if (ev.key === "Enter") { ev.preventDefault(); byPhrase(); } });
    form.appendChild(input);
    form.appendChild(go);
    col.appendChild(form);
    return col;
  }

  // the two columns move together, by the same share of their length
  function sync(view) {
    var boxes = view.querySelectorAll(".compare-scroll");
    var busy = false;
    Array.prototype.forEach.call(boxes, function (box, i) {
      box.addEventListener("scroll", function () {
        if (busy) { busy = false; return; }
        var other = boxes[1 - i];
        var room = box.scrollHeight - box.clientHeight, otherRoom = other.scrollHeight - other.clientHeight;
        var to = room > 0 ? box.scrollTop / room * otherRoom : 0;
        if (Math.abs(other.scrollTop - to) > 1) { busy = true; other.scrollTop = to; }
      });
    });
  }

  function draw() {
    var button = $("compare-button"), view = $("compare-view");
    var can = currentMode() === "account" && available() && board().passages.length > 1;
    button.hidden = !can;
    var open = isOpen();
    button.textContent = open ? "Close side by side" : "Compare side by side";
    button.setAttribute("aria-expanded", String(can && open));
    var keep = Array.prototype.map.call(view.querySelectorAll(".compare-scroll"), function (b) { return b.scrollTop; });
    clear(view);
    view.hidden = !(can && open);
    $("compare-message").hidden = view.hidden;
    if (view.hidden) return;
    var n = board().passages.length;
    picks = [picks[0] % n, picks[1] % n];
    var cols = el("div", "compare-cols");
    cols.appendChild(column(0));
    cols.appendChild(column(1));
    view.appendChild(cols);
    var row = el("div", "settings-row");
    var hl = el("button", "small-btn", "Highlight selected words");
    hl.type = "button";
    hl.addEventListener("mousedown", function (ev) { ev.preventDefault(); });   // keep the selection
    hl.addEventListener("click", highlightSelection);
    row.appendChild(hl);
    row.appendChild(el("span", "note", "Mark phrases that show what the writer wanted you to think. Scrolling one side moves the other."));
    view.appendChild(row);
    Array.prototype.forEach.call(view.querySelectorAll(".compare-scroll"), function (b, i) { b.scrollTop = keep[i] || 0; });
    sync(view);
  }

  $("compare-button").addEventListener("click", function () { choice = !isOpen(); draw(); });
  document.addEventListener("keydown", function (ev) {
    if (!isOpen() || ev.ctrlKey || ev.metaKey || ev.altKey || (ev.key !== "h" && ev.key !== "H")) return;
    if (!ev.target.closest || !ev.target.closest("#compare-view") || ev.target.tagName === "INPUT") return;
    ev.preventDefault();
    highlightSelection();
  });
  A.hooks.push(draw);
})();
