/*
 * R4-PW-14: co-op rooms. Every game's Tools has "Two-player room": open one (you get an invite link) or join with a
 * code, then take turns sending one of a fixed list of short messages (app/rooms.py). No free text, no names, no
 * timer. Nothing is asked of the server until you open this, and you check for a reply yourself.
 */
(function () {
  "use strict";
  if (window.NoyvjRooms) return;
  const extras = window.NoyvjExtras;
  const pw = window.NoyvjPW;
  if (!extras || !pw) return;

  const API = "https://noyvjgames.fastapicloud.dev/users/me/rooms";
  const WORDS = { yes: "Yes", no: "No", maybe: "Maybe", ready: "Ready", wait: "Wait", left: "Left", right: "Right", up: "Up",
    down: "Down", look: "Look here", found: "I found it", try_again: "Try again", your_idea: "Your idea?", nice: "Nice",
    done: "Done", one: "1", two: "2", three: "3", four: "4", five: "5", six: "6", seven: "7", eight: "8", nine: "9" };
  const CODE_RE = /^[A-Za-z0-9-]{8,24}$/;
  const el = pw.el;
  const token = () => { try { return localStorage.getItem("hub_bearer_token"); } catch (e) { return null; } };
  const invited = () => {
    const code = new URLSearchParams(location.search).get("pwroom");
    return code && CODE_RE.test(code) ? code : "";
  };
  const linkFor = (code) => `${location.origin}${location.pathname}?pwroom=${encodeURIComponent(code)}`;

  async function call(method, path, body) {
    try {
      const res = await fetch(API + path, { method, cache: "no-store",
        headers: { Authorization: "Bearer " + token(), "Content-Type": "application/json" },
        body: body ? JSON.stringify(body) : undefined });
      const data = await res.json().catch(() => null);
      return { ok: res.ok, data, detail: data && typeof data.detail === "string" ? data.detail : "" };
    } catch (e) { return { ok: false, data: null, detail: "" }; }
  }

  function open() {
    const dialog = extras.dialog("Two-player room");
    const body = dialog.body;
    const status = el("p", { role: "status", id: "noyvj-room-status" });
    const say = (text) => { status.textContent = text; };
    if (!token()) {
      body.appendChild(el("p", {}, "Sign in on the hub to use a room. It keeps only the turns and the set messages."));
      return;
    }
    const list = el("div", { id: "noyvj-rooms" });
    const failed = (res) => say(res.detail || "The server did not answer. Try again in a moment.");

    async function refresh(focus) {
      const res = await call("GET", "");
      if (!res.ok || !res.data) return failed(res);
      list.textContent = "";
      const mine = res.data.rooms.filter((r) => r.game === extras.slug);
      mine.forEach((room, i) => list.appendChild(card(room, i + 1)));
      if (!mine.length) list.appendChild(el("p", {}, "No room for this game yet."));
      if (focus) { const target = list.querySelector("button"); if (target) target.focus(); }
    }

    function card(room, number) {
      const box = el("fieldset", { class: "noyvj-room", "data-room": room.id });
      box.appendChild(el("legend", {}, "Room " + number));
      if (!room.partner_joined) {
        const link = linkFor(room.code);
        box.appendChild(el("p", {}, `Waiting for your partner. Code: ${room.code}`));
        const field = el("input", { type: "text", readonly: "", value: link, "aria-label": "Invite link", class: "noyvj-wide" });
        field.addEventListener("focus", () => field.select());
        box.appendChild(field);
      } else {
        box.appendChild(el("p", { class: "noyvj-room-turn" }, room.your_turn ? "Your turn: pick one message." : "Your partner's turn."));
      }
      if (room.log.length) {
        const log = el("ol", { class: "noyvj-room-log" });
        room.log.slice(-6).forEach((e) => log.appendChild(el("li", {}, `${e.who === "you" ? "You" : "Partner"}: ${WORDS[e.message] || e.message}`)));
        box.appendChild(log);
      }
      if (room.your_turn) {
        const words = el("div", { class: "noyvj-room-words" });
        Object.entries(WORDS).forEach(([id, text]) => {
          const button = el("button", { type: "button", "data-say": id }, text);
          button.addEventListener("click", async () => {
            const res = await call("POST", `/${encodeURIComponent(room.id)}/say`, { message: id });
            say(res.ok ? "Sent." : res.detail || "That did not work.");
            refresh(true);
          });
          words.appendChild(button);
        });
        box.appendChild(words);
      }
      const leave = el("button", { type: "button", class: "noyvj-room-leave" }, "Leave this room");
      leave.addEventListener("click", async () => {
        const res = await call("DELETE", `/${encodeURIComponent(room.id)}`);
        say(res.ok ? "You left the room." : res.detail || "That did not work.");
        refresh(true);
      });
      box.appendChild(leave);
      return box;
    }

    const make = el("button", { type: "button", id: "noyvj-room-open", class: "noyvj-wide" }, "Open a new room");
    make.addEventListener("click", async () => {
      const res = await call("POST", "", { game: extras.slug, opt_in: true });
      if (!res.ok) return failed(res);
      say("Room open. Send your partner the link.");
      refresh();
    });
    const row = el("label", { class: "noyvj-row" });
    const code = el("input", { type: "text", id: "noyvj-room-code", maxlength: "24", autocomplete: "off", value: invited() });
    row.append(el("span", {}, "Invite code"), code);
    const joinButton = el("button", { type: "button", id: "noyvj-room-join", class: "noyvj-wide" }, "Join with this code");
    joinButton.addEventListener("click", async () => {
      if (!CODE_RE.test(code.value.trim())) { say("That code does not look right."); return; }
      const res = await call("POST", "/join", { code: code.value.trim(), opt_in: true });
      if (!res.ok) return failed(res);
      say(res.data.game === extras.slug ? "You are in." : "You are in. That room is for another game.");
      code.value = "";
      refresh();
    });
    const again = el("button", { type: "button", id: "noyvj-room-check", class: "noyvj-wide" }, "Check for a reply");
    again.addEventListener("click", () => { say(""); refresh(); });
    body.append(el("p", {}, "Play side by side: take turns sending one short message. Both players see the same game on their own screens."),
      list, again, make, row, joinButton, status);
    dialog.root.addEventListener("keydown", (event) => event.stopPropagation());
    refresh();
  }

  window.NoyvjRooms = { open, WORDS, linkFor, invited };

  extras.tool({ id: "room", label: "Two-player room", order: 66, run: open });
  extras.ready(() => {
    if (!invited()) return;
    pw.notice("room-invite", { heading: "You are invited", text: "Someone sent you a two-player room for this game.",
      actions: [{ label: "Open it", run: open }] });
  });
})();
