/*
 * doodle.html, the doodle booth (R4-PW-28): a small pad for your own stickers and profile icon. Drawings are kept in
 * this browser only (pw "stickers" and "icon", shared/pw-core.js). Signed in as the owner it also has the art desk,
 * which sends a chosen drawing to the owner-only note "art-desk" for a later Claude session to read.
 */
(function () {
  "use strict";
  const API_BASE = "https://noyvjgames.fastapicloud.dev";
  const OWNER = "noyvj";
  const MAX_STICKERS = 12;
  const COLOURS = [["Ink", "#14162a"], ["Red", "#c0392b"], ["Orange", "#e67e22"], ["Yellow", "#e5b80b"], ["Green", "#1e8449"],
    ["Blue", "#2457c5"], ["Purple", "#7d3c98"], ["Grey", "#7f8c8d"]];
  const SIZES = [["Thin", 3], ["Medium", 7], ["Thick", 14]];
  const pw = window.NoyvjPW;
  const $ = (id) => document.getElementById(id);
  const el = pw.el;

  const pad = $("pad");
  const ctx = pad.getContext("2d");
  let colour = COLOURS[0][1];
  let size = SIZES[1][1];
  let erasing = false;
  let drawing = null;                       // the last point while the pen is down
  const cursor = { x: 120, y: 120, down: false };
  const history = [];

  const say = (text) => { $("pad-status").textContent = text; };
  const remember = () => { history.push(ctx.getImageData(0, 0, 240, 240)); if (history.length > 30) history.shift(); };

  function clear() { ctx.fillStyle = "#ffffff"; ctx.fillRect(0, 0, 240, 240); }
  function stroke(from, to) {
    ctx.strokeStyle = erasing ? "#ffffff" : colour;
    ctx.lineWidth = erasing ? size * 2 : size;
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    ctx.beginPath();
    ctx.moveTo(from.x, from.y);
    ctx.lineTo(to.x, to.y);
    ctx.stroke();
  }
  function point(event) {
    const box = pad.getBoundingClientRect();
    return { x: ((event.clientX - box.left) / box.width) * 240, y: ((event.clientY - box.top) / box.height) * 240 };
  }
  pad.addEventListener("pointerdown", (event) => {
    event.preventDefault();
    pad.setPointerCapture(event.pointerId);
    remember();
    drawing = point(event);
    stroke(drawing, drawing);
  });
  pad.addEventListener("pointermove", (event) => { if (!drawing) return; const next = point(event); stroke(drawing, next); drawing = next; });
  ["pointerup", "pointercancel"].forEach((name) => pad.addEventListener(name, () => { drawing = null; }));

  const MOVES = { ArrowUp: [0, -8], ArrowDown: [0, 8], ArrowLeft: [-8, 0], ArrowRight: [8, 0] };
  pad.addEventListener("keydown", (event) => {
    if (MOVES[event.key]) {
      event.preventDefault();
      const from = { x: cursor.x, y: cursor.y };
      cursor.x = Math.max(0, Math.min(240, cursor.x + MOVES[event.key][0]));
      cursor.y = Math.max(0, Math.min(240, cursor.y + MOVES[event.key][1]));
      if (cursor.down) stroke(from, cursor);
      say(`Pen ${cursor.down ? "down" : "up"} at ${Math.round(cursor.x)}, ${Math.round(cursor.y)}.`);
    } else if (event.key === " ") {
      event.preventDefault();
      cursor.down = !cursor.down;
      if (cursor.down) { remember(); stroke(cursor, cursor); }
      say(cursor.down ? "Pen down." : "Pen up.");
    } else if (event.key.toLowerCase() === "u") undo();
  });

  function undo() {
    const last = history.pop();
    if (last) ctx.putImageData(last, 0, 0);
    say(last ? "Undone." : "Nothing to undo.");
  }

  function pressGroup(host, items, isOn, pick, extra) {
    items.forEach(([label, value]) => {
      const button = el("button", { type: "button", "aria-pressed": String(isOn(value)), "data-value": String(value) }, label);
      if (extra) extra(button, value);
      button.addEventListener("click", () => {
        pick(value);
        host.querySelectorAll("button[data-value]").forEach((b) => b.setAttribute("aria-pressed", String(b === button)));
      });
      host.appendChild(button);
    });
  }
  pressGroup($("colours"), COLOURS, (v) => v === colour, (v) => { colour = v; erasing = false; }, (button, value) => {
    button.classList.add("swatch");
    button.setAttribute("aria-label", button.textContent);
    button.textContent = "";
    button.style.background = value;
  });
  pressGroup($("tools"), SIZES, (v) => v === size, (v) => { size = v; });
  const eraser = el("button", { type: "button", id: "eraser", "aria-pressed": "false" }, "Eraser");
  eraser.addEventListener("click", () => { erasing = !erasing; eraser.setAttribute("aria-pressed", String(erasing)); });
  const undoButton = el("button", { type: "button", id: "undo" }, "Undo");
  undoButton.addEventListener("click", undo);
  const wipe = el("button", { type: "button", id: "wipe" }, "Clear pad");
  wipe.addEventListener("click", () => { remember(); clear(); say("Cleared. Undo brings it back."); });
  $("tools").append(eraser, undoButton, wipe);

  // A small copy, so twelve of them stay well inside the browser's storage.
  function small(side) {
    const copy = document.createElement("canvas");
    copy.width = copy.height = side;
    copy.getContext("2d").drawImage(pad, 0, 0, side, side);
    return copy.toDataURL("image/png");
  }
  const stickers = () => {
    const list = pw.get("stickers", []);
    return Array.isArray(list) ? list.filter((s) => s && typeof s.png === "string" && s.png.indexOf("data:image/png") === 0) : [];
  };

  function paint() {
    const list = stickers();
    const icon = pw.get("icon", null);
    const host = $("stickers");
    host.textContent = "";
    $("stickers-none").hidden = list.length > 0;
    list.forEach((sticker, i) => {
      const item = el("li");
      const isIcon = icon === sticker.png;
      if (isIcon) item.setAttribute("data-icon", "");
      item.appendChild(el("img", { src: sticker.png, alt: `Sticker ${i + 1}${isIcon ? ", your icon" : ""}` }));
      const use = el("button", { type: "button", "data-use": String(i), "aria-pressed": String(isIcon) }, isIcon ? "My icon \u2713" : "Make my icon");
      use.addEventListener("click", () => { pw.set("icon", isIcon ? null : sticker.png); paint(); });
      const drop = el("button", { type: "button", "data-drop": String(i), "aria-label": `Remove sticker ${i + 1}` }, "Remove");
      drop.addEventListener("click", () => {
        pw.set("stickers", list.filter((_, at) => at !== i));
        if (isIcon) pw.set("icon", null);
        paint();
      });
      item.append(use, drop);
      host.appendChild(item);
    });
  }

  $("save").addEventListener("click", () => {
    const list = stickers();
    if (list.length >= MAX_STICKERS) { say(`You have ${MAX_STICKERS} stickers. Remove one to keep another.`); return; }
    list.push({ png: small(96) });
    pw.set("stickers", list);
    say("Kept.");
    paint();
  });
  $("download").addEventListener("click", () => {
    const link = el("a", { href: small(240), download: "my-doodle.png" });
    document.body.appendChild(link);
    link.click();
    link.remove();
  });

  // ---- the art desk -------------------------------------------------------------------------------------------
  async function api(method, path, body) {
    const token = typeof hubGetBearerToken === "function" ? hubGetBearerToken() : null;
    if (!token) return null;
    try {
      const res = await fetch(API_BASE + path, { method, cache: "no-store",
        headers: { Authorization: "Bearer " + token, "Content-Type": "application/json" }, body: body ? JSON.stringify(body) : undefined });
      return res.ok ? await res.json() : null;
    } catch (e) { return null; }
  }

  async function desk() {
    const me = await api("GET", "/users/me");
    if (!me || String(me.username).toLowerCase() !== OWNER) return;
    $("desk").hidden = false;
    let wanted = [];
    try { wanted = (await (await fetch("art-requests.json")).json()).requests || []; } catch (e) { wanted = []; }
    const list = $("desk-requests");
    if (!wanted.length) list.appendChild(el("li", {}, "No requests waiting. Send anything you like."));
    wanted.forEach((r) => {
      const item = el("li", {}, `${r.game}: ${r.words} `);
      const take = el("button", { type: "button" }, "Draw this one");
      take.addEventListener("click", () => { $("desk-game").value = r.game; $("desk-words").value = r.words; pad.focus(); });
      item.appendChild(take);
      list.appendChild(item);
    });
    $("desk-send").addEventListener("click", async () => {
      const status = $("desk-status");
      status.textContent = "Sending\u2026";
      const note = await api("GET", "/owner/notes/art-desk");
      const items = note && note.value && Array.isArray(note.value.items) ? note.value.items : [];
      items.push({ at: new Date().toISOString().slice(0, 10), game: $("desk-game").value.slice(0, 60),
        words: $("desk-words").value.slice(0, 140), png: small(160) });
      const saved = await api("PUT", "/owner/notes/art-desk", { value: { items: items.slice(-10) } });
      status.textContent = saved ? "Sent to the art desk." : "That did not work. Your drawing is still on the pad.";
    });
  }

  clear();
  paint();
  desk();
})();
