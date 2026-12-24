// GF-4 (planning/TODO.md): the third rival, the community median. When the rival strip is on screen this asks the
// shared aggregate-stats endpoint (the same one the report card uses) for the middle saved farm, scales its funds
// and methane to your round and adds one row to the table. Fails soft: offline, unreachable or too few saved farms
// just leaves the two local rivals. Nothing about you is sent.
(function () {
  "use strict";
  const STATS_URL = "https://noyvjgames.fastapicloud.dev/stats/games/herd";
  const strip = document.getElementById("rival-strip");
  if (!strip) return;
  let median = null; // {round, funds, methane}
  let asked = false;
  let failed = false;

  function fifty(data, field) {
    const f = data && data.fields && data.fields[field];
    const v = f && f.percentiles && f.percentiles.p50;
    return typeof v === "number" && isFinite(v) ? v : null;
  }

  function ask() {
    if (asked) return;
    asked = true;
    fetch(STATS_URL)
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        const round = fifty(data, "round_number");
        const funds = fifty(data, "funds");
        const methane = fifty(data, "methane");
        if (round === null || funds === null || methane === null || round < 2) failed = true;
        else median = { round, funds, methane };
        show();
      })
      .catch(() => { failed = true; show(); });
  }

  /** The median farm moved to your round, in a straight line from a new farm (starting funds, no methane). */
  function scaled(round, start) {
    const share = (round - 1) / (median.round - 1);
    return { funds: start + (median.funds - start) * share, methane: median.methane * share };
  }

  function words(funds, methane, rival) {
    const money = funds > rival.funds ? "more funds" : funds < rival.funds ? "less funds" : "same funds";
    const air = methane < rival.methane ? "less methane" : methane > rival.methane ? "more methane" : "same methane";
    const ahead = funds > rival.funds && methane < rival.methane ? "\u2713 " : "";
    return ahead + money + ", " + air;
  }

  function row(cells) {
    const tr = document.createElement("tr");
    tr.id = "rival-median-row";
    cells.forEach((value, i) => {
      const cell = document.createElement(i ? "td" : "th");
      if (!i) cell.scope = "row";
      cell.textContent = value;
      tr.appendChild(cell);
    });
    return tr;
  }

  function show() {
    const table = strip.querySelector(".rival-table");
    if (strip.hidden || !table || table.querySelector("#rival-median-row")) return;
    ask();
    const body = table.querySelector("tbody");
    if (failed) {
      body.appendChild(row(["Community median", "-", "-", "not enough saved farms to show"]));
    } else if (median) {
      const rival = scaled(Number(table.dataset.round), Number(table.dataset.start));
      body.appendChild(row(["Community median", String(Math.round(rival.funds)), String(Math.round(rival.methane)),
        words(Number(table.dataset.funds), Number(table.dataset.methane), rival)]));
    }
  }

  new MutationObserver(show).observe(strip, { childList: true, attributes: true, attributeFilter: ["hidden"] });
  show();
})();
