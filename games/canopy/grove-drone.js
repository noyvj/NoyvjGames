/* R4-PC-22: a small low-poly robot that scans plots and fills a scan log. */
(function () {
  "use strict";
  const grove = window.CanopyGrove;
  if (!grove) return;
  let at = null;

  function robot() {
    const el = grove.el;
    const face = (points, fill) => el("polygon", { points, fill });
    return el("g", { class: "drone-bot" },
      face("-14,-4 0,-12 14,-4 0,3", "#c9d4dc"), face("-14,-4 0,3 0,14 -14,6", "#8796a3"), face("14,-4 0,3 0,14 14,6", "#6d7b88"),
      el("circle", { cx: 0, cy: 8, r: 3.5, fill: "#6fe7ff" }),
      el("ellipse", { cx: -22, cy: -9, rx: 10, ry: 3, fill: "#3b4650" }), el("ellipse", { cx: 22, cy: -9, rx: 10, ry: 3, fill: "#3b4650" }),
      el("path", { d: "M-14 -5 L-22 -9 M14 -5 L22 -9", stroke: "#3b4650", "stroke-width": 2 }));
  }

  function scan(index) {
    const done = grove.call("drone_scan", index);
    if (done >= 0) at = done;
    grove.refresh();
  }

  grove.register({
    id: "drone", order: 80, icon: "\uD83E\uDD16", title: "Drone surveyor",
    render(body) {
      const el = grove.el;
      const state = grove.json("drone_json");
      const data = grove.json("plot_views_json");
      const rows = Math.ceil((Math.max(...data.plots.map((p) => p.index)) + 1) / data.cols);
      const svg = el("svg", { viewBox: "0 0 " + data.cols * 60 + " " + (rows * 60 + 20), width: data.cols * 60, class: "grove-section", role: "img",
        "aria-label": "Survey map: " + state.mapped.length + " of " + state.total + " plots mapped." });
      data.plots.forEach((plot) => {
        const x = (plot.index % data.cols) * 60, y = Math.floor(plot.index / data.cols) * 60 + 20;
        const mapped = state.mapped.includes(plot.index);
        svg.append(el("rect", { x: x + 3, y: y + 3, width: 54, height: 54, rx: 8, fill: mapped ? (plot.state === "cleared" ? "#8a6b45" : "#3f7d45") : "#39423b", stroke: mapped ? "#6fe7ff" : "#666", "stroke-width": 2 }));
        svg.append(el("text", { x: x + 30, y: y + 36, "text-anchor": "middle", fill: "#fff", "font-size": 14, text: mapped ? plot.label : "?" }));
      });
      const home = at === null ? 0 : at;
      const bot = robot();
      bot.setAttribute("transform", "translate(" + ((home % data.cols) * 60 + 30) + " " + (Math.floor(home / data.cols) * 60 + 24) + ")");
      svg.append(bot);
      body.append(el("p", { text: "Send the drone over a plot, or let it pick the next one it has not mapped." }), svg,
        el("div", { class: "grove-row" }, grove.button("Scan the next plot", () => scan(undefined), { id: "drone-next" })),
        grove.plotPicker(at, scan, "drone-plot"),
        el("h3", { text: "Scan log" }),
        el("ol", { class: "grove-list-plain", "aria-live": "polite" }, ...state.log.map((line) => el("li", { text: line }))),
        el("p", { class: "grove-count", text: "Scans logged: " + state.scans + " \u00b7 plots mapped: " + state.mapped.length + " of " + state.total }));
    },
  });
})();
