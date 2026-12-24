/* Circuit Playground, part 5: the standard kit pieces of the page: the About panel, What's New and the tutorial steps. Glue only. */
(function () {
  "use strict";

  var A = window.CircuitApp;
  var $ = A.$, el = A.el, setText = A.setText;

  function fillList(list, lines) {
    list.textContent = "";
    lines.forEach(function (t) { list.appendChild(el("li", null, t)); });
  }

  function renderInfo() {
    var info = A.view.info;
    if (!info) return;
    setText($("info-page-framing"), info.framing);
    setText($("how-heading"), info.how_heading);
    setText($("pledge-heading"), info.pledge_heading);
    var list = $("info-page-sources");
    if (list.dataset.built === "1") return;
    list.dataset.built = "1";
    fillList($("how-list"), info.how);
    fillList($("pledge-list"), info.pledge);
    list.textContent = "";
    info.facts.forEach(function (f) {
      var li = el("li", "info-page-source");
      li.appendChild(el("strong", null, f.heading));
      li.appendChild(el("p", "info-page-framing", f.fact));
      li.appendChild(el("p", "info-page-framing", f.tie_in));
      var note = el("p", "info-page-source-note", "Source: ");
      var a = el("a", null, f.source.title);
      a.href = f.source.url;
      a.rel = "noopener";
      a.target = "_blank";
      note.appendChild(a);
      note.appendChild(document.createTextNode(" (" + f.source.publisher + "), read " + info.date_read + "."));
      li.appendChild(note);
      list.appendChild(li);
    });
  }

  // ---- what's new: the page sets window.CHANGELOG_JSON (the raw text of changelog.json) for shared/whats-new-banner.js ----
  function renderChangelog(entries) {
    var holder = $("changelog-entries");
    holder.textContent = "";
    entries.forEach(function (entry) {
      var row = el("article", "changelog-entry");
      row.appendChild(el("div", "changelog-date", entry.date));
      row.appendChild(el("p", "changelog-text", entry.entry));
      holder.appendChild(row);
    });
    $("changelog-toggle-button").textContent = "What's New (" + entries.length + ")";
  }
  A.loadChangelog = function () {
    return fetch("changelog.json").then(function (r) { return r.text(); }).then(function (text) {
      window.CHANGELOG_JSON = text;
      var data = JSON.parse(text);
      var list = Array.isArray(data) ? data : (data && data.changelog) || [];
      renderChangelog(list.slice().sort(function (a, b) { return a.date < b.date ? 1 : -1; }));
    }).catch(function () { renderChangelog([]); });
  };

  var TUTORIAL_STEPS = [
    { title: "Welcome to Lowfield Station", text: "This is a workbench for circuits. Nothing breaks, nothing is timed and nothing is lost. Skip any time and reopen this from the Tutorial button." },
    { selector: "#drawer-panel", title: "The parts", text: "Press a part to put it on the board. Start with a battery and a lamp." },
    { selector: "#board-holder", title: "The board", text: "Click the end of one part, then the end of another, to wire them. Or drag between them. A lamp needs a wire to it and a wire back." },
    { selector: "#part-card", title: "The part card", text: "Pick a part to see its volts, amps and power, change its value, flip a switch, move it or remove it. You can also wire from the lists here." },
    { selector: "#undo-button", title: "Undo and Clear", text: "Both are free. Try anything." },
    { selector: "#step-button", title: "Step", text: "Capacitors charge a Step at a time, and only when you press it." },
    { selector: "#jobs-toggle-button", title: "Jobs", text: "Thirty optional briefs, all open. Each ticks itself off when your board does what it asks." },
    { selector: "#goals", title: "Your goals", text: "Three goals stay in view, in any order. Everything you build counts toward something." },
    { selector: "#wall-toggle-button", title: "The Workshop Wall", text: "Parts you meet, circuits you discover and jobs you finish are hung here." },
    { title: "You are ready", text: "Take your time. The bench is saved as you go." }
  ];
  A.TUTORIAL_STEPS = TUTORIAL_STEPS;
  A.initTutorial = function () {
    if (window.GameTutorial) window.GameTutorial.init(window.circuitTutorialSteps ? window.circuitTutorialSteps(TUTORIAL_STEPS) : TUTORIAL_STEPS, { gameId: "circuit-playground" });
  };
  A.wireKit = function () {
    ["changelog", "info-page"].forEach(function (name) { A.wirePanelToggle(name + "-toggle-button", name + "-panel"); });
  };
  A.renderers.push(renderInfo);
})();
