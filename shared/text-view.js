/*
 * R4-XG-5: a text view of the drawings. One entry under the Tools button turns whatever is drawn on the screen into
 * headings, lists and tables that a screen reader can walk: boards of cells become a table by row and column, drawn
 * SVG scenes and maps become a list of their named parts and labels, canvases give their description, and the
 * numbers on screen are listed. It reads the page only.
 *
 *   NoyvjTextView.add(() => ({title, lines?: [...], header?: [...], rows?: [[...], ...]}))
 *
 * lets a game describe a picture better than the page can (a canvas, or what positions mean); return null to add
 * nothing right now. It may return a list of such parts, and a part with `replaces: "<css selector>"` stands in for
 * the page reading of that picture, so its labels are not listed a second time. Asked afresh every time the view opens.
 */
(function () {
  "use strict";
  const extras = window.NoyvjExtras;
  if (!extras || window.NoyvjTextView) return;

  const CELLS = "button, [role=\"gridcell\"], [data-cell], .cell, .tile";
  const BOARD_NAME = /(grid|board|map|field|bench|ring|deck|floor|tray|chart|plots|coast|sky|room)/i;
  const added = [];
  let replaced = "";                             // pictures a game has described itself: not read from the page too
  const clean = (text) => String(text || "").replace(/\s+/g, " ").trim();

  const visible = (node) => {
    if (node.closest("dialog, [hidden], #save-widget, .game-toolbar, .noyvj-help-search")) return false;
    if (replaced && node.closest(replaced)) return false;
    const box = node.getBoundingClientRect();
    return box.width > 0 && box.height > 0 && getComputedStyle(node).visibility !== "hidden";
  };

  const label = (node) => clean(node.getAttribute("aria-label")
    || (node.querySelector(":scope > title") || {}).textContent || node.getAttribute("title") || node.textContent);

  function nameOf(node) {
    const own = clean(node.getAttribute("aria-label"));
    if (own) return own;
    const holder = node.closest("section, .section, .panel, figure");
    const heading = holder && holder.querySelector("h2, h3, figcaption");
    if (heading && clean(heading.textContent)) return clean(heading.textContent);
    return clean((node.id || "Drawing").replace(/[-_]+/g, " ")).replace(/^\w/, (c) => c.toUpperCase());
  }

  // Cells laid out on screen become rows and columns, whatever markup the game uses.
  function table(cells) {
    const items = cells.map((node) => ({ node, box: node.getBoundingClientRect() }))
      .sort((a, b) => a.box.top - b.box.top || a.box.left - b.box.left);
    const rows = [];
    items.forEach((item) => {
      const row = rows[rows.length - 1];
      const middle = item.box.top + item.box.height / 2;
      if (row && middle > row.top && middle < row.bottom) row.items.push(item);
      else rows.push({ top: item.box.top, bottom: item.box.top + item.box.height, items: [item] });
    });
    return rows.map((row) => row.items.sort((a, b) => a.box.left - b.box.left).map((item) => label(item.node) || "empty"));
  }

  function boards(root, taken) {
    const out = [];
    const found = Array.from(root.querySelectorAll("[role=\"grid\"], [id], [class]")).filter((node) => {
      if (node.tagName === "svg" || node.ownerSVGElement) return false;
      const name = `${node.id} ${typeof node.className === "string" ? node.className : ""}`;
      return node.getAttribute("role") === "grid" || BOARD_NAME.test(name);
    });
    // Innermost first, so a section that merely holds a board is not read as one big board.
    found.reverse().forEach((node) => {
      if (!visible(node) || taken.some((other) => node.contains(other) || other.contains(node))) return;
      const cells = Array.from(node.querySelectorAll(CELLS)).filter(visible);
      if (cells.length < 4) return;
      const rows = table(cells);
      if (rows.length < 2 && node.getAttribute("role") !== "grid") return;
      taken.push(node);
      const columns = Math.max.apply(null, rows.map((r) => r.length));
      out.unshift({ title: nameOf(node), header: Array.from({ length: columns }, (_, i) => `Column ${i + 1}`), rows });
    });
    return out;
  }

  function drawings(root) {
    const out = [];
    root.querySelectorAll("svg").forEach((svg) => {
      if (svg.id === "noyvj-filters" || !visible(svg) || svg.getBoundingClientRect().width < 100) return;
      const lines = [];
      const push = (text) => { const line = clean(text); if (line && lines.indexOf(line) === -1) lines.push(line); };
      svg.querySelectorAll("[aria-label], title, text").forEach((node) => {
        push(node.tagName.toLowerCase() === "title" || node.tagName.toLowerCase() === "text" ? node.textContent : node.getAttribute("aria-label"));
      });
      const title = clean(svg.getAttribute("aria-label") || (svg.querySelector(":scope > title") || {}).textContent) || nameOf(svg);
      const own = lines.filter((line) => line !== title);
      out.push({ title, lines: own.length ? own.slice(0, 120) : ["This drawing has no named parts."] });
    });
    root.querySelectorAll("canvas, [role=\"img\"]:not(svg):not(span)").forEach((node) => {
      if (!visible(node) || node.getBoundingClientRect().width < 100) return;
      out.push({ title: nameOf(node), lines: [clean(node.getAttribute("aria-label") || node.textContent) || "This picture has no description yet."] });
    });
    return out;
  }

  function numbers(root) {
    const lines = [];
    root.querySelectorAll("[id$=\"-display\"], [id^=\"stat-\"]").forEach((node) => {
      const text = clean(node.textContent);
      if (visible(node) && text && text.length <= 160 && lines.indexOf(text) === -1) lines.push(text);
    });
    return lines.length ? [{ title: "Numbers on screen", lines: lines.slice(0, 60) }] : [];
  }

  function describe() {
    const root = document.getElementById("game") || document.body;
    const sections = [];
    added.forEach((fn) => {
      try { [].concat(fn() || []).forEach((part) => { if (part && part.title) sections.push(part); }); } catch (e) { /* one game's description failing */ }
    });
    replaced = sections.map((s) => s.replaces).filter(Boolean).join(", ");
    return sections.concat(boards(root, []), drawings(root), numbers(root));
  }

  function asText(sections) {
    return sections.map((s) => [s.title].concat(s.lines || [], (s.rows || []).map((r, i) => `Row ${i + 1}: ${r.join(" | ")}`)).join("\n")).join("\n\n");
  }

  function render(body) {
    body.textContent = "";
    const sections = describe();
    if (!sections.length) { body.appendChild(extras.el("p", {}, "Nothing drawn is on screen right now.")); return sections; }
    sections.forEach((section) => {
      body.appendChild(extras.el("h3", {}, section.title));
      if (section.lines) {
        const list = extras.el("ul");
        section.lines.forEach((line) => list.appendChild(extras.el("li", {}, line)));
        body.appendChild(list);
      }
      if (section.rows) {
        const wrap = extras.el("div", { class: "noyvj-table-wrap", tabindex: "0" });
        const node = extras.el("table", { class: "noyvj-table", "aria-label": section.title });
        const head = node.insertRow();
        head.appendChild(extras.el("th", {}, ""));
        (section.header || []).forEach((text) => head.appendChild(extras.el("th", { scope: "col" }, text)));
        section.rows.forEach((row, i) => {
          const tr = node.insertRow();
          tr.appendChild(extras.el("th", { scope: "row" }, `Row ${i + 1}`));
          row.forEach((text) => tr.appendChild(extras.el("td", {}, text)));
        });
        wrap.appendChild(node);
        body.appendChild(wrap);
      }
    });
    return sections;
  }

  function open() {
    // Read the page before the dialog covers it.
    const panel = extras.dialog("Text view");
    const body = extras.el("div");
    const row = extras.el("div", { class: "noyvj-row" });
    const copy = extras.el("button", { type: "button" }, "Copy as text");
    const status = extras.el("span", { role: "status" });
    row.append(copy, status);
    panel.body.append(row, body);
    const sections = render(body);
    copy.addEventListener("click", () => {
      const done = (text) => { status.textContent = text; };
      if (!navigator.clipboard) { done("This browser does not allow copying."); return; }
      navigator.clipboard.writeText(asText(sections)).then(() => done("Copied."), () => done("This browser does not allow copying."));
    });
  }

  extras.ready(() => {
    const style = extras.el("style", { id: "noyvj-textview-style" });
    style.textContent = ".noyvj-table-wrap { overflow-x: auto; }\n.noyvj-table { border-collapse: collapse; font-size: 0.8rem; }\n" +
      ".noyvj-table th, .noyvj-table td { border: 1px solid rgba(140, 160, 255, 0.4); padding: 0.25rem 0.45rem; text-align: left; vertical-align: top; }";
    document.head.appendChild(style);
  });

  window.NoyvjTextView = { add: (fn) => added.push(fn), describe, open };
  extras.tool({ id: "textview", label: "Text view of the drawings", order: 30, run: open });
})();
