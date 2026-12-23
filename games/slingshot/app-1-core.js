/* Slingshot, part 1 of 4: the shared object, helpers, panels, the stats strip, mission navigation and the line to the engine (send, persist). Glue only; every rule is in the engine. */
(function () {
  "use strict";

  var A = window.SlingshotApp = {};
  var $ = function (id) { return document.getElementById(id); };
  A.$ = $;
  // State that more than one part reads or writes lives on this object.
  A.engine = null; A.view = null; A.missionShown = null; A.planSig = ""; A.scrubTime = Infinity; A.scrubIdx = 0; A.pendingScrubs = 0; A.scrubTimer = null; A.playTimer = null;
  A.chaptersSig = ""; A.atlasSig = ""; A.cardsSig = ""; A.foundShown = ""; A.achText = ""; A.knownEarned = null; A.goalsPanel = null;

  var ENGINE_MODULES = ["bodies_data.py", "bodies.py", "orbit.py", "plan.py", "missions_base.py", "missions_c1.py", "missions_c2.py", "missions_c3.py", "missions_c4.py", "missions_c5.py", "refplans.py", "missions.py", "atlas.py", "hints.py", "goals.py", "achievements.py", "info.py"];
  var STORE_KEY = "slingshot:state";
  var BACKUP_KEY = "slingshot:state-backup";
  var SVG_NS = "http://www.w3.org/2000/svg";
  var C = 500;               // the chart's centre, in its 1000 x 1000 drawing units
  var R_MAX = 440;           // the longest distance from the centre that is drawn


  function lsGet(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function lsSet(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* convenience only */ } }
  function setText(node, text) { if (node.textContent !== text) node.textContent = text; }
  function announce(text) {
    if (!text) return;
    if (window.NoyvjAnnounce) { window.NoyvjAnnounce.say(text); return; }      // the shared announcer when it is on the page, otherwise this page's own region (never both)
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
  function svgEl(tag, attrs, parent) {
    var node = document.createElementNS(SVG_NS, tag);
    if (attrs) for (var k in attrs) if (Object.prototype.hasOwnProperty.call(attrs, k)) node.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(node);
    return node;
  }
  function showToast(text) {
    var t = $("toast");
    t.textContent = text;
    t.classList.toggle("on", Boolean(text));
  }
  function plural(n, one, many) { return n + " " + (n === 1 ? one : many); }
  function grouped(n) { return Math.round(n).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ","); }
  function fmtKm(x) {
    var a = Math.abs(x);
    if (a >= 1e7) return (x / 1e6).toFixed(1) + " million km";
    if (a >= 1e6) return (x / 1e6).toFixed(2) + " million km";
    return grouped(x) + " km";
  }
  function fmtKmps(v) { return v.toFixed(3) + " km/s"; }
  function reducedMotion() { return document.documentElement.getAttribute("data-reduced-motion") === "true"; }

  // ---- panels --------------------------------------------------------------------------------------
  var PANELS = ["missions", "atlas", "achievements", "changelog", "settings", "info-page"];
  function setPanel(panelId, buttonId, open) {
    $(panelId).hidden = !open;
    $(buttonId).setAttribute("aria-expanded", String(open));
  }
  function wirePanelToggle(buttonId, panelId) {
    $(buttonId).addEventListener("click", function () { setPanel(panelId, buttonId, $(panelId).hidden); });
  }

  // ---- the stats ---------------------------------------------------------------------------------------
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
    var t = A.view.totals;
    bumpStat("stat-done", t.done + "/" + t.missions);
    bumpStat("stat-saved", t.saved.toFixed(2) + " km/s");
    bumpStat("stat-flights", t.flights);
    bumpStat("stat-chapters", t.chapters_done + "/" + t.chapters);
    bumpStat("stat-edits", t.edits);
    bumpStat("stat-hints", t.hints);
  }

  function prevMissionId() {
    var list = [];
    A.view.chapters.forEach(function (ch) { if (ch.open) ch.missions.forEach(function (m) { list.push(m); }); });
    var idx = list.findIndex(function (m) { return m.current; });
    return idx > 0 ? list[idx - 1].id : null;
  }
  function gotoMission(id) {
    A.stopPlay();
    A.scrubTime = Infinity;
    send({ action: "pick", mission: id });
    if ($("mission-panel").scrollIntoView) $("mission-panel").scrollIntoView({ block: "start" });
  }

  function persist() {
    try {
      var proxy = A.engine.getState();
      var obj = proxy.toJs({ dict_converter: Object.fromEntries });
      if (proxy.destroy) proxy.destroy();
      lsSet(STORE_KEY, JSON.stringify(obj));
    } catch (e) { /* the save widget keeps the real copy */ }
  }
  function send(request, quiet) {
    if (!A.engine) return null;
    var reply;
    A.achText = "";
    try { reply = JSON.parse(A.engine.handle(JSON.stringify(request))); } catch (err) { showToast("Something went wrong. Reload to try again."); return null; }
    if (reply.error) { showToast(reply.error); return null; }
    A.view = reply;
    A.render();
    if (quiet) {
      if (A.achText) { showToast(A.achText); announce(A.achText); }
      persist();
      return A.view;
    }
    showToast((A.view.message || "") + (A.achText ? (A.view.message ? " " : "") + A.achText : ""));      // a new achievement is said after the move's own message
    var extra = A.achText ? " " + A.achText : "";
    if (request.action === "pick" || request.action === "next") {
      announce("Mission " + A.view.mission.chapter + "." + A.view.mission.number + ", " + A.view.mission.name + ". " + A.view.mission.goal_text + extra);
    } else if (A.view.say) {
      announce(A.view.say + extra);
    } else if (A.achText) {
      announce(A.achText);
    }
    if (A.view.just && $("done-card").scrollIntoView) $("done-card").scrollIntoView({ block: "nearest" });
    persist();
    return A.view;
  }

  function neighbourMission(delta) {
    var list = [];
    A.view.chapters.forEach(function (ch) { if (ch.open) ch.missions.forEach(function (m) { list.push(m); }); });
    var idx = list.findIndex(function (m) { return m.current; });
    var target = list[idx + delta];
    if (target) gotoMission(target.id);
  }
  function askThen(id, message, confirmLabel, go) {
    if (window.ConfirmDialog) window.ConfirmDialog.ask({ id: id, message: message, confirmLabel: confirmLabel, allowSkip: false, onConfirm: go });
    else go();
  }

  // what the later parts use
  A.ENGINE_MODULES = ENGINE_MODULES; A.STORE_KEY = STORE_KEY; A.BACKUP_KEY = BACKUP_KEY; A.SVG_NS = SVG_NS; A.C = C; A.R_MAX = R_MAX; A.PANELS = PANELS;
  A.lsGet = lsGet;
  A.lsSet = lsSet;
  A.setText = setText;
  A.announce = announce;
  A.el = el;
  A.svgEl = svgEl;
  A.showToast = showToast;
  A.plural = plural;
  A.grouped = grouped;
  A.fmtKm = fmtKm;
  A.fmtKmps = fmtKmps;
  A.reducedMotion = reducedMotion;
  A.setPanel = setPanel;
  A.wirePanelToggle = wirePanelToggle;
  A.bumpStat = bumpStat;
  A.renderStats = renderStats;
  A.prevMissionId = prevMissionId;
  A.gotoMission = gotoMission;
  A.persist = persist;
  A.send = send;
  A.neighbourMission = neighbourMission;
  A.askThen = askThen;
})();
