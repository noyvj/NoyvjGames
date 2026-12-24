/* Query the Archive, part 4: the standard kit pieces of the page: the About panel (with its live Wikipedia read), What's New, the sound control and the
   tutorial steps. Glue only. */
(function () {
  "use strict";

  var A = window.QueryArchiveApp;
  var $ = A.$, el = A.el, setText = A.setText;
  var liveDone = false;

  function fillList(list, lines) {
    list.textContent = "";
    lines.forEach(function (t) { list.appendChild(el("li", null, t)); });
  }
  function link(source) {
    var a = el("a", null, source.title);
    a.href = source.url; a.target = "_blank"; a.rel = "noopener noreferrer";
    return a;
  }
  function today() {
    var d = new Date();
    return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
  }
  function firstSentences(text, limit) {
    var parts = text.split(/(?<=\.)\s+/), out = "";
    for (var i = 0; i < parts.length && (out + parts[i]).length <= limit; i++) out += (out ? " " : "") + parts[i];
    return out || text.slice(0, limit);
  }

  function renderInfo() {
    var info = A.view.info, body = $("info-page-sources");
    if (!info || body.dataset.built === "1") return;
    body.dataset.built = "1";
    setText($("info-page-framing"), info.framing);
    setText($("how-heading"), info.how_heading);
    setText($("facts-heading"), info.facts_heading);
    setText($("pledge-heading"), info.pledge_heading);
    fillList($("how-list"), info.how);
    fillList($("pledge-list"), info.pledge);
    info.facts.forEach(function (fact) {
      var li = el("li", "info-page-source");
      li.appendChild(el("strong", null, fact.heading));
      li.appendChild(el("p", "info-page-framing", fact.fact));
      li.appendChild(el("p", "info-page-tie-in", fact.tie_in));
      var src = el("p", "info-page-source-note");
      src.appendChild(link(fact.source));
      src.appendChild(document.createTextNode(", " + fact.source.publisher + ". Read on " + fact.source.date_read + "."));
      li.appendChild(src);
      body.appendChild(li);
    });
    info.inspiration.forEach(function (item) {
      var li = el("li", "info-page-source");
      li.appendChild(el("strong", null, item.title));
      li.appendChild(el("p", "info-page-framing", item.note));
      li.appendChild(el("p", "info-page-source-note", "Named as inspiration only."));
      body.appendChild(li);
    });
  }

  // The live read: once, the first time About is opened. If Wikipedia cannot be reached the bundled notes stand, with their own date.
  function readLive() {
    if (liveDone || !A.view || !A.view.info) return;
    liveDone = true;
    var box = $("info-live");
    A.view.info.live.forEach(function (source) {
      var part = el("div", "info-live-part");
      part.appendChild(el("p", "note", "Reading " + source.title + " from Wikipedia..."));
      box.appendChild(part);
      fetch(source.api, { headers: { Accept: "application/json" } }).then(function (r) {
        if (!r.ok) throw new Error("status " + r.status);
        return r.json();
      }).then(function (data) {
        if (!data || !data.extract) throw new Error("no summary");
        part.textContent = "";
        part.appendChild(el("p", "info-live-text", firstSentences(data.extract, 420)));
        var src = el("p", "info-page-source-note");
        src.appendChild(link(source));
        src.appendChild(document.createTextNode(", " + source.publisher + ", text under CC BY-SA. Read live on " + today() + "."));
        part.appendChild(src);
      }).catch(function () {
        part.textContent = "";
        part.appendChild(el("p", "note", source.title + " could not be read from Wikipedia just now, so the notes above stand. They were read on " + A.view.info.date_read + "."));
      });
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
    { title: "Cinder Station records", text: "You are the new records clerk. Every request is a question for the Archive, and you answer by writing a query. Nothing is timed. Skip any time and reopen this from the Tutorial button." },
    { selector: "#slip-panel", title: "The request slip", text: "It says what someone wants to know. The bold line starting with Show says which columns to give, and the order if it matters." },
    { selector: "#chips-button", title: "Clause chips", text: "Press a word, a table or a column to write it into your question. Hide them whenever you would rather type." },
    { selector: "#editor", title: "Your question", text: "A first one: SELECT name FROM crew. SELECT says what you want, FROM says which table." },
    { selector: "#search-button", title: "Search", text: "The Archive shows the table it finds. If it is the one the slip wants, the slip is stamped and filed. A wrong try costs nothing." },
    { selector: "#hint-button", title: "Hints are free", text: "A nudge names the table, a hint names the clause, and the answer writes a working query you can use. Only when you press." },
    { selector: "#index-toggle-button", title: "The Archive index", text: "All seven tables and their columns. The Clause Drawer beside it fills with every query word you use." },
    { selector: "#stacks-panel", title: "The Stacks", text: "Six shelves of six drawers, open in any order. The free desk at the end lets you explore with nothing to check." },
    { title: "Nothing can be deleted", text: "The Archive only reads. Try to change something and it will politely say no. Your filed slips are saved as you go." }
  ];
  A.initTutorial = function () {
    if (window.GameTutorial) window.GameTutorial.init(window.queryArchiveTutorialSteps ? window.queryArchiveTutorialSteps(TUTORIAL_STEPS) : TUTORIAL_STEPS, { gameId: "query-the-archive" });
  };
  A.wireKit = function () {
    ["changelog", "info-page"].forEach(function (name) { A.wirePanelToggle(name + "-toggle-button", name + "-panel"); });
    $("info-page-toggle-button").addEventListener("click", function () { if (!$("info-page-panel").hidden) readLive(); });
    if (window.NoyvjSfx) $("sfx-slot").appendChild(window.NoyvjSfx.control());
  };
  A.renderers.push(renderInfo);
})();
