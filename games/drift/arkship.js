/*
 * Drift: Arkship mode (R4-PD-4). The same game retold as a space habitat taking in refugees from a failing colony,
 * with ring sections in place of towns. It changes words and pictures only: every rule and number is the same, and
 * the save is untouched. Like the other wording settings it is kept per browser (localStorage "drift-setting").
 *
 * terms.js calls translate() on the page's visible text; anything inside [data-real] (the real-world notes and the
 * sources) keeps its Earth wording, because those are claims about the real world. The pictures are CSS under
 * html.arkship (style-3-panels.css). No animation and no timers.
 */
(function () {
  "use strict";

  var KEY = "drift-setting";
  // Longest phrases first, so "regional" is not read as "region" + "al".
  var WORDS = [
    ["neighbouring district", "sister ring"],
    ["displacement pressure", "evacuation pressure"],
    ["background severity", "colony failure"],
    ["neighbourhoods", "decks"],
    ["neighbourhood", "deck"],
    ["infrastructure", "life support"],
    ["displacement", "evacuation"],
    ["city staff", "ship's crew"],
    ["districts", "rings"],
    ["district", "ring"],
    ["regional", "shipwide"],
    ["regions", "arks"],
    ["region", "ark"],
    ["housing", "habitat"],
    ["streets", "corridors"],
    ["street", "corridor"],
    ["buses", "lifts"],
    ["towns", "rings"],
    ["town", "ring"],
  ];
  var REPLACE = {};
  WORDS.forEach(function (pair) {
    REPLACE[pair[0]] = pair[1];
  });
  var PATTERN = new RegExp("\\b(" + WORDS.map(function (pair) { return pair[0]; }).join("|") + ")\\b", "gi");
  var on = false;

  function translate(text) {
    return text
      .replace(PATTERN, function (match) {
        var next = REPLACE[match.toLowerCase()];
        if (match.charAt(0) !== match.charAt(0).toUpperCase()) return next;
        // A capitalised word or label ("Infrastructure") keeps its capitals ("Life Support").
        return next.replace(/(^| )([a-z])/g, function (all, gap, letter) { return gap + letter.toUpperCase(); });
      })
      .replace(/\b([Aa]) (?=([Aa]rk|[Ee]vacuation)\b)/g, "$1n ");
  }

  function note(show) {
    var line = document.getElementById("arkship-note");
    var tagline = document.querySelector(".tagline");
    if (!line && show && tagline) {
      line = document.createElement("p");
      line.id = "arkship-note";
      line.className = "context-blurb";
      line.setAttribute("data-real", "");
      line.textContent = "Arkship mode: a ring habitat takes in people from a failing colony. The rules and numbers are "
        + "the same, and the real-world notes are still about Earth.";
      tagline.parentNode.insertBefore(line, tagline.nextSibling);
    }
    if (line) line.hidden = !show;
  }

  function apply(next, save) {
    on = !!next;
    document.documentElement.classList.toggle("arkship", on);
    if (save) {
      try {
        window.localStorage.setItem(KEY, on ? "ark" : "region");
      } catch (e) {
        // Storage can throw in private mode: the choice just is not kept.
      }
    }
    var button = document.getElementById("arkship-toggle-button");
    if (button) {
      button.textContent = "Arkship: " + (on ? "On" : "Off");
      button.classList.toggle("active", on);
      button.setAttribute("aria-pressed", on ? "true" : "false");
    }
    note(on);
    if (window.DriftTerms) window.DriftTerms.refresh();
  }

  function init() {
    var saved = null;
    try {
      saved = window.localStorage.getItem(KEY);
    } catch (e) {
      // Storage can throw in private mode: use the default.
    }
    apply(saved === "ark", false);
    var button = document.getElementById("arkship-toggle-button");
    if (button) button.addEventListener("click", function () { apply(!on, true); });
    var reset = document.getElementById("settings-reset-button");
    if (reset) reset.addEventListener("click", function () { apply(false, true); });
  }

  window.DriftArk = { translate: translate, set: function (next) { apply(next, true); }, isOn: function () { return on; } };
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
