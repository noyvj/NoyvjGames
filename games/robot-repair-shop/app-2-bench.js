/* Robot Repair Shop, part 2: the bench. The robot figure, the Wanted card, the patch bay (click, drag, keyboard or the lists), the probe buttons,
   the parts, the Test Rig and the probe log. Glue only. */
(function () {
  "use strict";

  var A = window.RobotRepairApp;
  var $ = A.$, el = A.el, send = A.send, setText = A.setText;
  var picked = null;            // {bay, socket} of the cable in hand
  var twinFirst = null;         // the first command of a Twin Probe press
  var dragFrom = null;
  var MOODS = { waiting: "Waiting", pleased: "Pleased", puzzled: "Puzzled", dim: "Dim", content: "Content" };

  function renderHeader() {
    var r = A.view.robot;
    setText($("bench-shelf"), "Shelf " + r.shelf + ": " + r.shelf_name + ", robot " + r.number + " of " + r.of);
    setText($("bench-heading"), r.name);
    setText($("bench-story"), r.story);
    var note = r.number === 1 ? r.shelf_new : "";
    $("bench-new").hidden = !note;
    setText($("bench-new"), note);
  }

  function renderFigures() {
    var holder = $("figure-holder");
    var sig = A.view.robot.figures.map(function (f) { return f.svg; }).join("");
    if (holder.dataset.sig !== sig || A.lastAction === "press") {
      holder.innerHTML = "";
      A.view.robot.figures.forEach(function (f) {
        var box = el("figure", "figure");
        box.innerHTML = f.svg;
        box.appendChild(el("figcaption", "note", f.caption));
        holder.appendChild(box);
      });
      holder.dataset.sig = sig;
    }
    var r = A.view.robot;
    setText($("lamp-word"), "Lamp: " + MOODS[r.mood]);
    $("lamp-word").setAttribute("data-mood", r.mood);
  }

  function renderWanted() {
    var list = $("wanted-list");
    var sig = A.view.robot.id;
    if (list.dataset.sig === sig) return;
    list.dataset.sig = sig;
    list.textContent = "";
    A.view.robot.wanted.forEach(function (w) {
      var li = el("li");
      li.appendChild(el("strong", null, w.word + ": "));
      li.appendChild(document.createTextNode(w.text));
      list.appendChild(li);
    });
  }

  function portOptions(select, n) {
    for (var p = 0; p < n; p++) {
      var opt = el("option", null, "port " + (p + 1));
      opt.value = String(p);
      select.appendChild(opt);
    }
  }

  function buildBay(bay, k) {
    var r = A.view.robot;
    var section = el("div", "bay");
    section.appendChild(el("h4", null, bay.name));
    var holder = el("div", "bay-holder");
    holder.innerHTML = bay.svg;
    section.appendChild(holder);
    var lists = el("details", "bay-lists");
    lists.setAttribute("data-bay", String(k));
    lists.appendChild(el("summary", null, "Cables and parts as lists"));
    var ul = el("ul", "cable-list");
    bay.labels.forEach(function (label, socket) {
      var li = el("li");
      var lab = el("label");
      lab.appendChild(el("span", null, label + " goes to "));
      var select = el("select", "cable-select");
      select.setAttribute("data-bay", String(k));
      select.setAttribute("data-socket", String(socket));
      select.setAttribute("data-testid", "robot-repair-shop-cable-" + k + "-" + socket);
      portOptions(select, r.n);
      select.value = String(bay.cables[socket]);
      lab.appendChild(select);
      li.appendChild(lab);
      ul.appendChild(li);
    });
    lists.appendChild(ul);
    if (r.bin.length) {
      var parts = el("ul", "part-list");
      bay.parts.forEach(function (part, port) {
        var li = el("li");
        var lab = el("label");
        lab.appendChild(el("span", null, "Port " + (port + 1) + " holds "));
        var select = el("select", "part-select");
        select.setAttribute("data-bay", String(k));
        select.setAttribute("data-port", String(port));
        select.setAttribute("data-testid", "robot-repair-shop-part-" + k + "-" + port);
        var none = el("option", null, "nothing");
        none.value = "";
        select.appendChild(none);
        r.bin.forEach(function (b) {
          var opt = el("option", null, b.name);
          opt.value = b.part;
          select.appendChild(opt);
        });
        select.value = part;
        lab.appendChild(select);
        li.appendChild(lab);
        parts.appendChild(li);
      });
      lists.appendChild(parts);
    }
    section.appendChild(lists);
    return section;
  }

  function renderBays() {
    var holder = $("bays-holder");
    var sig = A.view.robot.id + A.view.robot.bays.map(function (b) { return b.svg; }).join("");
    if (holder.dataset.sig !== sig) {
      // keep the open lists and the focused control across the redraw
      var open = {};
      holder.querySelectorAll("details.bay-lists[open]").forEach(function (d) { open[d.getAttribute("data-bay")] = true; });
      var focus = focusKey(document.activeElement);
      holder.textContent = "";
      A.view.robot.bays.forEach(function (bay, k) { holder.appendChild(buildBay(bay, k)); });
      Object.keys(open).forEach(function (k) {
        var d = holder.querySelector('details.bay-lists[data-bay="' + k + '"]');
        if (d) d.open = true;
      });
      holder.dataset.sig = sig;
      if (focus) {
        var node = holder.querySelector(focus);
        if (node && node.focus) node.focus();
      }
    }
    markPicked();
  }

  function focusKey(node) {
    if (!node || !node.getAttribute || node.getAttribute("data-bay") === null) return "";
    var parts = ["socket", "port"].filter(function (n) { return node.getAttribute("data-" + n) !== null; });
    if (!parts.length) return "";
    var tag = node.tagName.toLowerCase() === "select" ? "select" : "g";
    return tag + '[data-bay="' + node.getAttribute("data-bay") + '"][data-' + parts[0] + '="' + node.getAttribute("data-" + parts[0]) + '"]';
  }

  function markPicked() {
    var holder = $("bays-holder");
    holder.querySelectorAll(".rr-jack").forEach(function (g) {
      var on = picked && Number(g.getAttribute("data-bay")) === picked.bay && Number(g.getAttribute("data-socket")) === picked.socket;
      g.classList.toggle("picked", Boolean(on));
      g.setAttribute("aria-pressed", String(Boolean(on)));
    });
    setText($("picked-status"), picked ? A.view.robot.bays[picked.bay].labels[picked.socket] + " cable in hand: choose a port (click it, or press its number)." : "");
  }

  function pickUp(bay, socket) {
    picked = picked && picked.bay === bay && picked.socket === socket ? null : { bay: bay, socket: socket };
    markPicked();
    if (picked) A.announce($("picked-status").textContent);
  }

  function plugInto(bay, port) {
    if (!picked || picked.bay !== bay) {
      A.showToast("Pick up a cable first (a button on the left of this patch bay), then choose its port.");
      return;
    }
    var socket = picked.socket;
    picked = null;
    send({ action: "plug", bay: bay, socket: socket, port: port });
    markPicked();
  }

  function num(node, name) { return Number(node.getAttribute("data-" + name)); }

  function onBayActivate(node) {
    if (node.classList.contains("rr-jack")) pickUp(num(node, "bay"), num(node, "socket"));
    else plugInto(num(node, "bay"), num(node, "port"));
  }

  function renderBin() {
    var bin = A.view.robot.bin;
    var text = bin.length
      ? "Parts bin: " + bin.map(function (b) { return b.count + " " + b.name + " (for a port that " + b.fixes + "; " + b.free + " spare)"; }).join(", ") + ". Fit a part in the lists under the patch bay."
      : "Parts bin: empty. This robot only needs its cables moved.";
    setText($("bin-text"), text);
  }

  function renderProbes() {
    var holder = $("probe-buttons");
    var r = A.view.robot;
    var sig = r.id;
    if (holder.dataset.sig !== sig) {
      holder.dataset.sig = sig;
      holder.textContent = "";
      r.words.forEach(function (word, i) {
        var btn = el("button", "probe-btn", "Press " + word);
        btn.type = "button";
        btn.setAttribute("data-cmd", String(i));
        btn.setAttribute("data-testid", "robot-repair-shop-press-" + i);
        holder.appendChild(btn);
      });
    }
    $("twin-row").hidden = !A.view.tools.twin;
    markTwin();
    var notes = $("notes-holder");
    notes.textContent = "";
    r.notes.forEach(function (n) {
      var box = el("div", "chalk");
      box.appendChild(el("h4", null, n.title));
      var ul = el("ul");
      n.lines.forEach(function (t) { ul.appendChild(el("li", null, t)); });
      box.appendChild(ul);
      notes.appendChild(box);
    });
    var lines = $("last-lines");
    lines.textContent = "";
    A.view.last.forEach(function (t) { lines.appendChild(el("li", null, t)); });
  }

  function renderButtons() {
    var r = A.view.robot;
    $("restart-button").disabled = !r.can_restart;
    $("next-button").disabled = !r.next;
    setText($("probe-count"), "Probes this go: " + r.probes + (r.par ? " (a few-probes tag needs " + r.par + " or fewer)" : ""));
  }

  function renderTest() {
    var list = $("test-list");
    var test = A.view.test;
    $("test-box").hidden = !test;
    list.textContent = "";
    if (!test) return;
    test.forEach(function (row) {
      var li = el("li", row.right ? "right" : "wrong");
      li.appendChild(el("strong", "verdict-word", row.right ? "Right" : "Wrong"));
      li.appendChild(document.createTextNode(" " + row.word + ": " + row.got + (row.right ? "." : " (wanted: " + row.wanted + ").")));
      list.appendChild(li);
    });
  }

  function renderVerdict() {
    var v = A.view.verdict;
    var card = $("verdict-card");
    var show = Boolean(v) && v.kind !== "wrong";
    card.hidden = !show;
    if (!show) return;
    setText($("verdict-title"), v.kind === "fixed" ? A.view.robot.name + " is fixed!" : "A clean tune-up");
    var bits = [v.tag ? "A few-probes tag." : "", v.first_run ? "First run of the Test Rig." : ""].filter(Boolean).join(" ");
    setText($("verdict-text"), bits);
    setText($("verdict-line"), v.caption);
  }

  function renderLog() {
    var log = A.view.robot.log;
    var list = $("log-list");
    list.textContent = "";
    log.slice(-20).forEach(function (t) { list.appendChild(el("li", null, t)); });
    setText($("log-summary"), "Probe log (" + log.length + ")");
  }

  A.clearPicked = function () { picked = null; if (A.view) markPicked(); };
  A.hasPicked = function () { return picked; };
  A.plugPicked = function (port) { if (picked) plugInto(picked.bay, port); };

  A.wireBench = function () {
    var holder = $("bays-holder");
    holder.addEventListener("click", function (e) {
      var node = e.target.closest ? e.target.closest(".rr-jack, .rr-port") : null;
      if (node) onBayActivate(node);
    });
    holder.addEventListener("keydown", function (e) {
      var node = e.target.closest ? e.target.closest(".rr-jack, .rr-port") : null;
      if (node && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); e.stopPropagation(); onBayActivate(node); }
    });
    holder.addEventListener("pointerdown", function (e) {
      var node = e.target.closest ? e.target.closest(".rr-jack") : null;
      dragFrom = node ? { bay: num(node, "bay"), socket: num(node, "socket") } : null;
    });
    document.addEventListener("pointerup", function (e) {
      var from = dragFrom;
      dragFrom = null;
      if (!from) return;
      var under = document.elementFromPoint(e.clientX, e.clientY);
      var port = under && under.closest ? under.closest(".rr-port") : null;
      if (port && num(port, "bay") === from.bay) {
        picked = from;
        plugInto(from.bay, num(port, "port"));
      }
    });
    holder.addEventListener("change", function (e) {
      var t = e.target;
      if (t.classList.contains("cable-select")) send({ action: "plug", bay: num(t, "bay"), socket: num(t, "socket"), port: Number(t.value) });
      else if (t.classList.contains("part-select")) send({ action: "part", bay: num(t, "bay"), port: num(t, "port"), part: t.value });
    });
    $("probe-buttons").addEventListener("click", function (e) {
      var btn = e.target.closest ? e.target.closest("[data-cmd]") : null;
      if (btn) A.press(num(btn, "cmd"));
    });
    $("test-button").addEventListener("click", function () { send({ action: "test" }); });
    $("next-button").addEventListener("click", function () { A.clearPicked(); send({ action: "next" }); });
    $("restart-button").addEventListener("click", function () {
      A.askThen("robot-repair-shop-restart", "Put this robot back as it arrived? The cables, parts, probe log and probe count start again. A fix you already made stays yours.",
        "Take it apart again", function () { A.clearPicked(); send({ action: "restart" }); });
    });
    $("twin-checkbox").addEventListener("change", function () { twinFirst = null; markTwin(); });
    document.addEventListener("keydown", onKey);
  };

  // With the Twin Probe switched on, the first press is held and the second sends both.
  A.press = function (cmd) {
    var twin = $("twin-checkbox");
    if (!A.view.tools.twin || !twin.checked) { twinFirst = null; send({ action: "press", cmd: cmd }); return; }
    if (twinFirst === null || twinFirst.robot !== A.view.robot.id) {
      twinFirst = { robot: A.view.robot.id, cmd: cmd };
      markTwin();
      A.announce(A.view.robot.words[cmd] + " is held. Press the second command.");
    } else if (twinFirst.cmd === cmd) {
      twinFirst = null;
      markTwin();
    } else {
      var first = twinFirst.cmd;
      twinFirst = null;
      send({ action: "press", cmd: first, also: cmd });
    }
  };

  function markTwin() {
    $("probe-buttons").querySelectorAll("[data-cmd]").forEach(function (btn) {
      var held = twinFirst !== null && twinFirst.robot === A.view.robot.id && Number(btn.getAttribute("data-cmd")) === twinFirst.cmd;
      if ($("twin-checkbox").checked && A.view.tools.twin) btn.setAttribute("aria-pressed", String(held));
      else btn.removeAttribute("aria-pressed");
    });
  }

  function typing(t) { return t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.tagName === "SELECT" || t.isContentEditable); }

  function onKey(e) {
    if (!A.view || e.ctrlKey || e.metaKey || e.altKey || typing(e.target)) return;
    if (document.querySelector("[role='dialog']:not([hidden]), #opening-screen:not([hidden])")) return;
    var key = e.key.toLowerCase();
    var n = A.view.robot.n;
    if (/^[1-6]$/.test(key) && Number(key) <= n) {
      e.preventDefault();
      if (picked) A.plugPicked(Number(key) - 1);
      else A.press(Number(key) - 1);
    } else if (key === "t") send({ action: "test" });
    else if (key === "n" && !$("next-button").disabled) $("next-button").click();
    else if (key === "r" && !$("restart-button").disabled) $("restart-button").click();
    else if (key === "h" && !$("hint-button").hidden) $("hint-button").click();
    else if (key === "escape" && picked) A.clearPicked();
  }

  A.renderers.push(renderHeader, renderFigures, renderWanted, renderBays, renderBin, renderProbes, renderButtons, renderTest, renderVerdict, renderLog);
})();
