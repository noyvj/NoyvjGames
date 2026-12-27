/*
 * The next-up achievement chip in a game with no code in the game (planning/TODO.md H-24). One tag on the page:
 *
 *   <script src="../../shared/next-achievement-auto.js" defer></script>
 *
 * It loads shared/next-achievement.js (the chip itself), puts it under the toolbar that holds
 * #achievements-toggle-button (or into an element with id "next-up-chip" when the page already has one), and keeps it
 * current from what the game already provides, in this order:
 *   1. the rows the game drew in #achievements-list ([data-achievement-id], class "earned", "3/10" or "3 of 10" in
 *      .tick, or "(3/10)" at the end of the description), so it can never say more than the game's own panel;
 *   2. the game's Python achievements_summary() (the games whose panel is drawn only while it is open).
 * A row or entry the game keeps secret ("???", "A mystery", data-achievement-hidden) is never named.
 *
 * Each look also fires document event "noyvj-achievements" ({list}), which the progress ledger and the goals panel
 * (section PW) listen to; NoyvjNextUpAuto.read() returns the same list on demand.
 *
 * It only reads: no game state is changed and nothing is stored or sent. It looks again after a click or key press and
 * every few seconds while the tab is visible (less often in lite mode). Turned off for all games by
 * localStorage["next-up-chip"] = "off" (the Settings page has the switch).
 */
(function () {
  "use strict";
  if (window.NoyvjNextUpAuto) return;

  var SCRIPT = document.currentScript;
  var PREF_KEY = "next-up-chip";
  var EVERY_MS = 3000;
  var LITE_MS = 9000;
  // Until the game can first be read the look is repeated often, so the chip (and the goals box that listens to it) lands
  // with the game's own first draw. A look every 3 s put them there up to 3 s later, pushing the board down under a finger.
  var FIRST_MS = 100;
  var FIRST_FOR_MS = 90000;
  var SECRET = /^\s*(\?{2,}|a mystery)\s*$/i;
  var COUNT = /^\s*(\d+)\s*(?:\/|of)\s*(\d+)\s*$/i;
  var TRAILING_COUNT = /\s*\(\s*(\d+)\s*\/\s*(\d+)\s*\)\s*$/;

  // Python run in its own namespace, so nothing is added to the game's globals. Empty string: no summary here.
  var PYTHON = [
    "import json, sys",
    "def _noyvj_next_up():",
    "    main = sys.modules.get('__main__')",
    "    fn = getattr(main, 'achievements_summary', None)",
    "    if not callable(fn):",
    "        for name, module in list(sys.modules.items()):",
    "            found = getattr(module, '__dict__', {}).get('achievements_summary')",
    "            if callable(found) and getattr(found, '__module__', None) == name:",
    "                fn = found",
    "                break",
    "    return json.dumps(fn(), default=str) if callable(fn) else ''",
    "_noyvj_next_up()",
  ].join("\n");

  function enabled() {
    try { return localStorage.getItem(PREF_KEY) !== "off"; } catch (e) { return true; }
  }

  function text(node) {
    return node ? String(node.textContent || "").replace(/\s+/g, " ").trim() : "";
  }

  // ---- source 1: the rows the game drew -----------------------------------------------------
  function fromRows(root) {
    var rows = (root || document).querySelectorAll("#achievements-list [data-achievement-id]");
    if (!rows.length) return null;
    return Array.prototype.map.call(rows, function (row) {
      var nameNode = row.querySelector("[data-achievement-label]");
      var tickNode = row.querySelector(".tick");
      var label = text(nameNode);
      var rest = row.cloneNode(true);
      Array.prototype.forEach.call(rest.querySelectorAll(".tick, [data-achievement-label], .noyvj-ach-stat, button"), function (n) {
        n.parentNode.removeChild(n);
      });
      var description = text(rest).replace(/^:\s*/, "");
      var count = COUNT.exec(text(tickNode));
      var trailing = TRAILING_COUNT.exec(description);
      if (trailing) {
        description = description.replace(TRAILING_COUNT, "");
        if (!count) count = trailing;
      }
      return {
        id: row.getAttribute("data-achievement-id"),
        label: label,
        description: description,
        earned: row.classList.contains("earned") || row.getAttribute("data-achievement-earned") === "true",
        have: count ? Number(count[1]) : undefined,
        need: count ? Number(count[2]) : undefined,
        hidden: SECRET.test(label) || row.getAttribute("data-achievement-hidden") === "true",
      };
    });
  }

  // ---- source 2: the game's Python summary --------------------------------------------------
  // A flat list ({progress: [have, need] or null}), or Le Champ de Mots' tiers ({group: {next: {current, target}}}).
  function fromSummary(summary) {
    if (Array.isArray(summary)) {
      return summary.map(function (a) {
        var p = a && Array.isArray(a.progress) ? a.progress : null;
        return {
          id: a.id, label: a.label, description: a.description, earned: a.earned === true,
          have: p ? p[0] : a.have, need: p ? p[1] : a.need, hidden: a.hidden === true,
        };
      });
    }
    if (!summary || typeof summary !== "object") return null;
    var out = [];
    Object.keys(summary).forEach(function (key) {
      var group = summary[key] || {};
      (group.earned || []).forEach(function (a) { out.push({ id: a.id, label: a.label, earned: true }); });
      if (group.next) {
        out.push({ id: group.next.id, label: group.next.label, have: group.next.current, need: group.next.target });
      }
    });
    return out.length ? out : null;
  }

  function fromEngine() {
    var py = window.pyodide;
    if (!py || typeof py.runPython !== "function" || typeof py.toPy !== "function") return null;
    var scope = null;
    try {
      scope = py.toPy({});
      var out = py.runPython(PYTHON, { globals: scope });
      return out ? fromSummary(JSON.parse(out)) : null;
    } catch (e) {
      return null; // the game is still starting, or it has no summary: the chip just waits
    } finally {
      if (scope && typeof scope.destroy === "function") scope.destroy();
    }
  }

  function read() { return fromRows() || fromEngine(); }

  // ---- the chip -----------------------------------------------------------------------------
  function desktop() {
    return window.NOYVJ_LAYOUT === "pc" || document.documentElement.getAttribute("data-layout") === "pc";
  }

  // The Desktop boot is one screen with no scrolling, so there the chip goes, small, into the scene's control strip
  // (and nowhere if that page has no strip: an extra row would take height from the game).
  function host(toggle) {
    var existing = document.getElementById("next-up-chip");
    if (existing) return existing;
    var made = document.createElement("div");
    made.id = "next-up-chip";
    made.setAttribute("data-noyvj-auto", "");
    if (desktop()) {
      var strip = document.getElementById("pc-stagebar");
      if (!strip) return null;
      made.setAttribute("data-noyvj-auto", "pc");
      strip.appendChild(made);
      return made;
    }
    var anchor = (toggle.closest && toggle.closest(".game-toolbar")) || toggle.parentNode;
    if (!anchor || !anchor.parentNode) return null;
    anchor.parentNode.insertBefore(made, anchor.nextSibling);
    return made;
  }

  function refresh() {
    var toggle = document.getElementById("achievements-toggle-button");
    if (!toggle || !window.NoyvjNextUp) return false;
    var chipHost = document.getElementById("next-up-chip");
    var list = read();
    if (list) {
      seen = true;
      document.dispatchEvent(new CustomEvent("noyvj-achievements", { detail: { list: list } }));
    }
    if (!enabled()) {
      if (chipHost) chipHost.hidden = true;
      return false;
    }
    if (!list) return false;
    chipHost = host(toggle);
    if (!chipHost) return false;
    chipHost.hidden = false;
    window.NoyvjNextUp.show(chipHost, list, { opens: "#achievements-toggle-button" });
    return true;
  }

  var pending = null;
  function soon() {
    if (pending) return;
    pending = setTimeout(function () { pending = null; refresh(); }, 350);
  }

  var started = 0;
  var seen = false;

  function tick() {
    if (!document.hidden) refresh();
    var lite = window.NoyvjLite && window.NoyvjLite.on();
    var waiting = !seen && enabled() && Date.now() - started < FIRST_FOR_MS;
    setTimeout(tick, waiting ? (lite ? 3 * FIRST_MS : FIRST_MS) : (lite ? LITE_MS : EVERY_MS));
  }

  function start() {
    if (!document.getElementById("achievements-toggle-button")) return;
    document.addEventListener("click", soon, true);
    document.addEventListener("keyup", soon, true);
    window.addEventListener("storage", soon);
    started = Date.now();
    tick();
  }

  function withChip(then) {
    if (window.NoyvjNextUp) { then(); return; }
    var tag = document.createElement("script");
    tag.src = SCRIPT.src.replace(/next-achievement-auto\.js(\?.*)?$/, "next-achievement.js");
    tag.onload = then;
    document.head.appendChild(tag);
  }

  window.NoyvjNextUpAuto = { refresh: refresh, read: read, fromRows: fromRows, fromSummary: fromSummary };

  withChip(function () {
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start, { once: true });
    else start();
  });
})();
