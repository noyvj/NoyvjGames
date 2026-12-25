// R4-THPC, Desktop only: the round details (THPC-9), science log (THPC-10), data (THPC-7) and Carbon Bank (THPC-5) windows. Reads desk_data(); changes nothing in the run.
(function () {
  "use strict";
  const desk = window.ThawDesk;
  if (!desk) return;
  const { el, KEYS, NAMES } = desk;

  // A table: head is a list of column names, rows lists of cell text; the first cell of a row is its header.
  function table(caption, head, rows) {
    return el("table", { class: "desk-table" }, el("caption", { text: caption }),
      el("thead", null, el("tr", null, ...head.map((h) => el("th", { scope: "col", text: h })))),
      el("tbody", null, ...rows.map((cells) => el("tr", null,
        ...cells.map((c, i) => el(i ? "td" : "th", { scope: i ? null : "row", text: String(c) }))))));
  }
  desk.table = table;

  // --- THPC-9: one round in full ------------------------------------------------------------------------------------
  let round = 1;
  const nav = el("div", { class: "desk-tools" });
  const body = el("div");
  const panel = desk.windowPanel("desk-round-panel", "Round details", "\u{1F50E} Round details", "Details", () => show());
  const prev = el("button", { type: "button", class: "secondary", text: "\u2190 Earlier round", onclick: () => { round -= 1; show(); } });
  const next = el("button", { type: "button", class: "secondary", text: "Later round \u2192", onclick: () => { round += 1; show(); } });
  nav.append(prev, next, el("span", { class: "desk-hint", text: "Double-click a point on any graph, or press Enter on a focused one, to open that round." }));
  panel.append(nav, body);

  function lastRound(d) { return Math.max(0, ...KEYS.map((key) => d.regions[key].temp.length)); }

  function show() {
    const d = desk.data();
    body.textContent = "";
    const max = d ? lastRound(d) : 0;
    if (!max) { body.append(el("p", { text: "Advance a round first: there is nothing to look at yet." })); prev.disabled = next.disabled = true; return; }
    round = Math.max(1, Math.min(max, round));
    prev.disabled = round <= 1;
    next.disabled = round >= max;
    const i = round - 1;
    const rows = KEYS.filter((key) => key !== "d" || d.dShown).map((key) => {
      const r = d.regions[key];
      if (i >= r.temp.length) return [NAMES[key], "no reading", "", "", ""];
      const before = i ? r.temp[i - 1] : r.start;
      return [NAMES[key], desk.deg(d, r.temp[i], true), desk.deg(d, r.temp[i] - before, true), desk.pct(r.damp[i]),
        r.accel[i] === null ? "not recorded" : r.accel[i].toFixed(2) + "x"];
    });
    body.append(table(`Round ${round}`, ["Region", "Temperature", "Rise this round", "Dampening", "Warming speed"], rows));
    const events = d.log.filter((e) => e.round === round);
    body.append(el("h3", { text: "Scientist's log for this round" }),
      events.length ? el("ul", { class: "desk-list" }, ...events.map((e) => el("li", { text: `Region ${e.region}: ${e.text}` })))
        : el("p", { text: "No key moments recorded for this round (the log keeps the newest and any pinned ones)." }));
  }

  desk.openRound = function (n) {
    round = n;
    if (panel.hidden) panel.hidden = false; else show();
  };

  // The small graphs on the page (and in the other windows' copies) open their round too.
  function pointsOf(graph) {
    try { return JSON.parse(graph.getAttribute("data-pts") || "[]"); } catch (e) { return []; }
  }
  function roundOf(point) {
    const found = point && /Round (\d+)/.exec(point[2]);
    return found ? Number(found[1]) : null;
  }
  document.addEventListener("dblclick", (e) => {
    const graph = e.target.closest && e.target.closest(".mini-temp-graph-svg[data-pts]");
    if (!graph || !graph.getScreenCTM) return;
    const pt = graph.createSVGPoint();
    pt.x = e.clientX; pt.y = e.clientY;
    const x = pt.matrixTransform(graph.getScreenCTM().inverse()).x;
    const best = pointsOf(graph).reduce((a, p) => (!a || Math.abs(p[0] - x) < Math.abs(a[0] - x) ? p : a), null);
    const n = roundOf(best);
    if (n) { e.preventDefault(); desk.openRound(n); }
  });
  document.addEventListener("keydown", (e) => {
    const graph = e.target.matches && e.target.matches(".mini-temp-graph-svg[data-pts]") ? e.target : null;
    if (!graph || e.key !== "Enter") return;
    const points = pointsOf(graph);
    const n = roundOf(points[Number(graph.getAttribute("data-sel") || points.length - 1)]);
    if (n) { e.preventDefault(); desk.openRound(n); }
  });
  // The chart draws its own double-click (the panes call openRound themselves).
  if (desk.chart) desk.chart.chart.addEventListener("dblclick", (e) => {
    const i = desk.chart.indexAt(e);
    if (i !== null) desk.openRound(i + 1);
  });
  desk.onRender(() => { if (!panel.hidden) show(); });

  // --- THPC-10: the science log, filtered ---------------------------------------------------------------------------
  const KINDS = [["all", "Every type"], ["tipping", "Tipping"], ["milestone", "Milestones"], ["invest", "Invest"],
    ["other", "Other"], ["pinned", "Pinned"]];
  function select(label, options) {
    const box = el("select", { "aria-label": label }, ...options.map(([v, t]) => el("option", { value: v, text: t })));
    return box;
  }
  const regionPick = select("Region", [["all", "Every region"], ["A", "Region A"], ["B", "Region B"], ["C", "Region C"]]);
  const kindPick = select("Event type", KINDS);
  const search = el("input", { type: "search", maxlength: "60", placeholder: "Search the log", "aria-label": "Search the log" });
  const count = el("p", { class: "desk-hint", role: "status" });
  const list = el("ul", { class: "desk-list desk-log" });
  const logPanel = desk.windowPanel("desk-log-panel", "Science log", "\u{1F4DC} Science log window", "Records", () => showLog());
  logPanel.append(el("div", { class: "desk-tools" }, el("label", null, "Region ", regionPick), el("label", null, "Type ", kindPick), search), count, list);

  function showLog() {
    const d = desk.data();
    if (!d) return;
    const words = search.value.trim().toLowerCase();
    const rows = d.log.filter((e) => (regionPick.value === "all" || e.region === regionPick.value)
      && (kindPick.value === "all" || (kindPick.value === "pinned" ? e.pinned : e.kind === kindPick.value))
      && (!words || `round ${e.round} region ${e.region} ${e.text}`.toLowerCase().includes(words))).reverse();
    list.textContent = "";
    rows.forEach((e) => list.append(el("li", null,
      el("button", { type: "button", class: "desk-link", text: "Round " + e.round, title: "Open round " + e.round, onclick: () => desk.openRound(e.round) }),
      ` Region ${e.region}: ${e.text}${e.pinned ? " (pinned)" : ""}`)));
    count.textContent = d.log.length ? `${rows.length} of ${d.log.length} entries, newest first.` : "No key moments recorded yet.";
  }
  [regionPick, kindPick].forEach((box) => box.addEventListener("change", showLog));
  search.addEventListener("input", showLog);
  desk.openLog = function (regionLetter) {
    regionPick.value = regionLetter || "all";
    kindPick.value = "all";
    search.value = "";
    if (logPanel.hidden) logPanel.hidden = false; else showLog();
  };
  desk.onRender(() => { if (!logPanel.hidden) showLog(); });

  // --- THPC-7: every round's raw numbers ----------------------------------------------------------------------------
  const dataNote = el("p", { class: "desk-hint", role: "status" });
  const dataBox = el("div", { class: "desk-scroll", tabindex: "0", role: "group", "aria-label": "Round data table" });
  const fallback = el("textarea", { class: "desk-csv", rows: "6", readonly: "", "aria-label": "CSV text" });
  fallback.hidden = true;
  const copy = el("button", { type: "button", class: "secondary", text: "Copy as CSV", onclick: () => copyCsv() });
  const dataPanel = desk.windowPanel("desk-data-panel", "Data", "\u{1F9EE} Data window", "Records", () => { fallback.hidden = true; dataNote.textContent = ""; showData(); });
  dataPanel.append(el("div", { class: "desk-tools" }, copy, el("span", { class: "desk-hint", text: "Raw numbers: temperature in degrees above the start, dampening from 0 to 1, warming speed as a multiple." })), dataNote, fallback, dataBox);

  // Columns and rows as plain values, the same for the table and the CSV.
  function rawRows(d) {
    const keys = KEYS.filter((key) => key !== "d" || d.dShown);
    const head = ["round"].concat(...keys.map((k) => [`region_${k}_temperature`, `region_${k}_dampening`, `region_${k}_speed`]));
    const rows = [];
    for (let i = 0; i < lastRound(d); i++) {
      const row = [i + 1];
      keys.forEach((key) => {
        const r = d.regions[key];
        [r.temp[i], r.damp[i], r.accel[i]].forEach((v) => row.push(v === null || v === undefined ? "" : Math.round(v * 10000) / 10000));
      });
      rows.push(row);
    }
    return { keys, head, rows };
  }

  function showData() {
    const d = desk.data();
    if (!d) return;
    const { keys, rows } = rawRows(d);
    dataBox.textContent = "";
    if (!rows.length) { dataBox.append(el("p", { text: "Advance a round first: there is no data yet." })); copy.disabled = true; return; }
    copy.disabled = false;
    const head = ["Round"].concat(...keys.map((k) => [`${k.toUpperCase()} temp`, `${k.toUpperCase()} damp`, `${k.toUpperCase()} speed`]));
    dataBox.append(table(`Every round, ${rows.length} so far (newest at the bottom)`, head, rows.map((row) => row.map((v) => (v === "" ? "-" : v)))));
  }

  function copyCsv() {
    const d = desk.data();
    if (!d) return;
    const { head, rows } = rawRows(d);
    const csv = [head.join(",")].concat(rows.map((row) => row.join(","))).join("\n") + "\n";
    const byHand = () => {
      fallback.value = csv;
      fallback.hidden = false;
      fallback.select();
      dataNote.textContent = "The clipboard is not available: the CSV is selected in the box below.";
    };
    if (!navigator.clipboard || !navigator.clipboard.writeText) { byHand(); return; }
    navigator.clipboard.writeText(csv).then(() => { dataNote.textContent = `Copied ${rows.length} rounds as CSV.`; }, byHand);
  }
  desk.onRender(() => { if (!dataPanel.hidden) showData(); });

  // --- THPC-5: the Carbon Bank as a ledger --------------------------------------------------------------------------
  const COLUMNS = [["n", "Deposit"], ["round", "Round"], ["region", "Region"], ["credits", "Credits"], ["damp", "Dampening then"]];
  let sortKey = "round", ascending = true;
  const bankNote = el("p", { class: "desk-hint" });
  const bankBox = el("div", { class: "desk-scroll", tabindex: "0", role: "group", "aria-label": "Carbon Bank ledger" });
  const bankPanel = desk.windowPanel("desk-bank-panel", "Carbon Bank ledger", "\u{1F3E6} Carbon Bank table", "Records", () => showBank());
  bankPanel.append(bankNote, bankBox);

  function showBank() {
    const d = desk.data();
    if (!d) return;
    const rows = d.ledger.map((e, i) => ({ n: i + 1, round: e[0], region: e[1], credits: e[2], damp: e[3] }));
    const listed = rows.reduce((sum, r) => sum + r.credits, 0);
    rows.sort((a, b) => (a[sortKey] < b[sortKey] ? -1 : a[sortKey] > b[sortKey] ? 1 : a.n - b.n) * (ascending ? 1 : -1));
    bankNote.textContent = "A deposit is one credit earned by holding warming down with Preservation; a grant takes credits out (shown as minus). "
      + "Select a column heading to sort.";
    bankBox.textContent = "";
    const head = el("tr", null, ...COLUMNS.map(([key, label]) => el("th", {
      scope: "col", "aria-sort": key === sortKey ? (ascending ? "ascending" : "descending") : "none",
    }, el("button", {
      type: "button", class: "desk-link", text: label + (key === sortKey ? (ascending ? " \u25B2" : " \u25BC") : ""),
      onclick: () => {
        ascending = key === sortKey ? !ascending : true;
        sortKey = key;
        showBank();
        bankBox.querySelectorAll("thead button")[COLUMNS.findIndex((c) => c[0] === key)].focus();
      },
    }))));
    const body = el("tbody", null, ...rows.map((r) => el("tr", null,
      el("th", { scope: "row", text: (r.credits < 0 ? "Grant " : "#") + r.n }), el("td", { text: String(r.round) }),
      el("td", { text: "Region " + r.region }), el("td", { text: (r.credits > 0 ? "+" : "") + r.credits }), el("td", { text: desk.pct(r.damp) }))));
    // Credits a save or challenge code brought without their history.
    if (d.bank !== listed) body.append(el("tr", null, el("th", { scope: "row", text: "Earlier" }), el("td", { text: "-" }),
      el("td", { text: "not listed" }), el("td", { text: (d.bank > listed ? "+" : "") + (d.bank - listed) }), el("td", { text: "-" })));
    const foot = el("tfoot", null, el("tr", null, el("th", { scope: "row", text: "Total in the bank" }), el("td"), el("td"),
      el("td", { text: String(d.bank) }), el("td")));
    bankBox.append(el("table", { class: "desk-table" }, el("caption", { text: rows.length ? "Deposits and grants" : "No deposits yet: hold a region's warming down with Preservation to earn credits." }),
      el("thead", null, head), body, foot));
  }
  desk.onRender(() => { if (!bankPanel.hidden) showBank(); });
})();
