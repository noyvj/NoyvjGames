/*
 * impostor.html, "Impostor in the lab" (R4-PW-22): a talking game for a small group. A lab code and a number of
 * players always make the same tray, the same two rules and the same impostor, so devices need no server. Nothing is
 * stored or sent, and no names are asked for.
 *
 * window.Impostor = { make(code, players), RULES, keeps(rule, sample) }
 */
(function () {
  "use strict";
  const SHAPES = ["circle", "triangle", "square"];
  const COLOURS = { red: "#c0392b", blue: "#2457c5", green: "#1e8449" };
  const MARKS = ["plain", "striped", "dotted"];
  const SIZE = 12;
  const LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
  const CODE_RE = /^[A-Z0-9]{3,8}$/;

  const RULES = [
    ["it is round", (s) => s.shape === "circle"],
    ["it has corners", (s) => s.shape !== "circle"],
    ["it is a triangle", (s) => s.shape === "triangle"],
    ["it is red", (s) => s.colour === "red"],
    ["it is not red", (s) => s.colour !== "red"],
    ["it is blue or green", (s) => s.colour === "blue" || s.colour === "green"],
    ["it is blue", (s) => s.colour === "blue"],
    ["it is striped", (s) => s.mark === "striped"],
    ["it has no marks", (s) => s.mark === "plain"],
    ["it has stripes or dots", (s) => s.mark !== "plain"],
    ["it is round or blue", (s) => s.shape === "circle" || s.colour === "blue"],
    ["it is square or striped", (s) => s.shape === "square" || s.mark === "striped"],
    ["it is green or dotted", (s) => s.colour === "green" || s.mark === "dotted"],
    ["it has corners and is not red", (s) => s.shape !== "circle" && s.colour !== "red"],
    ["it is big", (s) => s.big],
    ["it is small, or round", (s) => !s.big || s.shape === "circle"],
  ];

  // A small seeded generator, so one code makes one lab everywhere.
  function seeded(text) {
    let h = 2166136261;
    for (let i = 0; i < text.length; i++) h = Math.imul(h ^ text.charCodeAt(i), 16777619);
    let a = h >>> 0;
    return () => {
      a = (a + 0x6d2b79f5) >>> 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  const keeps = (rule, sample) => RULES[rule][1](sample);

  // Two rules that each keep some and drop some, share at least two samples and disagree on at least three.
  const fair = (tray, a, b) => {
    const A = tray.map((s) => keeps(a, s));
    const B = tray.map((s) => keeps(b, s));
    const count = (list) => list.filter(Boolean).length;
    return count(A) >= 3 && count(A) <= 9 && count(B) >= 3 && count(B) <= 9
      && count(A.map((v, i) => v && B[i])) >= 2 && count(A.map((v, i) => v !== B[i])) >= 3;
  };

  function make(code, players) {
    const n = Math.max(3, Math.min(8, Number(players) || 4));
    const random = seeded(`${code}|${n}`);
    const pick = (list) => list[Math.floor(random() * list.length)];
    for (;;) {
      const tray = [];
      const seen = new Set();
      while (tray.length < SIZE) {
        const sample = { shape: pick(SHAPES), colour: pick(Object.keys(COLOURS)), mark: pick(MARKS), big: random() < 0.5 };
        const key = JSON.stringify(sample);
        if (!seen.has(key)) { seen.add(key); tray.push(sample); }
      }
      for (let i = 0; i < 40; i++) {
        const shared = Math.floor(random() * RULES.length);
        const odd = Math.floor(random() * RULES.length);
        if (shared !== odd && fair(tray, shared, odd)) return { tray, shared, odd, impostor: 1 + Math.floor(random() * n), players: n };
      }
    }
  }

  window.Impostor = { make, keeps, RULES };

  // ---- the page -------------------------------------------------------------------------------------------------
  const $ = (id) => document.getElementById(id);
  const NS = "http://www.w3.org/2000/svg";
  const node = (tag, attrs, parent) => {
    const made = document.createElementNS(NS, tag);
    Object.entries(attrs).forEach(([k, v]) => made.setAttribute(k, v));
    if (parent) parent.appendChild(made);
    return made;
  };
  const words = (s) => `${s.big ? "big" : "small"} ${s.colour} ${s.shape}, ${s.mark === "plain" ? "no marks" : s.mark}`;

  function picture(sample) {
    const svg = node("svg", { viewBox: "0 0 64 64", width: "64", height: "64", "aria-hidden": "true" });
    const size = sample.big ? 25 : 15;
    const attrs = { fill: COLOURS[sample.colour], stroke: "#14162a", "stroke-width": "2" };
    if (sample.shape === "circle") node("circle", Object.assign({ cx: 32, cy: 32, r: size }, attrs), svg);
    else if (sample.shape === "square") node("rect", Object.assign({ x: 32 - size, y: 32 - size, width: size * 2, height: size * 2 }, attrs), svg);
    else node("path", Object.assign({ d: `M32 ${32 - size} L${32 + size} ${32 + size} L${32 - size} ${32 + size} Z` }, attrs), svg);
    const low = sample.shape === "triangle" ? size / 3 : 0;
    if (sample.mark === "striped") [-6, 0, 6].forEach((dy) => node("line", { x1: 32 - size / 2, y1: 32 + dy + low, x2: 32 + size / 2, y2: 32 + dy + low, stroke: "#fff", "stroke-width": 2.5 }, svg));
    if (sample.mark === "dotted") [[-5, -3], [5, -3], [0, 6]].forEach(([dx, dy]) => node("circle", { cx: 32 + dx, cy: 32 + dy + low, r: 2.8, fill: "#fff" }, svg));
    return svg;
  }

  let lab = null;
  let armed = false;

  const newCode = () => Array.from({ length: 4 }, () => LETTERS[Math.floor(Math.random() * LETTERS.length)]).join("");
  const option = (value, text) => { const o = document.createElement("option"); o.value = value; o.textContent = text; return o; };

  function hideRule() { $("my-rule").textContent = ""; $("show").textContent = "Show my rule"; }
  function hideAnswer() {
    armed = false;
    $("answer").textContent = "";
    $("reveal").textContent = "Reveal";
  }

  function paintTray(revealed) {
    const tray = $("tray");
    tray.textContent = "";
    lab.tray.forEach((sample, i) => {
      const item = document.createElement("li");
      item.appendChild(picture(sample));
      const label = document.createElement("span");
      label.textContent = `${i + 1}. ${words(sample)}`;
      item.appendChild(label);
      if (revealed) {
        const verdict = document.createElement("strong");
        const a = keeps(lab.shared, sample);
        const b = keeps(lab.odd, sample);
        verdict.textContent = a && b ? " Both kept it" : a ? " Only the group kept it" : b ? " Only the impostor kept it" : " Both threw it out";
        item.appendChild(verdict);
      }
      tray.appendChild(item);
    });
  }

  function open() {
    const code = $("code").value.trim().toUpperCase();
    if (!CODE_RE.test(code)) { $("link-line").textContent = "A lab code is 3 to 8 letters or numbers."; $("lab").hidden = true; return; }
    $("code").value = code;
    lab = make(code, $("players").value);
    const seat = $("seat");
    seat.textContent = "";
    for (let i = 1; i <= lab.players; i++) seat.appendChild(option(i, i));
    hideRule();
    hideAnswer();
    paintTray(false);
    $("lab").hidden = false;
    const url = new URL(location.href);
    url.search = `?code=${code}&n=${lab.players}`;
    $("link-line").textContent = `Others can open: ${url.href}`;
  }

  for (let i = 3; i <= 8; i++) $("players").appendChild(option(i, i));
  const params = new URLSearchParams(location.search);
  const asked = (params.get("code") || "").toUpperCase();
  $("players").value = String(Math.max(3, Math.min(8, Number(params.get("n")) || 4)));
  $("code").value = CODE_RE.test(asked) ? asked : newCode();
  $("set-form").addEventListener("submit", (event) => { event.preventDefault(); open(); });
  $("another").addEventListener("click", () => { $("code").value = newCode(); open(); });
  $("seat").addEventListener("change", hideRule);
  $("show").addEventListener("click", () => {
    if ($("my-rule").textContent) { hideRule(); return; }
    const mine = Number($("seat").value) === lab.impostor ? lab.odd : lab.shared;
    $("my-rule").textContent = `Keep a sample if ${RULES[mine][0]}.`;
    $("show").textContent = "Hide my rule";
  });
  $("reveal").addEventListener("click", () => {
    if (!armed) { armed = true; $("reveal").textContent = "Has everyone pointed? Press again"; return; }
    $("answer").textContent = `Player ${lab.impostor} was the impostor. The group kept a sample if ${RULES[lab.shared][0]}. The impostor kept it if ${RULES[lab.odd][0]}.`;
    paintTray(true);
  });
  if (CODE_RE.test(asked)) open();
})();
