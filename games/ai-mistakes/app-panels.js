/* AI Mistakes view, part 2: the stats and the Lab Wall (the collection of cases). */
(function () {
  "use strict";
  var A = (window.AIM = window.AIM || {});

  function setPanel(panelId, buttonId, open) {
    A.$(panelId).hidden = !open;
    A.$(buttonId).setAttribute("aria-expanded", String(open));
  }
  A.setPanel = setPanel;

  function renderStats(t) {
    A.setText(A.$("stat-checked"), t.checked + "/" + t.cases);
    A.setText(A.$("stat-spotted"), t.spotted + "/" + t.mistakes);
    A.setText(A.$("stat-kinds"), t.kinds + "/" + t.kinds_total);
    A.setText(A.$("stat-fixes"), String(t.fixes));
  }

  var wallSig = "";
  function renderWall(view) {
    var t = view.totals, el = A.el;
    A.setText(A.$("wall-count"), t.checked + " of " + t.cases + " cases checked (" + t.percent + "%), " + t.clean + " Clean.");
    A.$("wall-bar").value = t.percent;
    var sig = JSON.stringify(view.wall);
    if (sig === wallSig) return;
    wallSig = sig;
    var holder = A.$("wall-list");
    holder.textContent = "";
    view.wall.forEach(function (ch) {
      var block = el("div", "chapter-block");
      block.appendChild(el("h3", null, ch.name + " - " + ch.done + " of " + ch.total + " checked"));
      block.appendChild(el("p", "note", ch.blurb));
      var grid = el("ul", "wall-grid");
      ch.cases.forEach(function (c) {
        var li = el("li");
        var b = el("button", "wall-card" + (c.mark ? " filled" : "") + (c.current ? " current" : ""));
        b.type = "button";
        b.setAttribute("data-testid", "aim-case-" + c.id);
        b.appendChild(el("span", "wc-name", c.number + ". " + c.title));
        b.appendChild(el("span", "wc-mark", c.mark ? "Checked: " + c.mark_name : "Not checked"));
        b.addEventListener("click", function () {
          A.send({ action: "pick", case: c.id });
          setPanel("cases-panel", "cases-toggle-button", false);
          A.$("case-panel").focus({ preventScroll: true });
          A.$("case-panel").scrollIntoView({ block: "start" });
        });
        li.appendChild(b);
        grid.appendChild(li);
      });
      block.appendChild(grid);
      holder.appendChild(block);
    });
  }

  // ---- the Field Guide --------------------------------------------------------------------------------
  var SVG = "http://www.w3.org/2000/svg";
  function shape(svg, tag, attrs) {
    var n = document.createElementNS(SVG, tag);
    Object.keys(attrs).forEach(function (k) { n.setAttribute(k, attrs[k]); });
    svg.appendChild(n);
    return n;
  }
  // a tiny picture: a = filled square, o = hollow circle, x = crossed, s = striped scenery, q = question, d = dashed, k = written tag
  function picture(spec, words) {
    var svg = document.createElementNS(SVG, "svg");
    svg.setAttribute("viewBox", "0 0 " + spec.length * 34 + " 32");
    svg.setAttribute("class", "tiny");
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", words);
    svg.style.maxWidth = spec.length * 34 + "px";
    spec.split("").forEach(function (c, i) {
      var x = i * 34 + 3;
      if (c === "o") shape(svg, "circle", { cx: x + 13, cy: 16, r: 12, class: "t-line" });
      else if (c === "a") shape(svg, "rect", { x: x, y: 3, width: 26, height: 26, rx: 4, class: "t-fill" });
      else {
        shape(svg, "rect", { x: x, y: 3, width: 26, height: 26, rx: 4, class: "t-line" + (c === "d" ? " t-dash" : "") });
        if (c === "x") shape(svg, "path", { d: "M" + (x + 5) + " 8 L" + (x + 21) + " 24 M" + (x + 21) + " 8 L" + (x + 5) + " 24", class: "t-line" });
        if (c === "s") shape(svg, "path", { d: "M" + x + " 14 L" + (x + 11) + " 3 M" + x + " 26 L" + (x + 23) + " 3 M" + (x + 9) + " 29 L" + (x + 26) + " 12", class: "t-line" });
        if (c === "k") shape(svg, "path", { d: "M" + (x + 5) + " 12 H" + (x + 21) + " M" + (x + 5) + " 20 H" + (x + 16), class: "t-line" });
        if (c === "q") { var t = shape(svg, "text", { x: x + 13, y: 23, "text-anchor": "middle", class: "t-text" }); t.textContent = "?"; }
      }
    });
    return svg;
  }

  function sourceLine(s) {
    var el = A.el, p = el("p", "card-src");
    p.appendChild(document.createTextNode("Source: "));
    var link = el("a", null, s.title);
    link.href = s.url; link.target = "_blank"; link.rel = "noopener noreferrer";
    p.appendChild(link);
    p.appendChild(document.createTextNode(", " + s.publisher + ". Read on " + s.date_read + "."));
    return p;
  }

  var guideSig = "";
  function renderGuide(view) {
    var el = A.el, t = view.totals;
    A.setText(A.$("guide-count"), t.kinds + " of " + t.kinds_total + " kinds spotted.");
    var sig = view.guide.map(function (g) { return g.found ? 1 : 0; }).join("");
    if (sig === guideSig) return;
    guideSig = sig;
    var holder = A.$("guide-list");
    holder.textContent = "";
    view.guide.forEach(function (g) {
      var d = el("details", "entry " + (g.found ? "found" : "empty"));
      d.id = "guide-" + g.id;
      var sum = el("summary", null, g.name);
      sum.appendChild(el("span", "tag", g.found ? "3 pages open" : "Not spotted yet"));
      d.appendChild(sum);
      if (!g.found) d.appendChild(el("p", "note", "Check a case with this kind of mistake to open its pages."));
      g.pages.forEach(function (page) {
        var block = el("div", "page");
        block.appendChild(el("h4", null, page.title));
        if (page.picture) block.appendChild(picture(page.picture, page.picture_words));
        block.appendChild(el("p", null, page.text));
        (page.sources || []).forEach(function (s) {
          block.appendChild(sourceLine(s));
          var btn = el("button", "live-btn", "Read the " + s.title + " summary live");
          btn.type = "button";
          var box = el("div", "info-live");
          box.hidden = true;
          box.setAttribute("aria-live", "polite");
          btn.addEventListener("click", function () { btn.hidden = true; box.hidden = false; A.liveRead(box, s); });
          block.appendChild(btn);
          block.appendChild(box);
        });
        d.appendChild(block);
      });
      holder.appendChild(d);
    });
  }

  // ---- the live read of a Wikipedia summary (nothing is sent but the article's public name) ------------------
  function firstSentences(text, max) {
    var out = "";
    var parts = String(text).split(/(?<=[.!?])\s+/);
    for (var i = 0; i < parts.length; i++) {
      if ((out + " " + parts[i]).length > max && out) break;
      out = out ? out + " " + parts[i] : parts[i];
    }
    return out;
  }
  function today() { var d = new Date(); return d.getFullYear() + "-" + ("0" + (d.getMonth() + 1)).slice(-2) + "-" + ("0" + d.getDate()).slice(-2); }
  A.liveRead = function (box, source) {
    var el = A.el;
    box.textContent = "";
    box.appendChild(el("p", "note", "Reading the article summary..."));
    var fallback = function () {
      box.textContent = "";
      box.appendChild(el("p", "note", "Wikipedia could not be reached just now, so the note above stands."));
    };
    if (typeof fetch !== "function") { fallback(); return; }
    fetch(source.api, { headers: { Accept: "application/json" } }).then(function (r) {
      if (!r.ok) throw new Error("status " + r.status);
      return r.json();
    }).then(function (data) {
      var extract = data && typeof data.extract === "string" ? data.extract.trim() : "";
      if (!extract) throw new Error("empty");
      box.textContent = "";
      box.appendChild(el("p", "info-live-text", firstSentences(extract, 420)));
      var src = el("p", "card-src");
      src.appendChild(document.createTextNode("Source: "));
      var link = el("a", null, source.title);
      link.href = source.url; link.target = "_blank"; link.rel = "noopener noreferrer";
      src.appendChild(link);
      src.appendChild(document.createTextNode(", " + source.publisher + ", text under CC BY-SA. Read live on " + today() + "."));
      box.appendChild(src);
    }).catch(fallback);
  };

  // ---- About and What's New ----------------------------------------------------------------------------
  function listFill(id, items) {
    var node = A.$(id);
    node.textContent = "";
    items.forEach(function (text) { node.appendChild(A.el("li", null, text)); });
  }
  var infoDrawn = false, liveDone = false;
  function renderInfo(view) {
    if (infoDrawn || !view.info) return;
    infoDrawn = true;
    var info = view.info, el = A.el;
    A.setText(A.$("info-page-framing"), info.framing);
    A.setText(A.$("pledge-heading"), info.pledge_heading);
    listFill("pledge-list", info.pledge);
    A.setText(A.$("how-heading"), info.how_heading);
    listFill("how-list", info.how);
    A.setText(A.$("facts-heading"), info.facts_heading);
    var list = A.$("info-page-sources");
    info.facts.forEach(function (fact) {
      var item = el("li", "info-page-source");
      item.appendChild(el("strong", null, fact.heading));
      item.appendChild(el("p", "info-page-framing", fact.fact));
      item.appendChild(el("p", "info-page-tie-in", fact.tie_in));
      item.appendChild(sourceLine(fact.source));
      list.appendChild(item);
    });
  }
  A.loadInfoLive = function (view) {
    if (liveDone || !view || !view.info) return;
    liveDone = true;
    A.liveRead(A.$("info-live"), view.info.live);
  };
  A.renderChangelog = function (entries) {
    var holder = A.$("changelog-entries"), el = A.el;
    holder.textContent = "";
    entries.forEach(function (entry) {
      var row = el("article", "changelog-entry");
      row.appendChild(el("div", "changelog-date", entry.date));
      row.appendChild(el("p", "changelog-text", entry.entry));
      holder.appendChild(row);
    });
  };

  // ---- achievements (the engine decides what is earned; this lists them and says so once when one is new) ------------
  var knownEarned = null;      // null until the first view, so loading a game or a save never fires a message
  A.forgetEarned = function () { knownEarned = null; };
  A.renderAchievements = function (view) {
    var el = A.el, list = A.$("achievements-list"), items = view.achievements;
    var sig = items.map(function (a) { return a.id + ":" + a.have; }).join(",");
    if (list.dataset.sig !== sig) {
      list.dataset.sig = sig;
      list.textContent = "";
      items.forEach(function (a) {
        var li = el("li", a.earned ? "earned" : "");
        li.setAttribute("data-achievement-id", a.id);
        li.appendChild(el("span", "tick", a.earned ? "Earned" : a.have + " of " + a.need));
        var name = el("strong", null, " " + a.label + " ");
        name.setAttribute("data-achievement-label", "");
        li.appendChild(name);
        li.appendChild(el("span", null, a.description));
        list.appendChild(li);
      });
    }
    var earned = items.filter(function (a) { return a.earned; }).map(function (a) { return a.id; });
    var count = earned.length + " of " + items.length;
    A.setText(A.$("achievements-count"), count + " achievements earned.");
    var button = A.$("achievements-toggle-button");
    button.setAttribute("aria-label", "Achievements, " + count + " earned");
    A.setText(button.querySelector(".btn-long"), "Achievements (" + earned.length + "/" + items.length + ")");
    var text = "";
    if (knownEarned !== null) {
      text = items.filter(function (a) { return a.earned && knownEarned.indexOf(a.id) === -1; })
        .map(function (a) { return "Achievement unlocked: " + a.label + "."; }).join(" ");
    }
    knownEarned = earned;
    return text;
  };

  A.resetPanels = function () { wallSig = guideSig = ""; };
  A.renderPanels = function (view) {
    renderStats(view.totals);
    renderWall(view);
    renderGuide(view);
    renderInfo(view);
  };
})();
