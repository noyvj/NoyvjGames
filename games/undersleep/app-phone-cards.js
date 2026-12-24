/* Undersleep, phone layout: the day's debrief as a row of story cards, one per beat, that you flick through. Swiping only moves
   between cards. Glue only; every word is the engine's. */
(function () {
  "use strict";

  var A = window.UndersleepApp;
  var $ = A.$, el = A.el, setText = A.setText;
  var cards = $("story-cards");
  var shownReport = null;        // the report the cards were built from

  function count() { return cards.children.length; }
  function current() { return cards.clientWidth ? Math.round(cards.scrollLeft / cards.clientWidth) : 0; }
  function sync() {
    var at = Math.max(0, Math.min(count() - 1, current()));
    setText($("story-count"), (at + 1) + " of " + count());
    $("story-back").setAttribute("aria-disabled", String(at === 0));
    $("story-next").setAttribute("aria-disabled", String(at === count() - 1));
  }
  function go(step) {
    var at = Math.max(0, Math.min(count() - 1, current() + step));
    cards.scrollTo({ left: at * cards.clientWidth, behavior: document.documentElement.getAttribute("data-reduced-motion") === "true" ? "auto" : "smooth" });
  }
  function card(build) {
    var node = el("article", "story-card");
    build(node);
    cards.appendChild(node);
  }
  function build(d) {
    var r = d.report;
    cards.textContent = "";
    card(function (node) {
      var scene = el("div", "scene-holder");
      scene.innerHTML = d.scene;
      node.appendChild(scene);
      node.appendChild(el("p", "stars", "\u2605\u2605\u2605".slice(0, r.stars) + "\u2606\u2606\u2606".slice(0, 3 - r.stars)));
      node.appendChild(el("p", "strong", "Swipe for the rest of the day."));
    });
    var beats = document.documentElement.getAttribute("data-notes") === "off" ? [] : (r.lines || []);
    beats.concat(r.meanwhile || []).forEach(function (text) {
      card(function (node) { node.appendChild(el("p", "story-beat", text)); });
    });
    card(function (node) {
      node.appendChild(el("p", "strong", "The numbers"));
      var list = el("ul", "chips");
      [["Energy", r.energy], ["Mood", r.mood], ["Rhythm", r.rhythm]].forEach(function (p) {
        list.appendChild(el("li", null, p[0] + " " + (p[1] > 0 ? "+" : "") + p[1]));
      });
      list.appendChild(el("li", null, "Output +" + r.output));
      list.appendChild(el("li", null, "Goodwill +" + r.goodwill));
      node.appendChild(list);
    });
    cards.scrollLeft = 0;
    sync();
  }

  A.renderers.push(function () {
    var d = A.view.debrief;
    if (d) shownReport = d;          // only the reply that finished a day carries it
    var phone = A.isPhone && A.isPhone();
    $("debrief-card").classList.toggle("as-cards", Boolean(phone && shownReport));
    if (phone && shownReport && (d || !count())) build(shownReport);
  });
  cards.addEventListener("scroll", sync, { passive: true });
  $("story-back").addEventListener("click", function () { go(-1); });
  $("story-next").addEventListener("click", function () { go(1); });
  cards.addEventListener("keydown", function (e) {
    if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
    e.preventDefault();
    go(e.key === "ArrowRight" ? 1 : -1);
  });
})();
