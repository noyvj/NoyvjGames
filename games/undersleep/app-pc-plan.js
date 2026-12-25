/* Undersleep, Desktop layout only: the flat 24-hour strip under the ring. Does nothing on the Classic page. Glue only. */
(function () {
  "use strict";

  if (window.NOYVJ_LAYOUT !== "pc") return;
  var A = window.UndersleepApp;
  var $ = A.$;

  var strip = $("strip-holder");
  strip.hidden = false;

  // ---- the strip: the same blocks as the ring, so dragging on either one moves it on both ---------------------------------------
  function stripAt(event) {
    var box = strip.querySelector("svg").getBoundingClientRect();
    var part = Math.max(0, Math.min(0.999, (event.clientX - box.left) / box.width));
    return { minutes: Math.floor(part * 96) * 15, high: (event.clientY - box.top) / box.height };
  }
  A.dragSurface(strip, stripAt, function (at) {
    if (at.high < 0.85) A.send({ action: "add", kind: A.chosenKind(), start: at.minutes });
  });
  A.renderers.push(function () { A.svg(strip, A.view.strip); });

  // ---- the hover card: what a block is doing (also shown for a focused row, so the keyboard gets it too) -------------------------
  var el = A.el;
  A.want.cards = true;
  var card = el("div", "hover-card");
  card.id = "hover-card";
  card.setAttribute("role", "tooltip");
  card.hidden = true;
  document.body.appendChild(card);
  var shown = null;           // { start, x, y }

  function paint() {
    var data = shown && A.view && A.view.cards[shown.start];
    card.hidden = !data;
    if (!data) return;
    card.textContent = "";
    card.appendChild(el("strong", null, data.title));
    card.appendChild(el("p", null, data.time));
    if (data.fit) card.appendChild(el("p", "strong", data.fit));
    if (data.effects.length) card.appendChild(el("p", null, "It adds to today: " + data.effects.join(", ")));
    data.neighbours.concat(data.notes).forEach(function (t) { card.appendChild(el("p", "note", t)); });
    var w = card.offsetWidth, h = card.offsetHeight;
    card.style.left = Math.max(4, Math.min(window.innerWidth - w - 4, shown.x + 14)) + "px";
    card.style.top = Math.max(4, shown.y + 14 + h > window.innerHeight ? shown.y - h - 10 : shown.y + 14) + "px";
  }
  A.hideCard = function () { shown = null; card.hidden = true; };

  function hovered(target) {
    return target && target.closest ? target.closest(".us-block[data-start], .block-row[data-start]") : null;
  }
  document.addEventListener("pointermove", function (event) {
    if (event.buttons) return A.hideCard();
    var node = hovered(event.target);
    if (!node || (event.target.closest && event.target.closest("button"))) { if (shown && !shown.focus) A.hideCard(); return; }
    shown = { start: node.getAttribute("data-start"), x: event.clientX, y: event.clientY };
    paint();
  });
  document.addEventListener("pointerdown", A.hideCard);
  document.addEventListener("focusin", function (event) {
    var row = event.target.classList && event.target.classList.contains("block-row") ? event.target : null;
    if (!row || !row.matches(":focus-visible")) { if (shown && shown.focus) A.hideCard(); return; }
    var box = row.getBoundingClientRect();
    shown = { start: row.getAttribute("data-start"), x: box.left, y: box.bottom - 10, focus: true };
    paint();
  });
  document.addEventListener("keydown", function (event) { if (event.key === "Escape") A.hideCard(); });
  window.addEventListener("scroll", A.hideCard, true);
  A.renderers.push(paint);
})();
