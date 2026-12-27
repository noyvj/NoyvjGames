/*
 * R4-XG-3: compare two runs. Puts any two of this game's runs (the one being played, finished ones, and ones you
 * kept) side by side and marks every difference in words as well as weight: "B better", "A better" or "differs".
 * Needs a game with run records (shared/runs.js); the entry under Tools only appears there.
 */
(function () {
  "use strict";
  const extras = window.NoyvjExtras;
  const runs = window.NoyvjRuns;
  if (!extras || !runs || window.NoyvjCompare) return;

  // The rows of the comparison: [{label, a, b, same, verdict}].
  function rows(a, b) {
    const value = (run, label) => (run.metrics.filter((m) => m.label === label)[0] || null);
    const labels = a.metrics.concat(b.metrics).map((m) => m.label).filter((label, i, all) => all.indexOf(label) === i);
    const out = labels.map((label) => {
      const x = value(a, label);
      const y = value(b, label);
      return build(label, x && x.value, y && y.value, (x || y).better);
    });
    const sa = a.series;
    const sb = b.series;
    if (sa || sb) {
      const better = (sa || sb).better;
      const name = (sa || sb).label;
      const pick = (s, fn) => (s && s.label === name ? fn(s.values) : null);
      const best = (values) => (better === "higher" ? Math.max.apply(null, values) : Math.min.apply(null, values));
      out.push(build(`${name}: best point`, pick(sa, best), pick(sb, best), better));
      out.push(build(`${name}: at the end`, pick(sa, (v) => v[v.length - 1]), pick(sb, (v) => v[v.length - 1]), better));
    }
    return out;
  }

  function build(label, a, b, better) {
    const missing = (v) => v === null || v === undefined;
    const same = String(a) === String(b);
    let verdict = same ? "same" : "differs";
    if (!same && typeof a === "number" && typeof b === "number" && better) {
      const bWins = better === "higher" ? b > a : b < a;
      verdict = `${bWins ? "B" : "A"} better by ${Math.round(Math.abs(b - a) * 10) / 10}`;
    }
    return { label, a: missing(a) ? "\u2014" : String(a), b: missing(b) ? "\u2014" : String(b), same, verdict };
  }

  function open(startId) {
    const panel = extras.dialog("Compare two runs");
    const list = runs.list();
    if (list.length < 2) {
      panel.body.appendChild(extras.el("p", {}, list.length
        ? "There is one run so far. Keep it from the run report card, play on or start again, then compare the two here."
        : "There is no run to compare yet. Play a few turns first."));
      return;
    }
    const picks = ["A", "B"].map((name, i) => {
      const row = extras.el("div", { class: "noyvj-row" });
      const id = "noyvj-compare-" + name.toLowerCase();
      const select = extras.el("select", { id });
      list.forEach((run) => select.appendChild(extras.el("option", { value: run.id }, run.title + (runs.note(run.id) ? ` (${runs.note(run.id)})` : ""))));
      const other = list.filter((run) => run.id !== startId)[0];
      select.value = i === 0 ? (startId || list[0].id) : (startId ? other.id : list[1].id);
      row.append(extras.el("label", { for: id }, "Run " + name), select);
      panel.body.appendChild(row);
      return select;
    });
    const holder = extras.el("div", { class: "noyvj-table-wrap" });
    panel.body.appendChild(holder);
    function paint() {
      const [a, b] = picks.map((select) => list.filter((run) => run.id === select.value)[0]);
      holder.textContent = "";
      const table = extras.el("table", { class: "noyvj-table", "aria-label": "Run A beside run B" });
      const head = table.insertRow();
      ["", "Run A", "Run B", "Difference"].forEach((text) => head.appendChild(extras.el("th", { scope: "col" }, text)));
      rows(a, b).forEach((row) => {
        const tr = table.insertRow();
        if (!row.same) tr.className = "noyvj-differs";
        tr.appendChild(extras.el("th", { scope: "row" }, row.label));
        [row.a, row.b, row.verdict].forEach((text) => tr.appendChild(extras.el("td", {}, text)));
      });
      holder.appendChild(table);
    }
    picks.forEach((select) => select.addEventListener("change", paint));
    paint();
  }

  extras.ready(() => {
    const style = extras.el("style", { id: "noyvj-compare-style" });
    style.textContent = ".noyvj-table-wrap { overflow-x: auto; }\n.noyvj-table { border-collapse: collapse; font-size: 0.82rem; width: 100%; }\n" +
      ".noyvj-table th, .noyvj-table td { border: 1px solid rgba(140, 160, 255, 0.4); padding: 0.25rem 0.45rem; text-align: left; }\n" +
      ".noyvj-differs { font-weight: 700; background: rgba(255, 209, 102, 0.16); }";
    document.head.appendChild(style);
  });

  window.NoyvjCompare = { open, rows };
  extras.tool({ id: "compare", label: "Compare two runs", order: 22, run: () => open(), when: runs.supported });
})();
