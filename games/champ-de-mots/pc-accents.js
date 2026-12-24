// Desktop accent keys: hold Alt and press a letter to type its French accented form in any text box (Alt+E gives é;
// press it again while Alt is still held for è, ê, ë). Shift gives the capital. A small chart sits in the corner.
(function () {
  "use strict";
  const api = window.ChampUI;
  const LAYER = { a: ["à", "â", "æ"], c: ["ç"], e: ["é", "è", "ê", "ë"], i: ["î", "ï"], o: ["ô", "œ"], u: ["ù", "û", "ü"], y: ["ÿ"] };
  let last = null; // {key, box, start, end, index}: the letter just typed, so a repeat cycles it
  let field = null; // the text box last used, for the clickable charts

  const isText = (node) => !!node && (node.tagName === "TEXTAREA" ||
    (node.tagName === "INPUT" && /^(text|search|)$/.test(node.getAttribute("type") || ""))) && !node.readOnly && !node.disabled;

  function insert(box, text, from, to) {
    const start = from === undefined ? (box.selectionStart ?? box.value.length) : from;
    const end = to === undefined ? (box.selectionEnd ?? start) : to;
    box.value = box.value.slice(0, start) + text + box.value.slice(end);
    box.setSelectionRange(start + text.length, start + text.length);
    box.dispatchEvent(new Event("input", { bubbles: true }));
    return start;
  }

  // Put a character into the text box last used (the charts below call this); false if there is none.
  api.typeChar = function (char) {
    if (!field || !field.isConnected || !field.getClientRects().length || field.disabled) return false;
    field.focus();
    insert(field, char);
    return true;
  };
  api.ACCENT_LAYER = LAYER;

  // The letter meant by the key: what it types (so AZERTY works), else the physical key (Option on a Mac).
  function letter(e) {
    const typed = (e.key || "").toLowerCase();
    if (/^[a-z]$/.test(typed)) return typed;
    const code = /^Key([A-Z])$/.exec(e.code || "");
    return code ? code[1].toLowerCase() : "";
  }

  window.addEventListener("keydown", (e) => {
    if (!e.altKey || e.ctrlKey || e.metaKey || (e.getModifierState && e.getModifierState("AltGraph"))) return;
    const box = e.target;
    const key = letter(e);
    if (!isText(box) || !LAYER[key]) return;
    e.preventDefault();
    e.stopPropagation();
    const forms = LAYER[key];
    const cycling = last && last.key === key && last.box === box && box.selectionStart === last.end && forms.length > 1;
    const index = cycling ? (last.index + 1) % forms.length : 0;
    const char = e.shiftKey ? forms[index].toUpperCase() : forms[index];
    const start = cycling ? insert(box, char, last.start, last.end) : insert(box, char);
    last = { key, box, start, end: start + char.length, index };
  }, true);
  window.addEventListener("keyup", (e) => { if (e.key === "Alt") last = null; }, true);

  api.ready(() => {
    const chart = api.el("aside", "champ-altchart");
    chart.id = "pc-alt-chart";
    chart.hidden = true;
    chart.setAttribute("aria-label", "Accent keys: hold Alt and press a letter");
    chart.appendChild(api.el("p", "champ-altchart-title", "Alt + letter (again for the next one)"));
    const list = api.el("dl", "champ-altchart-list");
    Object.keys(LAYER).forEach((key) => {
      const row = api.el("div");
      row.appendChild(api.el("dt", "", "Alt " + key.toUpperCase()));
      row.appendChild(api.el("dd", "", LAYER[key].join(" ")));
      list.appendChild(row);
    });
    chart.appendChild(list);
    document.body.appendChild(chart);
    document.addEventListener("focusin", (e) => {
      if (isText(e.target)) field = e.target;
      chart.hidden = !isText(e.target);
    });
    document.addEventListener("focusout", () => setTimeout(() => { chart.hidden = !isText(document.activeElement); }, 0));
  });
})();
