/* Continuum, Desktop page only -- R4-COPC-10: a mod-style Data window listing every building, research node and
 * citizen in sortable tables, with a Copy button that puts the table you are looking at on the clipboard as
 * tab-separated text (it pastes straight into a spreadsheet).
 */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT !== "pc" || !window.ContinuumUI) return;
  const UI = window.ContinuumUI;
  let win = null, tables = [], tab = "buildings";
  const sort = {}; // table id -> {column, direction}

  const compare = (a, b) => (typeof a === "number" && typeof b === "number"
    ? a - b
    : String(a).localeCompare(String(b), undefined, { numeric: true }));

  function rowsOf(table) {
    const s = sort[table.id];
    if (!s) return table.rows;
    return table.rows.slice().sort((a, b) => s.direction * compare(a[s.column], b[s.column]));
  }

  function copy() {
    const table = tables.find((t) => t.id === tab);
    if (!table) return;
    const text = [table.columns, ...rowsOf(table)].map((r) => r.join("\t")).join("\n");
    const done = () => UI.toast("Copied the " + table.title.toLowerCase() + " table (" + table.rows.length + " rows).");
    const fallback = () => {
      const area = document.createElement("textarea");
      area.value = text;
      win.body.appendChild(area);
      area.select();
      let ok = false;
      try { ok = document.execCommand("copy"); } catch (err) { ok = false; }
      area.remove();
      if (ok) done(); else UI.toast("This browser would not copy. Select the table and copy it by hand.");
    };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(done, fallback);
    else fallback();
  }

  function draw(focusColumn) {
    win.body.textContent = "";
    const bar = UI.el("div", "cx-databar");
    const tabs = UI.el("div", "cx-chips");
    tabs.setAttribute("role", "group");
    tabs.setAttribute("aria-label", "Table");
    tables.forEach((t) => {
      const b = UI.button(t.title + " (" + t.rows.length + ")", () => { tab = t.id; draw(); }, "cx-chip");
      b.dataset.table = t.id;
      b.setAttribute("aria-pressed", t.id === tab ? "true" : "false");
      tabs.appendChild(b);
    });
    bar.append(tabs, UI.button("Copy", copy, "cx-copy"));
    win.body.appendChild(bar);
    const table = tables.find((t) => t.id === tab);
    const wrap = UI.el("div", "cx-tablewrap");
    const el = UI.el("table", "cx-table");
    el.appendChild(UI.el("caption", "cx-dim", table.rows.length ? "Press a heading to sort by it." : "Nobody to list yet."));
    const head = el.createTHead().insertRow();
    const current = sort[table.id];
    table.columns.forEach((name, column) => {
      const th = document.createElement("th");
      th.scope = "col";
      const active = current && current.column === column;
      th.setAttribute("aria-sort", active ? (current.direction > 0 ? "ascending" : "descending") : "none");
      const b = UI.button(name + (active ? (current.direction > 0 ? " \u25b2" : " \u25bc") : ""), () => {
        sort[table.id] = { column, direction: active ? -current.direction : 1 };
        draw(column);
      }, "cx-sort");
      th.appendChild(b);
      head.appendChild(th);
    });
    const body = el.createTBody();
    rowsOf(table).forEach((row) => {
      const tr = body.insertRow();
      row.forEach((cell) => { tr.insertCell().textContent = cell; });
    });
    wrap.appendChild(el);
    win.body.appendChild(wrap);
    if (focusColumn !== undefined) head.querySelectorAll("button")[focusColumn].focus();
  }

  function open() {
    if (!window.pyodide) return;
    tables = UI.json("data_tables") || [];
    if (!tables.length) return;
    win = UI.dialog({ id: "cx-data", title: "Data", className: "cx-overlay--wide" });
    draw();
    win.open();
  }

  UI.ready(() => {
    const bar = document.querySelector(".game-toolbar");
    if (!bar) return;
    const button = UI.button("\ud83d\uddc3", open, "secondary");
    button.id = "pc-data-button";
    button.title = "Data tables";
    button.setAttribute("aria-label", "Data: every building, research and citizen in sortable tables");
    bar.appendChild(button);
  });
  window.ContinuumData = { open };
})();
