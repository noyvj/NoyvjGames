/* Three Sides of the Story, part 2: the thread itself: the messages, the answers, the ending card, the town drawing, the gauge, the thread tabs and
   the week map. Glue only. */
(function () {
  "use strict";

  var A = window.ThreeSidesApp;
  var $ = A.$, el = A.el, button = A.button, changed = A.changed, setText = A.setText, send = A.send;
  var shown = {};              // thread -> how many scenes were on screen, so only new ones animate

  function bubble(speaker, text, thread) {
    var mine = speaker === thread.name.split(" ")[0];
    var cls = "msg" + (speaker === "News" ? " news" : mine ? " mine" : "");
    var box = el("div", cls);
    box.appendChild(el("span", "speaker", speaker));
    box.appendChild(el("span", "words", text));
    return box;
  }

  function cardNote(card) {
    var box = el("aside", "card-note");
    var full = A.view.cards.list.filter(function (c) { return c.id === card.id; })[0];
    if (!card.read || !full) {
      var b = button("Did you know? (" + card.topic + ")", "card-open", { card: card.id });
      box.appendChild(b);
      return box;
    }
    box.appendChild(el("p", "card-text", full.text));
    var src = el("p", "note");
    src.appendChild(document.createTextNode("Where this comes from: "));
    var a = el("a", null, full.source.title + ", " + full.source.publisher);
    a.href = full.source.url; a.target = "_blank"; a.rel = "noopener noreferrer";
    src.appendChild(a);
    box.appendChild(src);
    return box;
  }

  function renderLog() {
    var t = A.view.thread, list = $("log");
    var sig = [t.id, t.log.map(function (e) { return e.scene + e.said + (e.card ? +e.card.read : "") + e.lines.length + (e.lines[0] || [""])[1] + e.changes; }).join()].join("|");
    if (!changed(list, sig)) return;
    var before = shown[t.id] === undefined ? t.log.length : shown[t.id];
    var lastDay = 0;
    t.log.forEach(function (entry, n) {
      var li = el("li", "entry");
      li.setAttribute("data-scene", entry.scene);
      if (entry.day !== lastDay) li.appendChild(el("p", "day-mark", "Day " + entry.day));
      lastDay = entry.day;
      entry.lines.forEach(function (line, i) {
        var m = bubble(line[0], line[1], t);
        if (n >= before) { m.classList.add("arriving"); m.style.animationDelay = (i * 0.18) + "s"; }
        li.appendChild(m);
      });
      if (entry.card) li.appendChild(cardNote(entry.card));
      if (entry.said !== null) {
        var you = el("div", "answer");
        you.appendChild(el("span", "speaker", "You chose"));
        you.appendChild(el("span", "words", entry.said));
        if (entry.changes) you.appendChild(el("span", "changes", entry.changes));
        var back = button("Change this answer", "rewind", { to: entry.index });
        you.appendChild(back);
        li.appendChild(you);
      }
      list.appendChild(li);
    });
    shown[t.id] = t.log.length;
    window.requestAnimationFrame(showNewest);     // one frame later, so the tabs and stats drawn after this have taken their space
  }

  // Keep the newest scene in view inside the message box only (the page itself does not move).
  function showNewest() {
    var box = $("log-scroll"), last = $("log").lastElementChild;
    if (last) box.scrollTop = A.view.thread.ending ? box.scrollHeight : Math.max(0, last.offsetTop - 8);
  }

  function renderChoices() {
    var t = A.view.thread, box = $("choices");
    var sig = t.id + t.scene + t.choices.map(function (c) { return c.i + "" + +c.open + c.effect + c.harms; }).join() + (A.view.hint.mark);
    if (!changed(box, sig)) return;
    t.choices.forEach(function (c, n) {
      var b = button("", "choice" + (A.view.hint.mark === c.i ? " suggested" : ""), { choice: c.i });
      b.setAttribute("data-testid", "three-sides-choice-" + (n + 1));
      b.appendChild(el("span", "key", String(n + 1)));
      b.appendChild(el("span", "say", c.say));
      if (!c.open) { b.setAttribute("aria-disabled", "true"); b.appendChild(el("span", "why", "Closed: " + c.why)); }
      if (c.effect) b.appendChild(el("span", "why", c.effect));
      if (c.harms) b.appendChild(el("span", "why harms", c.harms));
      box.appendChild(b);
    });
  }

  function renderThread() {
    var v = A.view, t = v.thread;
    setText($("thread-title"), t.name);
    setText($("thread-role"), t.role + " · " + (t.ending ? "the week is over" : "day " + t.day));
    var mark = $("thread-mark");
    if (mark.dataset.sig !== t.id) { mark.dataset.sig = t.id; mark.innerHTML = t.mark; }   // drawn by render.py
    renderLog();
    renderChoices();
    $("ending-card").hidden = !t.ending;
    if (t.ending && changed($("ending-text"), t.ending.id)) {
      t.ending.text.forEach(function (p) { $("ending-text").appendChild(el("p", null, p)); });
    }
    setText($("ending-title"), t.ending ? "Ending: " + t.ending.title : "");
    $("back-button").setAttribute("aria-disabled", String(!t.answered));
    $("again-button").setAttribute("aria-disabled", String(!t.answered));
  }

  function renderGauge() {
    var v = A.view, g = v.gauge;
    var art = $("gauge-art");
    if (art.dataset.sig !== g.svg) { art.dataset.sig = g.svg; art.innerHTML = g.svg; }
    setText($("gauge-level"), "Reservoir: " + g.word + (g.value === null ? "" : " (" + g.value + " percent)"));
    setText($("gauge-stats"), v.stats ? "This thread: trust " + v.stats.trust + ", fairness " + v.stats.fairness + "." : "Hard: the numbers stay hidden.");
    setText($("gauge-last"), v.last ? "Last week finished (" + v.last.name + ")" + (g.value === null ? "." : " with the reservoir at " + v.last.value + " percent.") : "No week finished yet.");
    var town = $("town");
    if (town.dataset.sig !== v.town) { town.dataset.sig = v.town; town.innerHTML = v.town; }
  }

  function renderMap() {
    var v = A.view, totals = v.totals;
    $("percent-fill").style.width = totals.percent + "%";
    setText($("percent-text"), totals.percent + "% of the week collected");
    var tabs = $("thread-tabs");
    if (changed(tabs, v.tabs.map(function (t) { return t.id + +t.current + t.day + +t.over + t.endings; }).join())) {
      v.tabs.forEach(function (t) {
        var b = button("", "thread-tab" + (t.current ? " on" : ""), { thread: t.id });
        b.setAttribute("aria-pressed", String(t.current));
        b.setAttribute("data-testid", "three-sides-tab-" + t.id);
        var mark = el("span", "tab-mark");
        mark.innerHTML = t.mark;
        b.appendChild(mark);
        b.appendChild(el("strong", null, t.name));
        b.appendChild(el("span", "tab-note", (t.over ? "Week over" : "Day " + t.day) + " · " + t.endings + "/" + t.of + " endings"));
        tabs.appendChild(b);
      });
    }
    var map = $("week-map");
    var sig = v.map.lanes.map(function (l) { return l.days.map(function (d) { return "" + +d.seen + +d.here; }).join(""); }).join() + v.map.council.seen + v.map.council.here;
    if (!changed(map, sig)) return;
    v.map.lanes.forEach(function (lane) {
      map.appendChild(el("span", "lane-name", lane.name));
      lane.days.forEach(function (d) {
        var b = button((d.seen ? "✓" : "?"), "day-tile" + (d.seen ? " seen" : "") + (d.here ? " here" : ""), { day: d.day, lane: lane.id });
        b.setAttribute("aria-label", lane.name + ", day " + d.day + (d.seen ? ", seen" : ", not seen yet") + (d.here ? ", you are here" : ""));
        b.appendChild(el("span", "day-number", String(d.day)));
        map.appendChild(b);
      });
    });
    var c = v.map.council;
    var tile = button("Council, day 7: " + c.seen + " of " + c.of + " scenes seen", "council-tile" + (c.here ? " here" : ""), { thread: "council" });
    map.appendChild(tile);
  }

  A.toThread = function () {
    var panel = $("thread-panel");
    panel.focus({ preventScroll: true });
    panel.scrollIntoView({ block: "start" });
  };

  A.pick = function (i) {
    var reply = send({ action: "pick", i: i });
    if (!reply || !reply.ok) { A.showToast(reply ? reply.message : ""); return; }
    A.sound(reply.thread.ending ? "success" : "tap");
    var next = $("choices").querySelector("button") || $("next-thread-button");
    next.focus({ preventScroll: true });
  };

  A.wireThread = function () {
    // The box can change height after a reply is drawn (a chip appears above it, the window is resized): follow the newest scene again.
    var height = 0;
    if (window.ResizeObserver) new window.ResizeObserver(function () {
      var now = $("log-scroll").clientHeight;
      if (A.view && now !== height) { height = now; showNewest(); }
    }).observe($("log-scroll"));
    $("choices").addEventListener("click", function (e) {
      var b = e.target.closest("[data-choice]");
      if (b && b.getAttribute("aria-disabled") !== "true") A.pick(Number(b.getAttribute("data-choice")));
    });
    $("log").addEventListener("click", function (e) {
      var card = e.target.closest("[data-card]");
      if (card) { send({ action: "card", id: card.getAttribute("data-card") }); return; }
      var back = e.target.closest("[data-to]");
      if (back) { send({ action: "rewind", to: Number(back.getAttribute("data-to")) }); A.toThread(); }
    });
    $("back-button").addEventListener("click", function () { if (A.view.thread.answered) send({ action: "rewind", to: A.view.thread.answered - 1 }); });
    $("again-button").addEventListener("click", function () { if (A.view.thread.answered) send({ action: "rewind", to: 0 }); });
    $("next-thread-button").addEventListener("click", function () { A.stepThread(1); });
    $("thread-tabs").addEventListener("click", function (e) {
      var b = e.target.closest("[data-thread]");
      if (b) send({ action: "thread", id: b.getAttribute("data-thread") });
    });
    $("week-map").addEventListener("click", function (e) {
      var b = e.target.closest("button");
      if (!b) return;
      if (b.hasAttribute("data-lane")) send({ action: "day", thread: b.getAttribute("data-lane"), day: Number(b.getAttribute("data-day")) });
      else send({ action: "thread", id: "council" });
      var reply = A.view;
      if (!reply.ok) A.showToast(reply.message);
      A.toThread();
    });
    document.addEventListener("keydown", function (e) {
      if (!A.view || e.ctrlKey || e.metaKey || e.altKey) return;
      var tag = (e.target && e.target.tagName) || "";
      if (/INPUT|SELECT|TEXTAREA/.test(tag) || document.querySelector("[role='dialog']:not([hidden]), dialog[open]")) return;
      if (/^[1-4]$/.test(e.key)) {
        var c = A.view.thread.choices[Number(e.key) - 1];
        if (c && c.open) { e.preventDefault(); A.pick(c.i); }
      } else if (e.key === "b" || e.key === "B" || (e.key === "Backspace" && tag !== "A")) {
        e.preventDefault();
        $("back-button").click();
      } else if (e.key === "[" || e.key === "]") {
        e.preventDefault();
        A.stepThread(e.key === "]" ? 1 : -1);
      } else if (e.key === "h" || e.key === "H") {
        e.preventDefault();
        $("hint-button").click();
      }
    });
  };

  A.stepThread = function (by) {
    var ids = A.view.tabs.map(function (t) { return t.id; });
    send({ action: "thread", id: ids[(ids.indexOf(A.view.thread.id) + by + ids.length) % ids.length] });
  };

  A.renderers.push(renderThread, renderGauge, renderMap);
})();
