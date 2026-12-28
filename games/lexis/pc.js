/* Lexis, Desktop boot only (loaded by pc.html). The guided tutorial for the Desktop layout: the Classic
   walkthrough points at the Crew log and About buttons, which the Desktop layout moves into icons, the Menu
   and windows. index.html uses these steps when they exist (window.LEXIS_PC_TUTORIAL_STEPS) and its own
   otherwise. */
window.LEXIS_PC_TUTORIAL_STEPS = [
  {
    title: "Welcome, officer",
    text: "You are the communications officer on a survey ship. Each planet speaks a language nobody has translated: your job is to work out what its signals mean, then answer. This walkthrough covers the Desktop layout. Skip it any time, and reopen it later from the Menu (or press Escape).",
  },
  {
    selector: "#pc-readouts",
    title: "Contact at a glance",
    text: "This chip counts the planets you have made contact with. Contact is how the story moves on: each one brings the next planet into range and adds a crew log entry.",
  },
  {
    selector: "#goal-line",
    title: "The crew's request",
    text: "The crew tells you what they need from each planet. When you manage it, contact is made. The planet tabs just above choose which world you are looking at; the next one stays out of range until the last one answers.",
  },
  {
    selector: "#transmissions-panel",
    title: "Watch what happens",
    text: "Each transmission is a signal and what the station did when it arrived. Press Receive next transmission, then compare them: what stays the same, and what changes? Everything you need is shown here before you are asked to rely on it.",
  },
  {
    selector: "#notebook-panel",
    title: "Write your guesses",
    text: "On the right is your notebook. Write what you think each group of marks means. Nothing here is marked right or wrong. Ticking entries and pressing Check tells you how many are right, never which.",
  },
  {
    selector: "#transmit-panel",
    title: "Answer",
    text: "Build a signal and send it. On Planet 1 you can type S for a short tick and L for a long bar, Backspace to take the last mark off and Delete to clear it. The station answers in its own terms, and when it cannot understand you, it says why.",
  },
  {
    selector: "#tab-compound",
    title: "Planet 2",
    text: "When planet 1 answers, a second world comes into range. Its signs are built from parts, so learning the parts lets you read signs nobody showed you.",
  },
  {
    selector: "#tab-bridge",
    title: "Planet 3",
    text: "The third world builds on the first two: things you learned on planet 2, numbers from planet 1, and a few new marks that change what a message does. Contact here needs a particular result on its counter, and the crew tells you which.",
  },
  {
    title: "Farther worlds",
    text: "Past planet 3 there are two fainter worlds. Each comes into range when the one before it answers. Watch, write and answer as before, and check what you think you already know.",
  },
  {
    selector: "#pc-menu-button",
    title: "Icons and the Menu",
    text: "The three icons open the Crew log, your Achievements and Settings (text size, reduce motion, effects, high contrast and the theme). The Menu, or Escape when nothing else is open, holds the rest: this tutorial, About Lexis with its named sources, What's New, and the Contact report once you reach planet 3. Each opens as a window over the game, and Escape closes the top one.",
  },
  {
    title: "You are ready",
    text: "Every word can be worked out from what you are shown. Take your time.",
  },
];

/* What a notebook row holds: the sign as it is named on screen, and the player's own words for it. */
function lexisNotebookRow(li) {
  var sign = li.querySelector("[data-sign]"), input = li.querySelector("input[type=text]");
  if (!input) return null;
  return { sign: sign ? sign.getAttribute("aria-label") || "" : li.textContent.trim(), gloss: input.value.trim() };
}

/* Hover line on crew-log entries showing planet and scene (PC only) */
document.addEventListener("DOMContentLoaded", function () {
  var observer = new MutationObserver(function () {
    var entries = document.querySelectorAll("#crew-log-entries > *");
    for (var i = 0; i < entries.length; i++) {
      var el = entries[i];
      if (!el.dataset.source) {
        var text = el.textContent || "";
        var planet = "1";
        var m = text.match(/Planet (\d+)/);
        if (m) planet = m[1];
        el.dataset.source = "Planet " + planet + " • Scene " + (i + 1);
      }
    }
  });
  observer.observe(document.getElementById("crew-log-entries"), { childList: true, subtree: true });
});

document.addEventListener("DOMContentLoaded", function () {
  /* Notebook search (PC only) */
  var searchInput = null;
  var matches = [];
  var matchIndex = -1;

  function initSearch() {
    searchInput = document.createElement("input");
    searchInput.id = "pc-notebook-search";
    searchInput.type = "text";
    searchInput.placeholder = "Search notebook (/)";
    searchInput.className = "pc-notebook-search-input";
    document.body.appendChild(searchInput);

    searchInput.addEventListener("input", function () { filterNotebook(); });
    searchInput.addEventListener("keydown", function (e) {
      if (e.key === "ArrowDown") { e.preventDefault(); moveMatch(1); }
      else if (e.key === "ArrowUp") { e.preventDefault(); moveMatch(-1); }
      else if (e.key === "Escape") { closeSearch(); }
    });

    document.addEventListener("keydown", function (e) {
      if (e.key === "/" && !searchInput.matches(":focus") && !isTypingInInput()) {
        e.preventDefault();
        openSearch();
      }
    });
  }

  function isTypingInInput() {
    var tag = document.activeElement.tagName.toLowerCase();
    return tag === "input" || tag === "textarea" || document.activeElement.isContentEditable;
  }

  function openSearch() {
    searchInput.value = "";
    searchInput.hidden = false;
    searchInput.focus();
    filterNotebook();
  }

  function closeSearch() {
    searchInput.hidden = true;
    searchInput.blur();
    document.querySelectorAll(".notebook-list li").forEach(function(li) {
      li.style.display = "";
      li.classList.remove("search-match");
    });
  }

  function filterNotebook() {
    var query = searchInput.value.toLowerCase().trim();
    var allItems = Array.from(document.querySelectorAll(".notebook-list li"));
    matches = [];
    matchIndex = -1;

    allItems.forEach(function(li) {
      var row = lexisNotebookRow(li);
      if (!query || (row && (row.sign + " " + row.gloss).toLowerCase().includes(query))) {
        li.style.display = "";
        matches.push(li);
      } else {
        li.style.display = "none";
      }
    });

    if (matches.length > 0 && matchIndex === -1) {
      moveMatch(1);
    } else if (matchIndex >= matches.length) {
      matchIndex = matches.length - 1;
    }
    highlightMatch();
  }

  function moveMatch(dir) {
    if (matches.length === 0) return;
    matchIndex += dir;
    if (matchIndex < 0) matchIndex = matches.length - 1;
    if (matchIndex >= matches.length) matchIndex = 0;
    highlightMatch();
  }

  function highlightMatch() {
    var still = document.documentElement.getAttribute("data-reduced-motion") === "true";
    matches.forEach(function(li, i) {
      li.classList.toggle("search-match", i === matchIndex);
      if (i === matchIndex) li.scrollIntoView({ behavior: still ? "auto" : "smooth", block: "nearest" });
    });
  }

  initSearch();
  // pc-shell builds the top bar after this file runs, so the box moves into its toolbar once everything is in place.
  window.addEventListener("load", function () {
    var bar = document.querySelector("#pc-topbar > .game-toolbar");
    if (bar) bar.insertBefore(searchInput, bar.firstChild);
  });
});

document.addEventListener("DOMContentLoaded", function () {
  /* Pin a scene to a floating player (PC only) */
  var pinnedPanel = null;
  var currentPinnedScene = null;

  function createPinnedPanel() {
    if (pinnedPanel) return pinnedPanel;
    pinnedPanel = document.createElement("div");
    pinnedPanel.className = "lexis-pinned-scene";
    pinnedPanel.setAttribute("role", "dialog");
    pinnedPanel.setAttribute("aria-label", "Pinned scene");
    pinnedPanel.innerHTML = `
      <div class="lexis-pinned-scene-header">
        <span>Pinned scene</span>
        <button type="button" class="lexis-pinned-scene-close" aria-label="Close pinned scene">&times;</button>
      </div>
      <div class="lexis-pinned-scene-content"></div>
    `;
    document.body.appendChild(pinnedPanel);
    pinnedPanel.querySelector(".lexis-pinned-scene-close").addEventListener("click", function () {
      closePinnedScene();
    });
    return pinnedPanel;
  }

  function openPinnedScene(sceneEl) {
    var panel = createPinnedPanel();
    if (currentPinnedScene === sceneEl) {
      closePinnedScene();
      return;
    }
    currentPinnedScene = sceneEl;
    panel.querySelector(".lexis-pinned-scene-content").innerHTML = sceneEl.innerHTML;
    panel.setAttribute("open", "");
    
    document.querySelectorAll(".scene-list li .pin-btn").forEach(function(btn) {
      btn.classList.remove("active");
    });
    var pinBtn = sceneEl.querySelector(".pin-btn");
    if (pinBtn) pinBtn.classList.add("active");
  }

  function closePinnedScene() {
    if (pinnedPanel) pinnedPanel.removeAttribute("open");
    currentPinnedScene = null;
    document.querySelectorAll(".scene-list li .pin-btn").forEach(function(btn) {
      btn.classList.remove("active");
    });
  }

  document.addEventListener("click", function (e) {
    var pinBtn = e.target.closest(".pin-btn");
    if (!pinBtn) return;
    var sceneEl = pinBtn.closest(".scene-list li");
    if (sceneEl) openPinnedScene(sceneEl);
  });

  function ensurePinButtons() {
    document.querySelectorAll(".scene-list li").forEach(function(li) {
      if (!li.querySelector(".pin-btn")) {
        var btn = document.createElement("button");
        btn.type = "button";
        btn.className = "pin-btn";
        btn.textContent = "📌";
        btn.setAttribute("aria-label", "Pin this scene");
        li.appendChild(btn);
      }
    });
  }

  ensurePinButtons();
  var observer = new MutationObserver(function () { ensurePinButtons(); });
  document.querySelectorAll(".scene-list").forEach(function(list) {
    observer.observe(list, { childList: true });
  });
});

/* R4-LEPC-1: hover any sign to light up every copy of it. app.js writes data-sign on each drawn sign (a pulse
   group, a glyph, a small sign); the story and crew log never show signs, so they have nothing to light. Only
   document-level listeners here, so it does not matter that this file loads before the page is built. */
(function () {
  function outermostSign(node) {
    var sign = node && node.closest ? node.closest("[data-sign]") : null;
    while (sign && sign.parentElement && sign.parentElement.closest("[data-sign]")) {
      sign = sign.parentElement.closest("[data-sign]");
    }
    return sign;
  }
  function clearMatches() {
    document.querySelectorAll(".sign-match").forEach(function (el) { el.classList.remove("sign-match"); });
  }
  document.addEventListener("mouseover", function (e) {
    var sign = outermostSign(e.target);
    clearMatches();
    if (!sign) return;
    document.querySelectorAll("[data-sign]").forEach(function (el) {
      if (el.dataset.sign === sign.dataset.sign && outermostSign(el) === el) el.classList.add("sign-match");
    });
  });
  document.addEventListener("mouseout", function (e) {
    if (!e.relatedTarget || !outermostSign(e.relatedTarget)) clearMatches();
  });
})();

document.addEventListener("DOMContentLoaded", function () {
  /* Double-click a scene to jump to the notebook row of a sign in it (PC only) */
  document.addEventListener("dblclick", function (e) {
    var sceneLi = e.target.closest(".scene-list li");
    if (!sceneLi) return;
    var list = sceneLi.closest('[id^="planet-"]').querySelector(".notebook-list");
    var rows = list ? Array.from(list.children) : [];
    var target = null;
    Array.from(sceneLi.querySelectorAll("[data-sign]")).some(function (sign) {
      target = rows.find(function (row) {
        var own = row.querySelector("[data-sign]");
        return own && own.dataset.sign === sign.dataset.sign;
      });
      return Boolean(target);
    });
    if (!target) return;
    var still = document.documentElement.getAttribute("data-reduced-motion") === "true";
    target.scrollIntoView({ behavior: still ? "auto" : "smooth", block: "nearest" });
    target.classList.add("notebook-jumped");
    setTimeout(function () { target.classList.remove("notebook-jumped"); }, 1500);
    var field = target.querySelector("input[type=text]");
    if (field) field.focus();
  });
});

document.addEventListener("DOMContentLoaded", function () {
  /* Print glossary (PC only): the signs you have written something for, one list per planet. */
  var printGlossary = document.createElement("div");
  printGlossary.id = "print-glossary";
  printGlossary.hidden = true;
  document.body.appendChild(printGlossary);

  function add(parent, tag, text) {
    var node = document.createElement(tag);
    node.textContent = text;
    parent.appendChild(node);
    return node;
  }
  function buildGlossary() {
    printGlossary.textContent = "";
    add(printGlossary, "h2", "Lexis Glossary");
    [["notebook-list", "Planet 1: Pulse"], ["c-notebook-list", "Planet 2: Compound"], ["b-notebook-list", "Planet 3: Bridge"],
     ["t-notebook-list", "Planet 4: Tally moon"], ["u-notebook-list", "Planet 5: Turning world"]].forEach(function (planet) {
      var ul = document.getElementById(planet[0]);
      var rows = ul ? Array.from(ul.children).map(lexisNotebookRow).filter(function (row) { return row && row.gloss; }) : [];
      if (!rows.length) return;
      add(printGlossary, "h3", planet[1]);
      var ol = add(printGlossary, "ol", "");
      rows.forEach(function (row) { add(ol, "li", row.sign + ": " + row.gloss); });
    });
  }

  window.addEventListener("beforeprint", buildGlossary);
  window.addEventListener("afterprint", function () {
    printGlossary.textContent = "";
    printGlossary.hidden = true;
  });
});

/* R4-LEPC-2: three docked panes (scene player | notebook | transmit) with two draggable dividers, on wide
   screens only (pc.css lays them out). pc-shell builds #pc-stage after this file runs, so the dividers are
   added on window load. The widths are CSS custom properties in fr units on #pc-stage, so they scale with the
   window; the dividers are keyboard operable (Left and Right) and never change the engine or the save. */
window.addEventListener("load", function () {
  var stage = document.getElementById("pc-stage");
  if (!stage) return;
  var MIN = 220, panes = [1, 1, 1];            // relative widths (fr) of the three panes
  function apply() { stage.style.setProperty("--lexis-pane-a", panes[0] + "fr"); stage.style.setProperty("--lexis-pane-b", panes[1] + "fr"); stage.style.setProperty("--lexis-pane-c", panes[2] + "fr"); }
  function shift(i, px, cols) {
    // Move the divider between pane i and i+1 by px, keeping the sum and both panes above MIN.
    var widths = paneWidths(cols);
    if (!widths) return;
    var total = widths[0] + widths[1] + widths[2];
    if (!total) return;
    var a = widths[i] + px, b = widths[i + 1] - px;
    if (a < MIN) { b -= MIN - a; a = MIN; }
    if (b < MIN) { a -= MIN - b; b = MIN; }
    widths[i] = a; widths[i + 1] = b;
    panes = widths.map(function (w) { return Math.round(w / total * 3000) / 1000; });
    apply();
  }
  function paneWidths(cols) {
    var first = cols.querySelector(":scope > .planet-col:first-child");
    var nb = cols.querySelector(".planet-col:last-child > section:first-of-type");
    var tx = cols.querySelector(".planet-col:last-child > section:nth-of-type(2)");
    if (!first || !nb || !tx) return null;
    return [first.getBoundingClientRect().width, nb.getBoundingClientRect().width, tx.getBoundingClientRect().width];
  }
  function makeBar(i, cols) {
    var bar = document.createElement("div");
    bar.className = "pc-divider pc-divider-" + (i + 1);
    bar.setAttribute("role", "separator");
    bar.setAttribute("aria-orientation", "vertical");
    bar.setAttribute("aria-label", i === 0 ? "Resize scene and notebook panes" : "Resize notebook and transmit panes");
    bar.tabIndex = 0;
    bar.addEventListener("pointerdown", function (e) {
      e.preventDefault();
      var last = e.clientX;
      bar.setPointerCapture(e.pointerId);
      function move(ev) { shift(i, ev.clientX - last, cols); last = ev.clientX; }
      function up() { bar.removeEventListener("pointermove", move); bar.removeEventListener("pointerup", up); }
      bar.addEventListener("pointermove", move);
      bar.addEventListener("pointerup", up);
    });
    bar.addEventListener("keydown", function (e) {
      if (e.key === "ArrowLeft") { e.preventDefault(); shift(i, -32, cols); }
      else if (e.key === "ArrowRight") { e.preventDefault(); shift(i, 32, cols); }
    });
    return bar;
  }
  // The dividers exist only while the window is wide: pc.css's existing rules use :last-child on the columns and
  // their panels, so a divider left in the markup would change them on narrower windows. The first divider sits
  // between the two columns; the second is the last child of the (display: contents) second column.
  function build() {
    stage.querySelectorAll(".planet-cols").forEach(function (cols) {
      var second = cols.querySelector(":scope > .planet-col:last-child");
      if (!second || cols.querySelector(".pc-divider")) return;
      cols.insertBefore(makeBar(0, cols), second);
      second.appendChild(makeBar(1, cols));
    });
  }
  function teardown() {
    stage.querySelectorAll(".pc-divider").forEach(function (bar) { bar.remove(); });
  }
  var wide = window.matchMedia("(min-width: 1200px)");
  function sync() { if (wide.matches) build(); else teardown(); }
  if (wide.addEventListener) wide.addEventListener("change", sync); else wide.addListener(sync);
  sync();
  apply();
});
