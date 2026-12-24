/* Last Line, part 5: the campaign screen (shared/level-select.js draws it) and the card shown when a run is over. */
(function () {
  "use strict";

  var A = window.LastLineApp;
  var $ = A.$, setText = A.setText, send = A.send;
  var picker = null;

  function starText(n) { return "★★★".slice(0, n) + "☆☆☆".slice(n); }

  function startLevel(id) {
    var go = function () { A.selected = null; send({ action: "level", level: id }); };
    var r = A.view.run;
    if (!r.over && (r.wave > 1 || r.built > 0)) A.askThen("last-line-level", "Leave this run and start that garden? The towers and wave count of this run are lost.", "Start the garden", go, false);
    else go();
  }
  A.startLevel = startLevel;

  function ensurePicker() {
    if (picker || !window.NoyvjLevels) return;
    var c = A.view.campaign;
    picker = window.NoyvjLevels.create({
      title: c.title,
      levels: c.levels.map(function (l) {
        return { id: l.id, title: l.name, blurb: l.blurb + " " + A.plural(l.waves, "wave") + ".", kind: l.kind };
      }),
      onStart: startLevel
    });
  }

  A.openCampaign = function () {
    if (!A.view || A.replay) return;
    ensurePicker();
    var done = [], best = {};
    A.view.campaign.levels.forEach(function (l) {
      if (l.stars) { done.push(l.id); best[l.id] = { value: l.stars, text: starText(l.stars) + " (" + l.stars + " of 3)" }; }
    });
    picker.setState({ done: done, best: best });
    picker.open();
  };

  function renderResult() {
    var v = A.view, r = v.run, c = v.campaign.current, card = $("result-card");
    card.hidden = !r.over || Boolean(A.replay);
    $("next-level-button").hidden = !(c && r.over === "won" && c.next);
    $("retry-button").hidden = !c;
    $("endless-button").hidden = Boolean(c);
    if (card.hidden) return;
    if (r.over === "won") {
      setText($("result-title"), c.name + " held: " + starText(c.run_stars) + " (" + c.run_stars + " of 3 stars)");
      setText($("result-text"), c.run_stars === 3 ? "Nothing got through. Perfect." : "Lose no lives for three stars; keep at least half for two. Your best stars are kept.");
    } else {
      setText($("result-title"), "The line has fallen");
      setText($("result-text"), c ? "No harm done: the garden is the same every time, so you can learn its ways and try again." : "You reached wave " + r.wave + ". Best wave survived: " + v.best_wave + ".");
    }
  }

  A.wireCampaign = function () {
    $("campaign-button").addEventListener("click", A.openCampaign);
    $("next-level-button").addEventListener("click", function () { startLevel(A.view.campaign.current.next); });
    $("retry-button").addEventListener("click", function () { startLevel(A.view.campaign.current.id); });
    $("endless-button").addEventListener("click", function () { A.startNewRun(null); });
  };
  A.renderers.push(renderResult);
})();
