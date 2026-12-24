// Desktop keymap (Shift+F1): where é, è, ç and œ sit on US, UK and AZERTY keyboards, with a click to type one.
(function () {
  "use strict";
  const api = window.ChampPC;
  // Only well-established keys. Alt codes are typed on the number pad with Num Lock on (Windows, any layout).
  const CHARS = ["é", "è", "ç", "œ"];
  const LAYOUTS = [
    ["US (Windows)", ["Alt + 0233", "Alt + 0232", "Alt + 0231", "Alt + 0156"]],
    ["US-International (Windows)", ["AltGr + E", "` then E", "AltGr + ,", "Alt + 0156"]],
    ["UK (Windows)", ["AltGr + E", "Alt + 0232", "Alt + 0231", "Alt + 0156"]],
    ["AZERTY, France (Windows)", ["2 (top row)", "7 (top row)", "9 (top row)", "Alt + 0156"]],
    ["US or British (Mac)", ["Option + E, then E", "Option + `, then E", "Option + C", "Option + Q"]],
  ];
  let panel = null, opener = null;

  function close() {
    if (panel.hidden) return;
    panel.hidden = true;
    if (opener && opener.isConnected) opener.focus();
  }
  function open() {
    opener = document.activeElement;
    panel.hidden = false;
    panel.querySelector(".champ-keymap-type button").focus();
  }

  api.ready(() => {
    panel = api.el("div", "champ-keymap champ-overlay");
    panel.id = "pc-keymap";
    panel.hidden = true;
    panel.setAttribute("role", "dialog");
    panel.setAttribute("aria-label", "French accent keys on your keyboard");
    panel.appendChild(api.el("h2", "", "French letters on your keyboard"));
    const type = api.el("div", "champ-keymap-type");
    const status = api.el("p", "champ-keymap-status");
    status.setAttribute("role", "status");
    Object.values(api.ACCENT_LAYER).flat().forEach((char) => {
      const key = api.button(char, () => {
        if (api.typeChar(char)) { panel.hidden = true; return; }
        status.textContent = "Open a question (or click a text box) first, then press Shift+F1 again.";
      });
      key.setAttribute("aria-label", "Type " + char);
      type.appendChild(key);
    });
    panel.appendChild(api.el("p", "", "Click a letter to type it into the box you were using. In this game, Alt + the plain letter also works."));
    panel.appendChild(type);
    panel.appendChild(status);
    const table = api.el("table", "champ-keymap-table");
    const head = table.createTHead().insertRow();
    ["Keyboard", ...CHARS].forEach((text) => head.appendChild(api.el("th", "", text)));
    const body = table.createTBody();
    LAYOUTS.forEach(([name, keys]) => {
      const row = body.insertRow();
      const label = api.el("th", "", name);
      label.scope = "row";
      row.appendChild(label);
      keys.forEach((k) => row.insertCell().appendChild(api.el("kbd", "", k)));
    });
    panel.appendChild(table);
    panel.appendChild(api.el("p", "champ-keymap-note", "Alt codes: hold Alt and type the digits on the number pad."));
    panel.appendChild(api.button("Close", close));
    document.body.appendChild(panel);

    window.addEventListener("keydown", (e) => {
      if (e.key === "F1" && e.shiftKey) {
        e.preventDefault();
        e.stopPropagation();
        if (panel.hidden) open(); else close();
        return;
      }
      if (e.key === "Escape" && !panel.hidden) {
        e.preventDefault();
        e.stopPropagation();
        e.__pcMenuOpened = true;
        close();
      }
    }, true);
    panel.addEventListener("keydown", (e) => e.stopPropagation());
  });
})();
