// R4-HCMO-4: on a phone the job plays as full-screen story cards, one beat to a card. A tap anywhere (or Enter,
// Space, the right arrow or a swipe to the left) moves on; Back or a swipe to the right looks again. Close returns
// to the timeline and list, and that choice is remembered. This only drives play.js's playback; no game logic.
(function () {
  "use strict";
  var HC = window.HC;
  if (!HC) return;

  // one beat's events on a card (also used to watch a past job again, past-jobs.js)
  HC.paintBeat = function (card, beatName, events, index) {
    var el = HC.el, list = el("ul");
    card.appendChild(el("h3", { text: beatName }));
    events.forEach(function (ev) {
      if (ev.beat !== index) return;
      if (ev.type === "beat") {
        card.appendChild(el("p", { "class": "note", text: ev.text + (ev.note ? " " + ev.note : "") }));
        return;
      }
      var mark = ev.outcome === "fail" ? "✗ " : ev.outcome === "partial" ? "~ " : ev.type === "complication" ? "⚡ " : ev.type === "absorb" ? "🛡 " :
        ev.type === "goal" ? "★ " : ev.outcome === "success" || ev.outcome === "crit" ? "✓ " : "";
      list.appendChild(el("li", {}, [el("span", { text: mark + ev.text }),
        ev.why ? el("span", { "class": "ev-why", text: "Why: " + ev.why }) : null,
        ev.flavor ? el("span", { "class": "ev-flavor", text: ev.flavor }) : null]));
    });
    card.appendChild(list);
    card.scrollTop = 0;
  };

  // a sideways swipe on `node`: go(1) for leftwards (onward), go(-1) for rightwards
  HC.onSwipe = function (node, go) {
    var from = null;
    node.addEventListener("touchstart", function (e) {
      from = e.touches.length === 1 ? { x: e.touches[0].clientX, y: e.touches[0].clientY } : null;
    }, { passive: true });
    node.addEventListener("touchend", function (e) {
      if (!from) return;
      var dx = e.changedTouches[0].clientX - from.x, dy = e.changedTouches[0].clientY - from.y;
      from = null;
      if (Math.abs(dx) < 50 || Math.abs(dx) < Math.abs(dy) * 1.5) return;
      if (e.cancelable) e.preventDefault();
      go(dx < 0 ? 1 : -1);
    });
  };

  var stage = document.getElementById("playback-body");
  if (!HC || !HC.playback || !stage) return;
  var el = HC.el;
  var phone = window.matchMedia("(max-width: 640px)");
  var KEY = "heist-story-cards";
  var box = null, card, progress, hint, backBtn, nextBtn, skipBtn, finishBtn, opener = null, running = false;

  function wanted() { return phone.matches && window.NOYVJ_LAYOUT !== "pc"; }
  function isOpen() { return box && !box.hidden; }
  function remember(value) { try { localStorage.setItem(KEY, value); } catch (e) { /* convenience only */ } }
  function optedOut() { try { return localStorage.getItem(KEY) === "off"; } catch (e) { return false; } }

  function button(id, text, onclick, cls) {
    return el("button", { type: "button", "data-testid": "heist-cards-" + id, "class": cls || "", text: text, onclick: onclick });
  }

  function build() {
    if (box) return;
    progress = el("b");
    card = el("div", { "class": "story-card", tabindex: "0", "aria-live": "polite" });
    hint = el("p", { "class": "story-hint" });
    backBtn = button("back", "◀ Back", function () { HC.playback.back(); });
    nextBtn = button("next", "Next beat ▶", function () { HC.playback.forward(); }, "primary");
    skipBtn = button("skip", "Skip to the end", function () { document.getElementById("pb-skip").click(); });
    finishBtn = button("finish", "See the payout", function () { document.getElementById("pb-finish").click(); }, "primary");
    box = el("div", { "class": "story-cards", id: "story-cards", role: "dialog", "aria-modal": "true", "aria-label": "The job, as story cards" }, [
      el("div", { "class": "story-cards-row" }, [progress, button("close", "✕ Close cards", function () { remember("off"); close(); })]),
      card, hint,
      el("div", { "class": "story-cards-row" }, [backBtn, nextBtn, finishBtn, skipBtn])]);
    box.hidden = true;
    document.body.appendChild(box);
    box.addEventListener("click", function (e) { if (!e.target.closest("button")) HC.playback.forward(); });
    HC.onSwipe(box, function (way) { if (way > 0) HC.playback.forward(); else HC.playback.back(); });
  }

  function paint() {
    var view = HC.view;
    if (!isOpen() || !view || view.phase !== "playback") return;
    var pb = view.playback, shown = HC.playback.shown();
    card.textContent = "";
    progress.textContent = shown ? "Beat " + shown + " of " + pb.n : "Ready";
    if (!shown) {
      card.appendChild(el("h3", { text: view.target.name }));
      card.appendChild(el("p", { text: "The crew are in position." }));
    } else {
      HC.paintBeat(card, view.beats[shown - 1].name, pb.events, shown - 1);
    }
    card.scrollTop = 0;
    var end = pb.done && shown >= pb.cursor;
    hint.textContent = end ? "That was the last beat." : "Tap anywhere for the next beat.";
    backBtn.disabled = shown === 0;
    nextBtn.hidden = end;
    skipBtn.hidden = pb.done;
    finishBtn.hidden = !end;
    if (document.activeElement && document.activeElement.hidden) card.focus({ preventScroll: true });
  }

  function open() {
    if (!wanted()) return;
    build();
    box.hidden = false;
    paint();
    card.focus({ preventScroll: true });
  }

  function close() {
    if (!isOpen()) return;
    box.hidden = true;
    if (opener && opener.isConnected && opener.offsetParent) opener.focus({ preventScroll: true });
  }

  HC.playback.onChange.push(function () {
    var controls = stage.querySelector(".pb-controls");
    if (controls && !opener) {
      opener = button("open", "📖 Story cards", function () { remember("on"); open(); }, "story-cards-open");
      controls.appendChild(opener);
    }
    paint();
  });
  HC.onRender.push(function (view) {
    if (view.phase !== "playback") { close(); running = false; return; }
    if (!running) { running = true; if (!optedOut()) open(); }
  });
  if (phone.addEventListener) phone.addEventListener("change", function () { if (!wanted()) close(); });

  // While the cards are up they own the keyboard.
  document.addEventListener("keydown", function (e) {
    if (!isOpen() || e.ctrlKey || e.metaKey || e.altKey) return;
    var onButton = e.target.tagName === "BUTTON";
    if (e.key === "Tab") {
      var all = Array.prototype.filter.call(box.querySelectorAll("button, .story-card"), function (b) { return !b.disabled && !b.hidden; });
      var i = all.indexOf(document.activeElement) + (e.shiftKey ? -1 : 1);
      e.preventDefault();
      all[(i + all.length) % all.length].focus();
    } else if (e.key === "Escape") {
      e.preventDefault();
      remember("off");
      close();
    } else if (e.key === "ArrowRight" || (!onButton && (e.key === "Enter" || e.key === " "))) {
      e.preventDefault();
      HC.playback.forward();
    } else if (e.key === "ArrowLeft") {
      e.preventDefault();
      HC.playback.back();
    }
    e.stopImmediatePropagation();
  }, true);
})();
