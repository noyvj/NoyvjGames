// G-7: the run report. A "Run report" button opens a poster built by Python (run_report() in thaw_report.py: a plain
// SVG with the three region graphs, the temperature saved, the best region and the top log lines). From here it can be
// printed (shared/print-summary.css prints only the poster) or saved as a PNG (the SVG file if the browser cannot draw
// it to a canvas). Nothing leaves the page.
(function () {
  var root = document.getElementById("run-report");
  if (!root) return;
  var open = document.createElement("button");
  open.type = "button"; open.id = "run-report-open"; open.className = "secondary";
  open.textContent = "Run report: print or save a poster";
  open.setAttribute("aria-expanded", "false"); open.setAttribute("aria-controls", "run-report-poster");
  var poster = document.createElement("div");
  poster.id = "run-report-poster"; poster.className = "print-summary run-report-poster"; poster.hidden = true;
  var figure = document.createElement("div");
  figure.id = "run-report-figure"; figure.setAttribute("role", "img");
  var actions = document.createElement("div");
  actions.className = "policy-stance-buttons";
  var print = document.createElement("button");
  print.type = "button"; print.id = "run-report-print"; print.className = "secondary"; print.textContent = "Print or save as PDF";
  var png = document.createElement("button");
  png.type = "button"; png.id = "run-report-png"; png.className = "secondary"; png.textContent = "Save as PNG";
  var status = document.createElement("p");
  status.id = "run-report-status"; status.className = "comparison-message"; status.setAttribute("role", "status");
  actions.appendChild(print); actions.appendChild(png);
  poster.appendChild(figure); poster.appendChild(actions); poster.appendChild(status);
  root.appendChild(open); root.appendChild(poster);

  var current = null;
  function read() {
    try {
      var f = window.pyodide && window.pyodide.globals.get("run_report");
      if (!f) return null;
      var text = f(); if (f.destroy) f.destroy();
      return JSON.parse(text);
    } catch (e) { return null; }
  }
  function refresh() {
    current = read();
    if (!current) { figure.textContent = "The game is still loading."; figure.removeAttribute("aria-label"); return false; }
    figure.innerHTML = current.svg;
    figure.setAttribute("aria-label", current.summary);
    var svg = figure.querySelector("svg");
    if (svg) { svg.style.maxWidth = "100%"; svg.style.height = "auto"; svg.setAttribute("aria-hidden", "true"); }
    return true;
  }
  function save(blob, name) {
    var url = URL.createObjectURL(blob);
    var link = document.createElement("a");
    link.href = url; link.download = name;
    document.body.appendChild(link); link.click(); link.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 2000);
  }
  open.addEventListener("click", function () {
    var show = poster.hidden;
    if (show && !refresh()) { status.textContent = ""; }
    poster.hidden = !show;
    open.setAttribute("aria-expanded", String(show));
    status.textContent = "";
  });
  print.addEventListener("click", function () {
    if (!refresh()) return;
    window.print();
  });
  png.addEventListener("click", function () {
    if (!refresh()) { status.textContent = "Nothing to save yet."; return; }
    var svgBlob = new Blob([current.svg], { type: "image/svg+xml;charset=utf-8" });
    function fallback() { save(svgBlob, "thaw-run-report.svg"); status.textContent = "Saved thaw-run-report.svg (this browser could not draw a PNG)."; }
    var img = new Image();
    var source = URL.createObjectURL(svgBlob);
    img.onload = function () {
      URL.revokeObjectURL(source);
      try {
        var scale = 2, canvas = document.createElement("canvas");
        canvas.width = (img.width || 720) * scale; canvas.height = (img.height || 456) * scale;
        canvas.getContext("2d").drawImage(img, 0, 0, canvas.width, canvas.height);
        canvas.toBlob(function (blob) {
          if (blob) { save(blob, "thaw-run-report.png"); status.textContent = "Saved thaw-run-report.png."; } else { fallback(); }
        }, "image/png");
      } catch (e) { fallback(); }
    };
    img.onerror = function () { URL.revokeObjectURL(source); fallback(); };
    img.src = source;
  });
})();
