// Desktop side clock (wide screens): the time, the words due today and a ring that fills as today's reviews get done.
(function () {
  "use strict";
  const api = window.ChampPC;
  const R = 26, ROUND = 2 * Math.PI * R;
  let time = null, due = null, sub = null, arc = null, ring = null;

  const clock = () => { time.textContent = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }); };

  function draw() {
    const info = api.json("desk_summary");
    const goal = info.watered + info.due;
    const share = goal ? info.watered / goal : 1;
    due.textContent = info.due + " word" + (info.due === 1 ? "" : "s") + " due today";
    sub.textContent = info.watered + " watered today · " + info.known + " words known";
    arc.setAttribute("stroke-dashoffset", String(ROUND * (1 - share)));
    ring.setAttribute("aria-label", goal ? "Today's reviews: " + Math.round(share * 100) + " percent done" : "No reviews due today");
    ring.querySelector("text").textContent = goal ? Math.round(share * 100) + "%" : "✓";
  }

  const svg = (tag, attrs) => {
    const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
    Object.entries(attrs).forEach(([k, v]) => node.setAttribute(k, v));
    return node;
  };

  api.ready(() => {
    const side = document.getElementById("pc-side");
    if (!side) return;
    const box = api.el("aside", "champ-clock");
    box.id = "pc-clock";
    box.setAttribute("aria-label", "Today's study target");
    ring = svg("svg", { viewBox: "0 0 64 64", width: "64", height: "64", role: "img" });
    ring.appendChild(svg("circle", { cx: 32, cy: 32, r: R, fill: "none", "stroke-width": 7, class: "champ-clock-track" }));
    arc = svg("circle", { cx: 32, cy: 32, r: R, fill: "none", "stroke-width": 7, class: "champ-clock-arc",
      "stroke-dasharray": ROUND, "stroke-linecap": "round", transform: "rotate(-90 32 32)" });
    ring.appendChild(arc);
    const pct = svg("text", { x: 32, y: 37, "text-anchor": "middle" });
    ring.appendChild(pct);
    const words = api.el("div", "champ-clock-words");
    time = api.el("p", "champ-clock-time");
    due = api.el("p", "champ-clock-due");
    sub = api.el("p", "champ-clock-sub");
    [time, due, sub].forEach((n) => words.appendChild(n));
    box.appendChild(ring);
    box.appendChild(words);
    side.insertBefore(box, side.firstChild);
    api.onRender(draw);
    draw();
    clock();
    setInterval(clock, 20000);
  });
})();
