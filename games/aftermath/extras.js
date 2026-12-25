/* R4-PA: the "More to do" panel. A small goals strip sits at the top of the status column; the rest opens in one
   dialog with tabs. All rules are in aftermath_extras.py; this file only draws and calls them. */
(function () {
  "use strict";
  const link = document.createElement("link");
  link.rel = "stylesheet";
  link.href = "extras.css";
  document.head.appendChild(link);

  const V = window.AftermathViews;
  const status = document.getElementById("status");
  if (!V || !status) return;
  const el = V.el, button = V.button;

  let state = null;
  let current = null;
  let opener = null;
  const tabs = [];

  const strip = el("div", "af-goals");
  strip.id = "af-goals";
  status.insertBefore(strip, status.firstChild);

  const overlay = el("div", "af-more-overlay");
  overlay.hidden = true;
  const dialog = el("div", "af-more");
  dialog.id = "af-more";
  dialog.setAttribute("role", "dialog");
  dialog.setAttribute("aria-modal", "true");
  dialog.setAttribute("aria-label", "More to do");
  const head = el("div", "af-more-head");
  head.appendChild(el("h2", "", "More to do"));
  head.appendChild(button("secondary af-more-close", "Close", close));
  const tabBar = el("div", "af-more-tabs");
  tabBar.setAttribute("role", "tablist");
  const body = el("div", "af-more-body");
  body.setAttribute("role", "tabpanel");
  const say = el("p", "af-more-say");
  say.setAttribute("role", "status");
  say.setAttribute("aria-live", "polite");
  dialog.append(head, tabBar, say, body);
  overlay.appendChild(dialog);
  document.body.appendChild(overlay);

  const api = {
    // tab = {id, label, draw(body, state)}; label may change with the state (badge(state) returns extra text).
    addTab: function (tab) { tabs.push(tab); },
    open: open,
    say: function (text) { say.textContent = text || ""; },
    refresh: refresh,
    state: function () { return state; },
    // Run one Python action (it returns a JSON {ok, text}), show its words and redraw.
    act: function (name) {
      const raw = V.call.apply(V, arguments);
      if (!raw) return null;
      const result = JSON.parse(raw);
      api.say(result.text);
      refresh();
      return result;
    },
  };
  window.AftermathExtras = api;

  function open(tabId) {
    if (overlay.hidden) opener = document.activeElement;
    current = tabId || current || (tabs[0] && tabs[0].id);
    overlay.hidden = false;
    api.say("");
    draw();
    const selected = tabBar.querySelector('[aria-selected="true"]');
    if (selected) selected.focus();
  }

  function close() {
    overlay.hidden = true;
    if (opener && opener.focus) opener.focus();
  }

  overlay.addEventListener("click", function (event) { if (event.target === overlay) close(); });
  // On the window, so it runs before the Desktop page's "Escape opens the Menu" handler, which is told to stand down.
  window.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && !overlay.hidden) { event.__pcMenuOpened = true; event.stopPropagation(); close(); }
  }, true);
  overlay.addEventListener("keydown", function (event) {
    event.stopPropagation(); // the game's own hotkeys wait while this panel is open
    if (event.key === "Escape") { close(); return; }
    if (event.key !== "Tab") return;
    const nodes = Array.prototype.filter.call(
      dialog.querySelectorAll("button, [href], input, select, summary, [tabindex]:not([tabindex='-1'])"),
      function (n) { return !n.disabled && n.getClientRects().length > 0; });
    if (!nodes.length) return;
    const first = nodes[0], last = nodes[nodes.length - 1];
    if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
    else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
  });

  function drawStrip() {
    strip.textContent = "";
    state.goals.forEach(function (goal) {
      const item = el("button", "af-goal" + (goal.done ? " af-goal--done" : ""));
      item.type = "button";
      item.title = goal.next;
      item.setAttribute("aria-label", goal.label + " goal: level " + goal.level + " of " + goal.of
        + ". Unlocks " + goal.reward + ". " + goal.next);
      item.appendChild(el("span", "af-goal-name", goal.label + " " + goal.level + "/" + goal.of));
      item.appendChild(el("span", "af-goal-reward", (goal.done ? "✓ " : "→ ") + goal.reward));
      const bar = el("span", "af-goal-bar");
      bar.style.setProperty("--fill", Math.round(100 * goal.level / goal.of) + "%");
      item.appendChild(bar);
      item.addEventListener("click", function () { open("goals"); });
      strip.appendChild(item);
    });
    const more = button("secondary af-more-open", "More to do", function () { open(); });
    strip.appendChild(more);
    if (state.clinic && state.clinic.open) {
      strip.appendChild(button("secondary af-more-open", "Field clinic is open", function () { open("clinic"); }));
    }
  }

  function draw() {
    if (overlay.hidden || !state) return;
    const focusKey = document.activeElement && dialog.contains(document.activeElement)
      ? document.activeElement.getAttribute("data-key") : null;
    tabBar.textContent = "";
    tabs.forEach(function (tab) {
      const node = button("secondary af-tab", tab.label + (tab.badge ? tab.badge(state) : ""), function () {
        current = tab.id;
        api.say("");
        draw();
        const again = tabBar.querySelector('[aria-selected="true"]');
        if (again) again.focus();
      });
      node.setAttribute("role", "tab");
      node.setAttribute("aria-selected", String(tab.id === current));
      tabBar.appendChild(node);
    });
    body.textContent = "";
    const active = tabs.find(function (t) { return t.id === current; });
    if (active) active.draw(body, state);
    if (focusKey) {
      const node = dialog.querySelector('[data-key="' + focusKey + '"]');
      if (node && !node.disabled) node.focus();
    }
  }

  function refresh() {
    V.call("keep_marathon");
    const raw = V.call("extras_state");
    if (!raw) return;
    state = JSON.parse(raw);
    drawStrip();
    draw();
  }

  api.addTab({
    id: "goals",
    label: "Goals",
    draw: function (host, data) {
      host.appendChild(el("p", "", "Three goals, in any order. Each skill you own counts one level, and so does each rank it earns by being used."));
      const list = el("ul", "af-list");
      data.goals.forEach(function (goal) {
        const row = el("li", "");
        row.appendChild(el("strong", "", goal.label + ": level " + goal.level + " of " + goal.of + " (" + goal.reward + ")"));
        row.appendChild(el("span", "", goal.next));
        list.appendChild(row);
      });
      host.appendChild(list);
    },
  });

  // Low-poly keepsakes: flat polygons only, drawn once per shelf.
  const KEEPSAKE_ART = {
    flood: [["#7a5a3a", "22,6 26,6 27,42 21,42"], ["#e8e2d0", "22,14 26,14 26,17 22,17"], ["#e8e2d0", "22,24 26,24 26,27 22,27"], ["#4a86c8", "6,38 16,34 26,39 36,34 42,38 42,44 6,44"]],
    heatwave: [["#e07a4a", "24,34 6,18 14,10"], ["#f0a060", "24,34 14,10 24,7"], ["#e07a4a", "24,34 24,7 34,10"], ["#f0a060", "24,34 34,10 42,18"], ["#8a5a3a", "22,34 26,34 25,43 23,43"]],
    storm: [["#8c98a8", "23,14 25,14 25,44 23,44"], ["#c9a24a", "6,18 30,10 30,22"], ["#e0c060", "30,15 42,9 39,17 44,23"]],
    supply_chain: [["#a8743c", "8,18 24,10 40,18 24,26"], ["#8a5c2c", "8,18 24,26 24,44 8,36"], ["#704a24", "40,18 24,26 24,44 40,36"]],
    infrastructure_failure: [["#5a6478", "18,10 30,10 34,16 14,16"], ["#ffd56a", "16,16 32,16 34,36 14,36"], ["#fff0b8", "21,20 27,20 28,32 20,32"], ["#5a6478", "13,36 35,36 31,43 17,43"]],
    civil_unrest: [["#c9a24a", "24,8 33,18 37,34 11,34 15,18"], ["#e0c060", "24,8 24,34 15,34 18,18"], ["#8a6a2a", "8,34 40,34 40,38 8,38"], ["#8a6a2a", "21,38 27,38 24,44"]],
    heat_mortality: [["#d8dde8", "24,6 40,15 40,33 24,42 8,33 8,15"], ["#aab4c8", "24,6 24,24 8,15"], ["#2a3040", "23,12 25,12 25,25 23,25"], ["#2a3040", "24,23 34,29 33,31 23,25"]],
  };
  function art(id, owned) {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("viewBox", "0 0 48 48");
    svg.setAttribute("aria-hidden", "true");
    svg.setAttribute("class", "af-art" + (owned ? "" : " af-art--missing"));
    (KEEPSAKE_ART[id] || []).forEach(function (part) {
      const shape = document.createElementNS(ns, "polygon");
      shape.setAttribute("points", part[1]);
      shape.setAttribute("fill", owned ? part[0] : "#3a4354");
      svg.appendChild(shape);
    });
    return svg;
  }

  api.addTab({
    id: "cabinet",
    label: "Keepsakes",
    badge: function (data) { return " " + data.cabinet.percent + "%"; },
    draw: function (host, data) {
      const c = data.cabinet;
      host.appendChild(el("p", "", "Memento Cabinet: " + c.owned + " of " + c.of + " (" + c.percent + "%). Each kind of event you come through leaves one."));
      const shelf = el("ul", "af-shelf");
      c.items.forEach(function (item) {
        const slot = el("li", item.owned ? "" : "af-slot--empty");
        slot.appendChild(art(item.id, item.owned));
        slot.appendChild(el("strong", "", item.owned ? item.name : "Empty shelf"));
        slot.appendChild(el("span", "", item.owned ? item.story : "Left by: " + item.event
          + (item.id === "heat_mortality" ? " (Heat season scenario)" : "")));
        shelf.appendChild(slot);
      });
      host.appendChild(shelf);
    },
  });

  // The Night After: 12 low-poly houses with four windows each. Lit windows are households that came through safe.
  function shape(svg, tag, attributes) {
    const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
    Object.keys(attributes).forEach(function (key) { node.setAttribute(key, attributes[key]); });
    svg.appendChild(node);
    return node;
  }
  function nightScene(night) {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 300 170");
    svg.setAttribute("class", "af-night");
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", night.text);
    const has = function (id) { return night.touches.indexOf(id) >= 0; };
    shape(svg, "rect", { width: 300, height: 170, fill: "#070b14" });
    if (has("weather")) {
      shape(svg, "polygon", { points: "0,20 60,6 130,26 210,4 300,22 300,34 210,18 130,40 60,20 0,36", fill: "#2f9c86", opacity: 0.55 });
      shape(svg, "polygon", { points: "20,34 90,22 160,42 250,18 300,32 300,40 250,28 160,54 90,34 20,46", fill: "#6a58b8", opacity: 0.45 });
    }
    shape(svg, "polygon", { points: "246,14 254,18 256,27 250,33 241,30 239,21", fill: "#d8dde8" });
    shape(svg, "polygon", { points: "0,110 70,84 140,108 220,80 300,104 300,170 0,170", fill: "#111a2a" });
    // Windows light in a fixed scattered order, so the same result always looks the same.
    for (let house = 0; house < 12; house += 1) {
      const col = house % 6, row = Math.floor(house / 6);
      const x = 12 + col * 47 + row * 8, y = 82 + row * 46;
      shape(svg, "polygon", { points: (x - 2) + "," + y + " " + (x + 17) + "," + (y - 14) + " " + (x + 36) + "," + y, fill: "#2a3550" });
      shape(svg, "rect", { x: x, y: y, width: 34, height: 28, fill: "#1b2438" });
      for (let w = 0; w < 4; w += 1) {
        const order = ((house * 4 + w) * 29) % night.households;
        shape(svg, "rect", { x: x + 4 + (w % 2) * 16, y: y + 4 + Math.floor(w / 2) * 12, width: 10, height: 8,
          fill: order < night.lit ? "#ffd77a" : "#0b101b", "class": order < night.lit ? "af-lit" : "af-dark" });
      }
    }
    if (has("community")) {
      shape(svg, "path", { d: "M0 128 Q75 146 150 128 T300 128", fill: "none", stroke: "#5a6a84", "stroke-width": 1 });
      for (let i = 0; i < 11; i += 1) {
        const lx = 14 + i * 27, ly = 131 + (i % 2) * 6 - (i % 3);
        shape(svg, "polygon", { points: lx + "," + ly + " " + (lx + 5) + "," + (ly + 5) + " " + lx + "," + (ly + 11) + " " + (lx - 5) + "," + (ly + 5), fill: "#ff9a5a" });
      }
    }
    if (has("building")) {
      shape(svg, "polygon", { points: "262,168 262,148 278,136 294,148 294,168", fill: "#1f5a52", stroke: "#9fe0c8", "stroke-width": 1.5 });
      shape(svg, "polygon", { points: "278,136 278,168 262,168 262,148", fill: "#2c7a6c" });
    }
    return svg;
  }

  api.addTab({
    id: "night",
    label: "Night After",
    draw: function (host, data) {
      host.appendChild(nightScene(data.night));
      host.appendChild(el("p", "", data.night.text));
      if (!data.night.touches.length) host.appendChild(el("p", "", "Finish a goal to add an aurora, a lantern parade or a greenhouse to this view."));
    },
  });

  // Relief convoys: pick a town, pick an amount, confirm.
  let town = "ridgeway";
  let pendingAmount = null;
  api.addTab({
    id: "convoys",
    label: "Neighbours",
    draw: function (host, data) {
      const c = data.convoys;
      host.appendChild(el("p", "", "Send some of your resources to a neighbour. A later run gets a quarter more back. You only lose what you choose to give."));
      if (c.note) host.appendChild(el("p", "", c.note));
      const towns = el("div", "af-row");
      c.towns.forEach(function (t) {
        const node = button("secondary af-tab", t.name + " · given " + t.given + " · homes strengthened " + t.level, function () { town = t.id; pendingAmount = null; draw(); });
        node.setAttribute("aria-selected", String(town === t.id));
        node.setAttribute("data-key", "town-" + t.id);
        towns.appendChild(node);
      });
      host.appendChild(towns);
      const row = el("div", "af-row");
      c.amounts.forEach(function (a) {
        const asked = pendingAmount === a.amount;
        const node = button("secondary", asked ? "Confirm: send " + a.amount : "Send " + a.amount + " (get " + a.back + " back)", function () {
          if (pendingAmount !== a.amount) { pendingAmount = a.amount; draw(); return; }
          pendingAmount = null;
          api.act("send_convoy", town, a.amount);
        });
        node.disabled = !a.affordable;
        node.setAttribute("data-key", "send-" + a.amount);
        row.appendChild(node);
      });
      host.appendChild(row);
      if (c.block) host.appendChild(el("p", "", c.block));
    },
  });

  // Field clinic: one choice per neighbour, and the shelf has to cover them all.
  let clinicKey = null;
  let picks = [];
  api.addTab({
    id: "clinic",
    label: "Clinic",
    badge: function (data) { return data.clinic.open ? " (open)" : ""; },
    draw: function (host, data) {
      const c = data.clinic;
      host.appendChild(el("p", "", "Neighbours helped so far: " + c.helped + "."));
      if (!c.open) {
        host.appendChild(el("p", "", "The field clinic opens after a heatwave or a heat-health emergency."));
        return;
      }
      if (clinicKey !== c.key) { clinicKey = c.key; picks = c.cases.map(function () { return -1; }); }
      const used = {};
      c.cases.forEach(function (one, i) {
        if (picks[i] >= 0) one.options[picks[i]].forEach(function (item) { used[item] = (used[item] || 0) + 1; });
      });
      host.appendChild(el("p", "", "On the shelf: " + c.shelf.map(function (s) {
        return s.name + " " + (used[s.id] || 0) + "/" + s.count;
      }).join(", ") + " (used/held)." + (c.recovers ? " A good plan recovers " + c.recovers + " resources." : "")));
      const list = el("ul", "af-list");
      c.cases.forEach(function (one, i) {
        const row = el("li", "");
        row.appendChild(el("strong", "", one.name + ": " + one.sign));
        const choices = el("div", "af-row");
        one.options.forEach(function (items, option) {
          const words = items.map(function (item) { return c.names[item]; }).join(" + ");
          const node = button("secondary af-tab", words, function () { picks[i] = option; api.say(""); draw(); });
          node.setAttribute("aria-pressed", String(picks[i] === option));
          node.setAttribute("aria-selected", String(picks[i] === option));
          node.setAttribute("data-key", "case-" + i + "-" + option);
          choices.appendChild(node);
        });
        row.appendChild(choices);
        list.appendChild(row);
      });
      host.appendChild(list);
      const go = button("", "Try this plan", function () { api.act("solve_clinic", JSON.stringify(picks)); });
      go.disabled = picks.indexOf(-1) >= 0;
      go.setAttribute("data-key", "clinic-go");
      host.appendChild(go);
    },
  });

  // Marathon: forty events, kept in this browser after every change.
  let confirmResume = false;
  api.addTab({
    id: "marathon",
    label: "Marathon",
    draw: function (host, data) {
      const m = data.marathon;
      host.appendChild(el("p", "", m.events + " events on one long timeline, with every kind of shock. No clock, and it is kept as you go. It gives at most 30 knowledge."));
      host.appendChild(el("p", "", "Marathons finished: " + m.finished + (m.finished ? ", best " + m.best + " resources." : ".")));
      if (m.running) host.appendChild(el("p", "", "You are on event " + (m.at + 1) + " of " + m.events + ". Close this and carry on whenever you like."));
      if (m.resume !== null) {
        const node = button("secondary", confirmResume ? "Confirm: replace this run" : "Resume marathon (" + m.resume + " of " + m.events + " done)", function () {
          if (!confirmResume) { confirmResume = true; draw(); return; }
          confirmResume = false;
          api.act("resume_marathon");
        });
        node.setAttribute("data-key", "marathon-resume");
        host.appendChild(node);
      }
      if (!m.running) {
        const start = button("", "Start a marathon", function () { api.act("start_marathon"); });
        start.disabled = !m.can_start;
        start.setAttribute("data-key", "marathon-start");
        host.appendChild(start);
        if (!m.can_start) host.appendChild(el("p", "", "A marathon starts between runs."));
      }
    },
  });

  V.onUpdate(function () { refresh(); });
  refresh();
})();
