// R4-HEPC, Desktop only: the three-round planner (HEPC-7). It returns at once elsewhere.
(function () {
  "use strict";
  const desk = window.HerdDesk;
  if (!desk) return;
  const { el, fixed } = desk;
  const NS = "http://www.w3.org/2000/svg";
  const svg = (tag, attrs, ...children) => {
    const node = document.createElementNS(NS, tag);
    Object.entries(attrs || {}).forEach(([k, v]) => node.setAttribute(k, v));
    children.forEach((c) => node.append(c));
    return node;
  };

  // --- HEPC-7: three rounds of levers and the methane line before you commit -----------------------------------------
  const NAMES = ["This round", "Next round", "The round after"];
  let columns = [{}, {}, {}], planRound = null, levers = null;
  const inputs = [];

  const grid = el("table", { class: "desk-table desk-plan" });
  const chart = el("div", { class: "desk-plan-chart" });
  const note = el("p", { class: "desk-hint", role: "status" });
  const commit = el("button", { type: "button", class: "secondary", text: "Commit this round\u2026", onclick: () => askCommit() });
  const clear = el("button", { type: "button", class: "secondary", text: "Clear the plan", onclick: () => { columns = [{}, {}, {}]; showPlan(); } });
  const panel = desk.windowPanel("desk-plan-panel", "Three-round planner", "\u{1F5D3} Three-round planner", "Details", () => showPlan());
  panel.append(el("p", { class: "desk-hint", text: "Queue levers for the next three rounds and watch the methane line. Nothing is bought until you commit this round; later columns move up as rounds pass." }),
    el("div", { class: "desk-scroll" }, grid), chart, el("div", { class: "desk-tools" }, commit, clear), note);

  function buildGrid() {
    grid.append(el("thead", null, el("tr", null, el("th", { scope: "col", text: "Lever" }), ...NAMES.map((n) => el("th", { scope: "col", text: n })))));
    grid.append(el("tbody", null, ...levers.map(([key, label]) => el("tr", null, el("th", { scope: "row", text: label }),
      ...NAMES.map((name, at) => {
        const input = el("input", { type: "number", min: "0", max: "20", step: "1", inputmode: "numeric", "aria-label": `${label}, ${name.toLowerCase()}` });
        input.addEventListener("input", () => {
          const n = Math.max(0, Math.min(20, Math.floor(Number(input.value) || 0)));
          if (n) columns[at][key] = n; else delete columns[at][key];
          showPlan();
        });
        inputs.push([input, at, key]);
        return el("td", null, input);
      })))));
  }

  function line(values, top, cls) {
    return svg("polyline", { class: cls, fill: "none", points: values.map((v, i) => `${40 + i * 100},${110 - (v / top) * 95}`).join(" ") });
  }

  function showPlan() {
    let d = desk.py("desk_plan", JSON.stringify(columns));
    if (!d) return;
    // A round has passed: this round's column is done with, the later ones move up.
    if (planRound !== null && d.round !== planRound) {
      columns = d.round > planRound ? columns.slice(d.round - planRound).concat([{}, {}, {}]).slice(0, 3) : [{}, {}, {}];
      d = desk.py("desk_plan", JSON.stringify(columns));
    }
    planRound = d.round;
    if (!levers) { levers = d.levers; buildGrid(); }
    inputs.forEach(([input, at, key]) => {
      const value = columns[at][key] ? String(columns[at][key]) : "";
      if (input !== document.activeElement) input.value = value;
    });
    const top = Math.max(1, ...d.plan, ...d.idle);
    const labels = ["now", "+1", "+2", "+3"];
    const words = `Total methane: ${labels.map((l, i) => `${l} ${fixed(d.plan[i])} with the plan, ${fixed(d.idle[i])} with no purchases`).join("; ")}.`;
    chart.textContent = "";
    chart.append(svg("svg", { viewBox: "0 0 380 130", role: "img", "aria-label": words },
      line(d.idle, top, "desk-line-idle"), line(d.plan, top, "desk-line-plan"),
      ...d.plan.map((v, i) => svg("circle", { class: "desk-plan-dot", cx: 40 + i * 100, cy: 110 - (v / top) * 95, r: 3 })),
      ...labels.map((l, i) => { const t = svg("text", { x: 40 + i * 100, y: 126, "text-anchor": "middle" }); t.textContent = l; return t; })),
      el("p", { class: "desk-hint", text: `Solid: your plan (${d.plan.map(fixed).join(", ")}). Dashed: no purchases (${d.idle.map(fixed).join(", ")}).` }));
    const queued = Object.keys(columns[0]).length;
    commit.disabled = !d.cost;
    note.textContent = [queued ? `This round's column costs ${fixed(d.cost)} funds.` : "Type how many of each lever to buy.", ...d.skipped].join(" ");
  }

  function askCommit() {
    const d = desk.py("desk_plan", JSON.stringify(columns));
    if (!d || !d.cost) return;
    const list = d.levers.filter(([key]) => columns[0][key]).map(([key, label]) => `${label} x${columns[0][key]}`).join(", ");
    const act = () => {
      const bought = window.pyodide.globals.get("desk_commit")(JSON.stringify(columns));
      columns[0] = {};
      showPlan();
      note.textContent = `Bought ${bought} of this round's plan.`;
    };
    if (window.ConfirmDialog) {
      window.ConfirmDialog.ask({ id: "herd-desk-plan", confirmLabel: "Buy", onConfirm: act,
        message: `Buy ${list} now for ${fixed(d.cost)} funds?` });
    } else act();
  }
  desk.onRender(() => { if (!panel.hidden) showPlan(); });
})();
