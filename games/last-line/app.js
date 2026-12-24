/* Last Line, the last script: wire() and boot(). Glue only: it starts the Python engine, hands every request to it and keeps the save in step. */
(function () {
  "use strict";

  var A = window.LastLineApp;
  var $ = A.$, send = A.send;

  function wire() {
    $("toast").addEventListener("click", function () { A.showToast(""); });
    A.wireBoard();
    A.wirePanel();
    A.wireReplay();
    A.settingsChanged = function () { if (A.view) A.render(); };
  }

  async function fetchText(url) {
    var response = await fetch(url, { cache: "no-cache" });
    if (!response.ok) throw new Error("could not load " + url);
    return response.text();
  }

  async function boot() {
    var pyodide = await window.loadPyodide();
    var files = A.SHARED_MODULES.map(function (n) { return ["../../shared/" + n, n]; })
      .concat(A.DATA_FILES.concat(A.ENGINE_MODULES).map(function (n) { return [n, n]; }));
    var texts = await Promise.all(files.map(function (f) { return fetchText(f[0]); }));
    files.forEach(function (f, i) { pyodide.FS.writeFile(f[1], texts[i], { encoding: "utf8" }); });
    A.kindInfo = {};
    JSON.parse(texts[files.findIndex(function (f) { return f[1] === "enemies.json"; })]).enemies.forEach(function (e) { A.kindInfo[e.id] = e; });
    await pyodide.runPythonAsync(await fetchText("game.py"));
    window.pyodide = pyodide;
    A.engine = { handle: pyodide.globals.get("handle") };
    $("engine-status").textContent = "";
    send({ action: "open" });
  }

  wire();
  boot().catch(function (err) {
    $("engine-status").textContent = "The garden could not start (" + err + "). Reload to try again.";
  });
})();
