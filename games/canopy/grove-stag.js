/* R4-PC-19: a silent stag. It walks after the pointer (or the focused control) and shows how it feels about the forest
   with its posture, never with words. It never takes a click, and it stands still when motion is reduced. */
(function () {
  "use strict";
  const grove = window.CanopyGrove;
  if (!grove) return;
  const still = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches || document.documentElement.classList.contains("reduce-motion");
  const POSTURE_WORDS = { proud: "head high, ears forward", calm: "standing easy", sad: "head hanging low", wary: "stiff, ears flat, watching" };
  /* head: rotation of neck and head in degrees; ears: ear tilt; tail: tail lift. */
  const POSTURES = { proud: { neck: -14, ears: -10, tail: -30 }, calm: { neck: 0, ears: 10, tail: 0 }, sad: { neck: 68, ears: 55, tail: 25 }, wary: { neck: -4, ears: 75, tail: -55 } };
  let stag = null;

  function drawStag(mood) {
    const el = grove.el;
    const pose = POSTURES[mood];
    const coat = "#8b5a2b";
    const svg = el("svg", { viewBox: "0 0 100 90", width: 72, height: 65, class: "stag-art" });
    const legs = [30, 40, 60, 70].map((x) => el("rect", { x, y: 56, width: 4, height: 28, rx: 2, fill: "#6d4420" }));
    const head = el("g", { transform: "rotate(" + pose.neck + " 66 48)" },
      el("path", { d: "M62 50 L72 26 L82 28 L74 52 Z", fill: coat }), el("ellipse", { cx: 82, cy: 25, rx: 11, ry: 7, fill: coat }),
      el("circle", { cx: 84, cy: 23, r: 1.6, fill: "#14100c" }), el("circle", { cx: 92, cy: 27, r: 2, fill: "#14100c" }),
      el("ellipse", { cx: 72, cy: 20, rx: 8, ry: 3, fill: coat, transform: "rotate(" + pose.ears + " 76 21)" }),
      el("path", { d: "M78 19 L74 6 M76 13 L68 9 M80 19 L84 5 M82 12 L90 8", stroke: "#d9bd8c", "stroke-width": 2.5, "stroke-linecap": "round", fill: "none" }));
    svg.append(...legs, el("ellipse", { cx: 48, cy: 54, rx: 26, ry: 14, fill: coat }),
      el("ellipse", { cx: 22, cy: 48, rx: 7, ry: 3.5, fill: "#f1e3cc", transform: "rotate(" + pose.tail + " 27 50)" }), head);
    return svg;
  }

  function follow(x, y) {
    if (!stag || still()) return;
    const flip = x < stag.offsetLeft + 36;
    stag.style.left = Math.max(0, Math.min(window.innerWidth - 80, x + 26)) + "px";
    stag.style.top = Math.max(0, Math.min(window.innerHeight - 74, y + 18)) + "px";
    stag.classList.toggle("stag-left", flip);
  }

  function update() {
    const state = grove.json("stag_json");
    if (!state) return;
    if (!state.on) {
      if (stag) stag.remove();
      stag = null;
      return;
    }
    if (!stag) {
      stag = grove.el("div", { id: "stag-companion", class: "stag-companion", "aria-hidden": "true" });
      document.body.appendChild(stag);
    }
    if (stag.dataset.mood !== state.mood) {
      stag.dataset.mood = state.mood;
      stag.replaceChildren(drawStag(state.mood));
    }
  }

  document.addEventListener("pointermove", (e) => follow(e.clientX, e.clientY), { passive: true });
  document.addEventListener("pointerdown", (e) => follow(e.clientX, e.clientY), { passive: true });
  document.addEventListener("focusin", (e) => {
    if (!stag || !e.target.getBoundingClientRect || !e.target.matches(":focus-visible")) return;
    const box = e.target.getBoundingClientRect();
    follow(box.right - 20, box.bottom - 14);
  });

  grove.register({
    id: "stag", order: 130, icon: "\uD83E\uDD8C", title: "The stag",
    render(body) {
      const state = grove.json("stag_json");
      body.append(grove.el("p", { text: "A stag may walk with you. It never speaks; watch how it holds itself. It cannot be clicked and never gets in the way of a plot." }),
        grove.button(state.on ? "Let the stag go" : "Walk with the stag", () => { grove.call("set_stag", !state.on); update(); grove.refresh(); }, { id: "stag-toggle", "aria-pressed": String(state.on) }),
        grove.el("div", { class: "stag-portrait", role: "img", "aria-label": "The stag: " + POSTURE_WORDS[state.mood] + "." }, drawStag(state.mood)),
        grove.el("p", { class: "grove-count", text: "Postures seen: " + state.seen + " of " + state.total }));
    },
  });
  grove.everySecond(update);
  update();
})();
