// Z-16: "Shared forest (co-op)", a pilot. Two players share one small forest kept on the server (app/coop.py, rules in
// app/COOP-MERGE-RULES.md): each queues one turn per UTC day and the server merges them. It is separate from this
// game's own forest and save. Nothing is asked of the server until the panel is opened. No free text and no names;
// every string is written with textContent.
(function () {
  const API = "https://noyvjgames.fastapicloud.dev";
  const after = document.getElementById("community-plot-details");
  if (!after) return;

  const ACTIONS = [
    ["tend", "Tend a forest plot (older trees, sooner)"],
    ["replant", "Replant a bare plot (free, 4 days)"],
    ["clear", "Clear a forest plot (adds its value to the income)"],
  ];
  const PAST = { tend: "tended", replant: "replanted", clear: "cleared" };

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

  const panel = el("details", null, "summary-details coop-panel");
  panel.id = "coop-details";
  panel.append(el("summary", "Shared forest (co-op, two players)"));
  panel.append(el("p", "A small forest you share with one person you give the code to. Each of you sends one turn a day; " +
    "when both have, or when the day ends (00:00 UTC), the server merges them. If you both pick the same plot, tending beats clearing. " +
    "It never touches your own forest.", "vault-note"));
  const message = el("p", "", "vault-note");
  message.id = "coop-message";
  message.setAttribute("role", "status");
  const body = el("div");
  body.id = "coop-body";
  panel.append(message, body);
  after.after(panel);

  let worlds = [];
  let maxWorlds = 3;
  let current = null; // id of the world on screen
  let action = "tend";
  let plot = null;
  let busy = false;

  function headers() {
    return typeof hubAuthHeaders === "function" ? hubAuthHeaders() : {};
  }

  function signedIn() {
    return !!headers().Authorization;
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
      let detail = data && typeof data.detail === "string" ? data.detail : "That did not work. Try again in a moment.";
      if (res.status === 401) detail = "Your sign-in has ended. Sign in again to use the shared forest.";
      throw new Error(detail);
    }
    return data;
  }

  // Run one action, then read the worlds again so the screen shows what the server holds.
  async function run(work) {
    if (busy) return;
    busy = true;
    message.textContent = "Loading...";
    let said = "";
    try {
      if (work) said = await work();
    } catch (err) {
      said = err instanceof TypeError ? "The shared forest isn't available right now." : err.message;
    }
    try {
      const list = await call("GET", "/users/me/coop");
      worlds = list.worlds;
      maxWorlds = list.max_worlds;
      if (!worlds.some((w) => w.id === current)) current = worlds.length ? worlds[0].id : null;
      draw();
    } catch (err) {
      said = said || (err instanceof TypeError ? "The shared forest isn't available right now." : err.message);
    }
    message.textContent = said;
    busy = false;
  }

  function plotWords(cell) {
    if (cell.state === "forest") return "forest " + cell.age + "d";
    if (cell.state === "replanting") return "sapling " + cell.days + "d";
    return "bare";
  }

  function turnStatus(world) {
    if (world.merged_today) return "Today's turns are merged. Your next turn is after 00:00 UTC.";
    const mine = world.your_turn
      ? "Waiting: " + world.your_turn.action + " " + world.your_turn.plot_name + " (you can change it until it is merged)."
      : "You have not sent today's turn.";
    if (!world.partner_joined) return mine + " Nobody has joined yet.";
    return mine + (world.partner_played ? " Your partner has sent theirs." : " Your partner has not sent theirs yet.");
  }

  function drawWorld(world) {
    const box = el("div");
    if (world.code) {
      const row = el("p", null, "coop-code");
      row.append("Invite code: ", el("strong", world.code), " ");
      row.append(button("Copy code", () => {
        navigator.clipboard.writeText(world.code).then(
          () => { message.textContent = "Code copied."; },
          () => { message.textContent = "Couldn't copy. Select the code by hand."; });
      }, true));
      box.append(row);
    }
    box.append(el("p", "Shared income " + world.income + " · standing forest value " + world.standing, "vault-summary"));
    box.append(el("p", turnStatus(world), "coop-turn-status"));

    const choose = el("fieldset", null, "coop-actions");
    choose.append(el("legend", "Today's action"));
    for (const [value, words] of ACTIONS) {
      const label = el("label");
      const radio = el("input");
      radio.type = "radio";
      radio.name = "coop-action";
      radio.value = value;
      radio.checked = value === action;
      radio.addEventListener("change", () => { action = value; });
      label.append(radio, " " + words);
      choose.append(label);
    }
    box.append(choose);

    const grid = el("div", null, "coop-grid");
    world.plots.forEach((cell, index) => {
      const tile = button("", () => {
        plot = index;
        grid.querySelectorAll("button").forEach((b, i) => b.setAttribute("aria-pressed", i === plot ? "true" : "false"));
        send.textContent = "Send turn for " + cell.name;
        send.disabled = world.merged_today;
      }, true);
      tile.className = "coop-plot coop-plot--" + cell.state;
      tile.setAttribute("aria-pressed", index === plot ? "true" : "false");
      tile.append(el("strong", cell.name), el("span", plotWords(cell)));
      tile.setAttribute("aria-label", cell.name + ", " + plotWords(cell) + (cell.state === "forest" ? ", worth " + cell.worth : ""));
      grid.append(tile);
    });
    box.append(grid);

    const send = button(plot === null ? "Choose a plot" : "Send turn for " + world.plots[plot].name, () => {
      if (plot === null) return;
      run(async () => {
        const after_turn = await call("POST", "/users/me/coop/" + encodeURIComponent(world.id) + "/turn", { action: action, plot: plot });
        return after_turn.merged_today ? "Both turns are in: the day is merged." : "Turn sent.";
      });
    });
    send.id = "coop-send";
    send.disabled = plot === null || world.merged_today;
    box.append(send);

    if (world.log.length) {
      box.append(el("p", "Recent merged days", "summary-graph-label"));
      const list = el("ul", null, "coop-log");
      world.log.slice().reverse().forEach((entry) => {
        const lines = entry.moves.map((m) => (m.who === "you" ? "you " : "your partner ") +
          (m.set_aside ? "wanted to " + m.action + " " + m.plot_name + " (set aside)" : PAST[m.action] + " " + m.plot_name));
        list.append(el("li", entry.day + ": " + lines.join("; ")));
      });
      box.append(list);
    }

    box.append(button("Leave this forest", () => {
      if (!window.confirm("Leave this shared forest? Your partner keeps it.")) return;
      run(async () => {
        await call("DELETE", "/users/me/coop/" + encodeURIComponent(world.id));
        return "You left the shared forest.";
      });
    }, true));
    return box;
  }

  function drawJoin() {
    const box = el("div", null, "coop-join");
    box.append(el("p", "Starting or joining means the server keeps this shared forest and your waiting turn. " +
      "Your partner is not told your name.", "vault-note"));
    box.append(button("Start a shared forest", () => run(async () => {
      const made = await call("POST", "/users/me/coop", { opt_in: true });
      current = made.id;
      plot = null;
      return "Started. Send the invite code to the person you want to share it with.";
    })));
    const label = el("label", "Have a code? ");
    const input = el("input");
    input.type = "text";
    input.id = "coop-code-input";
    input.maxLength = 40;
    input.autocomplete = "off";
    input.spellcheck = false;
    label.append(input);
    box.append(label, button("Join", () => {
      const code = input.value.trim();
      if (!code) {
        message.textContent = "Type the invite code first.";
        return;
      }
      run(async () => {
        const joined = await call("POST", "/users/me/coop/join", { code: code, opt_in: true });
        current = joined.id;
        plot = null;
        return "Joined.";
      });
    }, true));
    return box;
  }

  function draw() {
    body.replaceChildren();
    if (worlds.length > 1) {
      const label = el("label", "Forest ");
      const select = el("select");
      worlds.forEach((world, i) => {
        const option = el("option", "Forest " + (i + 1) + (world.partner_joined ? "" : " (waiting for a partner)"));
        option.value = world.id;
        option.selected = world.id === current;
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
    const world = worlds.find((w) => w.id === current);
    if (world) body.append(drawWorld(world));
    if (worlds.length < maxWorlds) body.append(drawJoin());
  }

  panel.addEventListener("toggle", () => {
    if (!panel.open) return;
    if (!signedIn()) {
      body.replaceChildren();
      message.textContent = "Sign in (on the hub page or in the save box) to use the shared forest: that is what keeps it to one turn a day each.";
      return;
    }
    run(null);
  });
})();
