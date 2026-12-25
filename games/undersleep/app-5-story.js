/* Undersleep, part 5: the story panel. The story cards themselves use the question card in part 2. */
(function () {
  "use strict";

  var A = window.UndersleepApp;
  var $ = A.$, el = A.el, setText = A.setText;
  var choosing = false;       // "begin again" shows the three starters

  function begin(id) {
    choosing = false;
    A.selected = null;
    A.forgetDebrief();
    A.send({ action: "story_begin", anchor: id });
  }

  function renderStory() {
    var v = A.view, s = v.story, panel = $("story-panel");
    panel.hidden = !s;
    if (!s) return;
    var picking = !s.anchor || choosing;
    setText($("story-whose"), s.over ? "Every thread has found its ending. Keep living, or begin again to find other endings." : s.whose);
    $("story-pick-note").hidden = !picking;
    var presets = $("story-presets");
    presets.hidden = !picking;
    if (A.changed(presets, JSON.stringify(s.presets))) {
      s.presets.forEach(function (p) {
        var card = el("div", "good");
        card.appendChild(el("strong", null, p.label));
        card.appendChild(el("span", "note", p.blurb));
        var b = A.button("", "Be the " + p.label.toLowerCase(), "st-" + p.id, function () { begin(p.id); });
        b.setAttribute("data-testid", "undersleep-story-" + p.id);
        card.appendChild(b);
        presets.appendChild(card);
      });
      A.restoreFocus(presets);
    }
    $("story-details").hidden = !s.anchor;
    var threads = $("story-threads");
    if (A.changed(threads, JSON.stringify(s.threads))) {
      s.threads.forEach(function (t) {
        var card = el("div", "good");
        card.appendChild(el("strong", null, t.title));
        card.appendChild(el("span", "note", t.beats + " of " + t.of + " parts"));
        t.endings.forEach(function (e) { card.appendChild(el("span", "note", (e.seen ? "\u2605 " : "\u2606 ") + (e.seen ? e.name : "An ending not yet found"))); });
        threads.appendChild(card);
      });
    }
    var bonds = $("story-bonds");
    if (A.changed(bonds, JSON.stringify(s.bonds))) s.bonds.forEach(function (t) { bonds.appendChild(el("li", null, t)); });
    $("run-button").setAttribute("aria-disabled", String(Boolean(v.pending) || !s.anchor));
  }

  A.wireStory = function () {
    $("story-restart").addEventListener("click", function () {
      A.askThen("undersleep-story-restart", "Begin the story again from the first day? Endings you have found are remembered.", "Begin again", function () {
        choosing = true;
        renderStory();
        $("story-panel").scrollIntoView({ block: "nearest" });
      });
    });
  };
  A.renderers.push(renderStory);
})();
