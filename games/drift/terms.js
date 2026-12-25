/*
 * Drift: wording and tone settings (I-11).
 *
 * Two per-browser display preferences, kept in localStorage like the rest of settings.js and never part of a save:
 *   - Wording: which word the page uses for the people who reach the region (arrivals, newcomers or new residents).
 *   - Numbers only: hides the story-style extras (the arrival dot stream, the thriving vignette, the story chapters
 *     and the town-news line), which suits a classroom that wants the figures and nothing else.
 *
 * Wording is applied to the page's visible text nodes, so it covers both the fixed markup and the text game.py writes
 * after every round. A text node is changed once and remembered, so switching back restores the original words.
 * Attributes (aria-label, title) keep the default word. No timers, no animation.
 */
(function () {
  "use strict";

  var VOCAB_KEY = "drift-vocabulary";
  var NUMBERS_KEY = "drift-numbers-only";
  // [plural, singular] for each choice; "arrivals" is the page's own wording and changes nothing.
  var VOCABS = {
    arrivals: ["arrivals", "arrival"],
    newcomers: ["newcomers", "newcomer"],
    residents: ["new residents", "new resident"],
  };
  var PATTERN = /\b(an )?(arrival)(s?)\b/gi;
  var vocab = "arrivals";
  var shown = new Map(); // text node -> { orig, shown }: nodes this script has rewritten
  var observer = null;

  function readChoice(key, allowed, fallback) {
    try {
      var raw = window.localStorage.getItem(key);
      if (allowed.indexOf(raw) !== -1) return raw;
    } catch (e) {
      // Storage can throw in private mode: use the default.
    }
    return fallback;
  }

  function write(key, value) {
    try {
      window.localStorage.setItem(key, value);
    } catch (e) {
      // Losing persistence is not worth breaking the control.
    }
  }

  function translate(text, choice) {
    if (choice === "arrivals" || !VOCABS[choice]) return text;
    var words = VOCABS[choice];
    return text.replace(PATTERN, function (match, article, word, plural) {
      var replacement = words[plural ? 0 : 1];
      var capital = word.charAt(0) === "A";
      if (capital) replacement = replacement.charAt(0).toUpperCase() + replacement.slice(1);
      if (article) {
        // "an arrival" becomes "a newcomer" / "a new resident".
        return (article.charAt(0) === "A" ? "A " : "a ") + replacement;
      }
      return replacement;
    });
  }

  function skipped(node) {
    for (var el = node.parentNode; el && el.nodeType === 1; el = el.parentNode) {
      var tag = el.nodeName;
      if (tag === "SCRIPT" || tag === "STYLE" || tag === "TEXTAREA" || tag === "NOSCRIPT") return true;
      if (el.hasAttribute && el.hasAttribute("data-no-terms")) return true;
    }
    return false;
  }

  // Arkship mode (arkship.js) retells the page's words, except inside [data-real]: notes about the real world.
  function arkOn() {
    return !!(window.DriftArk && window.DriftArk.isOn());
  }

  function real(node) {
    for (var el = node.parentNode; el && el.nodeType === 1; el = el.parentNode) {
      if (el.hasAttribute && el.hasAttribute("data-real")) return true;
    }
    return false;
  }

  function processText(node) {
    if (skipped(node)) return;
    var rec = shown.get(node);
    var orig = rec && node.nodeValue === rec.shown ? rec.orig : node.nodeValue;
    var next = translate(orig, vocab);
    if (arkOn() && !real(node)) next = window.DriftArk.translate(next);
    if (next !== orig) {
      if (node.nodeValue !== next) node.nodeValue = next;
      shown.set(node, { orig: orig, shown: next });
    } else {
      if (node.nodeValue !== orig) node.nodeValue = orig;
      shown.delete(node);
    }
  }

  function walk(root) {
    if (root.nodeType === 3) {
      processText(root);
      return;
    }
    var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null);
    var nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    nodes.forEach(processText);
  }

  function onMutations(records) {
    if (vocab === "arrivals" && !arkOn() && shown.size === 0) return;
    records.forEach(function (record) {
      if (record.type === "characterData") {
        processText(record.target);
      } else {
        Array.prototype.forEach.call(record.addedNodes, walk);
      }
    });
  }

  function setVocab(choice) {
    if (!VOCABS[choice]) choice = "arrivals";
    vocab = choice;
    write(VOCAB_KEY, choice);
    shown.forEach(function (rec, node) {
      if (!node.isConnected) shown.delete(node);
    });
    walk(document.body);
    markGroup();
    return choice;
  }

  function refresh() {
    shown.forEach(function (rec, node) {
      if (!node.isConnected) shown.delete(node);
    });
    walk(document.body);
  }

  function markGroup() {
    var group = document.getElementById("vocab-group");
    if (!group) return;
    Array.prototype.forEach.call(group.querySelectorAll("button"), function (button) {
      var on = button.getAttribute("data-vocab") === vocab;
      button.classList.toggle("active", on);
      button.setAttribute("aria-pressed", on ? "true" : "false");
    });
  }

  function setNumbersOnly(on) {
    document.documentElement.classList.toggle("numbers-only", on);
    write(NUMBERS_KEY, on ? "on" : "off");
    var button = document.getElementById("numbers-only-toggle-button");
    if (button) {
      button.textContent = "Numbers only: " + (on ? "On" : "Off");
      button.classList.toggle("active", on);
      button.setAttribute("aria-pressed", on ? "true" : "false");
    }
    return on;
  }

  function init() {
    setNumbersOnly(readChoice(NUMBERS_KEY, ["on", "off"], "off") === "on");
    setVocab(readChoice(VOCAB_KEY, Object.keys(VOCABS), "arrivals"));
    var group = document.getElementById("vocab-group");
    if (group) {
      Array.prototype.forEach.call(group.querySelectorAll("button"), function (button) {
        button.addEventListener("click", function () {
          setVocab(button.getAttribute("data-vocab"));
        });
      });
    }
    var numbers = document.getElementById("numbers-only-toggle-button");
    if (numbers) {
      numbers.addEventListener("click", function () {
        setNumbersOnly(!document.documentElement.classList.contains("numbers-only"));
      });
    }
    var reset = document.getElementById("settings-reset-button");
    if (reset) {
      reset.addEventListener("click", function () {
        setNumbersOnly(false);
        setVocab("arrivals");
      });
    }
    observer = new MutationObserver(onMutations);
    observer.observe(document.body, { childList: true, subtree: true, characterData: true });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }

  window.DriftTerms = { translate: translate, setVocab: setVocab, setNumbersOnly: setNumbersOnly, refresh: refresh, VOCABS: VOCABS };
})();
