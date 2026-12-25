// Phone layout only: one bottom sheet for the warning fixes (R4-GRMO-4) and the gauge explanations (R4-GRMO-10).
// window.GridSheet.open(title, draw) shows it; draw(body) is called again whenever the grid changes.
(function () {
  "use strict";
  const View = window.GridView;
  if (!View || View.isPc) return;

  const sheet = View.el("div", "m-sheet-wrap");
  sheet.id = "m-sheet";
  sheet.hidden = true;
  sheet.setAttribute("role", "dialog");
  sheet.setAttribute("aria-modal", "true");
  sheet.setAttribute("aria-labelledby", "m-sheet-title");
  const card = View.el("div", "m-sheet");
  const head = View.el("div", "m-sheet-head");
  const title = View.el("h2");
  title.id = "m-sheet-title";
  const close = View.el("button", "secondary", "Close");
  close.type = "button";
  close.id = "m-sheet-close";
  const body = View.el("div", "m-sheet-body");
  head.append(title, close);
  card.append(head, body);
  sheet.appendChild(card);
  document.body.appendChild(sheet);

  let painter = null;
  let opener = null;

  function paint() {
    if (painter && !sheet.hidden) painter(body);
  }

  function open(heading, draw) {
    if (sheet.hidden) opener = document.activeElement;
    title.textContent = heading;
    painter = draw;
    sheet.hidden = false;
    paint();
    close.focus({ preventScroll: true });
  }

  function shut() {
    if (sheet.hidden) return;
    sheet.hidden = true;
    painter = null;
    body.replaceChildren();
    if (opener && document.contains(opener) && opener.focus) opener.focus({ preventScroll: true });
  }

  close.addEventListener("click", shut);
  sheet.addEventListener("click", (event) => { if (event.target === sheet) shut(); });
  document.addEventListener("keydown", (event) => {
    if (sheet.hidden) return;
    if (event.key === "Escape") { shut(); event.stopPropagation(); }
    if (event.key === "Tab") {
      const items = [...card.querySelectorAll("button:not([disabled])")];
      const at = items.indexOf(document.activeElement);
      event.preventDefault();
      items[(at + (event.shiftKey ? items.length - 1 : 1)) % items.length].focus();
    }
  }, true);
  View.on(paint);

  window.GridSheet = { open, close: shut, element: sheet };
})();
