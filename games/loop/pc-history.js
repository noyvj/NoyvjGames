// Desktop only: Ctrl+Z and Ctrl+Y (or Ctrl+Shift+Z) step through this cycle's purchases; the History window lists them,
// and clicking one goes back (or forward) to just after it. Nothing is kept once the cycle runs.
(function () {
  "use strict";
  const bus = window.LoopBus;
  if (!bus || !bus.pc || !window.LoopWindows) return;
  const el = bus.el;
  const list = el("ol", { class: "loop-history-list" });
  const note = el("p", { class: "loop-history-note", role: "status" });
  const undo = el("button", { type: "button", class: "secondary", text: "Undo (Ctrl+Z)", onclick: () => bus.call("history_undo") });
  const redo = el("button", { type: "button", class: "secondary", text: "Redo (Ctrl+Y)", onclick: () => bus.call("history_redo") });
  const panel = window.LoopWindows.make("loop-history-panel", "This cycle's changes", "↶ Undo history", draw);
  panel.append(el("div", { class: "loop-history-actions" }, undo, redo), list, note);

  function draw() {
    const data = bus.read("history_state");
    if (!data) return;
    const row = (text, count) => el("li", null, el("button", {
      type: "button", class: "secondary" + (count > data.done ? " loop-history-undone" : ""),
      "aria-current": count === data.done ? "step" : null,
      text: text + (count > data.done ? " (undone)" : "") + (count === data.done ? " ◀ now" : ""),
      onclick: () => bus.call("history_jump", count),
    }));
    const had = list.contains(document.activeElement);
    list.textContent = "";
    list.append(row("Start of this cycle", 0), ...data.labels.map((label, i) => row(label, i + 1)));
    undo.disabled = data.done <= 0;
    redo.disabled = data.done >= data.labels.length;
    note.textContent = data.labels.length ? "Running the cycle keeps what you have and clears this list." : "Nothing bought this cycle yet.";
    if (had) { const now = list.querySelector("[aria-current]"); if (now) now.focus(); }
  }

  document.addEventListener("keydown", (e) => {
    if (!(e.ctrlKey || e.metaKey) || e.altKey || bus.typing(e) || bus.blocked()) return;
    const key = e.key.toLowerCase();
    const run = key === "z" ? (e.shiftKey ? "history_redo" : "history_undo") : key === "y" ? "history_redo" : null;
    if (!run) return;
    e.preventDefault();
    bus.call(run);
  });
  bus.onRender(() => { if (!panel.hidden) draw(); });
})();
