/* Aftermath, narrow Classic page only (does nothing on the Desktop page). Built on view-common.js. A swipe, drag,
   double-tap or long press here only looks or asks: nothing is spent without a tap on a button, and each gesture
   has a button or key that does the same. */
(function () {
  "use strict";
  const V = window.AftermathViews;
  if (!V || V.desktop) return;
  const media = window.matchMedia("(max-width: 640px)");
  const parts = []; // each: { build(state) once, update(state) every redraw, leave() when the screen widens }
  let built = false;

  function start(state) {
    if (!media.matches) {
      if (built) parts.forEach(function (p) { if (p.leave) p.leave(); });
      return;
    }
    if (!built) {
      built = true;
      parts.forEach(function (p) { if (p.build) p.build(state); });
    }
    parts.forEach(function (p) { if (p.update) p.update(state); });
  }

  function onNarrow() { return media.matches; }
  function onChange() { if (V.state()) start(V.state()); }
  if (media.addEventListener) media.addEventListener("change", onChange);
  else media.addListener(onChange);

  // ---- R4-AFMO-9: a thin strip at the top with knowledge and resilience, kept while scrolling ------------
  let strip = null;
  parts.push({
    build: function () {
      strip = V.el("div");
      strip.id = "view-strip";
      strip.setAttribute("role", "group");
      strip.setAttribute("aria-label", "Your main numbers");
      ["knowledge", "resilience", "resources"].forEach(function (name) { strip.appendChild(V.el("span", "view-strip-" + name)); });
      document.body.appendChild(strip);
    },
    update: function (state) {
      strip.children[0].textContent = "\uD83E\uDDE0 " + state.knowledge + " knowledge";
      strip.children[1].textContent = "\uD83D\uDEE1\uFE0F " + state.run.resilience + " resilience (" + state.run.mitigation + "%)";
      strip.children[2].textContent = "\uD83D\uDCE6 " + state.run.resources;
    },
  });

  // The phone-only cards sit in one column above the game's own panels: home card, then the coming disaster.
  let top = null;
  function topStack() {
    if (!top) {
      top = V.el("div");
      top.id = "view-top";
      const game = V.byId("game");
      game.insertBefore(top, game.querySelector(".game-toolbar"));
    }
    return top;
  }

  function skillById(id) {
    const state = V.state();
    return state && state.skills.find(function (s) { return s.id === id; });
  }

  // ---- R4-AFMO-4: the home card: resilience level, knowledge and the next skill you can reach -----------
  let home = null;
  let homeSkill = null;
  parts.push({
    build: function () {
      home = V.el("section");
      home.id = "view-home";
      home.setAttribute("aria-label", "Your tree at a glance");
      home.appendChild(V.el("p", "view-home-level"));
      home.appendChild(V.el("p", "view-home-knowledge"));
      home.appendChild(V.button("secondary view-home-next", "", function () { if (homeSkill) V.showSkill(homeSkill); }));
      topStack().appendChild(home);
    },
    update: function (state) {
      const owned = state.skills.filter(function (s) { return s.owned; }).length;
      home.children[0].textContent = "Resilience level " + owned + " of " + state.skills.length + " skills \u00B7 this run "
        + state.run.resilience + " resilience (" + state.run.mitigation + "% less damage)";
      home.children[1].textContent = "Knowledge " + state.knowledge + " to spend \u00B7 " + state.lifetime_knowledge + " earned in all";
      const next = state.next_skill;
      homeSkill = next && next.id;
      home.children[2].textContent = !next ? "Every skill is yours."
        : "Next: " + next.label + " (" + next.cost + ")" + (next.available ? ", ready to unlock" : ", " + next.short + " more knowledge");
      home.children[2].disabled = !next;
    },
  });

  // ---- R4-AFMO-3: the docked controls are a bottom sheet with three heights (peek, half, full) -----------
  const SNAPS = ["peek", "half", "full"];
  const SNAP_WORDS = { peek: "Small", half: "Half", full: "Full" };
  const SNAP_KEY = "aftermath-sheet-snap";
  let dock = null;
  let handle = null;
  let summary = null;
  let snap = SNAPS.indexOf(V.read(SNAP_KEY)) !== -1 ? V.read(SNAP_KEY) : "half";

  function setSnap(value, remember) {
    snap = value;
    if (remember) V.write(SNAP_KEY, value);
    if (!dock) return;
    dock.setAttribute("data-snap", value);
    handle.setAttribute("aria-expanded", String(value !== "peek"));
    handle.setAttribute("aria-label", "Investment sheet: " + SNAP_WORDS[value]
      + " height. Tap or drag to change it; up and down arrows work too.");
    handle.lastChild.textContent = value === "full" ? "Invest \u25BE" : "Invest \u25B4";
  }

  function stepSnap(steps) {
    const at = Math.max(0, Math.min(SNAPS.length - 1, SNAPS.indexOf(snap) + steps));
    setSnap(SNAPS[at], true);
  }

  parts.push({
    build: function () {
      dock = V.byId("actions-dock");
      if (!dock) return;
      handle = V.button("view-handle", undefined);
      handle.id = "view-sheet-handle";
      handle.appendChild(V.el("span", "view-grip"));
      handle.appendChild(V.el("span", "view-handle-words"));
      summary = V.el("p", "view-sheet-summary");
      dock.insertBefore(summary, dock.firstChild);
      dock.insertBefore(handle, dock.firstChild);

      let drag = null;
      let dragged = false;
      handle.addEventListener("pointerdown", function (event) {
        drag = { y: event.clientY, height: dock.getBoundingClientRect().height, id: event.pointerId };
        dragged = false;
        try { handle.setPointerCapture(event.pointerId); } catch (e) { /* synthetic events have no active pointer */ }
      });
      handle.addEventListener("pointermove", function (event) {
        if (!drag || event.pointerId !== drag.id) return;
        const up = drag.y - event.clientY;
        if (!dragged && Math.abs(up) < 10) return;
        dragged = true;
        dock.style.height = Math.max(96, Math.min(window.innerHeight * 0.75, drag.height + up)) + "px";
      });
      const release = function (event) {
        if (!drag || event.pointerId !== drag.id) return;
        const up = drag.y - event.clientY;
        drag = null;
        dock.style.height = "";
        if (dragged && Math.abs(up) > 30) stepSnap((up > 0 ? 1 : -1) * (Math.abs(up) > window.innerHeight * 0.3 ? 2 : 1));
      };
      handle.addEventListener("pointerup", release);
      handle.addEventListener("pointercancel", function () { drag = null; dock.style.height = ""; });
      handle.addEventListener("click", function () {
        if (dragged) { dragged = false; return; } // the drag already chose a height
        setSnap(SNAPS[(SNAPS.indexOf(snap) + 1) % SNAPS.length], true);
      });
      handle.addEventListener("keydown", function (event) {
        if (event.key !== "ArrowUp" && event.key !== "ArrowDown") return;
        event.preventDefault();
        stepSnap(event.key === "ArrowUp" ? 1 : -1);
      });
      setSnap(snap, false);
    },
    update: function (state) {
      if (!summary) return;
      const next = state.cards.find(function (c) { return c.state === "next"; });
      summary.textContent = !next ? "Run complete."
        : next.fogged ? "Next: hidden by the fog."
          : "Next: " + next.icon + " " + next.label + ", about " + next.damage + " damage (" + next.severity + ").";
    },
  });

  // ---- R4-AFMO-1: the run as a stack of event cards you swipe through -----------------------------------
  // Swiping only looks. The next card has its own button for facing the event; Invest is the bottom sheet.
  let deck = null;
  let track = null;
  let where = null;
  let shown = 0;
  let lastKey = "";

  function goCard(index, smooth) {
    if (!track || !track.children.length) return;
    shown = Math.max(0, Math.min(track.children.length - 1, index));
    const card = track.children[shown];
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches
      || document.documentElement.classList.contains("reduce-motion");
    track.scrollTo({ left: card.offsetLeft - track.offsetLeft, behavior: smooth && !reduce ? "smooth" : "auto" });
    markCard();
  }

  function markCard() {
    const n = track.children.length;
    where.textContent = "Card " + (shown + 1) + " of " + n;
    deck.querySelector(".view-deck-back").disabled = shown === 0;
    deck.querySelector(".view-deck-on").disabled = shown === n - 1;
  }

  function eventCard(card, total) {
    const item = V.el("li", "view-card-event view-card-event--" + card.state);
    item.appendChild(V.el("p", "view-event-state", "Event " + card.n + " of " + total + " \u00B7 "
      + (card.state === "done" ? "faced" : card.state === "next" ? "coming next" : "later")));
    if (card.fogged) {
      item.appendChild(V.el("h3", "", "\u2753 Hidden by the fog"));
      item.appendChild(V.el("p", "", "You see it when it arrives, or when your skills do."));
    } else {
      item.appendChild(V.el("h3", "", card.icon + " " + card.label));
      item.appendChild(V.el("p", "", (card.state === "done" ? "Did " : "About ") + card.damage + " damage, " + card.severity));
      item.appendChild(V.el("p", "view-event-brings", "Brings: " + card.brings));
    }
    if (card.state === "next") {
      item.appendChild(V.button("view-event-face", "\u2694\uFE0F Face this event", function () { V.press("resolve-event-button"); }));
    }
    return item;
  }

  parts.push({
    build: function () {
      deck = V.el("section");
      deck.id = "view-deck";
      deck.setAttribute("aria-label", "This run, one card per event");
      track = V.el("ol", "view-deck-track");
      track.tabIndex = 0;
      track.setAttribute("aria-label", "Event cards; left and right arrows move between them");
      const nav = V.el("div", "view-deck-nav");
      const back = V.button("secondary view-deck-back", "\u25C0", function () { goCard(shown - 1, true); });
      back.setAttribute("aria-label", "Earlier card");
      const on = V.button("secondary view-deck-on", "\u25B6", function () { goCard(shown + 1, true); });
      on.setAttribute("aria-label", "Later card");
      where = V.el("span", "view-deck-where");
      where.setAttribute("role", "status");
      nav.appendChild(back);
      nav.appendChild(where);
      nav.appendChild(on);
      deck.appendChild(track);
      deck.appendChild(nav);
      track.addEventListener("keydown", function (event) {
        if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
        event.preventDefault();
        goCard(shown + (event.key === "ArrowRight" ? 1 : -1), true);
      });
      let settle = null;
      track.addEventListener("scroll", function () {
        clearTimeout(settle);
        settle = setTimeout(function () {
          const step = track.children.length > 1 ? track.children[1].offsetLeft - track.children[0].offsetLeft : 1;
          shown = Math.max(0, Math.min(track.children.length - 1, Math.round(track.scrollLeft / step)));
          markCard();
        }, 80);
      }, { passive: true });
      const stack = topStack();
      stack.insertBefore(deck, stack.firstChild);
    },
    update: function (state) {
      if (!track) return;
      const run = state.run;
      const key = run.number + ":" + run.event_index;
      const hadFocus = track.contains(document.activeElement) && document.activeElement !== track;
      track.textContent = "";
      state.cards.forEach(function (card) { track.appendChild(eventCard(card, state.cards.length)); });
      if (run.complete) {
        const end = V.el("li", "view-card-event view-card-event--end");
        end.appendChild(V.el("h3", "", "Run complete"));
        end.appendChild(V.el("p", "", run.resources + " resources left."));
        end.appendChild(V.button("view-event-face", "Start the next run", function () { V.press("new-run-button"); }));
        track.appendChild(end);
      }
      // A new event (or a new run) brings its card to the front; other redraws leave you where you were.
      goCard(key !== lastKey ? Math.min(run.event_index, track.children.length - 1) : shown, key !== lastKey && lastKey !== "");
      lastKey = key;
      if (hadFocus) track.focus({ preventScroll: true });
    },
  });

  // ---- R4-AFMO-2: the coming disaster as a banner at the top; swipe down (or tap) for its Codex entry ----
  let banner = null;
  let head = null;
  let entry = null;

  function openEntry(open) {
    entry.hidden = !open;
    head.setAttribute("aria-expanded", String(open));
    head.querySelector(".view-threat-more").textContent = open ? "Hide the Codex entry \u25B4" : "Swipe down or tap for its Codex entry \u25BE";
  }

  parts.push({
    build: function () {
      banner = V.el("section");
      banner.id = "view-threat";
      banner.setAttribute("aria-label", "The coming disaster");
      let startY = null;
      let swiped = false;
      head = V.button("view-threat-head", undefined, function () {
        if (swiped) { swiped = false; return; } // the swipe already opened or closed it
        openEntry(entry.hidden);
      });
      ["view-threat-icon", "view-threat-name", "view-threat-severity", "view-threat-more"].forEach(function (name) {
        head.appendChild(V.el("span", name));
      });
      head.setAttribute("aria-controls", "view-threat-entry");
      entry = V.el("div");
      entry.id = "view-threat-entry";
      banner.appendChild(head);
      banner.appendChild(entry);
      head.addEventListener("pointerdown", function (event) {
        startY = event.clientY;
        swiped = false;
        try { head.setPointerCapture(event.pointerId); } catch (e) { /* synthetic events have no active pointer */ }
      });
      head.addEventListener("pointerup", function (event) {
        if (startY === null) return;
        const down = event.clientY - startY;
        startY = null;
        if (Math.abs(down) < 30) return;
        swiped = true;
        openEntry(down > 0);
      });
      head.addEventListener("pointercancel", function () { startY = null; });
      const stack = topStack();
      stack.insertBefore(banner, stack.firstChild);
      openEntry(false);
    },
    update: function (state) {
      if (!banner) return;
      const card = state.cards.find(function (c) { return c.state === "next"; });
      banner.hidden = !card;
      if (!card) return;
      const fog = card.fogged;
      head.children[0].textContent = fog ? "\u2753" : card.icon;
      head.children[1].textContent = fog ? "Hidden by the fog" : card.label;
      const word = fog ? "Unknown" : card.severity.charAt(0).toUpperCase() + card.severity.slice(1);
      head.children[2].textContent = word + (fog ? "" : " \u00B7 about " + card.damage + " damage");
      banner.setAttribute("data-severity", fog ? "unknown" : card.severity);
      entry.textContent = "";
      const row = !fog && state.codex.find(function (r) { return r.type === card.type; });
      if (!row) {
        entry.appendChild(V.el("p", "", "Nothing is known about this event until it arrives."));
        return;
      }
      entry.appendChild(V.el("p", "", "Brings: " + card.brings));
      entry.appendChild(V.el("p", "", row.stats));
      if (row.title) {
        entry.appendChild(V.el("p", "", "In the real world: " + row.title + ". " + row.text));
        const link = V.el("a", "", "Source: " + row.source);
        link.href = row.url;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        entry.appendChild(link);
      }
    },
  });

  // ---- R4-AFMO-5: the skill tree as one card per branch, each with its locked count; tap to open ---------
  const branches = [];
  let watcher = null;

  // A search or filter hides rows; open the branches that still hold some, and drop the empty ones.
  function syncBranches() {
    const filtering = branches.some(function (b) { return b.rows.some(function (row) { return row.hidden; }); });
    branches.forEach(function (b) {
      const shownRows = b.rows.filter(function (row) { return !row.hidden; }).length;
      if (b.box.hidden !== (shownRows === 0)) b.box.hidden = shownRows === 0;
      if (filtering && !b.forced && shownRows) { b.forced = true; b.was = b.box.open; b.box.open = true; }
      else if (!filtering && b.forced) { b.forced = false; b.box.open = b.was; }
    });
  }

  function arrange(state) {
    const reset = V.byId("reset-skill-tree-button");
    if (!reset || branches.length) return;
    state.skills.forEach(function (skill) {
      const row = V.byId("skill-" + skill.id + "-row");
      if (!row) return;
      let branch = branches.find(function (b) { return b.group === skill.group; });
      if (!branch) {
        branch = { group: skill.group, label: skill.group_label, rows: [], forced: false, was: false, box: V.el("details", "view-branch") };
        branch.summary = V.el("summary");
        branch.box.appendChild(branch.summary);
        branches.push(branch);
      }
      branch.rows.push(row);
    });
    branches.forEach(function (b) {
      reset.parentNode.insertBefore(b.box, reset);
      b.rows.forEach(function (row) { b.box.appendChild(row); });
    });
    watcher = new MutationObserver(syncBranches);
    watcher.observe(V.byId("skill-tree"), { attributes: true, attributeFilter: ["hidden"], subtree: true });
  }

  parts.push({
    update: function (state) {
      arrange(state);
      branches.forEach(function (b) {
        const skills = state.skills.filter(function (s) { return s.group === b.group; });
        const locked = skills.filter(function (s) { return !s.owned; }).length;
        const ready = skills.filter(function (s) { return s.available; }).length;
        b.summary.textContent = b.label + " \u00B7 " + locked + " of " + skills.length + " locked"
          + (ready ? " \u00B7 " + ready + " ready" : "");
      });
      syncBranches();
    },
    leave: function () {
      if (!branches.length) return;
      // Back to the wide layout: the rows return to one list, in their original order.
      const reset = V.byId("reset-skill-tree-button");
      const order = V.state().skills.map(function (s) { return s.id; });
      branches.forEach(function (b) { b.box.hidden = false; });
      order.forEach(function (id) {
        const row = V.byId("skill-" + id + "-row");
        if (row && reset) reset.parentNode.insertBefore(row, reset);
      });
      branches.forEach(function (b) { b.box.remove(); });
      branches.length = 0;
      if (watcher) watcher.disconnect();
    },
  });

  // ---- R4-AFMO-6: swipe a skill to the left to pin it as a goal (the Pin button does the same) -----------
  let toast = null;
  let toastTimer = null;

  function say(text, undoLabel, undo) {
    if (!toast) {
      toast = V.el("div");
      toast.id = "view-toast";
      toast.setAttribute("role", "status");
      document.body.appendChild(toast);
    }
    toast.textContent = "";
    toast.appendChild(V.el("span", "", text));
    if (undo) toast.appendChild(V.button("secondary", undoLabel, function () { toast.hidden = true; undo(); }));
    toast.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { toast.hidden = true; }, 5000);
  }

  function skillNode(target) {
    return target && target.closest ? target.closest(".skill-row, .skill-map-node") : null;
  }

  parts.push({
    build: function () {
      const tree = V.byId("skill-tree");
      if (!tree) return;
      let from = null;
      tree.addEventListener("pointerdown", function (event) {
        const row = event.target.closest(".skill-row");
        from = row && !event.target.closest("button, a, input, select, summary") && media.matches
          ? { row: row, x: event.clientX, y: event.clientY, id: event.pointerId } : null;
      });
      tree.addEventListener("pointercancel", function () { from = null; });
      tree.addEventListener("pointerup", function (event) {
        if (!from || event.pointerId !== from.id) return;
        const dx = event.clientX - from.x;
        const dy = event.clientY - from.y;
        const id = from.row.getAttribute("data-skill");
        from = null;
        if (dx > -60 || Math.abs(dy) > 40) return; // only a clear, level swipe to the left
        const skill = skillById(id);
        if (!skill || skill.owned) return;
        if (skill.pinned) { say(skill.label + " is already a goal."); return; }
        V.press("skill-" + id + "-pin-button");
        say("Pinned " + skill.label + " as a goal.", "Undo", function () { V.press("skill-" + id + "-pin-button"); });
      });
      const hint = V.el("p", "view-swipe-hint", "Swipe a skill left to pin it (or use Pin). Double-tap one you can afford to buy it (or use Unlock).");
      tree.insertBefore(hint, tree.firstChild);
    },
  });

  // ---- R4-AFMO-8: double-tap an affordable skill to buy it; a confirm tick stands between the two ---------
  let confirmBox = null;
  let confirmFrom = null;

  function closeConfirm() {
    if (!confirmBox || confirmBox.hidden) return;
    confirmBox.hidden = true;
    if (confirmFrom && document.contains(confirmFrom)) confirmFrom.focus({ preventScroll: true });
  }

  function askBuy(skill, from) {
    if (!confirmBox) {
      confirmBox = V.el("div");
      confirmBox.id = "view-confirm";
      confirmBox.setAttribute("role", "alertdialog");
      confirmBox.setAttribute("aria-modal", "false");
      confirmBox.setAttribute("aria-labelledby", "view-confirm-words");
      window.addEventListener("keydown", function (event) {
        if (event.key === "Escape" && !confirmBox.hidden) { event.preventDefault(); event.stopImmediatePropagation(); closeConfirm(); }
      }, true);
      document.body.appendChild(confirmBox);
    }
    confirmFrom = from;
    confirmBox.textContent = "";
    const words = V.el("p", "", "Buy " + skill.label + " for " + skill.cost + " knowledge?");
    words.id = "view-confirm-words";
    confirmBox.appendChild(words);
    const yes = V.button("view-confirm-yes", "\u2713 Buy", function () {
      confirmBox.hidden = true;
      V.press("skill-" + skill.id + "-unlock-button"); // does nothing if it is no longer affordable
    });
    confirmBox.appendChild(yes);
    confirmBox.appendChild(V.button("secondary", "\u2715 Not now", closeConfirm));
    confirmBox.hidden = false;
    yes.focus({ preventScroll: true });
  }

  parts.push({
    build: function () {
      let last = null;
      // "click" is what a tap becomes; two on the same skill within 400 ms ask to buy it.
      document.addEventListener("click", function (event) {
        const node = skillNode(event.target);
        const button = event.target.closest ? event.target.closest("button, a, input") : null;
        if (!media.matches || !node || (button && !button.classList.contains("skill-map-node"))) { last = null; return; }
        const id = node.getAttribute("data-skill");
        if (last && last.id === id && event.timeStamp - last.time < 400) {
          last = null;
          const skill = skillById(id);
          if (skill && skill.available) askBuy(skill, node);
          else if (skill) say(skill.owned ? "You already own " + skill.label + "." : skill.label + " cannot be bought yet.");
          return;
        }
        last = { id: id, time: event.timeStamp };
      });
    },
  });

  // ---- R4-AFMO-7: bed-time mode: a dimmer screen, bigger buttons and one suggested investment per round ---
  const BED_KEY = "aftermath-bedtime";
  const BED_DONE_KEY = "aftermath-bedtime-round"; // the round whose suggestion has already been taken
  let bed = V.read(BED_KEY) === "1";
  let bedButton = null;
  let bedCard = null;

  function showBed() {
    if (bed && media.matches) document.documentElement.setAttribute("data-bedtime", "1");
    else document.documentElement.removeAttribute("data-bedtime");
    if (bedButton) {
      bedButton.setAttribute("aria-pressed", String(bed));
      bedButton.textContent = bed ? "\uD83C\uDF19 Bed-time mode is on" : "\uD83C\uDF19 Bed-time mode";
    }
  }

  function drawBedCard(state) {
    if (!bedCard) return;
    const advice = state.recommend;
    bedCard.hidden = !bed || !advice;
    if (bedCard.hidden) return;
    const round = state.run.number + ":" + state.run.event_index;
    const taken = V.read(BED_DONE_KEY) === round;
    const hadFocus = bedCard.contains(document.activeElement);
    bedCard.textContent = "";
    bedCard.appendChild(V.el("p", "view-bed-title", "Tonight's one suggestion"));
    bedCard.appendChild(V.el("p", "", taken ? "Done for this round. Face the event when you are ready." : advice.text));
    let button = null;
    if (!taken && advice.kind) {
      button = V.button("view-bed-do", "Do it: invest in " + (advice.kind === "resilience" ? "Resilience" : "Growth"), function () {
        V.write(BED_DONE_KEY, round);
        V.call("bedtime_invest", advice.kind);
      });
      bedCard.appendChild(button);
    }
    if (hadFocus) {
      const next = button || V.byId("resolve-event-button");
      if (next) next.focus({ preventScroll: true });
    }
  }

  parts.push({
    build: function () {
      const card = V.byId("view-home");
      if (card) {
        bedButton = V.button("secondary view-bed-toggle", "", function () {
          bed = !bed;
          V.write(BED_KEY, bed ? "1" : "0");
          showBed();
          drawBedCard(V.state());
        });
        card.appendChild(bedButton);
      }
      const dockBox = V.byId("actions-dock");
      if (dockBox) {
        bedCard = V.el("div");
        bedCard.id = "view-bed-card";
        bedCard.setAttribute("role", "group");
        bedCard.setAttribute("aria-label", "Bed-time suggestion");
        const actions = V.byId("actions");
        dockBox.insertBefore(bedCard, actions && actions.parentNode === dockBox ? actions : null);
      }
    },
    update: function (state) { showBed(); drawBedCard(state); },
    leave: function () { document.documentElement.removeAttribute("data-bedtime"); },
  });

  // ---- R4-AFMO-10: long-press a past run (or its Lessons button) for its three biggest lessons -----------
  let sheet = null;
  let sheetFrom = null;

  function closeLessons() {
    if (!sheet || sheet.hidden) return;
    sheet.hidden = true;
    if (sheetFrom && document.contains(sheetFrom)) sheetFrom.focus({ preventScroll: true });
  }

  function runOf(card) {
    const button = card.querySelector("[data-run]");
    return button ? Number(button.getAttribute("data-run")) : null;
  }

  function openLessons(run, from) {
    const lessons = JSON.parse(V.call("run_lessons", run) || "[]");
    if (!sheet) {
      sheet = V.el("div");
      sheet.id = "view-lessons";
      sheet.setAttribute("role", "dialog");
      sheet.setAttribute("aria-modal", "true");
      sheet.setAttribute("aria-labelledby", "view-lessons-title");
      // Window capture: Escape closes this sheet only, before the game closes the Past Runs panel under it.
      window.addEventListener("keydown", function (event) {
        if (sheet.hidden) return;
        if (event.key === "Escape") { event.preventDefault(); event.stopImmediatePropagation(); closeLessons(); }
        else if (event.key === "Tab") { event.preventDefault(); sheet.querySelector("button").focus(); } // one control
      }, true);
      sheet.addEventListener("click", function (event) { if (event.target === sheet) closeLessons(); });
      document.body.appendChild(sheet);
    }
    sheetFrom = from;
    sheet.textContent = "";
    const panel = V.el("div", "view-lessons-panel");
    const title = V.el("h2", "", "Lessons of run #" + run);
    title.id = "view-lessons-title";
    panel.appendChild(title);
    if (!lessons.length) panel.appendChild(V.el("p", "", "This run has no event record to learn from."));
    lessons.forEach(function (lesson) {
      panel.appendChild(V.el("h3", "", lesson.title));
      panel.appendChild(V.el("p", "", lesson.text));
    });
    const close = V.button("secondary", "Close", closeLessons);
    panel.appendChild(close);
    sheet.appendChild(panel);
    sheet.hidden = false;
    close.focus({ preventScroll: true });
  }

  // Past run cards are redrawn by the game, so each new one gets its Lessons button as it appears.
  function addLessonButtons() {
    document.querySelectorAll("#past-runs-list .past-run-card").forEach(function (card) {
      const run = runOf(card);
      if (run === null || card.querySelector(".view-lessons-open")) return;
      const open = V.button("secondary view-lessons-open", "Lessons (or hold the card)", function () { openLessons(run, open); });
      card.appendChild(open);
    });
  }

  parts.push({
    build: function () {
      const list = V.byId("past-runs-list");
      if (!list) return;
      new MutationObserver(addLessonButtons).observe(list, { childList: true, subtree: true });
      let timer = null;
      let start = null;
      let held = false;
      const stop = function () { clearTimeout(timer); timer = null; };
      list.addEventListener("pointerdown", function (event) {
        const card = event.target.closest(".past-run-card");
        held = false;
        stop();
        if (!card || !media.matches || event.target.closest("button, a, input, textarea, select, summary")) return;
        const run = runOf(card);
        if (run === null) return;
        start = { x: event.clientX, y: event.clientY };
        timer = setTimeout(function () {
          held = true;
          openLessons(run, card.querySelector(".view-lessons-open"));
        }, 550);
      });
      list.addEventListener("pointermove", function (event) {
        if (timer && Math.hypot(event.clientX - start.x, event.clientY - start.y) > 10) stop(); // that is a scroll
      });
      ["pointerup", "pointercancel"].forEach(function (name) {
        document.addEventListener(name, function () {
          stop();
          // Lifting the finger moves focus to what was held; the open sheet takes it back.
          if (held) setTimeout(function () { const close = sheet && sheet.querySelector("button"); if (close) close.focus({ preventScroll: true }); }, 60);
        }, true);
      });
      // A new touch ends the "just held" state, so a later tap is never swallowed.
      document.addEventListener("pointerdown", function () { held = false; }, true);
      // The finger lifting after a long press must not also tap what now sits under it.
      document.addEventListener("click", function (event) {
        if (held) { held = false; event.preventDefault(); event.stopPropagation(); }
      }, true);
      list.addEventListener("contextmenu", function (event) {
        if (media.matches && event.target.closest(".past-run-card") && !event.target.closest("a, input, textarea")) event.preventDefault();
      });
    },
    update: addLessonButtons,
  });

  V.onUpdate(start);
})();
