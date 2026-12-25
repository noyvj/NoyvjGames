// R4-PS-5: Window Seat, a slow dark model of the system to leave on a second screen. It only watches: your
// Governors run the worlds, a one-line log says what changed, and closing it sums up what happened.
(function () {
  "use strict";
  const ft = window.SolFt;
  const ui = window.SolUI;
  const el = ft.el;
  const COLOURS = { Earth: "#4f8fd8", Mars: "#c1583a", Moon: "#9aa0ab", Venus: "#d9a13f", AsteroidBelt: "#a9794a", Pluto: "#9fc4d4", JupiterMoons: "#c9a875", SaturnMoons: "#d3b85a" };
  const ORDER = ["Venus", "Earth", "Moon", "Mars", "AsteroidBelt", "JupiterMoons", "SaturnMoons", "Pluto"];
  let box, canvas, line, summaryBox, frame = null, timer = null, first = null, last = null, queue = [], started = 0, angle = 0;

  const still = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches || document.documentElement.dataset.reducedMotion === "true";
  const worlds = () => ui.data().worlds;

  function changes(before, now) {
    const lines = [];
    now.forEach((w) => {
      const old = before.find((o) => o.key === w.key);
      if (!w.unlocked || !old) return;
      if (w.generators > old.generators) lines.push("The " + w.name + " Governor added " + (w.generators - old.generators) + " " + w.generatorName + (w.generators - old.generators > 1 ? "s" : "") + ".");
      if (w.recyclers > old.recyclers) lines.push("The " + w.name + " Governor added " + (w.recyclers - old.recyclers) + " Recycler" + (w.recyclers - old.recyclers > 1 ? "s" : "") + ".");
      if (Math.floor(w.terraform / 10) > Math.floor(old.terraform / 10)) lines.push(w.name + " is " + Math.floor(w.terraform) + "% terraformed.");
      if (w.ecology < 25 && old.ecology >= 25) lines.push(w.name + " ecology is getting thin.");
    });
    return lines;
  }

  // A rough low-poly ball: a few flat triangles round a middle point, lit from the sun's side.
  function ball(g, x, y, r, colour, lit) {
    const sides = 7;
    for (let i = 0; i < sides; i += 1) {
      const a = (i / sides) * 2 * Math.PI;
      const b = ((i + 1) / sides) * 2 * Math.PI;
      g.beginPath();
      g.moveTo(x, y);
      g.lineTo(x + r * Math.cos(a), y + r * Math.sin(a));
      g.lineTo(x + r * Math.cos(b), y + r * Math.sin(b));
      g.closePath();
      g.fillStyle = colour;
      g.globalAlpha = (lit ? 1 : 0.3) * (0.55 + 0.45 * Math.abs(Math.cos(a - 2.4)));
      g.fill();
    }
    g.globalAlpha = 1;
  }

  function draw() {
    const g = canvas.getContext("2d");
    const w = canvas.width = canvas.clientWidth;
    const h = canvas.height = canvas.clientHeight;
    const reach = Math.min(w, h) / 2 - 16;
    g.clearRect(0, 0, w, h);
    ball(g, w / 2, h / 2, Math.max(8, reach / 12), "#e8b34a", true);
    const data = last || [];
    ORDER.forEach((key, i) => {
      const world = data.find((d) => d.key === key);
      if (!world) return;
      const radius = reach * (i + 1.6) / (ORDER.length + 0.8);
      const a = angle * (1.4 - i * 0.14) + i * 2.1;
      const x = w / 2 + radius * Math.cos(a);
      const y = h / 2 + radius * Math.sin(a);
      g.strokeStyle = "rgba(150,170,220,0.18)";
      g.beginPath();
      g.arc(w / 2, h / 2, radius, 0, 2 * Math.PI);
      g.stroke();
      ball(g, x, y, Math.max(5, reach / 24), COLOURS[key], world.unlocked);
      if (world.terraform > 0) ball(g, x + 2, y - 2, Math.max(2, (reach / 40) * (world.terraform / 100)), "#5fd08a", true);
      if (world.unlocked) {
        g.fillStyle = "#c8cde0";
        g.font = "11px sans-serif";
        g.fillText(world.name, x + reach / 20, y + 3);
      }
    });
    if (!still()) {
      angle += 0.0015;
      frame = requestAnimationFrame(draw);
    }
  }

  function second() {
    const now = worlds();
    queue.push(...changes(last, now));
    last = now;
    if (queue.length) line.textContent = queue.shift();
    queue = queue.slice(-5);
    if (still()) draw();
  }

  function summary() {
    const seconds = Math.round((Date.now() - started) / 1000);
    const rows = last.filter((w) => w.unlocked).map((w) => {
      const old = first.find((o) => o.key === w.key) || w;
      const made = Math.floor(w.count - old.count);
      return w.name + ": " + (made >= 0 ? "+" : "") + made + " " + w.resource + ", " + (w.generators + w.recyclers - old.generators - old.recyclers) + " new machines, terraforming " + Math.floor(old.terraform) + "% to " + Math.floor(w.terraform) + "%.";
    });
    return [el("h2", { text: "While you were looking" }), el("p", { text: (seconds < 90 ? seconds + " seconds" : Math.round(seconds / 60) + " minutes") + " at the window." }),
      el("ul", {}, rows.map((r) => el("li", { text: r })))];
  }

  function close() {
    if (!box || box.hidden) return;
    if (summaryBox.hidden) {
      cancelAnimationFrame(frame);
      clearInterval(timer);
      summaryBox.replaceChildren(...summary(), el("button", { type: "button", class: "secondary ft-why", text: "Done", onclick: close }));
      summaryBox.hidden = false;
      summaryBox.querySelector("button").focus();
      return;
    }
    box.hidden = true;
    if (document.fullscreenElement === box) document.exitFullscreen();
  }

  function open() {
    ft.hide();
    if (!box) {
      canvas = el("canvas", { role: "img", "aria-label": "A slow model of the solar system" });
      line = el("p", { id: "ft-window-line", role: "status", "aria-live": "polite" });
      summaryBox = el("div", { id: "ft-window-summary", hidden: "" });
      const bar = el("div", { class: "ft-window-bar" }, [
        el("button", { type: "button", class: "secondary ft-why", text: "Full", title: "Full screen", onclick: () => box.requestFullscreen && box.requestFullscreen().catch(() => {}) }),
        el("button", { type: "button", class: "secondary ft-why", id: "ft-window-close", text: "Close", onclick: close }),
      ]);
      box = el("div", { id: "ft-window-seat", class: "sol-modal", role: "dialog", "aria-modal": "true", "aria-label": "Window Seat", hidden: "" }, [bar, canvas, line, summaryBox]);
      document.body.appendChild(box);
      document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !box.hidden) { e.preventDefault(); e.stopImmediatePropagation(); close(); } }, true);
    }
    box.hidden = false;
    summaryBox.hidden = true;
    first = last = worlds();
    queue = [];
    started = Date.now();
    line.textContent = "Quiet. Your Governors have the worlds you are not standing on.";
    draw();
    timer = setInterval(second, 1000);
    document.getElementById("ft-window-close").focus();
  }

  ft.register({
    id: "window", title: "Window", group: "Watch", about: "A calm moving model of the system",
    data: () => ({}),
    render(body) {
      body.append(ft.para("A slow, dark view to leave open. It changes nothing: your Governors run the other worlds."),
        ft.button("Open", open, { key: "open-window" }));
    },
  });
})();
