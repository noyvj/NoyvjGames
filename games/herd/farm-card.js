// F-4 (planning/TODO.md): the shareable farm card. The report card (a shared print-summary panel) gets a
// "Save farm card (PNG)" button; this draws the card on a canvas from farm_card_json() in game.py and hands the
// player a picture file. Everything stays in the browser: nothing is uploaded.
(function () {
  "use strict";
  const WIDTH = 1000;
  const HEIGHT = 700;
  const INK = "#f4f1e4";
  const MUTED = "#c9c4ae";
  const BACK = "#1f2a1c";
  const PANEL = "#2b3a26";
  const GOOD = "#9fe0ab";
  const WARN = "#ffd866";

  function data() {
    const getter = window.pyodide && window.pyodide.globals.get("farm_card_json");
    if (!getter) return null;
    try { return JSON.parse(getter()); } catch (e) { return null; }
  }

  function text(ctx, value, x, y, size, color, weight) {
    ctx.fillStyle = color || INK;
    ctx.font = `${weight || "400"} ${size}px system-ui, sans-serif`;
    ctx.fillText(value, x, y);
  }

  function panel(ctx, x, y, w, h) {
    ctx.fillStyle = PANEL;
    ctx.fillRect(x, y, w, h);
  }

  /** The coupling gauge: a half circle, filled by how far below the starting ratio the farm is. */
  function gauge(ctx, d) {
    const cx = 200;
    const cy = 300;
    ctx.lineWidth = 26;
    ctx.strokeStyle = "#55624c";
    ctx.beginPath();
    ctx.arc(cx, cy, 120, Math.PI, 2 * Math.PI);
    ctx.stroke();
    const share = Math.max(0, Math.min(1, d.coupling / d.base_coupling));
    ctx.strokeStyle = share <= 0.5 ? GOOD : WARN;
    ctx.beginPath();
    ctx.arc(cx, cy, 120, Math.PI, Math.PI + Math.PI * share);
    ctx.stroke();
    ctx.textAlign = "center";
    text(ctx, d.coupling.toFixed(2), cx, cy - 20, 44, INK, "700");
    text(ctx, "methane per herd unit", cx, cy + 12, 18, MUTED);
    text(ctx, `started at ${d.base_coupling.toFixed(2)}`, cx, cy + 36, 18, MUTED);
    ctx.textAlign = "left";
  }

  /** The methane total, round by round. */
  function sparkline(ctx, values, x, y, w, h) {
    text(ctx, "Total methane, round by round", x, y - 10, 20, MUTED);
    ctx.strokeStyle = WARN;
    ctx.lineWidth = 4;
    ctx.beginPath();
    const top = Math.max(1, ...values);
    values.forEach((value, i) => {
      const px = x + (values.length > 1 ? (i / (values.length - 1)) * w : 0);
      const py = y + h - (value / top) * h;
      if (i) ctx.lineTo(px, py); else ctx.moveTo(px, py);
    });
    if (values.length === 1) ctx.lineTo(x + w, y + h);
    ctx.stroke();
    text(ctx, `${Math.round(values[values.length - 1])} now`, x + w - 90, y + h + 24, 18, MUTED);
  }

  function draw(d) {
    const canvas = document.createElement("canvas");
    canvas.width = WIDTH;
    canvas.height = HEIGHT;
    const ctx = canvas.getContext("2d");
    ctx.fillStyle = BACK;
    ctx.fillRect(0, 0, WIDTH, HEIGHT);
    text(ctx, "Herd: my farm", 40, 62, 38, INK, "700");
    text(ctx, `${d.title} - round ${d.round}${d.note ? " - " + d.note : ""}`, 40, 98, 22, MUTED);

    panel(ctx, 30, 120, 340, 250);
    gauge(ctx, d);
    panel(ctx, 390, 120, 580, 250);
    sparkline(ctx, d.history, 420, 180, 520, 140);

    panel(ctx, 30, 390, 460, 200);
    text(ctx, "Score", 50, 425, 20, MUTED);
    text(ctx, String(Math.round(d.score)), 50, 478, 52, INK, "700");
    if (d.baseline === null) {
      text(ctx, "Blind run: the baseline is hidden", 50, 515, 20, MUTED);
    } else {
      const gap = Math.round(d.score - d.baseline);
      text(ctx, `Pure-growth baseline: ${Math.round(d.baseline)}`, 50, 515, 20, MUTED);
      text(ctx, gap >= 0 ? `\u2713 ${gap} ahead of the baseline` : `${-gap} behind the baseline`, 50, 548, 22, gap >= 0 ? GOOD : WARN, "700");
    }
    text(ctx, `Herd ${d.herd}, funds ${Math.round(d.funds)}, methane ${Math.round(d.methane)}`, 50, 576, 18, MUTED);

    panel(ctx, 510, 390, 460, 200);
    text(ctx, "Levers", 530, 425, 20, MUTED);
    d.levers.forEach((row, i) => {
      const column = i < 4 ? 530 : 760;
      text(ctx, `${row[0]}: ${row[1]}`, column, 460 + (i % 4) * 32, 20, INK);
    });

    text(ctx, `Achievements: ${d.achievements[0]} of ${d.achievements[1]}`, 40, 632, 24, INK, "700");
    text(ctx, "NoyvjGames - Herd", 40, 672, 18, MUTED);
    return canvas;
  }

  function say(message) {
    const status = document.getElementById("farm-card-status");
    if (status) status.textContent = message;
  }

  function save() {
    const d = data();
    if (!d) { say("The farm card is not ready yet."); return; }
    const canvas = draw(d);
    canvas.toBlob((blob) => {
      if (!blob) { say("This browser could not make the picture."); return; }
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = `herd-farm-card-round-${d.round}.png`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(link.href), 4000);
      say("Farm card saved as a picture.");
    }, "image/png");
  }

  document.addEventListener("click", (event) => {
    if (event.target && event.target.closest && event.target.closest("[data-farm-card]")) save();
  });
  window.herdFarmCard = { draw, save };
})();
