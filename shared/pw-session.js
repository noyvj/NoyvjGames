/*
 * What happens during one visit to a game (planning/TODO-NEXT.md section PW). shared/site-extras.js loads it after
 * shared/pw-game.js. Nothing here is timed: everything is counted in what you do, never in minutes.
 *
 *   note      R4-PW-3: a sentence you write for yourself, shown on your next visit
 *
 * A "visit" is one open tab: its counts live in memory, its goal in sessionStorage, and nothing is part of a save.
 */
(function () {
  "use strict";
  const extras = window.NoyvjExtras;
  const pw = window.NoyvjPW;
  const game = window.NoyvjPWGame;
  if (!extras || !pw || !game || window.NoyvjSession) return;

  const slug = extras.slug;

  // ---- R4-PW-3: a note for tomorrow --------------------------------------------------------------------------------

  const NOTE_MAX = 140;
  const loadId = `${Date.now()}-${Math.round(performance.now() * 1000)}`;
  const noteKey = "tomorrow:" + slug;
  const savedNote = () => { const n = pw.get(noteKey, null); return n && typeof n.text === "string" && n.text ? n : null; };
  const tidy = (text) => String(text || "").replace(/\s+/g, " ").trim().slice(0, NOTE_MAX);

  function saveNote(text) {
    const value = tidy(text);
    pw.set(noteKey, value ? { text: value, visit: loadId } : null);
    return value;
  }

  function openNote() {
    const panel = extras.dialog("Note for tomorrow");
    panel.body.appendChild(extras.el("p", {}, "One sentence to yourself. It says hello the next time you open this game, on this device."));
    const input = extras.el("input", { type: "text", id: "noyvj-tomorrow", maxlength: String(NOTE_MAX) });
    input.style.width = "100%";
    input.value = savedNote() ? savedNote().text : "";
    const label = extras.el("label", { for: "noyvj-tomorrow" }, "Your note");
    const status = extras.el("p", { role: "status" });
    const save = extras.el("button", { type: "button", id: "noyvj-tomorrow-save" }, "Keep it");
    const keep = () => { status.textContent = saveNote(input.value) ? "Kept. See you next time." : "No note kept."; };
    save.addEventListener("click", keep);
    input.addEventListener("keydown", (event) => { if (event.key === "Enter") keep(); });
    panel.body.append(label, input, save, status);
    input.focus();
  }

  function showNote() {
    const note = savedNote();
    if (!note || note.visit === loadId) return;
    pw.notice("tomorrow", { heading: "A note from last time", text: note.text,
      actions: [{ label: "Got it", run: () => pw.set(noteKey, null) }, { label: "Keep for next time" }] });
  }

  extras.tool({ id: "note", label: "Note for tomorrow", order: 25, run: openNote });

  window.NoyvjSession = { openNote, saveNote, savedNote };
  extras.ready(showNote);
})();
