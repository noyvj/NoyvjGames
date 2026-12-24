/* Last Line, phone layout: a short card after each wave with what got through and what the towers hit. Swipe it down, or press Close. */
(function () {
  "use strict";

  var A = window.LastLineApp;
  if (A.isPc) return;
  var $ = A.$, el = A.el, setText = A.setText, plural = A.plural;
  var card = $("wave-card"), from = null, moved = 0;

  A.closeWaveCard = function () {
    card.hidden = true;
    card.style.transform = "";
  };

  A.afterWave = function (view) {
    var s = view.last;
    if (!A.isPhone() || !s) return;
    if (A.sheet) A.sheet.close();
    setText($("wave-card-title"), "Wave " + s.wave + (s.leaked ? ": " + plural(s.leaked, "leak") : ": nothing got through"));
    var list = $("wave-card-list");
    list.textContent = "";
    [plural(s.leaked, "enemy", "enemies") + " reached the tower, costing " + plural(s.lost, "life", "lives"),
      plural(s.hits, "hit") + " landed, " + plural(s.kills, "enemy", "enemies") + " defeated",
      plural(s.gold + s.bonus, "gold", "gold") + " earned",
      plural(s.lives, "life", "lives") + " left"].forEach(function (t) { list.appendChild(el("li", null, t)); });
    card.style.transform = "";
    card.hidden = false;
  };

  // A downward swipe only puts the card away: nothing is spent or lost.
  card.addEventListener("pointerdown", function (e) {
    if (e.target.closest("button")) return;
    from = e.clientY;
    moved = 0;
    try { card.setPointerCapture(e.pointerId); } catch (err) { /* synthetic events */ }
  });
  card.addEventListener("pointermove", function (e) {
    if (from === null) return;
    moved = Math.max(0, e.clientY - from);
    card.style.transform = "translateY(" + moved + "px)";
  });
  ["pointerup", "pointercancel"].forEach(function (name) {
    card.addEventListener(name, function () {
      if (from === null) return;
      from = null;
      if (moved > 50) A.closeWaveCard();
      else card.style.transform = "";
    });
  });
  $("wave-card-close").addEventListener("click", A.closeWaveCard);
  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && !card.hidden) A.closeWaveCard(); });
  A.renderers.push(function () {
    if (A.replay || !A.view.last || !A.isPhone()) A.closeWaveCard();
  });
})();
