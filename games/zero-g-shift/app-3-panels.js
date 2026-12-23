/* Zero-G Shift, part 3 of 4: the stats strip, the Bays panel with the Cargo Manifest (every deck, every bay open) and the tally. Glue only. */
(function () {
  "use strict";

  var A = window.ZeroGShiftApp;
  var $ = A.$, el = A.el, plural = A.plural, send = A.send, bumpStat = A.bumpStat;
  var MEDAL_WORDS = { par: "Par", close: "Par + 3", done: "Done" };

  function renderStats() {
    var v = A.view, t = v.totals;
    bumpStat("stat-cleared", t.cleared + "/" + t.bays);
    bumpStat("stat-par", t.par);
    bumpStat("stat-moves", v.tally.moves);
    bumpStat("stat-decks", t.decks_done + "/" + t.decks);
    bumpStat("stat-back", v.tally.back);
    bumpStat("stat-restarts", v.tally.restarts);
    bumpStat("stat-checks", v.tally.checks);
  }

  function renderManifest() {
    var m = A.view.manifest;
    A.setText($("manifest-summary"), m.text);
    var holder = $("manifest-holder");
    if (holder.dataset.svg !== m.svg) {
      holder.innerHTML = m.svg;
      holder.dataset.svg = m.svg;
    }
  }

  function renderDecks() {
    var body = $("bays-body");
    var sig = A.view.decks.map(function (d) {
      return d.bays.map(function (b) { return b.id + (b.best || "") + (b.current ? "*" : ""); }).join(",");
    }).join(";");
    if (body.dataset.sig === sig) return;
    body.dataset.sig = sig;
    body.textContent = "";
    A.view.decks.forEach(function (deck) {
      var section = el("section", "deck");
      section.appendChild(el("h3", null, "Deck " + deck.number + ": " + deck.name + " (" + deck.cleared + "/" + deck.bays.length + " delivered, " + deck.par + " at par)"));
      section.appendChild(el("p", "note", deck.blurb));
      var ul = el("ul", "bay-grid");
      deck.bays.forEach(function (b) {
        var li = document.createElement("li");
        var btn = el("button", "bay-btn" + (b.cleared ? " cleared" : "") + (b.current ? " current" : "") + (b.medal === "par" ? " par" : ""));
        btn.type = "button";
        btn.setAttribute("data-id", b.id);
        btn.setAttribute("data-testid", "zero-g-shift-bay-" + b.id);
        btn.appendChild(el("span", "bname", b.number + ". " + b.name));
        btn.appendChild(el("span", "bmeta", b.cleared ? "Delivered in " + plural(b.best, "move", "moves") + " - " + MEDAL_WORDS[b.medal] + " medal" : "Not delivered (par " + b.par + ")"));
        li.appendChild(btn);
        ul.appendChild(li);
      });
      section.appendChild(ul);
      body.appendChild(section);
    });
  }

  function onPick(e) {
    var node = e.target.closest ? e.target.closest("[data-id]") : null;
    if (!node || node.disabled) return;
    send({ action: "pick", bay: node.getAttribute("data-id") });
    if (window.NOYVJ_LAYOUT !== "pc" && $("bay-panel").scrollIntoView) $("bay-panel").scrollIntoView({ block: "start" });      // the Desktop layout never scrolls the page
  }

  A.wirePanels = function () {
    A.wirePanelToggle("bays-toggle-button", "bays-panel");
    $("bays-body").addEventListener("click", onPick);
    $("manifest-holder").addEventListener("click", onPick);
    $("manifest-holder").addEventListener("keydown", function (e) {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onPick(e); }
    });
  };
  A.renderers.push(renderStats, renderManifest, renderDecks);
})();
