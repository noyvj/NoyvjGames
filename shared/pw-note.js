/*
 * R4-PW-12: add a note while you play (owner only). Signed in as the owner, every game's Tools button gains "Add a
 * note": it fills in the game and where you were, and adds the note to the same place as the ideas sheet's "Game
 * notes" (localStorage "ideas-game-notes-v1" and the owner note "game-notes"). Nobody else sees the button, and no
 * request is made for anyone who is not signed in under that name.
 */
(function () {
  "use strict";
  if (window.NoyvjOwnerNote) return;
  const extras = window.NoyvjExtras;
  const pw = window.NoyvjPW;
  if (!extras || !pw) return;

  const OWNER = "noyvj";
  const API = "https://noyvjgames.fastapicloud.dev";
  const LOCAL_KEY = "ideas-game-notes-v1";
  const KINDS = [["thought", "Thought"], ["feedback", "Feedback"], ["bug", "Bug"], ["idea", "Idea"], ["question", "Question for Claude"]];
  const el = pw.el;
  const read = (key) => { try { return localStorage.getItem(key); } catch (e) { return null; } };
  const token = () => read("hub_bearer_token");

  async function isOwner() {
    if (!token() || String(read("hub_account_username") || "").toLowerCase() !== OWNER) return false;
    try {
      const res = await fetch(API + "/users/me", { headers: { Authorization: "Bearer " + token() }, cache: "no-store" });
      return res.ok && String((await res.json()).username || "").toLowerCase() === OWNER;
    } catch (e) { return false; }
  }

  // Where you were: the chosen tab or the open panel's heading, else the first heading showing.
  function area() {
    const shown = (node) => node && node.getClientRects().length > 0 && node.textContent.trim();
    const picks = ['[role="tab"][aria-selected="true"]', '[aria-current]:not(a)', "dialog[open] h2", "main h2", "h2", "h1"];
    for (const selector of picks) {
      const found = Array.from(document.querySelectorAll(selector)).find((n) => shown(n) && !n.closest(".noyvj-dialog, .noyvj-pw-stack"));
      if (found) return found.textContent.trim().replace(/\s+/g, " ").slice(0, 60);
    }
    return "";
  }

  function localNotes() {
    try {
      const value = JSON.parse(read(LOCAL_KEY) || "{}");
      return value && typeof value === "object" && !Array.isArray(value) ? value : {};
    } catch (e) { return {}; }
  }

  // Merge this device's notes into the account's and write them back. Never writes without having read first.
  async function sync(notes) {
    const headers = { Authorization: "Bearer " + token(), "Content-Type": "application/json" };
    try {
      const res = await fetch(API + "/owner/notes/game-notes", { headers, cache: "no-store" });
      if (!res.ok) return false;
      const body = await res.json();
      const merged = Object.assign({}, (body.value && body.value.notes) || {});
      Object.keys(notes).forEach((id) => { if (!merged[id] || (notes[id].u || 0) > (merged[id].u || 0)) merged[id] = notes[id]; });
      const put = await fetch(API + "/owner/notes/game-notes",
        { method: "PUT", headers, body: JSON.stringify({ value: { version: 1, notes: merged } }) });
      return put.ok;
    } catch (e) { return false; }
  }

  function add(kind, where, text) {
    const trimmed = String(text || "").trim();
    if (!trimmed) return null;
    const notes = localNotes();
    const now = Date.now();
    const id = "n" + now.toString(36) + Math.random().toString(36).slice(2, 7);
    const place = String(where || "").trim();
    notes[id] = { g: extras.slug, k: kind, m: (place ? `[${place}] ` : "") + trimmed, c: now, u: now };
    try { localStorage.setItem(LOCAL_KEY, JSON.stringify(notes)); } catch (e) { return null; }
    return { id, notes };
  }

  function openDialog() {
    const where = area();
    const dialog = extras.dialog("Add a note");
    const field = (label, control) => {
      const row = el("label", { class: "noyvj-row" });
      row.append(el("span", {}, label), control);
      dialog.body.appendChild(row);
      return control;
    };
    const kind = field("Kind", el("select", { id: "noyvj-note-kind" }));
    KINDS.forEach(([value, label]) => kind.appendChild(el("option", { value }, label)));
    const place = field("Where", el("input", { type: "text", id: "noyvj-note-where", maxlength: "60", value: where }));
    const text = field("Note", el("textarea", { id: "noyvj-note-text", rows: "4" }));
    const save = el("button", { type: "button", id: "noyvj-note-save", class: "noyvj-wide" }, "Save the note");
    const status = el("p", { role: "status", id: "noyvj-note-status" });
    save.addEventListener("click", async () => {
      const made = add(kind.value, place.value, text.value);
      if (!made) { status.textContent = "Write something first."; return; }
      text.value = "";
      status.textContent = "Kept on this device. Sending\u2026";
      status.textContent = (await sync(made.notes)) ? "Saved to your account." : "Kept on this device. The ideas sheet sends it next time.";
    });
    dialog.body.append(save, status);
    dialog.root.addEventListener("keydown", (event) => event.stopPropagation());   // typing never drives the game
    text.focus();
  }

  window.NoyvjOwnerNote = { area, add, sync, isOwner, open: openDialog };

  isOwner().then((yes) => {
    if (yes) extras.tool({ id: "owner-note", label: "Add a note (owner)", order: 5, run: openDialog });
  });
})();
