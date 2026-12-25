/* R4-DRPC-10: the Data window: every recorded round in a sortable table, with Copy as CSV. Reads only. */
(function () {
  "use strict";
  const desk = window.DriftDesk;
  if (!desk) return;
  // [field, heading, digits, scale]
  const COLUMNS = [
    ["round", "Round", 0], ["arrivals", "Arrived", 0], ["integrated_new", "Newly integrated", 0], ["integrated", "Integrated", 0],
    ["pending", "Pending", 0], ["strain", "Strain %", 1, 100], ["wellbeing", "Wellbeing", 1], ["service", "Service", 1],
    ["economy", "Economy", 1], ["cohesion", "Cohesion", 1], ["capacity", "Capacity", 0], ["cap_housing", "Housing", 0],
    ["cap_services", "Services", 0], ["cap_infrastructure", "Infrastructure", 0], ["community", "Community", 0],
    ["income", "Income", 1], ["spent", "Spent", 0], ["funds", "Funds", 0],
  ];

  const panel = document.getElementById("data-panel");
  const body = document.getElementById("data-body");
  const toggle = document.getElementById("data-toggle-button");
  if (!panel || !body || !toggle) return;
  let sort = { field: "round", down: false };

  const cell = (row, [field, , digits, scale]) => (row[field] === null || row[field] === undefined ? "" : (row[field] * (scale || 1)).toFixed(digits));
  function rows() {
    const data = desk.data();
    const out = data ? data.rows.slice() : [];
    out.sort((a, b) => ((a[sort.field] ?? -1) - (b[sort.field] ?? -1) || a.round - b.round) * (sort.down ? -1 : 1));
    return out;
  }
  const csv = () => [COLUMNS.map((c) => c[1])].concat(rows().map((r) => COLUMNS.map((c) => cell(r, c)))).map((line) => line.join(",")).join("\n");

  const summary = desk.el("p", { class: "panel-note" });
  const copy = desk.el("button", { type: "button", class: "secondary", id: "data-copy-button", text: "Copy as CSV" });
  const status = desk.el("span", { role: "status" });
  const area = desk.el("textarea", { class: "ledger-copy-area", readonly: "", "aria-label": "The table as CSV" });
  area.hidden = true;
  const head = desk.el("tr", {});
  const tbody = desk.el("tbody", {});
  COLUMNS.forEach((column) => {
    const button = desk.el("button", { type: "button", "data-field": column[0], text: column[1] });
    button.addEventListener("click", () => {
      sort = { field: column[0], down: sort.field === column[0] ? !sort.down : false };
      render();
    });
    head.appendChild(desk.el("th", { scope: "col" }, button));
  });
  body.append(summary, desk.el("p", {}, copy, " ", status), area,
    desk.el("div", { class: "desk-data-scroll" }, desk.el("table", { class: "desk-data-table" }, desk.el("thead", {}, head), tbody)));

  function render() {
    if (panel.hidden) return;
    const list = rows();
    summary.textContent = list.length
      ? `${desk.plural(list.length, "round")} recorded (the latest 120 are kept). Press a heading to sort by it.`
      : "No rounds yet. Every Advance Round adds a row.";
    copy.disabled = !list.length;
    [...head.children].forEach((th, i) => {
      if (COLUMNS[i][0] === sort.field) th.setAttribute("aria-sort", sort.down ? "descending" : "ascending");
      else th.removeAttribute("aria-sort");
    });
    tbody.replaceChildren(...list.map((row) => desk.el("tr", {}, ...COLUMNS.map((c) => desk.el("td", { text: cell(row, c) || "–" })))));
  }

  copy.addEventListener("click", () => {
    const text = csv();
    const fallback = () => {
      area.value = text;
      area.hidden = false;
      area.focus();
      area.select();
      status.textContent = "Select and copy the text below.";
    };
    if (!navigator.clipboard) { fallback(); return; }
    navigator.clipboard.writeText(text).then(() => { area.hidden = true; status.textContent = "Copied."; }, fallback);
  });
  toggle.hidden = false;
  toggle.addEventListener("click", () => { panel.hidden = !panel.hidden; });
  new MutationObserver(() => {
    toggle.textContent = panel.hidden ? "🧮 Data" : "Hide Data";
    status.textContent = "";
    area.hidden = true;
    render();
  }).observe(panel, { attributes: true, attributeFilter: ["hidden"] });
  desk.onRedraw(render);
})();
