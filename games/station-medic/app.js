/* Station Medic view: glue only. The engine (game.py and its modules) holds every rule; this file draws what handle() returns
   and forwards what the player does. No game logic lives here. */
(function () {
  "use strict";
  var ENGINE_MODULES = ["lexicon.py", "cast.py", "shift.py", "solver.py", "casekit.py", "cases_1.py", "cases_index.py", "cases.py", "progress.py", "codex.py", "achievements.py", "render.py", "hints.py", "info.py"];
  // chapters 2 to 8 (cases_2.py to cases_8.py) are lazy packs: modules.json + shared/lazy-packs.js, loaded the first time they are opened
  var STORE_KEY = "station-medic:state";
  var DIFF_GAME = "station-medic";
  var DIFF_TEXT = {
    easy: "The first hint press opens the nudge and the hint together, and each seal allows one more point of cost (a Clean seal at a cost of 1 or less).",
    normal: "The game as designed: a Clean seal needs no cost, Steady allows 1 or 2.",
    hard: "No answer step (nudge and hint only), and the seals are tighter (Steady allows only 1). Hard seals are kept on their own record, so your Normal seals never change.",
  };
  var BACKUP_KEY = "station-medic:state-backup";

  var $ = function (id) { return document.getElementById(id); };
  var engine = null;
  var view = null;
  var shiftId = null;
  var sel = 0;

  function lsGet(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function lsSet(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* convenience only */ } }
  function setText(node, text) { if (node.textContent !== text) node.textContent = text; }
  function announce(text) {
    var live = $("announce");
    live.textContent = "";
    setTimeout(function () { live.textContent = text; }, 40);
  }
  function el(tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  }
  function showToast(text) {
    var t = $("toast");
    t.textContent = text;
    t.classList.toggle("on", Boolean(text));
  }
  function plural(n, one, many) { return n + " " + (n === 1 ? one : many); }
  // R4-SMMO-3: a soft buzz for a clean cure and a gentle double buzz when a cost is added, on phones that allow it. It is
  // part of the Effects switch and stays off under reduced motion; nothing is shown or changed on screen.
  function buzz(kind) {
    var root = document.documentElement;
    if (!navigator.vibrate || root.getAttribute("data-reduced-motion") === "true" || root.getAttribute("data-effects") === "off") return;
    try { navigator.vibrate(kind === "cost" ? [18, 90, 18] : [30]); } catch (e) { /* a browser that refuses is fine */ }
  }

  // ---- panels --------------------------------------------------------------------------------------
  function wirePanelToggle(buttonId, panelId) {
    $(buttonId).addEventListener("click", function () {
      $(panelId).hidden = !$(panelId).hidden;
      $(buttonId).setAttribute("aria-expanded", String(!$(panelId).hidden));
    });
  }
  function renderAbout() {
    var about = view.about;
    if (!about || $("pledge-list").dataset.done) return;
    $("pledge-list").dataset.done = "1";
    setText($("info-page-framing"), about.framing);
    setText($("info-page-notice"), about.notice);
    setText($("pledge-heading"), about.pledge_heading);
    setText($("how-heading"), about.how_heading);
    about.pledge.forEach(function (line) { $("pledge-list").appendChild(el("li", null, line)); });
    about.how.forEach(function (line) { $("how-list").appendChild(el("li", null, line)); });
  }
  function renderChangelog(entries) {
    var holder = $("changelog-entries");
    holder.textContent = "";
    entries.forEach(function (entry) {
      var row = el("article", "changelog-entry");
      row.appendChild(el("div", "changelog-date", entry.date));
      row.appendChild(el("p", "changelog-text", entry.entry));
      holder.appendChild(row);
    });
    document.querySelector("#changelog-toggle-button .btn-long").textContent = "What's New (" + entries.length + ")";
  }
  function loadChangelog() {
    return fetch("changelog.json").then(function (r) { return r.text(); }).then(function (text) {
      window.CHANGELOG_JSON = text;
      var data = JSON.parse(text);
      var list = Array.isArray(data) ? data : (data && data.changelog) || [];
      renderChangelog(list.slice().sort(function (a, b) { return a.date < b.date ? 1 : -1; }));
    }).catch(function () { renderChangelog([]); });
  }

  // ---- stats ---------------------------------------------------------------------------------------
  function bumpStat(id, value) {
    var node = $(id);
    var next = String(value);
    if (node.textContent === next) return;
    var had = node.dataset.seen === "1";
    node.textContent = next;
    node.dataset.seen = "1";
    if (had) {
      node.classList.remove("bump");
      void node.offsetWidth;
      node.classList.add("bump");
    }
  }
  function renderStats() {
    var t = view.totals;
    bumpStat("stat-shifts", t.done + "/" + t.shifts);
    bumpStat("stat-clean", t.clean);
    bumpStat("stat-patients", t.patients);
    bumpStat("stat-records", view.record.found + "/" + view.record.total);
    bumpStat("stat-scans", view.tally.scans);
    bumpStat("stat-treats", view.tally.treats);
    bumpStat("stat-restores", view.tally.restores);
    bumpStat("stat-borrows", view.tally.borrows);
    bumpStat("stat-hints", view.tally.hints);
    bumpStat("stat-comforts", view.tally.comforts);
    bumpStat("stat-steady", t.steady);
    bumpStat("stat-rough", t.rough);
  }
  // ---- Ironman (QI-53, shared/ironman.js): the page keeps the switch, the engine holds the rule and the badges ----
  var IRON_GAME = "station-medic", ironSwitch = null;
  function ironOn() { return Boolean(window.NoyvjIronman && window.NoyvjIronman.isOn(IRON_GAME)); }
  function sendIronman() { return send({ action: "ironman", on: ironOn() }); }
  // wraps every restore and step back: says why when the switch is on, and lets the engine say why on an Ironman shift
  function unlessIron(go) {
    function run() { if (view && view.ironman.locked && !ironOn()) send({ action: "restore" }); else go(); }
    if (window.NoyvjIronman) window.NoyvjIronman.guard(IRON_GAME, run);
    else run();
  }
  function wireIronman() {
    if (!window.NoyvjIronman) return;
    ironSwitch = window.NoyvjIronman.mount("#ironman-slot", {
      game: IRON_GAME,
      explain: "Here: no Undo, no Restore and no 'Do it for me' on a shift you start with it on. Finish that shift Clean to earn its Ironman badge. A rough finish is still a finish.",
      canChange: function () { return !view || view.ironman.can_change; },
      onChange: function () { sendIronman(); }
    });
  }
  function renderIronman() {
    var i = view.ironman;
    var holder = $("iron-line");
    holder.textContent = "";
    if (i.badge) {
      holder.appendChild(window.NoyvjIronman ? window.NoyvjIronman.badge(IRON_GAME, { name: "Ironman" }) : el("span", null, "Ironman"));
      holder.appendChild(document.createTextNode(" earned on this shift. "));
    }
    if (i.attempt) holder.appendChild(document.createTextNode("This shift is an Ironman run: it cannot be undone. "));
    if (i.count) holder.appendChild(document.createTextNode("Ironman badges: " + i.count + " of " + i.of + "."));
    holder.hidden = !holder.childNodes.length;
    if (ironSwitch) ironSwitch.refresh();
  }

  function sealNode(name) {
    return el("span", "seal seal-" + name.toLowerCase(), name);
  }

  // ---- the ward ----------------------------------------------------------------------------------------
  function statusOf(p) {
    if (p.closed) return "Settled";
    var bits = [];
    if (p.iso) bits.push("Cold room");
    if (p.steady === 1) bits.push("Steadied");
    if (p.steady === 2) bits.push("Tally helping");
    if (p.shaking && !p.steady) bits.push("Shaking");
    if (p.risky && !p.iso) bits.push("Flecks");
    return bits.length ? bits.join(", ") : "Waiting";
  }
  function renderShiftHead() {
    var s = view.shift;
    setText($("shift-chapter"), s.chapter + " · shift " + s.number + " of " + s.of + (s.best ? " · best seal" + (view.difficulty === "normal" ? "" : " on " + (view.difficulty === "easy" ? "Easy" : "Hard")) + ": " + s.best_name : ""));
    setText($("shift-heading"), s.title);
    setText($("shift-intro"), s.intro);
    if ($("scene-holder").dataset.sig !== s.id) {
      $("scene-holder").dataset.sig = s.id;
      $("scene-holder").innerHTML = s.scene;
    }
    var open = view.patients.filter(function (p) { return !p.closed; }).length;
    setText($("ward-count"), "(" + open + " waiting, " + (view.patients.length - open) + " settled)");
    var cost = s.cost;
    setText($("cost-line"), "Cost so far: " + cost + (cost === 0 ? " (clean so far)" : " (" + s.grade_now_name.toLowerCase() + ")"));
  }
  // the shelf letters of every scan or treatment this patient can have right now (the Desktop supply tray previews it)
  function usableGlyphs(p) {
    var out = [];
    if (p.closed) return out;
    view.cabinet.tests.forEach(function (t) { var a = p.actions.scan[t.t]; if (a && a.ok && out.indexOf(t.glyph) === -1) out.push(t.glyph); });
    view.cabinet.tx.forEach(function (x) { var a = p.actions.treat[x.x]; if (a && a.ok && out.indexOf(x.glyph) === -1) out.push(x.glyph); });
    return out;
  }
  // looking at a patient redraws the bedside, the cards and the sheet (the sheet dims what cannot fit them); the Desktop extras
  // (pc.js) listen for the event to redraw their own parts
  function selectPatient(i) {
    sel = i;
    renderBedside(); renderPatients(); renderSheet();
    document.dispatchEvent(new CustomEvent("station-medic-rendered"));
  }
  window.stationMedicSelect = function (i) { if (view && view.patients[i]) selectPatient(i); };
  function renderPatients() {
    var holder = $("patients");
    if (sel >= view.patients.length) sel = 0;
    var sig = view.patients.map(function (p) { return [p.i, p.closed, p.iso, p.steady, sel === p.i, usableGlyphs(p).join("")].join(":"); }).join("|") + shiftId;
    if (holder.dataset.sig === sig) return;
    holder.dataset.sig = sig;
    holder.textContent = "";
    view.patients.forEach(function (p) {
      var b = el("button", "patient" + (p.closed ? " settled" : ""));
      b.type = "button";
      b.dataset.testid = "station-medic-patient-" + p.i;
      b.dataset.patientId = p.i;
      b.dataset.usable = usableGlyphs(p).join("");
      b.setAttribute("aria-pressed", String(p.i === sel));
      var portrait = el("span");
      portrait.innerHTML = p.portrait;
      b.appendChild(portrait);
      b.appendChild(el("span", "pname", p.first));
      b.appendChild(el("span", "pstatus", statusOf(p)));
      b.setAttribute("aria-label", p.name + ", " + p.role + ". " + statusOf(p) + (p.i === sel ? ". Looking at them now." : ""));
      b.addEventListener("click", function () { selectPatient(p.i); applyPicked(p.i); });
      b.addEventListener("dragover", function (e) { if (pickedItem !== null) e.preventDefault(); });
      b.addEventListener("drop", function (e) {
        if (pickedItem === null) return;
        e.preventDefault();
        selectPatient(p.i);
        applyPicked(p.i);
      });
      holder.appendChild(b);
    });
  }
  function actButton(letter, label, extra, ok, why, handler, testid) {
    var b = el("button", ok ? "" : "unavailable");
    b.type = "button";
    b.dataset.testid = testid;
    if (letter) b.appendChild(el("span", "letter", letter));
    b.appendChild(document.createTextNode(label));
    if (extra) b.appendChild(el("span", "left", extra));
    if (!ok) { b.setAttribute("aria-disabled", "true"); b.title = why; }
    b.setAttribute("aria-label", label + (extra ? " " + extra : "") + (ok ? "" : ". Not available: " + why));
    b.addEventListener("click", handler);
    return b;
  }
  // R4-SMMO-6: each sign is a large tappable chip; pressing it lists the conditions on today's sheet that carry it
  var openSign = null;
  function renderSignInfo() {
    var info = $("sign-conditions");
    var p = view.patients[sel];
    var has = openSign !== null && p && p.signs.some(function (sg) { return sg.name === openSign; });
    if (!has) openSign = null;
    document.querySelectorAll("#bedside-signs .sign-chip").forEach(function (chip) { chip.setAttribute("aria-pressed", String(chip.textContent === openSign)); });
    info.hidden = !has;
    if (!has) { info.textContent = ""; return; }
    var names = view.sheet.filter(function (c) { return c.signs.indexOf(openSign) !== -1; }).map(function (c) { return c.name; });
    setText(info, openSign + " is carried by: " + (names.length ? names.join(", ") : "nothing on today's sheet") + ".");
  }
  function renderBedside() {
    var p = view.patients[sel];
    if (!p) return;
    $("bedside-portrait").innerHTML = p.portrait;
    setText($("bedside-name"), p.name + " · " + statusOf(p));
    setText($("bedside-role"), p.role);
    setText($("bedside-say"), "“" + p.say + "”");
    var signs = $("bedside-signs");
    signs.textContent = "";
    p.signs.forEach(function (sg) {
      var li = el("li");
      var chip = el("button", "sign-chip", sg.name);
      chip.type = "button";
      chip.setAttribute("aria-pressed", String(openSign === sg.name));
      chip.setAttribute("aria-label", sg.name + ". Press to list the conditions that carry this sign.");
      chip.addEventListener("click", function () { openSign = openSign === sg.name ? null : sg.name; renderSignInfo(); });
      li.appendChild(chip);
      signs.appendChild(li);
    });
    renderSignInfo();
    var notes = $("bedside-notes");
    notes.textContent = "";
    p.notes.forEach(function (n) { notes.appendChild(el("li", null, n)); });

    renderNotesBanner(p);
    var readings = $("bedside-readings");
    readings.textContent = "";
    if (!p.readings.length) readings.appendChild(el("li", "unknown", "No scans on this shift."));
    p.readings.forEach(function (r) {
      var text = r.test + ": " + (r.state === "unknown" ? "not run" : r.state === "positive" ? r.positive : "nothing");
      var rli = el("li", r.state, text);
      rli.dataset.scan = r.test + " " + r.positive;     // the same wording the sheet lists under "Scans" (the Desktop hover matches on it)
      readings.appendChild(rli);
    });
    setText($("bedside-certain"), p.matches.length === 1 ? "(only one fits)" : "(" + p.matches.length + " fit)");
    var matches = $("bedside-matches");
    matches.textContent = "";
    p.matches.forEach(function (m) { matches.appendChild(el("li", null, m)); });
    var state = p.closed ? p.name + ": " + p.outcome : (p.shaking && !p.steady ? p.first + " is shaking too hard for a scan or a treatment until steadied." : (p.risky && !p.iso ? p.first + " might be catching: the cold room first." : ""));
    setText($("bedside-state"), state);
    var cab = view.cabinet;
    var scanRow = $("scan-row"), treatRow = $("treat-row"), careRow = $("care-row");
    scanRow.textContent = ""; treatRow.textContent = ""; careRow.textContent = "";
    $("bedside-actions").hidden = p.closed;
    if (p.closed) return;
    if (!cab.tests.length) scanRow.appendChild(el("span", "note", "No scans on this shift."));
    cab.tests.forEach(function (t) {
      var a = p.actions.scan[t.t];
      var left = shelfCount(t.item);
      scanRow.appendChild(actButton(t.glyph, t.name, "(" + left + " left)", a.ok, a.why, function () { act({ action: "scan", p: p.i, t: t.t }); }, "station-medic-scan-" + t.t));
    });
    cab.tx.forEach(function (x) {
      var a = p.actions.treat[x.x];
      var left = shelfCount(x.item);
      var tags = x.tags.length ? " [" + x.tags.join(", ") + "]" : "";
      treatRow.appendChild(actButton(x.glyph, x.name + tags, "(" + left + " left)", a.ok, a.why, function () { act({ action: "treat", p: p.i, x: x.x }); }, "station-medic-treat-" + x.x));
    });
    var care = p.care;
    if (care.band !== undefined && care.band) careRow.appendChild(actButton("", "Steadying band", "", care.band.ok, care.band.why, function () { act({ action: "band", p: p.i }); }, "station-medic-band"));
    if (care.robot) careRow.appendChild(actButton("", "Ask Tally to steady", "", care.robot.ok, care.robot.why, function () { act({ action: "robot", p: p.i }); }, "station-medic-robot"));
    if (care.isolate) careRow.appendChild(actButton("", "Move to the cold room", "", care.isolate.ok, care.isolate.why, function () { act({ action: "isolate", p: p.i }); }, "station-medic-isolate"));
    if (care.release) careRow.appendChild(actButton("", "Back to the ward", "", care.release.ok, care.release.why, function () { act({ action: "release", p: p.i }); }, "station-medic-release"));
    careRow.appendChild(actButton("", "Comfort care", "(cost 1)", true, "", function () {
      askThen("station-medic-comfort", "Settle " + p.first + " with comfort care now? It costs 1 on this shift's seal." + (view.ironman.locked ? " Ironman is on, so it cannot be undone." : " You can restore the shift afterwards if you change your mind."), "Settle them", function () { act({ action: "comfort", p: p.i }); });
    }, "station-medic-comfort"));
  }
  function shelfCount(itemName) {
    var found = view.cabinet.items.filter(function (i) { return i.name === itemName; })[0];
    return found ? found.count : 0;
  }
  // R4-SMMO-7: on a phone the shelves split into a Scans tab and a Treatments tab, each with the supplies left on it.
  // Wide screens and the Desktop layout keep one list of every shelf (the tabs are hidden there).
  var cabinetTab = "scan";
  function isPc() { return window.NOYVJ_LAYOUT === "pc" || document.documentElement.getAttribute("data-layout") === "pc"; }
  function isPhone() { return !isPc() && Boolean(window.matchMedia && window.matchMedia("(max-width: 600px)").matches); }
  function shelfKinds(cab) {
    var scanItems = {}, treatItems = {};
    cab.tests.forEach(function (t) { scanItems[t.item] = true; });
    cab.tx.forEach(function (x) { treatItems[x.item] = true; });
    return function (item) {
      var scan = Boolean(scanItems[item.name]), treat = Boolean(treatItems[item.name]);
      if (!scan && !treat) treat = true;      // a shelf only the steadying band uses sits with the treatments
      return { scan: scan, treat: treat };
    };
  }
  function ensureCabinetTabs() {
    var tabs = $("cabinet-tabs");
    if (tabs.dataset.built) return tabs;
    tabs.dataset.built = "1";
    tabs.setAttribute("role", "tablist");
    tabs.setAttribute("aria-label", "Supply cabinet");
    [["scan", "Scans"], ["treat", "Treatments"]].forEach(function (pair) {
      var b = el("button", "cabinet-tab", pair[1]);
      b.type = "button";
      b.id = "cabinet-tab-" + pair[0];
      b.dataset.tab = pair[0];
      b.setAttribute("role", "tab");
      b.setAttribute("aria-controls", "cabinet-list");
      b.addEventListener("click", function () { cabinetTab = pair[0]; renderCabinet(); });
      tabs.appendChild(b);
    });
    return tabs;
  }
  // R4-SMMO-2: press a shelf, then a patient, to use it; or drag the shelf onto a patient. Either way the engine is only
  // sent a scan or treat it already offers for that patient; if the shelf can do more than one thing there, the player picks.
  var pickedItem = null;
  function itemByIndex(k) { return view.cabinet.items.filter(function (i) { return i.i === k; })[0]; }
  function shelfNode(i) {
    var picked = pickedItem === i.i;
    var li = el("li", "shelf" + (i.count === 0 ? " empty" : "") + (picked ? " selected" : ""));
    li.dataset.supply = i.glyph;
    li.dataset.item = String(i.i);
    var b = el("button", "shelf-pick");
    b.type = "button";
    b.setAttribute("aria-pressed", String(picked));
    b.setAttribute("aria-label", i.name + ": " + plural(i.count, "left", "left") + " of " + i.start + ". Used for " + i.uses.join(", ") +
      (i.count ? (picked ? ". Picked up: choose a patient." : ". Press to pick it up, then choose a patient.") : ". None left.") + " Press and hold to borrow a spare.");
    b.appendChild(el("span", "letter", i.glyph));
    var body = el("span", "sname", i.name);
    body.appendChild(el("span", "uses", i.uses.join(", ")));
    if (picked) body.appendChild(el("span", "uses picked-note", "Picked up: now choose a patient"));
    b.appendChild(body);
    b.appendChild(el("span", "count", String(i.count)));
    if (i.count > 0) {
      b.draggable = true;
      b.addEventListener("dragstart", function (e) {
        pickedItem = i.i;                       // no re-render here: replacing the dragged node would cancel the drag
        li.classList.add("selected");
        b.setAttribute("aria-pressed", "true");
        if (e.dataTransfer) { e.dataTransfer.effectAllowed = "copy"; e.dataTransfer.setData("text/plain", i.name); }
      });
    }
    b.addEventListener("click", function () { pickShelf(i); });
    li.appendChild(b);
    return li;
  }
  function pickShelf(i) {
    var say;
    if (i.count === 0) say = "The " + i.name + " shelf is empty. If you are short, borrow a spare under Short of something.";
    else if (pickedItem === i.i) { pickedItem = null; say = "Put the " + i.name + " shelf back."; }
    else { pickedItem = i.i; say = "Picked up the " + i.name + " shelf. Now choose a patient."; }
    renderCabinet();
    var again = document.querySelector('#cabinet-list li[data-item="' + i.i + '"] .shelf-pick');
    if (again) again.focus();
    setText($("action-line"), say);
    announce(say);
  }
  function applyPicked(index) {
    if (pickedItem === null) return;
    var item = itemByIndex(pickedItem);
    var p = view.patients[index];
    pickedItem = null;
    if (!item || !p) { renderCabinet(); return; }
    var uses = [];
    if (!p.closed) {
      view.cabinet.tests.forEach(function (t) {
        var a = p.actions.scan[t.t];
        if (t.item === item.name && a && a.ok) uses.push({ action: "scan", p: p.i, t: t.t });
      });
      view.cabinet.tx.forEach(function (x) {
        var a = p.actions.treat[x.x];
        if (x.item === item.name && a && a.ok) uses.push({ action: "treat", p: p.i, x: x.x });
      });
    }
    if (uses.length === 1) { act(uses[0]); return; }
    var say = uses.length ? "The " + item.name + " shelf can do " + uses.length + " things for " + p.first + ": choose one under Scan or Treat below."
      : "Nothing from the " + item.name + " shelf works for " + p.first + " right now.";
    renderCabinet();
    setText($("action-line"), say);
    announce(say);
    if (uses.length) wantActions();
  }
  // the phone keeps Scan, Treat and Care in a bottom drawer (mobile-ward.js), which opens when they are asked for
  function wantActions() { document.dispatchEvent(new CustomEvent("station-medic-want-actions")); }
  function renderCabinet() {
    var cab = view.cabinet;
    var list = $("cabinet-list");
    var tabs = ensureCabinetTabs();
    var phone = isPhone();
    tabs.hidden = !phone;
    var kindOf = shelfKinds(cab);
    var left = { scan: 0, treat: 0 };
    cab.items.forEach(function (i) {
      var k = kindOf(i);
      if (k.scan) left.scan += i.count;
      if (k.treat) left.treat += i.count;
    });
    ["scan", "treat"].forEach(function (name) {
      var b = $("cabinet-tab-" + name);
      setText(b, (name === "scan" ? "Scans" : "Treatments") + " (" + left[name] + " left)");
      b.setAttribute("aria-selected", String(cabinetTab === name));
      b.classList.toggle("active", cabinetTab === name);
    });
    if (phone) list.setAttribute("aria-labelledby", "cabinet-tab-" + cabinetTab);
    else list.removeAttribute("aria-labelledby");
    list.textContent = "";
    cab.items.forEach(function (i) {
      if (phone && !kindOf(i)[cabinetTab]) return;
      list.appendChild(shelfNode(i));
    });

    var extra = [];
    if (cab.beds) extra.push("Cold room: " + cab.beds_used + " of " + plural(cab.beds, "bed", "beds") + " in use.");
    if (cab.robots) extra.push("Tally: " + (cab.robots_used ? "steadying one patient" : "free to steady one patient") + ".");
    setText($("cabinet-extra"), extra.join(" "));
    var row = $("borrow-row");
    row.textContent = "";
    cab.items.forEach(function (i) {
      row.appendChild(actButton(i.glyph, "Borrow " + i.name.toLowerCase(), "(cost 1)", true, "", function () { act({ action: "borrow", item: i.i }); }, "station-medic-borrow-" + i.id));
    });
  }
  function renderSheet() {
    var list = $("sheet-list");
    var fits = (view.patients[sel] || { fits: [] }).fits;
    list.textContent = "";
    view.sheet.forEach(function (c) {
      var li = el("li", fits.indexOf(c.id) === -1 ? "ruled-out" : "");
      li.dataset.cond = c.id;
      var head = el("span", "cname", c.name);
      if (c.spreads) head.appendChild(el("span", "tag", "spreads"));
      li.appendChild(head);
      li.appendChild(el("span", "cline", "Signs: " + c.signs.join(", ")));
      li.appendChild(el("span", "cline", "Scans: " + (c.scans.length ? c.scans.join("; ") : "none read positive")));
      li.appendChild(el("span", "cline", "Cured by: " + c.cures.join(" or ") + ". Only eased by: " + c.ease + "."));
      list.appendChild(li);
    });
  }
  function renderLog() {
    var list = $("log-list");
    list.textContent = "";
    view.log.forEach(function (l) {
      var cls = l.kind === "refused" ? "refused" : (/Cost \d/.test(l.msg) ? "cost" : (l.kind === "cure" ? "cure" : ""));
      list.appendChild(el("li", cls, l.msg));
    });
    list.scrollTop = list.scrollHeight;
  }
  function renderGoalStrip() {
    var list = $("goals-list");
    var sig = view.goals.map(function (g) { return g.id + g.have; }).join(",");
    if (list.dataset.sig === sig) return;
    list.dataset.sig = sig;
    list.textContent = "";
    if (!view.goals.length) { list.appendChild(el("li", null, "Every goal you can reach right now is done. New ones appear as you play.")); return; }
    view.goals.forEach(function (g) {
      var li = el("li");
      li.appendChild(el("strong", null, g.label + ": "));
      li.appendChild(document.createTextNode(g.description + " "));
      var bar = el("span", "bar");
      bar.setAttribute("aria-hidden", "true");
      var fill = el("span", "bar-fill");
      fill.style.width = Math.round(100 * g.have / g.need) + "%";
      bar.appendChild(fill);
      li.appendChild(bar);
      li.appendChild(el("span", "goal-count", " " + g.have + "/" + g.need));
      list.appendChild(li);
    });
  }
  var knownEarned = null;
  function renderAchievements() {
    var list = $("achievements-list");
    var earnedNow = [];
    var sig = view.achievements.map(function (a) { return a.id + a.have; }).join(",");
    if (list.dataset.sig !== sig) {
      list.dataset.sig = sig;
      list.textContent = "";
      view.achievements.forEach(function (a) {
        var li = el("li", a.earned ? "earned" : "");
        li.setAttribute("data-achievement-id", a.id);
        li.appendChild(el("span", "tick", a.earned ? "Earned" : a.have + "/" + a.need));
        var name = el("strong", null, " " + a.label + " ");
        name.setAttribute("data-achievement-label", "");
        li.appendChild(name);
        li.appendChild(el("span", null, a.description));
        list.appendChild(li);
      });
    }
    view.achievements.forEach(function (a) { if (a.earned) earnedNow.push(a.id); });
    $("achievements-toggle-button").textContent = "Achievements (" + earnedNow.length + "/" + view.achievements.length + ")";
    if (knownEarned !== null) {
      earnedNow.filter(function (id) { return knownEarned.indexOf(id) === -1; }).forEach(function (id) {
        var a = view.achievements.filter(function (x) { return x.id === id; })[0];
        showToast("Achievement unlocked: " + a.label + ".");
        announce("Achievement unlocked: " + a.label + ".");
      });
    }
    knownEarned = earnedNow;
  }
  function renderRecord() {
    var r = view.record;
    var sig = r.found + ":" + r.crew_told;
    if ($("record-body").dataset.sig === sig) return;
    $("record-body").dataset.sig = sig;
    setText($("record-notice"), r.notice);
    setText($("record-summary"), r.found + " of " + r.total + " pages filed. Pages are filed by playing: nothing is missable and nothing runs out.");
    var body = $("record-body");
    body.textContent = "";
    r.sections.forEach(function (sec) {
      var d = el("details", "record-section");
      if (sec.id === "crew" || sec.found < sec.total) d.open = false;
      var sum = el("summary", null, sec.name + " (" + sec.found + "/" + sec.total + ")");
      d.appendChild(sum);
      var ul = el("ul", "record-list");
      sec.entries.forEach(function (e) {
        var li = el("li", e.unlocked ? "filed" : "unfiled");
        li.appendChild(el("strong", null, e.title));
        li.appendChild(el("span", "rtext", e.text));
        e.lines.forEach(function (l) { li.appendChild(el("span", "rline", l)); });
        ul.appendChild(li);
      });
      d.appendChild(ul);
      body.appendChild(d);
    });
  }
  function renderResult() {
    var r = view.result;
    var card = $("result-card");
    card.hidden = !r;
    if (!r) return;
    setText($("result-title"), "Shift done");
    var g = $("result-grade");
    g.textContent = "";
    g.appendChild(sealNode(r.grade_name));
    var ladder = r.difficulty === "easy" ? " on Easy" : r.difficulty === "hard" ? " on Hard" : "";
    g.appendChild(document.createTextNode(" Cost " + r.cost + ladder + (r.new_best ? ". A new best seal for this shift." : ". Your best here is " + r.best_name + ".") +
      (r.difficulty !== "normal" && r.normal_grade_name ? " On Normal this cost is a " + r.normal_grade_name + " seal." : "")));
    var iron = r.iron === "earned" ? " Ironman badge earned." : r.iron === "missed" ? " This Ironman run was not Clean, so no badge this time." : "";
    setText($("result-text"), (r.note ? r.note + " " : "") + r.line + iron);
    var beats = $("result-beats");
    beats.textContent = "";
    r.beats.forEach(function (b) {
      var li = el("li", "story-text");
      li.appendChild(el("strong", null, b.who + ": "));
      li.appendChild(document.createTextNode(b.text));
      beats.appendChild(li);
    });
    $("next-button").hidden = !r.next;
    setText($("next-button"), r.next ? "Next shift: " + r.next_name : "Next shift");
  }
  function renderHints() {
    var h = view.hint;
    var btn = $("hint-button");
    var done = view.shift.done;
    btn.hidden = done || h.rung >= h.max;
    $("hint-limit").hidden = done || !(h.max < 3 && h.rung >= h.max);
    setText(btn, h.rung === 0 ? "Would you like a suggestion?" : (h.rung === 1 ? "Another hint" : "Another hint: the answer"));
    $("hint-nudge").hidden = !h.nudge;
    setText($("hint-nudge"), h.nudge ? "Nudge: " + h.nudge : "");
    $("hint-hint").hidden = !h.hint;
    setText($("hint-hint"), h.hint ? "Hint: " + h.hint : "");
    $("hint-answer").hidden = !h.answer;
    if (h.answer) {
      setText($("hint-answer-text"), "Answer: " + h.answer);
      setText($("hint-do-button"), h.kind === "restore" ? "Restore the shift" : "Do it for me");
    }
  }
  function renderShifts() {
    var holder = $("shifts-body");
    holder.textContent = "";
    view.rooms.forEach(function (c) {
      var sec = el("section", "chapter" + (c.open ? "" : " locked"));
      var h = el("h3", null, c.name + " (" + c.done + "/" + c.total + ")");
      sec.appendChild(h);
      sec.appendChild(el("p", "note", c.blurb));
      var ul = el("ul", "shift-grid");
      c.shifts.forEach(function (r) {
        var li = el("li");
        var b = el("button", "shift-btn" + (r.current ? " current" : ""));
        b.type = "button";
        b.dataset.testid = "station-medic-shift-" + r.id;
        b.appendChild(el("span", "rname", r.number + ". " + r.name));
        var meta = el("span", "rmeta");
        if (r.grade) { meta.appendChild(sealNode(r.grade_name)); meta.appendChild(document.createTextNode(" " + plural(r.patients, "patient", "patients"))); if (r.iron) meta.appendChild(document.createTextNode(", Ironman badge")); }
        else meta.textContent = r.open ? (r.started ? "Started, " : "Not done, ") + plural(r.patients, "patient", "patients") : "Locked";
        b.appendChild(meta);
        b.setAttribute("aria-label", r.number + ", " + r.name + ". " + (r.grade ? r.grade_name + " seal" : (r.open ? "Not done" : "Locked")) + (r.iron ? ". Ironman badge" : "") + (r.current ? ". Current shift" : ""));
        if (!r.open) b.setAttribute("aria-disabled", "true");
        b.addEventListener("click", function () {
          sel = 0;
          send({ action: "pick", shift: r.id });
          $("shifts-panel").hidden = true;
          $("shifts-toggle-button").setAttribute("aria-expanded", "false");
          var anchor = $("shift-panel");
          if (anchor.scrollIntoView) anchor.scrollIntoView({ block: "start" });
        });
        li.appendChild(b);
        ul.appendChild(li);
      });
      sec.appendChild(ul);
      holder.appendChild(sec);
    });
  }

  // ---- render everything ----------------------------------------------------------------------------------
  function render() {
    renderAbout();
    if (view.shift.id !== shiftId) {
      shiftId = view.shift.id;
      $("patients").dataset.sig = "";
      var first = view.patients.filter(function (p) { return !p.closed; })[0];
      sel = first ? first.i : 0;
    }
    renderStats();
    renderShiftHead(); renderIronman();
    renderPatients();
    renderBedside();
    renderCabinet();
    renderSheet();
    renderLog();
    renderResult();
    renderHints();
    renderShifts();
    renderGoalStrip();
    renderAchievements();
    renderRecord();
    document.dispatchEvent(new CustomEvent("station-medic-rendered"));
  }
  // the Desktop boot (pc.js) reads the drawn view through this and redraws its extras after every "station-medic-rendered"
  window.stationMedicView = function () { return view; };

  // ---- talking to the engine --------------------------------------------------------------------------------
  function persist() {
    try {
      var proxy = engine.getState();
      var obj = proxy.toJs({ dict_converter: Object.fromEntries });
      if (proxy.destroy) proxy.destroy();
      lsSet(STORE_KEY, JSON.stringify(obj));
    } catch (e) { /* the save widget keeps the real copy */ }
  }
  // the lazy packs (chapters) a request needs before the engine can answer it
  function packsFor(request) {
    return window.NoyvjPacks ? JSON.parse(engine.needs(JSON.stringify(request))) : [];
  }
  function send(request) {
    if (!engine) return null;
    var packs = packsFor(request);
    if (!packs.length) return sendNow(request);
    // behind the loader's own card; "Not now" or a failed download changes nothing
    window.NoyvjPacks.requires(packs).then(function () { sendNow(request); }, function (err) { showToast(err.message); });
    return null;
  }
  function sendNow(request) {
    var result = JSON.parse(engine.handle(JSON.stringify(request)));
    if (result.error) { $("engine-status").textContent = "Something went wrong: " + result.error; return null; }
    view = result;
    showToast("");
    render();
    setText($("action-line"), result.message || "");
    if (result.message) announce(result.message);
    persist();
    return result;
  }
  // an action on the shift: after it, move to the next patient still waiting if this one is settled
  function act(request) {
    var before = view.patients[sel];
    var result = send(request);
    if (result && result.ok && result.log.length) {
      var last = result.log[result.log.length - 1];
      if (/Cost \d/.test(last.msg)) buzz("cost");
      else if (last.kind === "cure") buzz("cure");
    }
    if (result && result.ok && before && view.patients[sel] && view.patients[sel].closed) {
      var next = view.patients.filter(function (p) { return !p.closed; })[0];
      if (next) { sel = next.i; render(); }
    }
  }

  // R4-SMPC-1: the Desktop boot's job chips (pc.js) look at a patient and act on them with these; a shelf picked up earlier
  // is put back first, so one gesture never uses two things
  window.stationMedicAct = function (i, request) { if (view && view.patients[i]) { selectPatient(i); act(request); } };
  window.stationMedicSend = function (request) { send(request); };      // R4-SMPC-6: the history list's rewind and re-run
  window.stationMedicDropShelf = function () { if (view && pickedItem !== null) { pickedItem = null; renderCabinet(); } };
  window.stationMedicSay = function (text) { setText($("action-line"), text); announce(text); };

  // ---- keyboard ------------------------------------------------------------------------------------------
  function focusFirst(rowId) {
    if ($("bedside-actions").hidden) return false;
    wantActions();
    var b = $(rowId).querySelector("button");
    if (b) b.focus();
    return Boolean(b);
  }
  function onKey(e) {
    if (!view || e.ctrlKey || e.metaKey || e.altKey) return;
    var tag = e.target && e.target.tagName;
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
    // an open window or dialog owns the keys (on the Desktop layout every closed window frame is a hidden role=dialog)
    if (document.querySelector("dialog[open], .confirm-dialog, [role='dialog']:not([hidden])")) return;
    if (e.key === "Escape" && isPhone() && $("sheet-panel").dataset.open === "true") { setSheetOpen(false); return; }
    if (e.key === "Escape" && pickedItem !== null) { pickedItem = null; renderCabinet(); return; }
    var n = parseInt(e.key, 10);
    if (n >= 1 && n <= view.patients.length && e.key.length === 1) {
      sel = n - 1;
      render();
      return;
    }
    // R4-SMPC-5: S moves to the scans, T to the treatments, Z steps back one action (free); with 1 to 4 a shift plays from the keyboard
    var key = e.key.length === 1 ? e.key.toLowerCase() : "";
    if (key === "s" && focusFirst("scan-row")) e.preventDefault();
    else if (key === "t" && focusFirst("treat-row")) e.preventDefault();
    else if (key === "z") { e.preventDefault(); unlessIron(function () { send({ action: "undo" }); }); }
  }

  function askThen(id, message, confirmLabel, go) {
    if (window.ConfirmDialog) window.ConfirmDialog.ask({ id: id, message: message, confirmLabel: confirmLabel, allowSkip: false, onConfirm: go });
    else go();
  }

  // ---- difficulty (AN-17, shared/difficulty.js): the page keeps the choice, the engine applies it and is never told to save it ----
  function sendDifficulty() {
    if (!engine) return null;
    if (!window.NoyvjDifficulty) return send({ action: "open" });
    return send({ action: "difficulty", level: window.NoyvjDifficulty.get(DIFF_GAME) });
  }
  function wireDifficulty() {
    if (!window.NoyvjDifficulty) return;
    window.NoyvjDifficulty.mount("#difficulty-slot", { game: DIFF_GAME, collapsible: true, descriptions: DIFF_TEXT });
    window.NoyvjDifficulty.onChange(function (d) { if (d.game === DIFF_GAME) sendDifficulty(); });
  }

  // R4-SMMO-4: on a phone the Condition Sheet is a bottom sheet. A fixed "Condition Sheet" tab opens it (a tap, or a drag
  // upward); dragging its heading down, the Close button or Esc closes it. Wide screens and the Desktop layout keep the
  // ordinary panel, and the tab and Close button are hidden there by CSS.
  function setSheetOpen(open) {
    var panel = $("sheet-panel"), tab = $("sheet-tab");
    panel.dataset.open = String(open);
    tab.setAttribute("aria-expanded", String(open));
    if (isPhone()) (open ? $("sheet-close-button") : tab).focus();
  }
  function _initSheetGesture() {
    var tab = $("sheet-tab"), head = $("sheet-heading");
    var y0 = null;
    function down(e) { y0 = e.clientY; }
    function up(e, delta) {
      if (y0 === null) return;
      var dy = e.clientY - y0;
      y0 = null;
      if (delta(dy)) setSheetOpen(tab.getAttribute("aria-expanded") !== "true");
    }
    tab.addEventListener("click", function () { setSheetOpen(true); });
    tab.addEventListener("pointerdown", down);
    tab.addEventListener("pointerup", function (e) { up(e, function (dy) { return dy < -30 && tab.getAttribute("aria-expanded") !== "true"; }); });
    head.addEventListener("pointerdown", down);
    head.addEventListener("pointerup", function (e) { up(e, function (dy) { return dy > 50 && tab.getAttribute("aria-expanded") === "true"; }); });
    ["pointercancel"].forEach(function (name) { tab.addEventListener(name, function () { y0 = null; }); head.addEventListener(name, function () { y0 = null; }); });
    $("sheet-close-button").addEventListener("click", function () { setSheetOpen(false); });
  }

  // R4-SMMO-10: on a phone the chart notes of the patient being looked at show as a banner that sticks to the top. A swipe
  // upward or the Hide button puts it away, and a "Chart notes" tab brings it back. Wide screens and the Desktop layout
  // never show it (the notes are already on the chart there); the notes stay on the chart on a phone as well.
  var notesDismissed = false;
  function renderNotesBanner(p) {
    var list = $("notes-list");
    list.textContent = "";
    p.notes.forEach(function (n) { list.appendChild(el("li", null, n)); });
    $("notes-banner").hidden = !p.notes.length || notesDismissed;
    $("notes-tab").hidden = !p.notes.length || !notesDismissed;
  }
  function _initNotesBanner() {
    var banner = $("notes-banner"), y0 = null;
    function setDismissed(value) {
      notesDismissed = value;
      if (view && view.patients[sel]) renderNotesBanner(view.patients[sel]);
      var target = value ? $("notes-tab") : $("notes-close-btn");
      if (!target.hidden) target.focus();
    }
    $("notes-close-btn").addEventListener("click", function () { setDismissed(true); });
    $("notes-tab").addEventListener("click", function () { setDismissed(false); });
    banner.addEventListener("pointerdown", function (e) { y0 = e.clientY; });
    banner.addEventListener("pointerup", function (e) {
      if (y0 !== null && e.clientY - y0 < -30) setDismissed(true);
      y0 = null;
    });
    banner.addEventListener("pointercancel", function () { y0 = null; });
  }

  // R4-SMMO-5: hold the shift title to restore the shift, behind the same confirm as the Restore button (which stays the
  // keyboard and one-tap way). The page uses no timers (a tested pledge), so the hold is judged when the finger or button is
  // released: pressed for at least HOLD_MS (the event's own time stamp) without moving, it opens the confirm.
  var HOLD_MS = 700;
  function _initHoldToRestore() {
    var heading = $("shift-heading");
    var t0 = null, x0 = 0, y0 = 0, moved = false;
    heading.title = "Hold to restore this shift";
    heading.addEventListener("pointerdown", function (e) {
      if (e.button) return;
      t0 = e.timeStamp; x0 = e.clientX; y0 = e.clientY; moved = false;
    });
    heading.addEventListener("pointermove", function (e) { if (t0 !== null && (Math.abs(e.clientX - x0) > 10 || Math.abs(e.clientY - y0) > 10)) moved = true; });
    heading.addEventListener("pointerup", function (e) {
      var held = t0 !== null && !moved && e.timeStamp - t0 >= HOLD_MS;
      t0 = null;
      if (held) unlessIron(function () { askThen("station-medic-restore-hold", "Restore this shift to its start? Your seals are kept; only this shift's actions are cleared.", "Restore it", function () { send({ action: "restore" }); }); });
    });
    ["pointercancel", "pointerleave"].forEach(function (name) { heading.addEventListener(name, function () { t0 = null; }); });
    heading.addEventListener("contextmenu", function (e) { e.preventDefault(); });   // a phone's long press would open its own menu
  }

  // R4-SMMO-8: press and hold a shelf to borrow a spare of it. Like the title hold above, the hold is judged when the finger
  // or button is released (the event's own time stamp; the page uses no timers). It opens the shared confirm, which names the
  // cost; the "Short of something?" buttons stay as the keyboard and one-tap way. An empty shelf can be held too.
  function _initBorrowHold() {
    var list = $("cabinet-list");
    var held = null, t0 = null, x0 = 0, y0 = 0, moved = false, swallow = false;
    list.addEventListener("pointerdown", function (e) {
      if (e.button) return;
      swallow = false;
      var li = e.target.closest ? e.target.closest("#cabinet-list li[data-item]") : null;
      if (!li) { t0 = null; return; }
      held = parseInt(li.dataset.item, 10); t0 = e.timeStamp; x0 = e.clientX; y0 = e.clientY; moved = false;
    });
    list.addEventListener("pointermove", function (e) { if (t0 !== null && (Math.abs(e.clientX - x0) > 10 || Math.abs(e.clientY - y0) > 10)) moved = true; });
    list.addEventListener("pointerup", function (e) {
      var long = t0 !== null && !moved && e.timeStamp - t0 >= HOLD_MS;
      var k = held;
      t0 = null; held = null;
      if (!long || !view || !view.cabinet) return;
      var item = itemByIndex(k);
      if (!item) return;
      swallow = true;   // the click that follows the release must not also pick the shelf up
      askThen("station-medic-borrow-hold", "Borrow one spare " + item.name.toLowerCase() + " from the ring's reserve? It costs 1 on this shift (a cost only lowers the shift's seal) and it never runs out.", "Borrow it (cost 1)", function () { act({ action: "borrow", item: item.i }); });
    });
    ["pointercancel", "pointerleave"].forEach(function (name) { list.addEventListener(name, function () { t0 = null; held = null; }); });
    list.addEventListener("click", function (e) { if (swallow) { swallow = false; e.stopPropagation(); e.preventDefault(); } }, true);
    list.addEventListener("contextmenu", function (e) { e.preventDefault(); });   // a phone's long press would open its own menu
  }

  function wire() {
    wireDifficulty();
    wireIronman();
    $("toast").addEventListener("click", function () { showToast(""); });
    wirePanelToggle("shifts-toggle-button", "shifts-panel");
    wirePanelToggle("achievements-toggle-button", "achievements-panel");
    wirePanelToggle("record-toggle-button", "record-panel");
    wirePanelToggle("changelog-toggle-button", "changelog-panel");
    wirePanelToggle("info-page-toggle-button", "info-page-panel");
    $("hint-button").addEventListener("click", function () { send({ action: "hint" }); });
    $("hint-do-button").addEventListener("click", function () { act({ action: "hint_do" }); });
    $("next-button").addEventListener("click", function () { sel = 0; send({ action: "next" }); });
    // FY-D2: the same free single-step undo as the Z key, as a real button (the engine refuses it, with a sentence, when there is nothing to take back)
    $("undo-button").addEventListener("click", function () { unlessIron(function () { send({ action: "undo" }); }); });
    $("restore-button").addEventListener("click", function () { unlessIron(function () {
      var started = view && (view.log.length > 1 || view.shift.cost > 0 || view.result);
      if (!started) { send({ action: "restore" }); return; }
      askThen("station-medic-restore", "Restore this shift to its start? Your seals are kept; only this shift's actions are cleared.", "Restore it", function () { send({ action: "restore" }); });
    }); });
    $("reset-button").addEventListener("click", function () {
      askThen("station-medic-reset", "Start the whole station over? Your seals, records and tally will be erased.", "Erase it", function () { shiftId = null; send({ action: "reset" }); });
    });
    document.addEventListener("keydown", onKey);
    document.addEventListener("station-medic-narrow-change", function () { if (view) { renderSheet(); document.dispatchEvent(new CustomEvent("station-medic-rendered")); } });
    // The save widget loads a save straight into the engine; this redraws afterwards.
    window.stationMedicRefresh = function () { if (engine) { shiftId = null; send({ action: "open" }); } };
    _initSheetGesture();
    _initHoldToRestore();
    _initNotesBanner();
    _initBorrowHold();
    if (window.matchMedia) {
      var phoneQuery = window.matchMedia("(max-width: 600px)");
      if (phoneQuery.addEventListener) phoneQuery.addEventListener("change", function () { if (view) { renderCabinet(); } });
    }
  }

  var TUTORIAL_STEPS = [
    { title: "Welcome to the infirmary", text: "You are the only medic on Lowlight Station. Crew come in with signs, and you choose the scans and the treatments. Nothing is timed, and a bad call only costs a seal. This is a fiction game with invented conditions, not medical advice. Skip any time and reopen this from the Tutorial button." },
    { selector: "#patients", title: "The ward", text: "Each person waiting is a card. Tap one to look at them. Their signs are on the card below: a patient shows all the signs of what they have." },
    { selector: "#sheet-panel", title: "Today's sheet", text: "These are the conditions going round the ring this week: their signs, which scans read positive for them, and what cures them. If the sheet's conditions are dimmed, they cannot fit the patient you are looking at." },
    { selector: "#bedside-actions", title: "Scan and treat", text: "A scan answers yes or no and uses a supply. A treatment uses a supply too. Treat only when one condition fits, or when one treatment cures every one that does. Chart notes forbid some treatments." },
    { selector: "#cabinet-panel", title: "The cabinet", text: "Each shelf has a letter and a count. It restocks between shifts, and some shelves serve two jobs. If you are short, you can borrow a spare for a cost of 1." },
    { selector: "#restore-button", title: "Restore", text: "A bad call costs a seal, never a person: the patient is settled later by Tally's night round. You can restore the shift to its start at any time, for free, and try a different plan." },
    { selector: "#goals", title: "Your goals", text: "Three goals stay in view, in any order. Every scan, treatment and hint counts toward something on the screen." },
    { selector: "#record-toggle-button", title: "The Record", text: "Every condition you cure, every scan and treatment you use and every crew story you hear is filed in the Record. Nothing is missable." },
    { title: "You are ready", text: "Take your time. Your seals and records are saved as you go." }
  ];

  async function boot() {
    var changelog = loadChangelog();
    var pyodide = await window.loadPyodide();
    for (var i = 0; i < ENGINE_MODULES.length; i++) {
      var source = await (await fetch(ENGINE_MODULES[i], { cache: "no-cache" })).text();
      pyodide.FS.writeFile(ENGINE_MODULES[i], source, { encoding: "utf8" });
    }
    await pyodide.runPythonAsync(await (await fetch("game.py", { cache: "no-cache" })).text());
    window.pyodide = pyodide;   // the shared save widget looks for it
    engine = { handle: pyodide.globals.get("handle"), getState: pyodide.globals.get("get_state"), loadState: pyodide.globals.get("load_state"), needs: pyodide.globals.get("needs") };
    if (window.StationMedicReplay) window.StationMedicReplay.attach(pyodide);
    var saved = lsGet(STORE_KEY);
    if (saved && saved !== "{}") {
      lsSet(BACKUP_KEY, saved);      // kept until the next good save, so a load problem can never cost the player a game
      try {
        var data = JSON.parse(saved);
        var packs = packsFor({ action: "load", save: data });   // the saved shift's chapter first, so it opens straight away
        if (packs.length) await window.NoyvjPacks.requires(packs, { soft: true });
        engine.loadState(pyodide.toPy(data));
      } catch (e) { /* a bad save never blocks play */ }
    }
    $("engine-status").textContent = "";
    sendIronman();
    sendDifficulty();
    await changelog;
    // on a phone the sheet and the scan and treat buttons sit off screen until opened, so the walkthrough points at their tabs
    var PHONE_TARGETS = { "#sheet-panel": "#sheet-tab", "#bedside-actions": "#drawer-tab" };
    if (isPhone()) TUTORIAL_STEPS.forEach(function (step) { step.selector = PHONE_TARGETS[step.selector] || step.selector; });
    if (window.GameTutorial) window.GameTutorial.init(window.stationMedicTutorialSteps ? window.stationMedicTutorialSteps(TUTORIAL_STEPS) : TUTORIAL_STEPS, { gameId: "station-medic" });
  }

  wire();
  boot().catch(function (err) {
    $("engine-status").textContent = "The infirmary could not start (" + err + "). Reload to try again.";
  });
})();
