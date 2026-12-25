/* R4-PC-23: camera traps. Move the viewfinder over the animal and take the picture; the best shot goes in the album. */
(function () {
  "use strict";
  const grove = window.CanopyGrove;
  if (!grove) return;
  let chosen = null;
  let frame = { x: 150, y: 100 };
  let message = "";
  const clamp = (v, low, high) => Math.min(high, Math.max(low, v));

  grove.register({
    id: "camera", order: 90, icon: "\uD83D\uDCF7", title: "Camera traps",
    render(body) {
      const el = grove.el;
      let state = grove.json("camera_json", chosen === null ? -1 : chosen);
      if (chosen === null && state.plots.length) { chosen = state.plots[0]; state = grove.json("camera_json", chosen); }
      body.append(el("p", { text: state.plots.length ? "Pick a plot with wildlife, move the frame over the animal and take the picture." : "No animals yet. Leave plots standing and wildlife will arrive." }));
      body.append(el("div", { class: "grove-row" }, ...state.plots.map((index) => grove.button("Plot " + grove.call("plot_coordinate_label", index),
        () => { chosen = index; message = ""; grove.refresh(); }, { id: "camera-plot-" + index, "aria-pressed": String(index === chosen) }))));
      if (state.animal) {
        const svg = el("svg", { viewBox: "0 0 300 200", class: "grove-section camera-scene", tabindex: "0", role: "application",
          "aria-label": "Camera trap at plot " + state.label + ". A " + state.animal + " is " + (state.x < 120 ? "left" : state.x > 180 ? "right" : "central") + ", " + (state.y < 90 ? "high" : state.y > 120 ? "low" : "level") + ". Arrow keys move the frame, Enter takes the picture." });
        svg.append(el("rect", { width: 300, height: 200, fill: "#1f2f22" }), el("rect", { y: 150, width: 300, height: 50, fill: "#2f2416" }));
        [20, 70, 135, 215, 270].forEach((x, i) => svg.append(el("polygon", { points: x + "," + (30 + (i % 3) * 16) + " " + (x + 26) + ",150 " + (x - 26) + ",150", fill: i % 2 ? "#2c4a30" : "#38603c" })));
        svg.append(el("text", { x: state.x, y: state.y + 12, "text-anchor": "middle", "font-size": 34, text: state.icon }));
        const finder = el("g", { class: "camera-finder" }, el("rect", { x: -36, y: -28, width: 72, height: 56, rx: 4, fill: "none", stroke: "#fff", "stroke-width": 2 }),
          el("path", { d: "M-8 0 H8 M0 -8 V8", stroke: "#fff", "stroke-width": 2 }));
        const place = () => finder.setAttribute("transform", "translate(" + frame.x + " " + frame.y + ")");
        const move = (x, y) => { frame = { x: clamp(x, 36, 264), y: clamp(y, 28, 172) }; place(); };
        const snap = () => {
          const stars = grove.call("camera_snap", chosen, frame.x, frame.y);
          message = stars > 0 ? "Snap! " + "\u2605".repeat(stars) + " \u2014 a " + state.animal + " for the album." : "The frame missed. Move it over the animal.";
          grove.refresh();
        };
        place();
        svg.append(finder);
        svg.addEventListener("click", (event) => {
          const box = svg.getBoundingClientRect();
          move((event.clientX - box.left) / box.width * 300, (event.clientY - box.top) / box.height * 200);
        });
        svg.addEventListener("keydown", (event) => {
          const step = { ArrowLeft: [-12, 0], ArrowRight: [12, 0], ArrowUp: [0, -12], ArrowDown: [0, 12] }[event.key];
          if (step) move(frame.x + step[0], frame.y + step[1]);
          else if (event.key === "Enter" || event.key === " ") snap();
          else return;
          event.preventDefault();
          event.stopPropagation();
          const again = document.querySelector("#grove-panel .camera-scene");
          if (again) again.focus({ preventScroll: true });
        });
        body.append(svg, el("div", { class: "grove-row" },
          ...[["\u2190", -12, 0, "left"], ["\u2192", 12, 0, "right"], ["\u2191", 0, -12, "up"], ["\u2193", 0, 12, "down"]].map(([text, dx, dy, name]) =>
            grove.button(text, () => move(frame.x + dx, frame.y + dy), { id: "frame-" + name, "aria-label": "Move frame " + name })),
          grove.button("Take the picture", snap, { id: "camera-snap" })));
      }
      body.append(el("p", { role: "status", text: message }), el("h3", { text: "Photo album" }),
        el("ul", { class: "grove-list-plain" }, ...state.album.map((a) => el("li", { text: a.stars ? a.icon + " " + a.name + " " + "\u2605".repeat(a.stars) : "\u2610 ???" }))),
        el("p", { class: "grove-count", text: "Photos taken: " + state.photos + " \u00b7 animals in the album: " + state.album.filter((a) => a.stars).length + " of " + state.album.length }));
    },
  });
})();
