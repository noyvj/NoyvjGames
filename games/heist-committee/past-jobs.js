// R4-HCMO-10: a phone list of finished jobs on the board. Swipe one sideways (or press Replay) to watch it again as
// story cards. The engine rebuilds the night from what was stored; watching changes nothing.
(function () {
  "use strict";
  var HC = window.HC;
  var section = document.getElementById("past-jobs");
  if (!HC || !section || !HC.paintBeat) return;
  var el = HC.el;
  var listNode = document.getElementById("past-jobs-list");
  var WORDS = { clean: "★ Clean getaway", loud: "⚠ Got it, loudly", stranded: "🚶 Stranded", bust: "✗ Empty-handed" };
  var box = null, card, progress, backBtn, nextBtn, job = null, beat = 0, returnTo = null;

  function button(id, text, onclick, cls) {
    return el("button", { type: "button", "data-testid": "heist-" + id, "class": cls || "", text: text, onclick: onclick });
  }

  function close() {
    if (!box || box.hidden) return;
    box.hidden = true;
    if (returnTo && returnTo.isConnected) returnTo.focus({ preventScroll: true });
  }

  function paint() {
    card.textContent = "";
    progress.textContent = "Replay: beat " + (beat + 1) + " of " + job.beats.length;
    if (beat === 0) card.appendChild(el("p", { "class": "note", text: job.name + ": " + job.title + ". Payout " + job.net + "." }));
    HC.paintBeat(card, job.beats[beat], job.events, beat);
    backBtn.disabled = beat === 0;
    nextBtn.textContent = beat === job.beats.length - 1 ? "Done" : "Next beat ▶";
  }

  function move(way) {
    if (way > 0 && beat === job.beats.length - 1) { close(); return; }
    beat = Math.max(0, Math.min(job.beats.length - 1, beat + way));
    paint();
  }

  function build() {
    if (box) return;
    progress = el("b");
    card = el("div", { "class": "story-card", tabindex: "0", "aria-live": "polite" });
    backBtn = button("replay-back", "◀ Back", function () { move(-1); });
    nextBtn = button("replay-next", "Next beat ▶", function () { move(1); }, "primary");
    box = el("div", { "class": "story-cards", id: "past-cards", role: "dialog", "aria-modal": "true", "aria-label": "A past job, watched again" }, [
      el("div", { "class": "story-cards-row" }, [progress, button("replay-close", "✕ Close", close)]),
      card,
      el("p", { "class": "story-hint", text: "Tap anywhere for the next beat." }),
      el("div", { "class": "story-cards-row" }, [backBtn, nextBtn])]);
    box.hidden = true;
    document.body.appendChild(box);
    box.addEventListener("click", function (e) { if (!e.target.closest("button")) move(1); });
    HC.onSwipe(box, move);
  }

  function replay(index, from) {
    var reply = HC.send({ action: "replay", index: index });
    if (!reply || !reply.replay) return;
    build();
    job = reply.replay;
    beat = 0;
    returnTo = from && from.isConnected ? from : listNode.querySelectorAll("button")[index];
    box.hidden = false;
    paint();
    card.focus({ preventScroll: true });
  }

  var drawn = "";
  HC.onRender.push(function (view) {
    var history = view.phase === "board" ? view.history || [] : [];
    section.hidden = !history.length;
    if (view.phase !== "board") close();
    var signature = JSON.stringify(history);
    if (signature === drawn) return;
    drawn = signature;
    listNode.textContent = "";
    history.forEach(function (h, i) {
      var go = button("replay-" + i, "▶ Replay", function () { replay(i, go); });
      go.setAttribute("aria-label", "Replay " + h.name);
      var row = el("li", {}, [el("span", {}, [el("b", { text: h.name }),
        el("small", { text: WORDS[h.cls] + ", payout " + h.net + (h.attempt > 1 ? ", attempt " + h.attempt : "") })]), go]);
      HC.onSwipe(row, function () { replay(i, go); });
      listNode.appendChild(row);
    });
  });

  document.addEventListener("keydown", function (e) {
    if (!box || box.hidden || e.ctrlKey || e.metaKey || e.altKey) return;
    var onButton = e.target.tagName === "BUTTON";
    if (e.key === "Tab") {
      var all = Array.prototype.filter.call(box.querySelectorAll("button, .story-card"), function (b) { return !b.disabled; });
      var i = all.indexOf(document.activeElement) + (e.shiftKey ? -1 : 1);
      e.preventDefault();
      all[(i + all.length) % all.length].focus();
    } else if (e.key === "Escape") {
      e.preventDefault();
      close();
    } else if (e.key === "ArrowRight" || (!onButton && (e.key === "Enter" || e.key === " "))) {
      e.preventDefault();
      move(1);
    } else if (e.key === "ArrowLeft") {
      e.preventDefault();
      move(-1);
    }
    e.stopImmediatePropagation();
  }, true);
})();
