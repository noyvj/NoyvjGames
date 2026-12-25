// R4-PC-13: the shared grove. Two friends tend one small grove by invite link (server rules in app/grove.py): each
// plants and tends their own half and may send one kind of help a day across the border. It is separate from this
// game's own forest and save. Opt-in (nothing is asked of the server until the panel is opened), no names, no free
// text; every string is written with textContent. Signed out or offline the game is unchanged.
(function () {
  "use strict";
  const API = "https://noyvjgames.fastapicloud.dev";
  const after = document.getElementById("coop-details") || document.getElementById("community-plot-details");
  if (!after) return;

  const STAGE = ["bare", "sapling", "young", "grown"];
  const ICON = ["·", "🌱", "🌿", "🌳"];
  const MOVES = {
    plant: { words: "Plant a sapling", past: "planted" },
    tend: { words: "Tend it", past: "tended" },
    water: { words: "Send water across", past: "watered", help: true },
    seedling: { words: "Give a seedling", past: "gave a seedling to", help: true },
    nest: { words: "Hang a nest box", past: "hung a nest box in", help: true },
  };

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

  const panel = el("details", null, "summary-details shared-grove");
  panel.id = "shared-grove-details";
  panel.append(el("summary", "Shared grove (two friends)"));
  panel.append(el("p", "One small grove, split down the middle. You plant and tend your half; your friend has the other. " +
    "Three moves a day, and one kind of help across the border. Nothing withers if you are away. It never touches your own forest.", "vault-note"));
  const message = el("p", "", "vault-note");
  message.id = "shared-grove-message";
  message.setAttribute("role", "status");
  const body = el("div");
  body.id = "shared-grove-body";
  panel.append(message, body);
  after.after(panel);

  let groves = [];
  let maxGroves = 3;
  let current = null;
  let plot = null;
  let busy = false;
  let invited = null; // the code from an invite link, until it is used

  function headers() {
    return typeof hubAuthHeaders === "function" ? hubAuthHeaders() : {};
  }

  async function call(method, path, payload) {
    const options = { method: method, cache: "no-store", headers: headers() };
    if (payload) {
      options.headers["Content-Type"] = "application/json";
      options.body = JSON.stringify(payload);
    }
    const res = await fetch(API + path, options);
    let data = null;
    try {
      data = await res.json();
    } catch (err) {
      data = null;
    }
    if (!res.ok) {
      let detail = data && typeof data.detail === "string" && data.detail !== "Not Found" ? data.detail : "That did not work. Try again in a moment.";
      if (res.status === 401) detail = "Your sign-in has ended. Sign in again to use the shared grove.";
      throw new Error(detail);
    }
    return data;
  }

  const offline = (err) => (err instanceof TypeError ? "The shared grove isn't available right now." : err.message);

  // Run one action, then read the groves again so the screen shows what the server holds.
  async function run(work) {
    if (busy) return;
    busy = true;
    message.textContent = "Loading...";
    let said = "";
    try {
      if (work) said = await work();
    } catch (err) {
      said = offline(err);
    }
    try {
      const list = await call("GET", "/users/me/grove");
      groves = list.groves;
      maxGroves = list.max_groves;
      if (!groves.some((g) => g.id === current)) current = groves.length ? groves[0].id : null;
      draw();
    } catch (err) {
      said = said || offline(err);
    }
    message.textContent = said;
    busy = false;
  }

  function inviteLink(code) {
    return new URL("index.html", window.location.href).href.split(/[?#]/)[0] + "#grove=" + code;
  }

  function choicesFor(cell) {
    if (cell.yours) return cell.growth === 0 ? ["plant"] : cell.growth < 3 ? ["tend"] : [];
    if (cell.growth === 0) return ["seedling"];
    if (cell.growth < 3) return ["water"];
    return cell.nest ? [] : ["nest"];
  }

  function cellWords(cell) {
    return STAGE[cell.growth] + (cell.nest ? " with nest box" : "");
  }

  function drawGrove(grove) {
    const box = el("div");
    if (grove.code) {
      const row = el("p", null, "shared-grove-code");
      row.append("Invite code: ", el("strong", grove.code), " ");
      row.append(button("Copy invite link", () => {
        navigator.clipboard.writeText(inviteLink(grove.code)).then(
          () => { message.textContent = "Invite link copied. Send it to one friend."; },
          () => { message.textContent = "Couldn't copy. Send your friend the code instead."; });
      }, true));
      box.append(row);
    }
    box.append(el("p", "Grown trees " + grove.grown + " of 16 · Help you sent " + grove.helps_sent + " · Help you received " +
      grove.helps_received, "vault-summary shared-grove-totals"));
    box.append(el("p", "Today: " + grove.acts_left + " move" + (grove.acts_left === 1 ? "" : "s") + " and " + grove.helps_left +
      " help left." + (grove.partner_joined ? "" : " Nobody has joined yet."), "shared-grove-today"));
    if (grove.grown === 16) box.append(el("p", "The grove is whole: every plot has a grown tree.", "vault-summary"));
    box.append(el("p", (grove.seat === 1 ? "Your half is on the left (A and B)." : "Your half is on the right (C and D)."), "vault-note"));

    const grid = el("div", null, "shared-grove-grid");
    grid.setAttribute("role", "group");
    grid.setAttribute("aria-label", "Shared grove plots");
    grove.plots.forEach((cell, index) => {
      const tile = button("", () => {
        plot = index;
        draw();
        const again = body.querySelector('.shared-grove-cell[data-plot="' + index + '"]');
        if (again) again.focus();
      }, true);
      tile.className = "shared-grove-cell" + (cell.yours ? " shared-grove-cell--yours" : "") + (index % 4 === 2 ? " shared-grove-cell--border" : "");
      tile.dataset.plot = index;
      tile.setAttribute("aria-pressed", index === plot ? "true" : "false");
      const icon = el("span", ICON[cell.growth] + (cell.nest ? "🪺" : ""));
      icon.setAttribute("aria-hidden", "true");
      tile.append(el("strong", cell.name), icon, el("span", STAGE[cell.growth] + (cell.nest ? " + nest" : "")));
      tile.setAttribute("aria-label", cell.name + ", " + (cell.yours ? "your half" : "your friend's half") + ", " + cellWords(cell));
      grid.append(tile);
    });
    box.append(grid);

    const actions = el("div", null, "shared-grove-actions");
    if (plot === null) {
      actions.append(el("p", "Choose a plot.", "vault-note"));
    } else {
      const cell = grove.plots[plot];
      const choices = choicesFor(cell).filter((kind) => !MOVES[kind].help || grove.partner_joined);
      if (!choices.length) {
        actions.append(el("p", cell.name + " needs nothing just now.", "vault-note"));
      }
      choices.forEach((kind) => {
        const move = MOVES[kind];
        const go = button(move.words + " (" + cell.name + ")", () => run(async () => {
          const base = "/users/me/grove/" + encodeURIComponent(grove.id);
          if (move.help) await call("POST", base + "/help", { kind: kind, plot: index_of(cell) });
          else await call("POST", base + "/act", { action: kind, plot: index_of(cell) });
          return "You " + move.past + " " + cell.name + ".";
        }));
        go.dataset.move = kind;
        go.disabled = (move.help ? grove.helps_left : grove.acts_left) < 1;
        actions.append(go);
      });
    }
    box.append(actions);

    if (grove.log.length) {
      box.append(el("p", "Lately", "summary-graph-label"));
      const list = el("ul", null, "shared-grove-log");
      grove.log.slice().reverse().forEach((entry) => {
        const move = MOVES[entry.action];
        list.append(el("li", entry.day + ": " + (entry.who === "you" ? "you " : "your friend ") + (move ? move.past : entry.action) + " " + entry.plot_name));
      });
      box.append(list);
    }

    box.append(button("Leave this grove", () => {
      if (!window.confirm("Leave this shared grove? Your friend keeps it.")) return;
      run(async () => {
        await call("DELETE", "/users/me/grove/" + encodeURIComponent(grove.id));
        plot = null;
        return "You left the shared grove.";
      });
    }, true));
    return box;

    function index_of(cell) {
      return grove.plots.indexOf(cell);
    }
  }

  function drawJoin() {
    const box = el("div", null, "shared-grove-join");
    box.append(el("p", "Starting or joining means the server keeps this grove and the moves made in it. " +
      "Your friend is never told your name, and you can leave at any time.", "vault-note"));
    const start = button("Start a shared grove", () => run(async () => {
      const made = await call("POST", "/users/me/grove", { opt_in: true });
      current = made.id;
      plot = null;
      return "Started. Copy the invite link and send it to one friend.";
    }));
    start.id = "shared-grove-start";
    const label = el("label", "Have an invite code? ");
    const input = el("input");
    input.type = "text";
    input.id = "shared-grove-code-input";
    input.maxLength = 40;
    input.autocomplete = "off";
    input.spellcheck = false;
    if (invited) input.value = invited;
    label.append(input);
    const join = button("Join", () => {
      const code = input.value.trim();
      if (!code) {
        message.textContent = "Type the invite code first.";
        return;
      }
      run(async () => {
        const joined = await call("POST", "/users/me/grove/join", { code: code, opt_in: true });
        current = joined.id;
        plot = null;
        invited = null;
        if (/^#grove=/.test(window.location.hash)) window.history.replaceState(null, "", window.location.pathname + window.location.search);
        return "You joined the grove.";
      });
    }, true);
    join.id = "shared-grove-join";
    box.append(start, label, join);
    return box;
  }

  function draw() {
    body.replaceChildren();
    if (groves.length > 1) {
      const label = el("label", "Grove ");
      const select = el("select");
      groves.forEach((grove, i) => {
        const option = el("option", "Grove " + (i + 1) + (grove.partner_joined ? "" : " (waiting for a friend)"));
        option.value = grove.id;
        option.selected = grove.id === current;
        select.append(option);
      });
      select.addEventListener("change", () => {
        current = select.value;
        plot = null;
        draw();
      });
      label.append(select);
      body.append(label);
    }
    const grove = groves.find((g) => g.id === current);
    if (grove) body.append(drawGrove(grove));
    if (groves.length < maxGroves) body.append(drawJoin());
  }

  panel.addEventListener("toggle", () => {
    if (!panel.open) return;
    if (!headers().Authorization) {
      body.replaceChildren();
      message.textContent = "Sign in (on the hub page or in the save box) to use the shared grove." +
        (invited ? " Then open the invite link again." : "");
      return;
    }
    run(null);
  });

  // An invite link (…/canopy/index.html#grove=CODE) opens the panel with the code filled in. Nothing is joined until
  // the player presses Join.
  function openInvite() {
    const found = /^#grove=([A-Za-z0-9-]{12,20})$/.exec(window.location.hash);
    if (!found) return;
    invited = found[1];
    let tries = 0;
    const wait = window.setInterval(() => {
      tries += 1;
      const ready = window.pyodide && window.pyodide.globals.get("get_state");
      if (!ready && tries < 600) return;
      window.clearInterval(wait);
      const summary = document.getElementById("session-summary-panel");
      const toggle = document.getElementById("session-summary-toggle-button");
      if (summary && summary.hidden && toggle) toggle.click();
      panel.open = false;
      panel.open = true;
      window.setTimeout(() => panel.scrollIntoView({ block: "center" }), 50);
    }, 300);
  }

  window.addEventListener("hashchange", openInvite);
  openInvite();
})();
