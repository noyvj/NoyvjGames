// R4-PI-21: bottle messages. A player corks one shell and one picked icon note (both from fixed lists, no typed words)
// and gets a link or code to give a friend (server rules in app/bottles.py). Whoever opens it sees only the shell and
// the icon, never who sent it, and may keep it on a shelf in this browser. Sending needs an account; opening does not.
// Nothing is asked of the server until this panel is used, and nothing here changes the game or its save.
(function () {
  "use strict";
  const API = "https://noyvjgames.fastapicloud.dev";
  const SHELF_KEY = "tide-bottles-v1";
  const SHELF_MAX = 30;
  const panel = document.getElementById("bottle-panel");
  const body = document.getElementById("bottle-body");
  if (!panel || !body) return;

  // Shell shapes are drawn here, in a 40 by 40 box.
  const SHELLS = {
    scallop: { name: "Scallop", d: "M20 36 L5 18 C7 8 13 5 20 5 C27 5 33 8 35 18 Z M20 36 L11 9 M20 36 L20 5 M20 36 L29 9" },
    conch: { name: "Conch", d: "M8 34 C4 24 10 12 22 10 L34 4 L31 15 C36 24 30 34 20 35 Z M20 28 C15 27 15 20 20 19 C26 18 28 26 23 28" },
    cowrie: { name: "Cowrie", d: "M20 6 C30 6 34 14 34 21 C34 29 28 35 20 35 C12 35 6 29 6 21 C6 14 10 6 20 6 Z M20 10 C17 18 23 23 20 31" },
    whelk: { name: "Whelk", d: "M20 3 L29 20 C33 28 28 36 20 36 C12 36 7 28 11 20 Z M16 11 L24 11 M13 18 L27 18 M10 26 L30 26" },
    sanddollar: { name: "Sand dollar", d: "M20 5 C29 5 35 11 35 20 C35 29 29 35 20 35 C11 35 5 29 5 20 C5 11 11 5 20 5 Z M20 11 L22 18 L29 17 L23 22 L26 29 L20 24 L14 29 L17 22 L11 17 L18 18 Z" },
    mussel: { name: "Mussel", d: "M7 34 C6 18 18 4 33 6 C36 20 24 34 7 34 Z M9 32 C14 24 20 17 29 11" },
  };
  const NOTES = {
    wave: { icon: "🌊", words: "The sea says hello" },
    sun: { icon: "☀️", words: "A warm day to you" },
    lighthouse: { icon: "🗼", words: "You light the way" },
    heart: { icon: "💛", words: "Thinking of you" },
    star: { icon: "⭐", words: "Well done" },
    leaf: { icon: "🌿", words: "Something is growing" },
    fish: { icon: "🐟", words: "A good catch today" },
    boat: { icon: "⛵", words: "Come sailing" },
  };
  const has = (table, key) => typeof key === "string" && Object.prototype.hasOwnProperty.call(table, key);
  const CODE_RE = /^[A-Za-z0-9 -]{12,20}$/;

  let sent = [];
  let kept = 10;
  let shell = "scallop";
  let note = "wave";

  function el(tag, text, className) {
    const node = document.createElement(tag);
    if (text !== undefined && text !== null) node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  function button(text, onClick, secondary) {
    const node = el("button", text, secondary ? "secondary" : "");
    node.type = "button";
    node.addEventListener("click", onClick);
    return node;
  }

  function drawing(kind) {
    const NS = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("viewBox", "0 0 40 40");
    svg.setAttribute("class", "bottle-shell");
    svg.setAttribute("aria-hidden", "true");
    const path = document.createElementNS(NS, "path");
    path.setAttribute("d", SHELLS[kind].d);
    svg.appendChild(path);
    return svg;
  }

  function contents(item) {
    const row = el("span", null, "bottle-contents");
    const icon = el("span", NOTES[item.note].icon);
    icon.setAttribute("aria-hidden", "true");
    row.append(drawing(item.shell), icon, el("span", SHELLS[item.shell].name + ": " + NOTES[item.note].words));
    return row;
  }

  // -- the shelf of bottles opened on this device -------------------------------------------------------------
  function shelf() {
    try {
      const list = JSON.parse(localStorage.getItem(SHELF_KEY) || "[]");
      return Array.isArray(list) ? list.filter((i) => i && has(SHELLS, i.shell) && has(NOTES, i.note) && typeof i.code === "string").slice(-SHELF_MAX) : [];
    } catch (err) {
      return [];
    }
  }

  function saveShelf(list) {
    try { localStorage.setItem(SHELF_KEY, JSON.stringify(list.slice(-SHELF_MAX))); } catch (err) { /* storage off */ }
  }

  function headers() {
    return typeof hubAuthHeaders === "function" ? hubAuthHeaders() : {};
  }

  async function call(method, path, payload) {
    const options = { method: method, cache: "no-store", headers: headers() };
    if (payload) {
      options.headers["Content-Type"] = "application/json";
      options.body = JSON.stringify(payload);
    }
    let res;
    try {
      res = await fetch(API + path, options);
    } catch (err) {
      throw new Error("Bottles can't be reached right now.");
    }
    let data = null;
    try { data = await res.json(); } catch (err) { data = null; }
    if (!res.ok) {
      if (res.status === 401) throw new Error("Your sign-in has ended. Sign in again from the hub.");
      throw new Error(data && typeof data.detail === "string" && data.detail !== "Not Found" ? data.detail : "That did not work. Try again in a moment.");
    }
    return data;
  }

  const link = (code) => new URL("index.html", window.location.href).href.split(/[?#]/)[0] + "#bottle=" + code;

  const message = el("p", "", "comparison-message");
  message.id = "bottle-message";
  message.setAttribute("role", "status");
  const found = el("div");
  found.id = "bottle-found";
  const send = el("div");
  send.id = "bottle-send";
  const open = el("div", null, "bottle-row");
  const shelfBox = el("div");
  shelfBox.id = "bottle-shelf";

  function copy(code) {
    navigator.clipboard.writeText(link(code)).then(
      () => { message.textContent = "Bottle link copied. Give it to a friend."; },
      () => { message.textContent = "Couldn't copy. Give your friend the code " + code + " instead."; });
  }

  // -- opening a bottle -------------------------------------------------------------------------------------
  function clearHash() {
    if (/^#bottle=/.test(window.location.hash)) window.history.replaceState(null, "", window.location.pathname + window.location.search);
  }

  function showArrival(item) {
    const dialog = el("dialog", null, "bottle-dialog");
    dialog.setAttribute("aria-labelledby", "bottle-dialog-title");
    const title = el("h2", "A bottle washed ashore");
    title.id = "bottle-dialog-title";
    const close = () => { dialog.close(); dialog.remove(); };
    const keep = button("Keep it on my shelf", () => {
      saveShelf(shelf().filter((i) => i.code !== item.code).concat([item]));
      drawShelf();
      message.textContent = "Kept: " + SHELLS[item.shell].name + ".";
      close();
    });
    keep.id = "bottle-keep";
    dialog.append(title, contents(item), el("p", "No name travels with a bottle."), keep, button("Let it drift", close, true));
    dialog.addEventListener("cancel", () => dialog.remove());
    document.body.appendChild(dialog);
    dialog.showModal();
  }

  async function openBottle(text) {
    const typed = String(text || "").trim();
    const code = typed.replace(/[ -]/g, "").toUpperCase();
    if (!CODE_RE.test(typed) || code.length !== 12) {
      message.textContent = "Type the bottle code your friend gave you.";
      return;
    }
    message.textContent = "Fishing it out...";
    try {
      const got = await call("GET", "/bottles/" + encodeURIComponent(code));
      if (!has(SHELLS, got.shell) || !has(NOTES, got.note)) throw new Error("That bottle holds something this version does not know.");
      message.textContent = "";
      clearHash();
      showArrival({ code: code, shell: got.shell, note: got.note });
    } catch (err) {
      message.textContent = err.message;
      panel.open = true;
    }
  }

  // -- drawing the panel ------------------------------------------------------------------------------------
  function choices(legend, name, table, chosen, onPick, decorate) {
    const set = el("fieldset", null, "bottle-choices");
    set.append(el("legend", legend));
    Object.keys(table).forEach((key) => {
      const label = el("label");
      const radio = el("input");
      radio.type = "radio";
      radio.name = name;
      radio.value = key;
      radio.checked = key === chosen;
      radio.addEventListener("change", () => onPick(key));
      label.append(radio);
      decorate(label, key);
      set.append(label);
    });
    return set;
  }

  function drawSend() {
    send.replaceChildren(el("h3", "Send a bottle"));
    if (!headers().Authorization) {
      send.append(el("p", "Sign in on the hub to send a bottle. Opening one needs no account.", "comparison-message"));
      return;
    }
    send.append(choices("Shell", "bottle-shell", SHELLS, shell, (k) => { shell = k; }, (label, key) => {
      label.append(drawing(key), el("span", SHELLS[key].name));
    }));
    send.append(choices("Note", "bottle-note", NOTES, note, (k) => { note = k; }, (label, key) => {
      const icon = el("span", NOTES[key].icon);
      icon.setAttribute("aria-hidden", "true");
      label.append(icon, el("span", NOTES[key].words));
    }));
    const cork = button("Cork and send", async () => {
      cork.disabled = true;
      try {
        const made = await call("POST", "/users/me/bottles", { shell: shell, note: note });
        sent = made.bottles;
        kept = made.max;
        drawSend();
        message.textContent = "Corked. Copy its link below and give it to a friend.";
      } catch (err) {
        message.textContent = err.message;
        cork.disabled = false;
      }
    });
    cork.id = "bottle-cork";
    send.append(cork);
    if (!sent.length) return;
    send.append(el("p", "Bottles you have afloat (the newest " + kept + " are kept):", "comparison-message"));
    const list = el("ul", null, "bottle-list");
    sent.forEach((item) => {
      if (!has(SHELLS, item.shell) || !has(NOTES, item.note)) return;
      const row = el("li");
      row.append(contents(item), el("span", item.code, "bottle-code"), button("Copy link", () => copy(item.code), true),
        button("Take back", async () => {
          try {
            await call("DELETE", "/users/me/bottles/" + encodeURIComponent(item.code));
            sent = sent.filter((b) => b.code !== item.code);
            drawSend();
            message.textContent = "Taken back: that link no longer opens.";
          } catch (err) {
            message.textContent = err.message;
          }
        }, true));
      list.append(row);
    });
    send.append(list);
  }

  function drawShelf() {
    const list = shelf();
    found.textContent = "";
    shelfBox.replaceChildren(el("h3", "Your shelf of bottles"));
    const kinds = new Set(list.map((i) => i.shell)).size;
    shelfBox.append(el("p", "Bottles kept: " + list.length + " · Shell kinds: " + kinds + " of " + Object.keys(SHELLS).length, "comparison-message bottle-count"));
    const ul = el("ul", null, "bottle-list");
    list.slice().reverse().forEach((item) => {
      const row = el("li");
      row.append(contents(item), button("Put back in the sea", () => {
        saveShelf(shelf().filter((i) => i.code !== item.code));
        drawShelf();
      }, true));
      ul.append(row);
    });
    shelfBox.append(ul);
  }

  const codeLabel = el("label", "Have a bottle code? ");
  const codeInput = el("input");
  codeInput.type = "text";
  codeInput.id = "bottle-code-input";
  codeInput.maxLength = 20;
  codeInput.autocomplete = "off";
  codeInput.spellcheck = false;
  codeLabel.append(codeInput);
  const openButton = button("Open it", () => openBottle(codeInput.value), true);
  openButton.id = "bottle-open";
  codeInput.addEventListener("keydown", (event) => {
    if (event.key === "Enter") { event.preventDefault(); openBottle(codeInput.value); }
  });
  open.append(codeLabel, openButton);
  body.append(message, found, open, shelfBox, send);
  drawShelf();
  drawSend();

  let loading = false;
  async function refresh() {
    drawShelf();
    drawSend();
    if (!headers().Authorization || loading) return;
    loading = true;
    try {
      const mine = await call("GET", "/users/me/bottles");
      sent = mine.bottles;
      kept = mine.max;
      drawSend();
    } catch (err) {
      message.textContent = err.message;
    }
    loading = false;
  }
  panel.addEventListener("toggle", () => { if (panel.open) refresh(); });

  // A bottle link (…/tide/index.html#bottle=CODE) opens the bottle. Keeping it still takes a press.
  function openLink() {
    const match = /^#bottle=([A-Za-z0-9-]{12,20})$/.exec(window.location.hash);
    if (match) openBottle(match[1]);
  }
  window.addEventListener("hashchange", openLink);
  openLink();
})();
