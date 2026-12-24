/* Material Match, part 5: the standard kit pieces of the page: About (with its live Wikipedia reads), What's New, the
   sound control, starting over and the tutorial steps. Glue only. */
(function () {
  "use strict";

  var A = window.MaterialMatchApp;
  var $ = A.$, el = A.el, setText = A.setText;
  var opened = false;

  function link(url, title) {
    var a = el("a", null, title);
    a.href = url; a.target = "_blank"; a.rel = "noopener noreferrer";
    return a;
  }
  function today() {
    var d = new Date();
    return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
  }
  function fillList(list, lines) {
    list.textContent = "";
    lines.forEach(function (t) { list.appendChild(el("li", null, t)); });
  }
  function firstSentences(text, limit) {
    var parts = text.split(/(?<=\.)\s+/), out = "";
    for (var i = 0; i < parts.length && (out + parts[i]).length <= limit; i++) out += (out ? " " : "") + parts[i];
    return out || text.slice(0, limit);
  }
  function getJson(url) {
    return fetch(url, { headers: { Accept: "application/json" } }).then(function (r) {
      if (!r.ok) throw new Error("status " + r.status);
      return r.json();
    });
  }

  function renderInfo() {
    var info = A.about, holder = $("info-publishers");
    if (!info || holder.dataset.built === "1") return;
    holder.dataset.built = "1";
    setText($("info-page-framing"), info.framing);
    fillList($("how-list"), info.how);
    fillList($("caveat-list"), info.caveats);
    fillList($("pledge-list"), info.pledge);
    info.publishers.forEach(function (pub) {
      var box = el("details", "source-group");
      box.appendChild(el("summary", null, pub.publisher + ": " + pub.pages.length + " pages"));
      box.appendChild(el("p", "note", pub.note + " Read on " + info.date_read + "."));
      var list = el("ul");
      pub.pages.forEach(function (page) {
        var li = el("li");
        li.appendChild(link(page.url, page.title));
        list.appendChild(li);
      });
      box.appendChild(list);
      holder.appendChild(box);
    });
    info.inspiration.forEach(function (item) {
      var li = el("li");
      li.appendChild(el("strong", null, item.title + ": "));
      li.appendChild(document.createTextNode(item.note + " (inspiration only)"));
      $("inspiration-list").appendChild(li);
    });
  }

  // Once, the first time About is opened: a short live read of what material selection is.
  function readSummary() {
    var source = A.about.summary, box = $("info-live");
    box.textContent = "";
    box.appendChild(el("p", "note", "Reading " + source.title + " from " + source.publisher + "..."));
    getJson(source.api).then(function (data) {
      if (!data || !data.extract) throw new Error("no summary");
      box.textContent = "";
      box.appendChild(el("p", "info-live-text", firstSentences(data.extract, 420)));
      var src = el("p", "note");
      src.appendChild(link(source.url, source.title));
      src.appendChild(document.createTextNode(", " + source.publisher + ", text under CC BY-SA. Read live on " + today() + "."));
      box.appendChild(src);
    }).catch(function () {
      box.textContent = "";
      box.appendChild(el("p", "note", "That article could not be read just now. Everything else here is stored with the game."));
    });
  }

  function clean(text) { return (text || "").replace(/\[[^\]]{0,40}\]/g, "").replace(/\s+/g, " ").trim(); }

  /* Is the figure still on the page? In a table: a row naming the material that carries the same number. In running text:
     the number appears in the article (a weaker check, and said so). The page is only parsed, never run. */
  function findValue(doc, value) {
    if (value.row === "(in the text)") return clean(doc.body.textContent).indexOf(value.raw) !== -1;
    var rows = doc.querySelectorAll("tr");
    for (var i = 0; i < rows.length; i++) {
      var cells = [].map.call(rows[i].querySelectorAll("th, td"), function (c) { return clean(c.textContent); });
      var text = cells.join(" | ");
      if (text.indexOf(value.row) !== -1 && text.indexOf(value.raw) !== -1) return true;
    }
    return false;
  }

  var checking = false;
  function checkFigures() {
    if (checking || !A.about) return;
    checking = true;
    var button = $("figure-check-button"), out = $("figure-check"), status = $("figure-check-status");
    button.disabled = true;
    out.textContent = "";
    var pages = A.about.checks, found = 0, missing = 0, unread = 0, done = 0;
    setText(status, "Reading " + pages.length + " Wikipedia pages...");
    var chain = Promise.resolve();
    pages.forEach(function (page) {
      chain = chain.then(function () {
        return getJson(page.api).then(function (data) {
          var doc = new DOMParser().parseFromString(data.parse.text, "text/html");
          page.values.forEach(function (v) {
            if (findValue(doc, v)) { found++; return; }
            missing++;
            var li = el("li", null, v.material + ", " + v.label.toLowerCase() + " " + v.shown + ": not found the same way in ");
            li.appendChild(link(page.url, page.title));
            out.appendChild(li);
          });
        }).catch(function () { unread += page.values.length; }).then(function () {
          done++;
          setText(status, "Read " + done + " of " + pages.length + " pages...");
        });
      });
    });
    chain.then(function () {
      checking = false;
      button.disabled = false;
      setText(status, "Checked on " + today() + ": " + found + " figures still on their pages, " + missing + " not found the same way, " +
        unread + " on pages that could not be read. The game keeps the figures read on " + A.about.date_read + ".");
    });
  }

  function openAbout() {
    if ($("info-page-panel").hidden) return;
    if (!A.about) {
      var r = A.send({ action: "about" });
      if (!r) return;
    }
    if (!opened && A.about) {
      opened = true;
      readSummary();
    }
  }

  function renderAchievements() {
    var list = $("achievements-list"), all = A.view.achievements, earned = [];
    all.forEach(function (a) { if (a.earned) earned.push(a.id); });
    if (A.changed(list, all.map(function (a) { return a.id + a.have; }).join(","))) {
      all.forEach(function (a) {
        var li = el("li", a.earned ? "earned" : "");
        li.setAttribute("data-achievement-id", a.id);
        li.appendChild(el("span", "tick", a.earned ? "✓ Earned" : a.have + " of " + a.need));
        var name = el("strong", null, " " + a.label + " ");
        name.setAttribute("data-achievement-label", "");
        li.appendChild(name);
        li.appendChild(el("span", null, a.description));
        list.appendChild(li);
      });
    }
    setText($("achievements-count"), earned.length + " of " + all.length + " earned.");
    setText($("achievements-toggle-button"), "Achievements (" + earned.length + "/" + all.length + ")");
    if (A.knownEarned !== null) {
      var fresh = all.filter(function (a) { return a.earned && A.knownEarned.indexOf(a.id) === -1; });
      if (fresh.length) {
        var words = "Achievement unlocked: " + fresh.map(function (a) { return a.label; }).join(", ") + ".";
        A.showToast(words);
        A.announce(words);
      }
    }
    A.knownEarned = earned;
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
    { title: "Rook Workshop", text: "You run the supply shelf. A brief comes in, you pick a material by its figures, and the made part goes on the wall. Nothing is timed and nothing is lost. Skip any time and reopen this from the Tutorial button." },
    { selector: "#parts", title: "The brief", text: "Each part lists what it needs. Read the limits first." },
    { selector: "#shelf-list", title: "The shelf", text: "Thirty materials, each with its shape, name and figures. Press Put on the part to try one. All figures and sources opens where each was read." },
    { selector: "#sort-by", title: "Sort and filter", text: "Order the shelf by any property, or hide what cannot do the job." },
    { selector: "#check-button", title: "Check the pick", text: "A wrong pick costs nothing. The note says which figure misses." },
    { selector: "#hint-button", title: "Hints are free", text: "A nudge, then the shelf greyed by the first limit, then a pick that works. Only when you ask." },
    { selector: "#notes", title: "Other ways to see it", text: "Some briefs have people with a different concern: cost, recycling, health. Hear them if you like." },
    { selector: "#book-toggle-button", title: "Materials Book", text: "A material goes in the book when it is part of a pick that works. There are thirty." },
    { title: "You are ready", text: "Start with the hammer head. Your workshop saves as you go." }
  ];
  A.TUTORIAL_STEPS = TUTORIAL_STEPS;
  A.initTutorial = function () {
    if (window.GameTutorial) window.GameTutorial.init(window.materialMatchTutorialSteps ? window.materialMatchTutorialSteps(TUTORIAL_STEPS) : TUTORIAL_STEPS, { gameId: "material-match" });
  };

  A.wireKit = function () {
    ["achievements", "changelog", "info-page"].forEach(function (name) { A.wirePanelToggle(name + "-toggle-button", name + "-panel"); });
    $("info-page-toggle-button").addEventListener("click", openAbout);
    $("figure-check-button").addEventListener("click", checkFigures);
    $("reset-button").addEventListener("click", function () {
      A.askThen("material-match-reset", "Start the workshop over? The wall, the Materials Book and everything you have done are emptied.", "Start over", function () {
        A.knownEarned = null;
        A.resetChapter();
        A.send({ action: "reset" });
      });
    });
    if (window.NoyvjSfx) $("sfx-slot").appendChild(window.NoyvjSfx.control());
  };
  A.renderers.push(renderInfo, renderAchievements);
})();
