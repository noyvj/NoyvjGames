/* Heist Committee, Desktop boot only (loaded by pc.html). The guided tutorial for the Desktop layout: the Classic
   walkthrough points at the cash strip and toolbar buttons, which the Desktop layout turns into readout chips, icons
   and the Menu. index.html uses these steps when they exist (window.HEIST_COMMITTEE_PC_TUTORIAL_STEPS) and its
   own otherwise. */
window.HEIST_COMMITTEE_PC_TUTORIAL_STEPS = [
  {
    title: "Welcome to the committee",
    text: "You never control the heist itself. You control the plan: who does what, and when. Then you watch it play out, and whatever goes wrong goes wrong for a reason you can read. This walkthrough covers the Desktop layout. Skip it any time, and reopen it later from the Menu (or press Escape).",
  },
  {
    selector: "#pc-readouts",
    title: "Cash, reputation and where you are",
    text: "Cash pays the crew and buys gear. Reputation opens new jobs, new crew and new gear, and only goes up when a job goes better than you managed before. The last chip says which stage you are on.",
  },
  {
    selector: "#board-cards",
    title: "Pick a job",
    text: "Each job is a target with a prize. A bad night still pays a little, nobody is ever eliminated, and more jobs open as your reputation grows.",
  },
  {
    selector: "#pc-stage",
    title: "Everything happens here",
    text: "Scouting, hiring, planning, playback and the payout all take turns in this window. Scout to learn what might go wrong, hire five of eight crew (each has a visible trait and a quirk you discover by watching them or paying for a background check), then fill the timeline: rows are crew, columns are beats. Pick an action and tap cells, or drag it, or use the arrow keys and Enter.",
  },
  {
    title: "The checklist and Standby",
    text: "While planning, the list beside the timeline says which goals your plan covers, which actions are missing something they need and which crew will clash. Warnings never block you. A crew member on Standby for one kind of trouble absorbs it; standing around costs a turn.",
  },
  {
    title: "Watch it play",
    text: "Next beat reveals the job one beat at a time, and every line says why it happened. The payout shows the chain of events and which link started it. Retry the same night with a better plan any time.",
  },
  {
    selector: "#pc-menu-button",
    title: "Icons and the Menu",
    text: "The three icons open the Minutes of the Committee, your Achievements and Settings. The Menu, or Escape when nothing else is open, holds the rest: this tutorial, How it works and What's New. Each opens as a window over the game, and Escape closes the top one.",
  },
  {
    title: "You are ready",
    text: "Have fun, and keep the plan flexible.",
  },
];

/* R4-HCPC-3: Drag-box selection and arrow-key shift for the timeline */
(function () {
  "use strict";
  var dragStart = null;
  var dragBox = null;
  var clipboard = null;

  function getTimeline() { return document.getElementById("timeline"); }

  function getCells() {
    var tl = getTimeline();
    return tl ? Array.from(tl.querySelectorAll(".cell")) : [];
  }

  function toggleSelection(cell) {
    cell.classList.toggle("selected");
  }

  document.addEventListener("mousedown", function (e) {
    var timeline = getTimeline();
    if (!timeline || e.button !== 0 || !timeline.contains(e.target)) return;
    var rect = timeline.getBoundingClientRect();
    dragStart = { x: e.clientX - rect.left, y: e.clientY - rect.top };
    if (!dragBox) {
      dragBox = document.createElement("div");
      dragBox.className = "plan-drag-box";
      dragBox.style.display = "none";
      timeline.appendChild(dragBox);
    }
    dragBox.style.display = "block";
    dragBox.style.left = dragStart.x + "px";
    dragBox.style.top = dragStart.y + "px";
    dragBox.style.width = "0";
    dragBox.style.height = "0";
    document.addEventListener("mousemove", onDrag);
    document.addEventListener("mouseup", endDrag);
  });

  function onDrag(e) {
    if (!dragStart || !dragBox) return;
    var timeline = getTimeline();
    if (!timeline) return;
    var rect = timeline.getBoundingClientRect();
    var x = Math.max(0, e.clientX - rect.left);
    var y = Math.max(0, e.clientY - rect.top);
    var left = Math.min(dragStart.x, x);
    var top = Math.min(dragStart.y, y);
    var width = Math.abs(x - dragStart.x);
    var height = Math.abs(y - dragStart.y);
    dragBox.style.left = left + "px";
    dragBox.style.top = top + "px";
    dragBox.style.width = width + "px";
    dragBox.style.height = height + "px";
  }

  function endDrag() {
    document.removeEventListener("mousemove", onDrag);
    document.removeEventListener("mouseup", endDrag);
    if (!dragStart || !dragBox) return;
    var timeline = getTimeline();
    if (!timeline) return;
    var rect = timeline.getBoundingClientRect();
    var bw = parseFloat(dragBox.style.width) || 0;
    var bh = parseFloat(dragBox.style.height) || 0;
    if (bw > 4 || bh > 4) {
      // The box is kept in timeline coordinates; cells are measured in viewport coordinates.
      var bl = rect.left + (parseFloat(dragBox.style.left) || 0);
      var bt = rect.top + (parseFloat(dragBox.style.top) || 0);
      var br = bl + bw;
      var bb = bt + bh;
      getCells().forEach(function (cell) {
        var cr = cell.getBoundingClientRect();
        if (cr.left < br && cr.right > bl && cr.top < bb && cr.bottom > bt) {
          toggleSelection(cell);
        }
      });
    }
    dragStart = null;
    dragBox.style.display = "none";
  }

  document.addEventListener("keydown", function (e) {
    if (document.activeElement.tagName === "INPUT" || document.activeElement.tagName === "TEXTAREA") return;
    var timeline = getTimeline();
    if (!timeline) return;
    var phase = timeline.closest(".phase");
    var isPlan = phase && phase.id === "phase-plan" && !phase.hidden;
    if (!isPlan) return;

    // Ctrl+C / Ctrl+V for copying plan rows
    if (e.ctrlKey && e.key === 'c') {
      e.preventDefault();
      clipboard = {};
      getCells().filter(function (c) { return c.classList.contains("selected"); }).forEach(function (c) {
        var lane = parseInt(c.dataset.lane, 10);
        var beat = c.dataset.beat;
        var cellData = HC.view.plan.lanes[lane][beat];
        var actionId = cellData && (cellData.id || cellData.name);
        if (actionId) clipboard[beat] = actionId;
      });
      var toast = document.getElementById("toast");
      if (toast && Object.keys(clipboard).length > 0) toast.textContent = "Copied " + Object.keys(clipboard).length + " actions to clipboard";
      return;
    }
    if (e.ctrlKey && e.key === 'v') {
      e.preventDefault();
      if (!clipboard || !Object.keys(clipboard).length) return;
      var targetRow = null;
      var activeCell = document.activeElement;
      if (activeCell && activeCell.classList.contains("cell")) {
        targetRow = parseInt(activeCell.dataset.lane, 10);
      } else {
        var firstSelected = getCells().find(function(c) { return c.classList.contains("selected"); });
        if (firstSelected) targetRow = parseInt(firstSelected.dataset.lane, 10);
      }
      if (targetRow !== null) {
        timeline.dispatchEvent(new CustomEvent("hc-paste", { detail: { lane: targetRow, beats: clipboard } }));
      }
      return;
    }

    var delta = 0;
    if (e.key === "ArrowLeft") delta = -1;
    else if (e.key === "ArrowRight") delta = 1;
    else {
      var controls = window.HeistCommitteePC && window.HeistCommitteePC.getControls ? window.HeistCommitteePC.getControls() : null;
      if (controls && controls.arm) {
        var isControlKey = controls.arm.indexOf(e.key) !== -1 ||
                           controls.standby.indexOf(e.key) !== -1 ||
                           controls.delete.indexOf(e.key) !== -1;
        if (!isControlKey) return;
      } else {
        return;
      }
    }

    var selected = getCells().filter(function (c) { return c.classList.contains("selected"); });
    if (!selected.length) return;
    e.preventDefault();

    var beats = parseInt(getComputedStyle(timeline).getPropertyValue('--beats'), 10) || 10;
    selected.forEach(function (c) {
      var b = parseInt(c.dataset.beat, 10);
      c.dataset.beat = Math.max(0, Math.min(beats - 1, b + delta));
    });

    if (window.HeistCommittee && window.HeistCommittee.onPlanShift) {
      window.HeistCommittee.onPlanShift(delta);
    }
  });

  /* R4-HCPC-6: Track and list changed cells */
  var _changedCells = new Set();
  var _changesPanel = null;
  var _changesList = null;

  function _initChangesTracker() {
    if (_changesPanel) return;
    var planSide = document.querySelector(".plan-side");
    if (!planSide) return;
    _changesPanel = document.createElement("section");
    _changesPanel.className = "panel pc-changes-panel";
    _changesPanel.id = "pc-changes-panel";
    _changesPanel.innerHTML = '<h3 id="changes-heading">Changed cells</h3><ul id="changes-list" class="pc-changes-list"></ul><button id="clear-changes-button" type="button">Clear list</button>';
    planSide.appendChild(_changesPanel);
    _changesList = document.getElementById("changes-list");

    var timeline = getTimeline();
    if (!timeline) return;

    var observer = new MutationObserver(function (mutations) {
      for (var m of mutations) {
        if (m.type === "childList" || m.type === "attributes") {
          var nodes = m.addedNodes ? Array.from(m.addedNodes) : [];
          if (m.removedNodes) nodes = nodes.concat(Array.from(m.removedNodes));
          if (m.target.classList && m.target.classList.contains("cell")) nodes.push(m.target);
          for (var node of nodes) {
            if (node.classList && node.classList.contains("cell")) {
              var key = node.dataset.lane + "-" + node.dataset.beat;
              if (key) _changedCells.add(key);
            }
          }
        }
      }
      _renderChanges();
    });
    observer.observe(timeline, { childList: true, subtree: true, attributes: true, attributeFilter: ["class", "data-lane", "data-beat"] });
  }

  function _renderChanges() {
    if (!_changesList) return;
    _changesList.innerHTML = "";
    _changedCells.forEach(function (key) {
      var li = document.createElement("li");
      var parts = key.split("-");
      li.textContent = "Lane " + parts[0] + ", Beat " + parts[1];
      _changesList.appendChild(li);
    });
  }

  function _resetChanges() {
    _changedCells.clear();
    if (_changesList) _changesList.innerHTML = "";
  }

  document.addEventListener("click", function (e) {
    if (e.target.id === "clear-plan-button" || e.target.id === "start-heist-button") {
      _resetChanges();
    }
    if (e.target.id === "clear-changes-button") {
      _resetChanges();
    }
  });

  var _phaseObserver = new MutationObserver(function (mutations) {
    for (var m of mutations) {
      if (m.type === "attributes" && m.attributeName === "hidden") {
        var phase = m.target;
        if (phase.id === "phase-plan" && !phase.hidden) {
          _initChangesTracker();
        }
      }
    }
  });
  var mainStage = document.getElementById("main-stage");
  if (mainStage) _phaseObserver.observe(mainStage, { attributes: true, subtree: true, attributeFilter: ["hidden"] });

  /* R4-HCPC-7: Second-screen playback log */
  (function () {
    "use strict";
    var _logPanel = null;
    var _logContent = null;
    var _popoutWin = null;

    function initPlaybackLog() {
      if (_logPanel) return;
      _logPanel = document.createElement("div");
      _logPanel.id = "pc-playback-log";
      _logPanel.className = "pc-playback-log";
      _logPanel.innerHTML = '<h3>Playback Log</h3><div id="pc-playback-log-content"></div><button id="pc-log-popout-button" type="button">Pop out to new window</button><button id="pc-log-close-button" type="button">Close log</button>';
      document.body.appendChild(_logPanel);
      _logContent = document.getElementById("pc-playback-log-content");

      var popBtn = document.getElementById("pc-log-popout-button");
      if (popBtn) {
        popBtn.addEventListener("click", function () {
          if (_popoutWin && !_popoutWin.closed) {
            _popoutWin.focus();
            return;
          }
          _popoutWin = window.open("", "_blank", "width=800,height=600,scrollbars=yes");
          if (_popoutWin) {
            _popoutWin.document.write("<!DOCTYPE html><html><head><title>Heist Log</title><style>body{font-family:monospace;font-size:1.2rem;padding:2rem;white-space:pre-wrap;background:#1d2133;color:#fff;}</style></head><body id='popout-log'></body></html>");
            _popoutWin.document.close();
          }
        });
      }

      var closeBtn = document.getElementById("pc-log-close-button");
      if (closeBtn) {
        closeBtn.addEventListener("click", function () { toggleLog(false); });
      }
    }

    function toggleLog(show) {
      if (_logPanel) _logPanel.classList.toggle("visible", show);
    }

    function updateLog() {
      if (!_logContent || !_logPanel.classList.contains("visible")) return;
      var log = [];
      if (window.HeistCommittee && window.HeistCommittee.view && window.HeistCommittee.view.play && window.HeistCommittee.view.play.log) {
        log = window.HeistCommittee.view.play.log;
      } else {
        var body = document.getElementById("playback-body");
        if (body) log = [body.innerText];
      }
      _logContent.textContent = log.join("\n\n");
      _logContent.scrollTop = _logContent.scrollHeight;

      if (_popoutWin && !_popoutWin.closed && _popoutWin.document.getElementById("popout-log")) {
        _popoutWin.document.getElementById("popout-log").textContent = _logContent.textContent;
      }
    }

    var _logPhaseObs = new MutationObserver(function (mutations) {
      for (var m of mutations) {
        if (m.attributeName === "hidden") {
          var phase = m.target;
          if (phase.id === "phase-playback" && !phase.hidden) {
            initPlaybackLog();
            toggleLog(true);
          } else if (phase.id === "phase-playback" && phase.hidden) {
            toggleLog(false);
          }
        }
      }
    });
    var logMainStage = document.getElementById("main-stage");
    if (logMainStage) _logPhaseObs.observe(logMainStage, { attributes: true, subtree: true, attributeFilter: ["hidden"] });

    setInterval(updateLog, 1000);

    window.HeistCommitteePC = window.HeistCommitteePC || {};
    window.HeistCommitteePC.togglePlaybackLog = toggleLog;
  })();

  /* R4-HCPC-8: the client brief, popped out to a second window (or shown on the page if pop-ups are blocked), with
     the target's rules and every complication the case file knows about. It follows the job as it changes. */
  (function () {
    "use strict";
    document.addEventListener("DOMContentLoaded", function () {
      var HC = window.HC;
      var bar = document.querySelector(".game-toolbar");
      if (!HC || !bar) return;
      var button = document.createElement("button");
      button.type = "button";
      button.id = "client-brief-button";
      button.textContent = "\ud83d\udccb Client brief";
      button.setAttribute("aria-expanded", "false");
      button.hidden = true;
      bar.appendChild(button);
      var win = null, panel = null;

      function node(doc, tag, text, className) {
        var n = doc.createElement(tag);
        if (text) n.textContent = text;
        if (className) n.className = className;
        return n;
      }

      function write(doc, host) {
        var view = HC.view;
        host.textContent = "";
        function add(tag, text, className) { return host.appendChild(node(doc, tag, text, className)); }
        function list(lines) {
          var ul = add("ul");
          lines.forEach(function (line) { ul.appendChild(node(doc, "li", line)); });
        }
        if (!view || !view.target) { add("p", "No job is open. Take one from the board."); return; }
        add("h3", view.target.name);
        add("p", view.target.blurb);
        add("p", "Budget " + view.target.budget + ", prize " + view.target.prize + ".");
        add("h4", "Rules");
        list(view.requirements.map(function (r) {
          return r.label + ": " + r.actions.join(" or ") + ", between beats " + r.window[0] + " and " + r.window[1] +
            (r.value ? ", worth " + r.value : "") + (r.optional ? " (optional)" : "");
        }));
        add("h4", "Beats");
        list(view.beats.map(function (b, i) {
          return (i + 1) + ". " + b.name + (b.tags.length ? ": " + b.tags.map(function (t) { return t.label; }).join(", ") : "") +
            (b.note ? ". " + b.note : "");
        }));
        add("h4", "Complications");
        var scout = view.scout;
        if (scout.complications.length) {
          list(scout.complications.map(function (c) {
            return c.name + ": beats " + c.beats[0] + " to " + c.beats[1] + (c.kinds.length ? "; " + c.kinds.map(function (k) {
              return k.label;
            }).join(", ") + " helps" : "");
          }));
        } else {
          add("p", "None known yet.");
        }
        if (scout.unknown_count) add("p", scout.unknown_count + " more possible that nobody has scouted.");
        if (scout.details.length) {
          add("h4", "Scouting notes");
          list(scout.details);
        }
      }

      function popped() { return win && !win.closed; }

      function update() {
        button.hidden = !(HC.view && HC.view.target);
        if (popped()) write(win.document, win.document.body);
        else if (win) { win = null; button.setAttribute("aria-expanded", "false"); }
        if (panel && !panel.hidden) write(document, panel.lastChild);
      }

      function shutPanel() {
        if (!panel || panel.hidden) return;
        panel.hidden = true;
        button.setAttribute("aria-expanded", "false");
        button.focus({ preventScroll: true });
      }

      function onPage() {
        if (!panel) {
          panel = node(document, "div", "", "pc-brief-panel");
          panel.id = "pc-brief-panel";
          panel.setAttribute("role", "dialog");
          panel.setAttribute("aria-label", "Client brief");
          var close = node(document, "button", "Close");
          close.type = "button";
          close.id = "pc-brief-close";
          close.addEventListener("click", shutPanel);
          panel.appendChild(close);
          panel.appendChild(node(document, "div"));
          panel.addEventListener("keydown", function (e) {
            if (e.key === "Escape") { e.stopPropagation(); shutPanel(); }
          });
          document.body.appendChild(panel);
        }
        panel.hidden = false;
        write(document, panel.lastChild);
        panel.firstChild.focus({ preventScroll: true });
      }

      button.addEventListener("click", function () {
        if (panel && !panel.hidden) { shutPanel(); return; }
        if (popped()) { win.focus(); return; }
        win = window.open("", "heist-brief", "width=420,height=640");
        button.setAttribute("aria-expanded", "true");
        if (!win) { onPage(); return; }
        win.document.title = "Client brief";
        if (!win.document.getElementById("brief-style")) {
          var style = node(win.document, "style",
            "body{margin:0;padding:1rem;font:14px/1.4 system-ui,sans-serif;background:#10131f;color:#e8e9f0}" +
            "h3{margin:0 0 .4rem;font-size:1.2rem}h4{margin:1rem 0 .2rem}ul{margin:0;padding-left:1.1rem}");
          style.id = "brief-style";
          if (document.documentElement.getAttribute("data-theme") === "light") style.textContent += "body{background:#fbf6ec;color:#1b1710}";
          win.document.head.appendChild(style);
        }
        update();
        win.focus();
      });
      window.addEventListener("pagehide", function () { if (popped()) win.close(); });
      HC.onRender.push(update);
      update();
    });
  })();

  /* R4-HCPC-9: Controls tab for key rebinding */
  (function () {
    "use strict";
    var STORAGE_KEY = "heist-controls";
    var defaults = { arm: ["1", "2", "3", "4", "5", "6", "7", "8", "9"], standby: ["s"], delete: ["Delete"] };
    var bindings = {};

    function load() {
      try {
        var saved = JSON.parse(localStorage.getItem(STORAGE_KEY));
        if (saved && typeof saved === "object") {
          bindings = Object.assign({}, defaults, saved);
        } else {
          bindings = Object.assign({}, defaults);
        }
      } catch (e) {
        bindings = Object.assign({}, defaults);
      }
      for (var key in defaults) {
        if (typeof bindings[key] === "string") bindings[key] = parseKeys(bindings[key]);
        if (!Array.isArray(bindings[key])) bindings[key] = defaults[key];
      }
    }

    function save() {
      try { localStorage.setItem(STORAGE_KEY, JSON.stringify(bindings)); } catch (e) {}
    }

    function parseKeys(str) {
      return str.split(",").map(function(k){ return k.trim(); }).filter(Boolean);
    }

    load();

    function injectUI() {
      var panel = document.getElementById("settings-panel");
      if (!panel || document.getElementById("controls-tab")) return;
      var div = document.createElement("div");
      div.id = "controls-tab";
      div.className = "settings-section";
      div.innerHTML = '<h3>Controls</h3>' +
        '<div class="settings-row"><label>Arm action (1-9): <input type="text" id="ctrl-arm" maxlength="50"></label></div>' +
        '<div class="settings-row"><label>Standby: <input type="text" id="ctrl-standby" maxlength="20"></label></div>' +
        '<div class="settings-row"><label>Delete cell: <input type="text" id="ctrl-delete" maxlength="20"></label></div>' +
        '<div class="settings-row"><button id="reset-controls-button" type="button">Reset to defaults</button></div>';
      panel.appendChild(div);

      var armInput = document.getElementById("ctrl-arm");
      var standbyInput = document.getElementById("ctrl-standby");
      var deleteInput = document.getElementById("ctrl-delete");
      var resetBtn = document.getElementById("reset-controls-button");

      function updateInputs() {
        armInput.value = bindings.arm.join(",");
        standbyInput.value = bindings.standby.join(",");
        deleteInput.value = bindings.delete.join(",");
      }

      updateInputs();

      armInput.addEventListener("input", function() {
        bindings.arm = parseKeys(armInput.value);
        save();
      });
      standbyInput.addEventListener("input", function() {
        bindings.standby = parseKeys(standbyInput.value);
        save();
      });
      deleteInput.addEventListener("input", function() {
        bindings.delete = parseKeys(deleteInput.value);
        save();
      });

      resetBtn.addEventListener("click", function() {
        bindings = Object.assign({}, defaults);
        save();
        updateInputs();
      });
    }

    window.HeistCommitteePC = window.HeistCommitteePC || {};
    window.HeistCommitteePC.getControls = function() { return bindings; };
    window.HeistCommitteePC.initControls = injectUI;

    document.addEventListener("DOMContentLoaded", function() {
      var panel = document.getElementById("settings-panel");
      if (panel) {
        var obs = new MutationObserver(function(mutations) {
          for (var m of mutations) {
            if (m.attributeName === "hidden" && !panel.hidden) {
              injectUI();
              obs.disconnect();
            }
          }
        });
        obs.observe(panel, { attributes: true, attributeFilter: ["hidden"] });
      }
    });
  })();
})();

/* R4-HCPC-1: a hover card on every timeline cell: the odds in words, who clashes there and what it could set off.
   Hovering or focusing a cell shows it; Escape or moving away hides it. It only reads the view the engine sent.
   This file runs in the head, so everything waits for the page (and for app.js's HC). */
(function () {
  "use strict";
  document.addEventListener("DOMContentLoaded", function () {
    var HC = window.HC;
    if (!HC) return;
    var card = document.createElement("div");
    card.id = "pc-cell-card";
    card.className = "pc-cell-card";
    card.setAttribute("role", "tooltip");
    card.hidden = true;
    document.body.appendChild(card);
    var shownFor = null;

    function add(tag, text, className) {
      var node = document.createElement(tag);
      node.textContent = text;
      if (className) node.className = className;
      card.appendChild(node);
      return node;
    }

    function fill(view, lane, beat) {
      var c = view.plan.lanes[lane][beat];
      if (c.role === "cont") { beat = c.of; c = view.plan.lanes[lane][beat]; }
      var crew = view.crew[lane];
      card.textContent = "";
      add("h4", crew.short + ", beat " + (beat + 1) + ": " + view.beats[beat].name);
      if (c.role !== "start") {
        add("p", "Nothing planned here.");
      } else {
        add("p", c.icon + " " + c.name + (c.arg_label ? " for " + c.arg_label : "") + (c.span > 1 ? ", " + c.span + " beats" : ""));
        if (c.odds) {
          add("p", HC.showOdds() ? "Odds: " + c.odds.label + " (score " + (c.odds.margin > 0 ? "+" : "") + c.odds.margin + ")"
            : "Odds: hidden on Hard.", "pc-cell-odds");
        } else {
          add("p", c.kind === "standby" ? "No odds: it absorbs the first matching trouble." : "No odds: it is a gamble when trouble lands.", "pc-cell-odds");
        }
      }
      var last = beat + Math.max(1, c.span || 1) - 1;
      var pairs = view.plan.pairs.filter(function (p) {
        return p.beat >= beat && p.beat <= last && (p.lane === lane || p.partner === lane);
      });
      add("h5", "Between the crew here");
      if (!pairs.length) add("p", "Nobody clashes or helps.");
      pairs.forEach(function (p) {
        add("p", (p.value < 0 ? "\u26a1 Clash: " : p.value > 0 ? "\u2665 Helps: " : "\u2022 ") + p.text);
      });
      add("h5", "Could set off");
      if (c.role === "start") {
        if (!c.chains.length) add("p", "No trouble you know of.");
        c.chains.forEach(function (line) { add("p", line); });
      } else {
        var due = view.scout.complications.filter(function (x) { return x.beats[0] <= beat + 1 && x.beats[1] >= beat + 1; });
        add("p", due.length ? "Known trouble that can land in this beat: " + due.map(function (x) { return x.name; }).join(", ") + "."
          : "No trouble you know of.");
      }
    }

    function show(cell) {
      var view = HC.view;
      if (!view || view.phase !== "plan" || !cell.closest("#timeline")) return;
      fill(view, +cell.dataset.lane, +cell.dataset.beat);
      card.hidden = false;
      shownFor = cell;
      cell.setAttribute("aria-describedby", "pc-cell-card");
      var r = cell.getBoundingClientRect();
      var width = card.offsetWidth, height = card.offsetHeight;
      var left = r.right + 8;
      if (left + width > window.innerWidth - 4) left = Math.max(4, r.left - width - 8);
      card.style.left = left + "px";
      card.style.top = Math.max(4, Math.min(r.top, window.innerHeight - height - 4)) + "px";
    }

    function hide() {
      card.hidden = true;
      if (shownFor) shownFor.removeAttribute("aria-describedby");
      shownFor = null;
    }

    function cellOf(target) {
      return target && target.closest ? target.closest("#timeline .cell[data-lane]") : null;
    }
    document.addEventListener("mouseover", function (e) {
      var cell = cellOf(e.target);
      if (cell && cell !== shownFor && !e.buttons) show(cell);
      else if (!cell && shownFor && shownFor !== document.activeElement) hide();
    });
    document.addEventListener("focusin", function (e) {
      var cell = cellOf(e.target);
      if (cell) show(cell); else hide();
    });
    document.addEventListener("pointerdown", hide, true);
    document.addEventListener("scroll", hide, true);
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") hide(); }, true);
    HC.onRender.push(hide);
    new MutationObserver(function () { if (shownFor && !shownFor.isConnected) hide(); })
      .observe(document.getElementById("timeline"), { childList: true });
  });
})();

/* R4-HCPC-5: a film strip under the playback timeline: one frame per beat, a draggable playhead, J back, K play or
   pause, L forward, S speed, and the chain that led to each piece of trouble in the beat on show. Unrevealed beats
   stay blank: looking back never spoils what has not happened yet. */
(function () {
  "use strict";
  document.addEventListener("DOMContentLoaded", function () {
    var HC = window.HC;
    if (!HC || !HC.playback) return;
    var el = HC.el;
    var box = null, frames, head, speed, play, chain, dragging = false;

    function build() {
      var body = document.getElementById("playback-body");
      var after = body && body.querySelector(".timeline-wrap");
      if (!after) return false;
      frames = el("div", { "class": "pc-frames", role: "group", "aria-label": "Beats of the job" });
      head = el("input", { type: "range", id: "pc-playhead", min: "0", step: "1", "aria-label": "Playhead: beats shown" });
      play = el("button", { type: "button", id: "pc-strip-play", "aria-keyshortcuts": "k", onclick: function () { HC.playback.toggle(); } });
      speed = el("button", { type: "button", id: "pc-strip-speed", "aria-keyshortcuts": "s", onclick: function () { HC.playback.cycleSpeed(); } });
      chain = el("ul", { "class": "pc-chain", "aria-live": "polite" });
      box = el("div", { "class": "pc-filmstrip", id: "pc-filmstrip" }, [
        frames, head,
        el("div", { "class": "pc-strip-controls" }, [
          el("button", { type: "button", id: "pc-strip-back", text: "J Back", "aria-keyshortcuts": "j", onclick: function () { HC.playback.back(); } }),
          play,
          el("button", { type: "button", id: "pc-strip-forward", text: "L Forward", "aria-keyshortcuts": "l", onclick: function () { HC.playback.forward(); } }),
          speed,
        ]),
        chain,
      ]);
      after.parentNode.insertBefore(box, after.nextSibling);
      head.addEventListener("input", function () { HC.playback.seek(+head.value); });
      // dragging across the frames moves the playhead too
      frames.addEventListener("pointerdown", function (e) { dragging = true; seekAt(e); });
      document.addEventListener("pointermove", function (e) { if (dragging) seekAt(e); });
      document.addEventListener("pointerup", function () { dragging = false; });
      return true;
    }

    function seekAt(e) {
      var node = document.elementFromPoint(e.clientX, e.clientY);
      var frame = node && node.closest ? node.closest(".pc-frame") : null;
      if (frame && !frame.disabled) HC.playback.seek(+frame.dataset.beat);
    }

    function marks(events, beat) {
      var trouble = 0, failed = 0, done = 0, absorbed = 0;
      events.forEach(function (ev) {
        if (ev.beat !== beat) return;
        if (ev.type === "complication") trouble++;
        else if (ev.type === "absorb") absorbed++;
        else if (ev.type === "goal") done++;
        else if ((ev.type === "action" || ev.type === "support") && ev.outcome === "fail") failed++;
      });
      var out = [];
      if (trouble) out.push("\u26a1" + trouble + " trouble");
      if (absorbed) out.push("\ud83d\udee1" + absorbed + " absorbed");
      if (failed) out.push("\u2717" + failed + " failed");
      if (done) out.push("\u2605" + done + " done");
      return out.join(" ") || "quiet";
    }

    function chainLines(events, beat) {
      var byIndex = {};
      events.forEach(function (ev) { byIndex[ev.i] = ev; });
      return events.filter(function (ev) {
        return ev.beat === beat && ev.cause !== null && ev.cause !== undefined && byIndex[ev.cause];
      }).map(function (ev) {
        var parts = [ev.text], cause = byIndex[ev.cause], guard = 0;
        while (cause && guard++ < 8) {
          parts.push("set off by (beat " + (cause.beat + 1) + "): " + cause.text);
          cause = byIndex[cause.cause];
        }
        return parts.join(" \u2190 ");
      });
    }

    HC.playback.onChange.push(function (view, shown) {
      if (!box || !box.isConnected) { if (!build()) return; }
      var pb = view.playback;
      var sig = view.beats.length + ":" + pb.cursor;
      if (frames.dataset.signature !== sig) {
        frames.textContent = "";
        view.beats.forEach(function (beat, i) {
          var revealed = i < pb.cursor;
          frames.appendChild(el("button", { type: "button", "class": "pc-frame", "data-beat": i + 1, disabled: revealed ? null : true,
            onclick: function () { HC.playback.seek(i + 1); } },
          [el("b", { text: (i + 1) + ". " + beat.name }), el("span", { text: revealed ? marks(pb.events, i) : "not yet" })]));
        });
        frames.dataset.signature = sig;
      }
      Array.prototype.forEach.call(frames.children, function (frame, i) {
        if (i + 1 === shown) frame.setAttribute("aria-current", "true"); else frame.removeAttribute("aria-current");
      });
      head.max = String(pb.cursor);
      head.value = String(shown);
      head.setAttribute("aria-valuetext", shown ? "Beat " + shown + " of " + pb.cursor + " revealed" : "Before the first beat");
      play.textContent = HC.playback.playing() ? "K Pause" : "K Play";
      speed.textContent = "S Speed " + HC.playback.speed() + "\u00d7";
      chain.textContent = "";
      var lines = shown ? chainLines(pb.events, shown - 1) : [];
      lines.forEach(function (line) { chain.appendChild(el("li", { text: line })); });
      if (shown && !lines.length) chain.appendChild(el("li", { text: "Nothing chained in this beat." }));
    });

    document.addEventListener("keydown", function (e) {
      var view = HC.view;
      if (!view || view.phase !== "playback" || e.ctrlKey || e.metaKey || e.altKey) return;
      var t = e.target;
      if (t && (t.tagName === "TEXTAREA" || t.tagName === "SELECT" || (t.tagName === "INPUT" && t.type !== "range"))) return;
      var run = { j: HC.playback.back, k: HC.playback.toggle, l: HC.playback.forward, s: HC.playback.cycleSpeed }[String(e.key).toLowerCase()];
      if (!run) return;
      e.preventDefault();
      run();
    });
  });
})();

/* R4-HCPC-10: hover or focus a crew portrait and the side panel shows who they clash with, get on with or coach,
   and whether that person is hired and in which lane. The pairs come from the engine (plancheck.ties). */
(function () {
  "use strict";
  document.addEventListener("DOMContentLoaded", function () {
    var HC = window.HC;
    if (!HC) return;
    var el = HC.el, shown = null;
    var ICONS = { clash: "\u26a1", friends: "\u2665", mentor: "\u2605" };
    var WORDS = { clash: "Clash", friends: "Gets on", mentor: "Coaching" };
    var boxes = {};

    function box(phase) {
      if (boxes[phase] && boxes[phase].isConnected) return boxes[phase];
      var home = phase === "plan" ? document.querySelector(".plan-side") : document.getElementById("recruit-summary");
      if (!home) return null;
      var node = el("section", { "class": "panel pc-ties", id: "pc-ties-" + phase, "aria-live": "polite", "aria-label": "Crew pairs" });
      if (phase === "plan") home.insertBefore(node, home.firstChild);
      else home.parentNode.insertBefore(node, home);
      boxes[phase] = node;
      return node;
    }

    function crewById(view, id) {
      return (view.offer || []).concat(view.crew || []).filter(function (c) { return c.id === id; })[0];
    }

    function paint() {
      var view = HC.view;
      if (!view || (view.phase !== "plan" && view.phase !== "recruit")) return;
      var node = box(view.phase);
      if (!node) return;
      node.textContent = "";
      var who = shown && crewById(view, shown);
      if (!who) {
        node.appendChild(el("p", { "class": "note", text: "Point at a crew portrait to see clashes and friendships." }));
        return;
      }
      node.appendChild(el("h3", { text: who.short + "'s pairs" }));
      var list = el("ul");
      view.ties.forEach(function (tie) {
        if (tie.a !== shown && tie.b !== shown) return;
        var other = crewById(view, tie.a === shown ? tie.b : tie.a);
        if (!other) return;
        var lane = view.crew_ids.indexOf(other.id);
        list.appendChild(el("li", { "data-kind": tie.kind }, [
          el("span", { "class": "pc-tie-icon", role: "img", "aria-label": WORDS[tie.kind], title: WORDS[tie.kind], text: ICONS[tie.kind] }),
          HC.glyph(other),
          el("span", {}, [el("b", { text: other.short + (lane < 0 ? " (not hired)" : " (lane " + (lane + 1) + ")") }), " " + tie.text])]));
      });
      if (!list.firstChild) list.appendChild(el("li", { text: "No clashes or friendships that you know of." }));
      node.appendChild(list);
    }

    // the portrait in a timeline row, or anywhere on a recruit card
    function idFor(target) {
      var view = HC.view;
      if (!view || !target || !target.closest) return null;
      if (view.phase === "recruit") {
        var card = target.closest("#recruit-cards article[data-testid^='heist-crew-']");
        return card ? card.getAttribute("data-testid").slice("heist-crew-".length) : null;
      }
      var head = view.phase === "plan" && target.closest("#timeline .lane-head");
      if (!head) return null;
      var row = Array.prototype.indexOf.call(document.getElementById("timeline").children, head.parentNode) - 1;
      return view.crew[row] ? view.crew[row].id : null;
    }

    function point(e) {
      var id = idFor(e.target);
      if (id && id !== shown) { shown = id; paint(); }
    }
    document.addEventListener("mouseover", point);
    document.addEventListener("focusin", point);

    function focusable() {
      var view = HC.view;
      if (!view || view.phase !== "plan") return;
      Array.prototype.forEach.call(document.querySelectorAll("#timeline .lane-head"), function (head, lane) {
        var glyph = head.firstChild;
        if (!glyph || !view.crew[lane] || glyph.hasAttribute("tabindex")) return;
        glyph.setAttribute("tabindex", "0");
        glyph.setAttribute("aria-label", view.crew[lane].short + ": show clashes and friendships");
        glyph.removeAttribute("aria-hidden");
      });
    }
    var timeline = document.getElementById("timeline");
    if (timeline) new MutationObserver(focusable).observe(timeline, { childList: true });
    HC.onRender.push(function () { focusable(); paint(); });
    focusable();
    paint();
  });
})();
