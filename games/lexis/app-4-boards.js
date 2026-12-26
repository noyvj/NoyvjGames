/* Lexis, part 4 of 5: number bench, star map, glyph museum, globe, evidence board and its stray messages, sign keyboard, transmission cards and render(). */
(function () {
  "use strict";

  var A = window.LexisApp;
  var $ = A.$, addToMessage = A.addToMessage, describeMarks = A.describeMarks, fillOnce = A.fillOnce,
      guard = A.guard, lsSet = A.lsSet, ordinalIn = A.ordinalIn, partSvg = A.partSvg, renderAchievements = A.renderAchievements,
      renderBridge = A.renderBridge, renderCompound = A.renderCompound, renderInfo = A.renderInfo,
      renderNotebook = A.renderNotebook, renderReport = A.renderReport, renderScenes = A.renderScenes,
      renderStation = A.renderStation, renderStory = A.renderStory, renderTabs = A.renderTabs,
      renderTransmit = A.renderTransmit, saveResumeFrame = A.saveResumeFrame, seenTokens = A.seenTokens,
      setEnabled = A.setEnabled, setText = A.setText, signalNode = A.signalNode, tokenNode = A.tokenNode,
      tokenOfMessage = A.tokenOfMessage;

  // ---- number bench --------------------------------------------------------------------------

  function generateBenchTarget() {
    return "0" + (1 + Math.floor(Math.random() * 7)).toString(2).padStart(3, "0");   // never zero: that is already set
  }

  // The eight switches are built once and only relabelled after, so keyboard focus stays on the one just pressed.
  function benchSwitch(key, bit, name) {
    var button = el("button", "switch");
    button.type = "button";
    button.setAttribute("aria-label", "Bit " + (bit + 1) + " for " + name + " number");
    button.addEventListener("click", function () { A[key] ^= (1 << bit); renderBench(); });
    return button;
  }
  function renderBench(checked) {
    var targetEl = $("bench-target");
    targetEl.textContent = "";
    if (A.benchTarget) {
      var tNode = tokenNode(A.benchTarget);
      tNode.setAttribute("aria-label", "Target: " + A.benchTarget);
      targetEl.appendChild(tNode);
    } else {
      targetEl.textContent = "Press 'New puzzle' to start.";
    }

    [["bench-a", "currentBenchA", "first"], ["bench-b", "currentBenchB", "second"]].forEach(function (row) {
      fillOnce($(row[0]), "built", function (holder) {
        for (var bit = 3; bit >= 0; bit--) holder.appendChild(benchSwitch(row[1], bit, row[2]));   // 8, 4, 2, 1
      });
      $(row[0]).querySelectorAll("button").forEach(function (button, i) {
        var on = Boolean(A[row[1]] & (1 << (3 - i)));
        button.classList.toggle("on", on);
        button.setAttribute("aria-pressed", String(on));
        button.textContent = on ? "1" : "0";
      });
    });

    var resultEl = $("bench-result");
    var sum = A.currentBenchA + A.currentBenchB;
    if (!A.benchTarget) {
      setText(resultEl, "");
    } else if (sum > 7) {
      setText(resultEl, "Overflow! The bench only holds up to 7.");
    } else if (sum === parseInt(A.benchTarget.substring(1), 2)) {
      A.benchTarget = generateBenchTarget();
      A.currentBenchA = 0;
      A.currentBenchB = 0;
      renderBench();
      setText(resultEl, "Correct! Here is the next one.");
    } else {
      setText(resultEl, sum || checked ? "Not quite. Adjust the switches." : "");
    }
  }

  function renderStarMap() {
    var container = $("star-map-container");
    if (!container) return;
    var map = A.view.star_map || [];
    var discovered = new Set(A.view.discovered_stars || []);
    fillOnce(container, "built", function () {
      map.forEach(function (star) {
        var dot = el("button", "star-dot");
        dot.type = "button";
        dot.setAttribute("data-touch-exempt", "");    // a point on a map; style.css gives it the wider hit area
        dot.style.left = (star.x * 10) + "%";
        dot.style.top = (star.y * 10) + "%";
        dot.addEventListener("click", function () { A.send({ action: "tune_star", id: star.id }); });
        container.appendChild(dot);
      });
    });
    container.querySelectorAll(".star-dot").forEach(function (dot, i) {
      var star = map[i], tuned = discovered.has(star.id);
      dot.classList.toggle("discovered", tuned);
      dot.setAttribute("aria-label", tuned ? star.label + ", tuned" : "Untuned signal at " + star.x + "," + star.y);
    });
    var info = $("star-map-info");
    if (info && A.view.tuned_star) {
      setText(info, "Tuned: " + A.view.tuned_star.label + " at (" + A.view.tuned_star.x + ", " + A.view.tuned_star.y + "), strength " + A.view.tuned_star.strength);
      delete A.view.tuned_star;
    }
  }

  var MUSEUM_PLANETS = { pulse: 1, compound: 2, bridge: 3, tally: 4, turning: 5 };
  function renderMuseum() {
    var list = $("museum-wall");
    list.textContent = "";
    var places = {};
    (A.view.museum || []).forEach(function (item) {
      var n = places[item.planet] = (places[item.planet] || 0) + 1;
      var card = el("div", "museum-card" + (item.confirmed ? " confirmed" : ""));
      card.setAttribute("role", "group");
      var formBox = el("div", "museum-form"), name = item.form;
      // Signs are drawn, never written as their internal code letters (they would give a meaning away).
      if (item.planet === "pulse") formBox.appendChild(tokenNode(item.form));
      else if (item.planet === "compound" || item.planet === "bridge") {
        name = "sign " + n;
        formBox.appendChild(strayPart(item.form, A.view.sign_paths || {}));
      } else formBox.textContent = item.form;
      var planet = "Planet " + MUSEUM_PLANETS[item.planet];
      card.setAttribute("aria-label", planet + ", " + (item.planet === "pulse" ? "sign " + n : name) + (item.confirmed ? ", meaning: " + item.meaning : ", not yet confirmed"));
      card.appendChild(el("span", "museum-planet", planet));
      card.appendChild(formBox);
      card.appendChild(el("div", "museum-meaning", item.confirmed ? item.meaning : "?"));
      list.appendChild(card);
    });
  }

  function renderGlobe() {
    var container = $("globe-container");
    if (!container) return;
    var lamps = (A.view && A.view.station && A.view.station.lamps) ? A.view.station.lamps : 0;
    try {
      container.innerHTML = A.engine.globe_svg(lamps);
    } catch (e) { /* fallback to empty */ }
  }

  // ---- evidence board (R4-PX-19) -----------------------------------------------------------------
  // The fragments are the Pulse transmissions received so far; the player names what might be sending each one.
  // The names live in the engine (`name_pin`) and so in the save.
  function renderEvidenceBoard() {
    var pins = $("evidence-pins");
    var board = A.view.evidence || { fragments: [], pins: {} };
    fillOnce(pins, board.fragments.join(","), function () {
      board.fragments.forEach(function (marks, i) {
        var pin = document.createElement("div");
        pin.className = "evidence-pin";
        var fragment = document.createElement("div");
        fragment.className = "evidence-fragment";
        var label = document.createElement("strong");
        label.textContent = "Fragment " + (i + 1) + " ";
        fragment.appendChild(label);
        fragment.appendChild(signalNode(marks));
        var input = document.createElement("input");
        input.type = "text";
        input.className = "evidence-input";
        input.maxLength = 60;
        input.dataset.pin = String(i);
        input.placeholder = "What is sending this?";
        input.setAttribute("aria-label", "Your guess for what is sending fragment " + (i + 1));
        input.addEventListener("change", function () { A.send({ action: "name_pin", pin: i, text: input.value }); });
        pin.appendChild(fragment);
        pin.appendChild(input);
        pins.appendChild(pin);
      });
      if (!board.fragments.length) {
        var empty = document.createElement("p");
        empty.className = "note";
        empty.textContent = "Receive a transmission on planet 1 and it is pinned here.";
        pins.appendChild(empty);
      }
    });
    pins.querySelectorAll("input[type=text]").forEach(function (input) {
      var stored = board.pins[input.dataset.pin] || "";
      if (document.activeElement !== input && input.value !== stored) input.value = stored;
    });
  }

  // ---- evidence board, planets 2 and 3: stray messages and who sends them (FY-D8) ----------------
  // The fragments, the senders and the judging all come from the engine (senders.py); this only draws them.
  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text) node.textContent = text;
    return node;
  }
  function strayPart(code, paths) {
    var svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("class", "part");
    svg.setAttribute("aria-hidden", "true");
    svg.dataset.sign = code;
    var path = document.createElementNS("http://www.w3.org/2000/svg", "path");
    path.setAttribute("d", paths[code] || "");
    svg.appendChild(path);
    return svg;
  }
  function strayToken(token, paths) {
    if (token.kind === "number") return tokenNode(token.code);
    var span = el("span", token.kind === "marker" ? "glyph marker" : "glyph");
    span.dataset.sign = token.code;
    span.setAttribute("role", "img");
    span.setAttribute("aria-label", token.label);
    token.code.split("").forEach(function (code) { span.appendChild(strayPart(code, paths)); });
    return span;
  }
  function senderChoices(entry) {
    var box = el("div", "sender-choices"), field = el("fieldset");
    field.appendChild(el("legend", "", "Who is sending these?"));
    entry.senders.forEach(function (sender) {
      var label = el("label", "sender-choice"), radio = el("input");
      radio.type = "radio";
      radio.name = "sender-" + entry.id;
      radio.value = sender.id;
      var words = el("span");
      words.appendChild(el("strong", "", sender.name + ". "));
      words.appendChild(document.createTextNode(sender.habit));
      label.appendChild(radio);
      label.appendChild(words);
      field.appendChild(label);
    });
    var button = el("button", "", "Name the sender"), result = el("p", "sender-result");
    button.type = "button";
    result.setAttribute("role", "status");
    button.addEventListener("click", function () {
      var picked = field.querySelector("input:checked");
      result.textContent = "";
      if (!picked) { result.textContent = "Choose a sender first."; return; }
      A.send({ action: "identify", "case": entry.id, sender: picked.value });
    });
    box.appendChild(field);
    box.appendChild(button);
    box.appendChild(result);
    return box;
  }
  function senderCase(entry, paths) {
    var box = el("section", "sender-case" + (entry.solved ? " solved" : ""));
    box.dataset.case = entry.id;
    var heading = el("h3", "", entry.ready ? entry.title : "A stray message");
    heading.tabIndex = -1;
    box.appendChild(heading);
    if (!entry.ready) {
      box.appendChild(el("p", "note", "Receive every transmission on planet " + (entry.id === "compound" ? 2 : 3) +
        " and something else turns up here."));
      return box;
    }
    box.appendChild(el("p", "note", entry.intro));
    var list = el("ol", "sender-fragments");
    entry.fragments.forEach(function (fragment) {
      var item = el("li"), signs = el("span", "message");
      fragment.forEach(function (token) { signs.appendChild(strayToken(token, paths)); });
      item.appendChild(signs);
      list.appendChild(item);
    });
    box.appendChild(list);
    if (entry.solved) {
      box.appendChild(el("p", "sender-answer", "Named: " + entry.answer.name + ". " + entry.answer.habit));
      box.appendChild(el("p", "", entry.reveal));
    } else {
      box.appendChild(senderChoices(entry));
    }
    return box;
  }
  function renderSenders() {
    var data = A.view.senders || { cases: [] }, holder = $("sender-cases");
    setText($("senders-count"), data.cases.length ? "Senders named: " + data.named + " of " + data.total + "." : "");
    $("evidence-pins-heading").hidden = !data.cases.length;
    var signature = data.cases.map(function (c) { return c.id + ":" + c.ready + ":" + c.solved; }).join(",");
    fillOnce(holder, signature, function () {
      data.cases.forEach(function (entry) { holder.appendChild(senderCase(entry, data.paths)); });
    });
    var result = A.view.sender_result;
    if (!result) return;
    delete A.view.sender_result;
    var box = holder.querySelector('[data-case="' + result.case + '"]');
    if (!box) return;
    if (result.right) {                      // the choices are gone, so keep focus on this case and read the ending
      box.querySelector("h3").focus();
      A.announce(result.text);
    } else {
      box.querySelector(".sender-result").textContent = result.text;
    }
  }

  // ---- sign keyboard (R4-LEMO-4, phones only: the CSS hides it on wider screens) -----------------------
  // The signs you know, as a grid at the bottom. Names are ordinals, never the internal letters.
  function signKeyboardItems() {
    if (!A.view) return [];
    if (A.currentPlanet === "pulse") return seenTokens();
    if (A.currentPlanet === "compound") return A.view.letters || [];
    if (A.currentPlanet === "tally") return A.view.digits || [];
    if (A.currentPlanet === "turning") return (A.view.shapes || []).concat(A.view.digits || []);
    return Array.from(new Set((A.view.nouns || []).concat(A.view.markers || [], A.view.numbers || [])));
  }
  function signKeyboardButton(item) {
    if (A.currentPlanet === "tally" || A.currentPlanet === "turning") {
      var far = A.farSignButton(item);
      far.className = "sign-btn";
      return far;
    }
    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "sign-btn";
    if (A.currentPlanet === "pulse") {
      btn.appendChild(tokenNode(item));
      btn.setAttribute("aria-label", "Add group " + ordinalIn(seenTokens(), item) + " (" + describeMarks(item) + ")");
      btn.addEventListener("click", function () { A.addMarks(item); });
    } else if (A.currentPlanet === "compound") {
      btn.appendChild(partSvg(item));
      btn.setAttribute("aria-label", "Add part " + ordinalIn(A.view.letters, item));
      btn.addEventListener("click", function () { A.addPart(item); });
    } else {
      btn.appendChild(tokenOfMessage(item));
      var n = ordinalIn(A.view.nouns, item), m = ordinalIn(A.view.markers, item);
      btn.setAttribute("aria-label", n ? "Add thing " + n : m ? "Add small sign " + m : "Add number: " + describeMarks(item));
      btn.addEventListener("click", function () { addToMessage(item); });
    }
    return btn;
  }
  function renderSignKeyboard() {
    var kb = $("sign-keyboard"), grid = $("sign-grid");
    var items = signKeyboardItems();
    kb.hidden = !items.length;
    $("game").classList.toggle("has-sign-keyboard", items.length > 0);
    fillOnce(grid, A.currentPlanet + ":" + items.join(","), function () {
      items.forEach(function (item) { grid.appendChild(signKeyboardButton(item)); });
    });
  }

  // ---- transmission cards (R4-LEMO-1, phones only) ------------------------------------------------------
  // Received Pulse transmissions, one full-screen card at a time. Swipe up (or Next) for the following one; when
  // the last one is showing and more exist, Next also receives the next transmission. Nothing is timed, so there
  // is no autoplay to pause.
  var cardIndex = 0;
  function sceneChanges(scene) {
    var changes = [];
    if (scene.before.lamps !== scene.after.lamps) changes.push("lamps: " + scene.before.lamps + " → " + scene.after.lamps);
    if (scene.before.door !== scene.after.door) changes.push("door: " + scene.before.door + " → " + scene.after.door);
    return changes.length ? changes.join("; ") : "no change";
  }
  function sceneCardViewer() { return $("scene-card-viewer"); }
  function renderSceneCardToggle() {
    var btn = $("scene-card-toggle-button");
    btn.hidden = !(A.currentPlanet === "pulse" && (A.view.scenes || []).length > 0);
    if (btn.hidden && !sceneCardViewer().hidden) closeSceneCards();
    else if (!sceneCardViewer().hidden) renderSceneCard();
  }
  function renderSceneCard() {
    var scenes = A.view.scenes, total = scenes.length;
    cardIndex = Math.max(0, Math.min(cardIndex, total - 1));
    var scene = scenes[cardIndex], card = $("scene-card");
    card.textContent = "";
    if (!scene) return;
    var head = document.createElement("strong");
    head.textContent = "Transmission " + (cardIndex + 1);
    var what = document.createElement("div");
    what.className = "what";
    what.textContent = "The station: " + sceneChanges(scene);
    card.appendChild(head);
    card.appendChild(signalNode(scene.marks));
    card.appendChild(what);
    setText($("scene-card-count"), "Transmission " + (cardIndex + 1) + " of " + A.view.scenes_total);
    setEnabled("scene-card-prev", cardIndex > 0);
    setEnabled("scene-card-next", cardIndex < total - 1 || total < A.view.scenes_total);
  }
  function stepSceneCard(delta) {
    if (delta > 0 && cardIndex >= A.view.scenes.length - 1) {
      if (A.view.scenes.length < A.view.scenes_total) { cardIndex = A.view.scenes.length; A.send({ action: "next_scene" }); }
      return;
    }
    cardIndex = Math.max(0, cardIndex + delta);
    renderSceneCard();
  }
  function openSceneCards() {
    cardIndex = Math.max(0, A.view.scenes.length - 1);
    sceneCardViewer().hidden = false;
    $("scene-card-toggle-button").setAttribute("aria-expanded", "true");
    renderSceneCard();
    $("scene-card").focus();
  }
  function closeSceneCards() {
    sceneCardViewer().hidden = true;
    $("scene-card-toggle-button").setAttribute("aria-expanded", "false");
    if (!$("scene-card-toggle-button").hidden) $("scene-card-toggle-button").focus();
  }
  function wireSceneCards() {
    $("scene-card-toggle-button").addEventListener("click", openSceneCards);
    $("scene-card-close").addEventListener("click", closeSceneCards);
    guard("scene-card-prev", function () { stepSceneCard(-1); });
    guard("scene-card-next", function () { stepSceneCard(1); });
    var viewer = sceneCardViewer(), startY = null;
    viewer.addEventListener("touchstart", function (e) { startY = e.touches[0].clientY; }, { passive: true });
    viewer.addEventListener("touchend", function (e) {
      if (startY === null) return;
      var dy = e.changedTouches[0].clientY - startY;
      startY = null;
      if (dy < -50) stepSceneCard(1);
      else if (dy > 50) stepSceneCard(-1);
    }, { passive: true });
    viewer.addEventListener("keydown", function (e) {
      if (e.key === "Escape") { e.stopPropagation(); closeSceneCards(); }
      else if (e.key === "ArrowDown" || e.key === "PageDown") { e.preventDefault(); stepSceneCard(1); }
      else if (e.key === "ArrowUp" || e.key === "PageUp") { e.preventDefault(); stepSceneCard(-1); }
    });
  }

  // ---- home-screen card (R4-LEMO-7) -----------------------------------------------------------
  // The opening screen (shared/opening-screen.js) is the home screen; on a phone it shows where you stand. The last
  // summary is kept on this device, so the card is there before the engine has loaded; render() keeps it fresh.
  var HOME_KEY = "lexis:home";

  function homeSummary() {
    try {
      var home = JSON.parse(localStorage.getItem(HOME_KEY) || "null");
      return home && typeof home.goal === "string" ? home : null;
    } catch (e) { return null; }
  }

  function paintHomeCard() {
    var screen = document.querySelector("#opening-screen .opening-card");
    var home = homeSummary();
    if (!screen || !home) return;
    var card = screen.querySelector(".lexis-home-card");
    if (!card) {
      card = document.createElement("section");
      card.className = "lexis-home-card";
      card.setAttribute("aria-label", "Your progress");
      screen.insertBefore(card, screen.querySelector(".opening-menu"));
    }
    card.textContent = "";
    var list = document.createElement("dl");
    [["Planets contacted", home.contacted + " of " + home.planets], ["Signs decoded", home.signs + " of " + home.signs_total], ["Next goal", home.goal]].forEach(function (row) {
      var item = document.createElement("div");
      var term = document.createElement("dt");
      var value = document.createElement("dd");
      term.textContent = row[0];
      value.textContent = row[1];
      item.appendChild(term);
      item.appendChild(value);
      list.appendChild(item);
    });
    card.appendChild(list);
  }

  function renderHomeCard() {
    if (A.view.home) lsSet(HOME_KEY, JSON.stringify(A.view.home));
    paintHomeCard();
  }

  // The screen can open before this script runs, and again from the Menu button.
  new MutationObserver(paintHomeCard).observe(document.body, { childList: true });
  paintHomeCard();

  function render() {
    renderHomeCard();
    renderGlobe();
    renderAchievements();
    renderStory();
    renderReport();
    renderInfo();
    renderTabs();
    renderStarMap();
    renderMuseum();
    renderEvidenceBoard();
    renderSenders();
    renderSceneCardToggle();
    renderSignKeyboard();
    if (A.currentPlanet === "bridge") { renderBridge(); return; }
    if (A.currentPlanet === "compound") { renderCompound(); return; }
    if (A.currentPlanet === "tally" || A.currentPlanet === "turning") { A.renderFar(); return; }
    if (A.currentPlanet === "pulse") renderBench();
    renderStation();
    renderScenes();
    renderNotebook();
    renderTransmit();
    saveResumeFrame();   // also written when the page is left (app-1-core.js), for the planets that returned above
  }

  // what the other parts use (see the File map in CLAUDE.md)
  A.generateBenchTarget = generateBenchTarget; A.render = render; A.renderBench = renderBench;
  A.sceneChanges = sceneChanges; A.wireSceneCards = wireSceneCards;
})();
