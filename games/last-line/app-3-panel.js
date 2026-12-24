/* Last Line, part 3: the stats strip, the forecast sentence, the plinth list with its build panel, the run panel and the words list. */
(function () {
  "use strict";

  var A = window.LastLineApp;
  var $ = A.$, el = A.el, plural = A.plural, send = A.send, setText = A.setText;

  function renderStats() {
    var r = A.view.run;
    setText($("stat-wave"), String(r.wave));
    setText($("stat-gold"), String(r.gold));
    setText($("stat-lives"), r.lives + "/" + r.max_lives);
    setText($("stat-best"), String(A.view.best_wave));
  }

  function waveSentence() {
    var v = A.view, w = v.wave, b = v.board;
    if (!w) return v.run.over === "won" ? "Every wave is behind you." : "The line has fallen. Start a new run whenever you like.";
    var kinds = w.kinds.map(function (k) { return k.count === null ? k.plural : k.count + " " + (k.count === 1 ? k.name : k.plural); });
    var parts = ["Wave " + w.number + (w.of ? " of " + w.of : "") + " brings " + kinds.join(", ") + "."];
    parts.push("As you send it, " + plural(b.budding, "hedge square") + " will grow and " + b.withering + " will die back.");
    parts.push(b.gates.map(function (g) { return "Gate " + g.n + " walks " + g.length + " steps"; }).join("; ") + ".");
    return parts.join(" ");
  }

  function renderForecast() {
    setText($("forecast-text"), A.replay ? "" : waveSentence());
    var btn = $("send-button");
    var r = A.view.run;
    setText(btn, r.over ? "Run over" : "Send wave " + r.wave);
    btn.disabled = Boolean(r.over) || Boolean(A.replay);
  }

  function renderChips() {
    var holder = $("pad-chips");
    var pads = A.view.pads;
    var sig = pads.map(function (p) { return p.cell; }).join(",");
    if (holder.dataset.sig !== sig) {
      holder.dataset.sig = sig;
      holder.textContent = "";
      pads.forEach(function (p) {
        var b = A.button("pad-chip", "", function () { if (!A.replay) A.select(p.cell); });
        b.setAttribute("data-cell", p.cell);
        b.setAttribute("data-testid", "last-line-chip-" + p.letter);
        b.appendChild(el("span", "chip-name"));
        b.appendChild(el("span", "chip-cover"));
        holder.appendChild(b);
      });
    }
    pads.forEach(function (p, n) {
      var b = holder.children[n];
      setText(b.firstChild, p.letter + (p.tower ? " · " + p.tower.letter + p.tower.level : ""));
      setText(b.lastChild, String(p.tower ? p.tower.cover : p.cover.thorn));
      b.classList.toggle("built", Boolean(p.tower));
      b.setAttribute("aria-pressed", String(A.selected === p.cell));
      b.setAttribute("aria-label", A.padLabel(p));
    });
  }

  function statLine(t) {
    var out = t.damage + " damage, " + t.per_second + " a second, reach " + t.range;
    if (t.splash) out += ", splash " + t.splash;
    if (t.slow) out += ", slows " + t.slow + "%";
    return out;
  }

  function renderDetail() {
    var holder = $("pad-detail");
    var pad = A.view.pads.filter(function (p) { return p.cell === A.selected; })[0];
    holder.textContent = "";
    if (!pad) {
      holder.appendChild(el("p", "note", "No plinth chosen yet."));
      return;
    }
    holder.appendChild(el("h3", null, "Plinth " + pad.letter + (pad.high ? " (raised: longer reach)" : "")));
    var over = Boolean(A.view.run.over) || Boolean(A.replay);
    if (pad.tower) {
      var t = pad.tower;
      holder.appendChild(el("p", "note", t.name + " level " + t.level + " of " + t.max + ": " + statLine(t) + ". Reaches " + plural(t.cover, "step") + " of the coming way."));
      if (t.next) {
        var up = A.button("primary", "Upgrade (" + t.upgrade_cost + " gold)", function () { send({ action: "upgrade", pad: pad.cell }); });
        up.disabled = over || t.upgrade_cost > A.view.run.gold;
        up.setAttribute("data-testid", "last-line-upgrade");
        holder.appendChild(up);
        holder.appendChild(el("p", "note", "Next level: " + statLine(t.next) + "."));
      }
      var sell = A.button(null, "Sell (" + t.sell + " gold)", function () { A.askSell(pad); });
      sell.disabled = over;
      sell.setAttribute("data-testid", "last-line-sell");
      holder.appendChild(sell);
      return;
    }
    A.view.shop.forEach(function (item, n) {
      var row = el("div", "shop-row");
      var buy = A.button("primary", (n + 1) + ". " + item.name + " (" + item.cost + " gold)", function () { send({ action: "build", pad: pad.cell, kind: item.id }); });
      buy.disabled = over || item.cost > A.view.run.gold;
      buy.setAttribute("data-testid", "last-line-build-" + item.id);
      row.appendChild(buy);
      row.appendChild(el("p", "note", item.blurb + " " + statLine(item) + ". Would reach " + plural(pad.cover[item.id], "step") + "."));
      holder.appendChild(row);
    });
  }

  A.askSell = function (pad) {
    var t = pad.tower;
    A.askThen("last-line-sell", "Sell this " + t.name + " for " + t.sell + " gold?", "Sell it", function () { send({ action: "sell", pad: pad.cell }); }, true);
  };

  function renderRun() {
    var v = A.view, c = v.campaign.current;
    setText($("run-code"), v.run.seed);
    setText($("board-sub"), c ? "Campaign garden " + c.number + " of " + v.campaign.levels.length + ": " + c.name : "Endless run");
    setText($("campaign-summary"), "Campaign stars: " + v.campaign.stars + " of " + v.campaign.max_stars + ". Best endless wave: " + v.best_wave + ".");
  }

  function renderWords() {
    var list = $("words-list");
    var sig = A.view.words.join("|");
    if (list.dataset.sig === sig) return;
    list.dataset.sig = sig;
    list.textContent = "";
    A.view.words.forEach(function (t) { list.appendChild(el("li", null, t)); });
  }

  A.startNewRun = function (code) {
    var go = function () {
      A.selected = null;
      var result = send(code ? { action: "new", code: code } : { action: "new" });
      if (result && !result.ok) A.showToast(result.message);
    };
    var r = A.view.run;
    if (!r.over && (r.wave > 1 || r.built > 0)) A.askThen("last-line-new-run", "Leave this run and start another? Its towers and wave count are lost.", "Start over", go, false);
    else go();
  };

  A.wirePanel = function () {
    $("send-button").addEventListener("click", function () { if (!A.replay) send({ action: "send" }); });
    $("new-run-button").addEventListener("click", function () { A.startNewRun(null); });
    $("code-button").addEventListener("click", function () {
      var code = $("code-input").value.trim();
      if (code) A.startNewRun(code);
    });
    $("code-input").addEventListener("keydown", function (e) { if (e.key === "Enter") $("code-button").click(); });
    $("copy-code-button").addEventListener("click", function () {
      var code = A.view.run.seed;
      var done = function () { A.showToast("Code copied: " + code); };
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(code).then(done, function () { A.showToast("The code is " + code); });
      else A.showToast("The code is " + code);
    });
    $("reset-button").addEventListener("click", function () {
      A.askThen("last-line-reset", "Erase the run, your best wave and every record? This cannot be undone.", "Erase it all", function () {
        if (A.replay) A.endReplay();
        A.selected = null;
        A.knownEarned = null;
        send({ action: "reset" });
      }, false);
    });
    document.addEventListener("keydown", onKey);
  };

  // True when a key press belongs to something else: a text field, a modifier chord or an open dialog.
  A.keysBusy = function (e) {
    if (e.ctrlKey || e.metaKey || e.altKey || !A.view) return true;
    var tag = e.target && e.target.tagName;
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return true;
    return Array.prototype.some.call(document.querySelectorAll('[role="dialog"]:not([hidden]), [role="alertdialog"]:not([hidden])'), function (d) { return d.getClientRects().length > 0; });
  };

  function onKey(e) {
    if (e.defaultPrevented || A.keysBusy(e)) return;
    var k = e.key.toLowerCase();
    var pads = A.view.pads;
    var at = pads.map(function (p) { return p.cell; }).indexOf(A.selected);
    if (k === "]" || k === "[") {
      e.preventDefault();
      A.select(pads[(at + (k === "]" ? 1 : pads.length - 1) + (at < 0 && k === "[" ? 1 : 0)) % pads.length].cell);
      return;
    }
    if (A.replay) {
      if (k === "p") $("pause-button").click();
      if (k === "k") $("skip-button").click();
      return;
    }
    if (k === "n") { e.preventDefault(); $("send-button").click(); return; }
    var pad = pads[at];
    if (!pad) return;
    if (!pad.tower && /^[123]$/.test(k) && A.view.shop[k - 1]) send({ action: "build", pad: pad.cell, kind: A.view.shop[k - 1].id });
    else if (pad.tower && k === "u") send({ action: "upgrade", pad: pad.cell });
    else if (pad.tower && k === "x") {
      var sell = document.querySelector('[data-testid="last-line-sell"]');
      if (sell) sell.click();
    }
  }

  A.renderers.push(renderStats, renderForecast, renderChips, renderDetail, renderRun, renderWords);
})();
