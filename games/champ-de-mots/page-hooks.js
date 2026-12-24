// Browser-side helpers game.py (the Python side) calls through `js.window`: speech, per-browser prefs, the real date,
// the Faux Amis fetch, downloads and the answer-report sender. Python decides what to do; this file owns the one external thing.
// L7a: the real calendar date (device-local, YYYY-MM-DD) for the study
// calendar. game.py may not touch a clock itself, so it asks here.
// L9: French speech via the browser's own voices; no audio files.
window.champSpeechAvailable = function () {
  return "speechSynthesis" in window && typeof SpeechSynthesisUtterance === "function";
};
window.champSpeak = function (text, slow) {
  if (!window.champSpeechAvailable()) return;
  try {
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(String(text));
    utterance.lang = "fr-FR";
    const voice = window.speechSynthesis.getVoices().find((v) => (v.lang || "").toLowerCase().startsWith("fr"));
    if (voice) utterance.voice = voice;
    utterance.rate = slow ? 0.6 : 0.9;
    window.speechSynthesis.speak(utterance);
  } catch (e) { /* speech is a nicety; never break the game */ }
};
// Per-browser preferences (the Always multiple choice setting and every
// minigame's difficulty). Not part of the save code; failures are silent.
window.champPrefGet = function (key) {
  try { return window.localStorage.getItem(String(key)); } catch (e) { return null; }
};
window.champPrefSet = function (key, value) {
  try { window.localStorage.setItem(String(key), String(value)); } catch (e) { /* a nicety */ }
};
window.studyToday = function () {
  const d = new Date();
  const pad = (n) => String(n).padStart(2, "0");
  return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate());
};
window.championFetchText = function (url) {
  // Faux Amis: reads the live public list (a GET only; nothing is ever sent).
  return fetch(url, { credentials: "omit" }).then(function (r) {
    if (!r.ok) throw new Error("HTTP " + r.status);
    return r.text();
  });
};
window.championDownload = function (filename, text, mime) {
  try {
    const blob = new Blob([text], { type: mime + ";charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
  } catch (e) { /* a download is a nicety; never break the game */ }
};
window.championRecapImage = function (title, linesJson) {
  // L-21: the weekly recap as a PNG card (drawn here, downloaded here; Python only supplies the words).
  try {
    const lines = JSON.parse(linesJson);
    const canvas = document.createElement("canvas");
    canvas.width = 800;
    canvas.height = 120 + lines.length * 58;
    const g = canvas.getContext("2d");
    g.fillStyle = "#f6f1de";
    g.fillRect(0, 0, canvas.width, canvas.height);
    g.strokeStyle = "#5b7a3a";
    g.lineWidth = 8;
    g.strokeRect(4, 4, canvas.width - 8, canvas.height - 8);
    g.fillStyle = "#2f4a1c";
    g.font = "bold 36px sans-serif";
    g.fillText(title, 36, 70);
    g.font = "28px sans-serif";
    g.fillStyle = "#3b2a14";
    lines.forEach(function (line, i) { g.fillText(line, 36, 128 + i * 58); });
    canvas.toBlob(function (blob) {
      if (!blob) return;
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "le-champ-de-mots-recap.png";
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
    }, "image/png");
  } catch (e) { /* a picture is a nicety; never break the game */ }
};
window.championSvgImage = function (svg, filename) {
  // L-11: the farm card as a PNG (the SVG is built in Python and uses no outside file or font).
  try {
    const url = URL.createObjectURL(new Blob([svg], { type: "image/svg+xml;charset=utf-8" }));
    const image = new Image();
    image.onload = function () {
      const canvas = document.createElement("canvas");
      canvas.width = image.width * 2;
      canvas.height = image.height * 2;
      canvas.getContext("2d").drawImage(image, 0, 0, canvas.width, canvas.height);
      URL.revokeObjectURL(url);
      canvas.toBlob(function (blob) {
        if (!blob) return;
        const link = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = link;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
        setTimeout(function () { URL.revokeObjectURL(link); }, 1000);
      }, "image/png");
    };
    image.src = url;
  } catch (e) { /* a picture is a nicety; never break the game */ }
};
// L-27: how long a Review or proficiency question took, only for the "quickest right answer" line on the results
// screen. Nothing shows it while answering, it is never saved and it plays no part in grading.
window.champAnswerTimer = (function () {
  const marks = {};
  return {
    start: function (key) { marks[key] = performance.now(); },
    take: function (key) {
      const mark = marks[key];
      delete marks[key];
      return mark === undefined ? null : performance.now() - mark;
    },
  };
})();
window.submitAnswerReport = function (jsonPayload) {
  // F-12: with no network, shared/offline-status.js keeps the report on this device and sends it later.
  if (window.NoyvjOffline) {
    window.NoyvjOffline.submit("https://noyvjgames.fastapicloud.dev/answer-reports", JSON.parse(jsonPayload)).catch(function () {});
    return;
  }
  fetch("https://noyvjgames.fastapicloud.dev/answer-reports", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: jsonPayload,
  }).catch(function () {});
};

// AN-17 (shared/difficulty.js): the start choice maps onto two options the farm already has. Easy is "Always multiple
// choice", Hard is Hardcore mode, Normal is both off. Nothing new is saved. The minigames keep their own menus.
(function () {
  "use strict";
  function watchDifficulty() {
    const api = window.NoyvjDifficulty;
    if (!api || !document.getElementById("difficulty-slot")) return;
    if (!window.pyodide || !window.pyodide.globals.get("set_hardcore")) { setTimeout(watchDifficulty, 300); return; }
    const box = document.getElementById("always-mc-checkbox");
    const hardcore = function () { return !!window.pyodide.runPython("import champ_runstate; champ_runstate.HARDCORE"); };
    let mirroring = false;
    // What the farm is really set to (the player may have used the Hardcore panel or the settings box).
    function mirror() {
      mirroring = true;
      api.set("champ-de-mots", hardcore() ? "hard" : (box.checked ? "easy" : "normal"), { force: true });
      mirroring = false;
    }
    if (api.has("champ-de-mots") || hardcore() || box.checked) mirror();
    const ui = api.mount("#difficulty-slot", {
      game: "champ-de-mots", collapsible: true,
      descriptions: {
        easy: "Always multiple choice: every question offers choices wherever the plot has them.",
        normal: "The game as designed: a plot asks for more typing as it grows.",
        hard: "Hardcore mode: typed answers wherever possible, accents count, no hint cards and no slip undo.",
      },
      note: "Normal is the game as designed. No plot is ever lost, every achievement stays open there and you can change " +
        "your mind at any time. The minigames keep their own difficulty menus.",
    });
    if (!ui) return;
    const details = ui.element.querySelector("details");
    if (window.NOYVJ_LAYOUT === "pc") details.open = false;   // the Desktop page does not scroll
    details.addEventListener("toggle", function () { if (details.open && api.has("champ-de-mots")) mirror(); });
    api.onChange(function (d) {
      if (d.game !== "champ-de-mots" || mirroring) return;
      window.pyodide.runPython("set_hardcore(" + (d.level === "hard" ? "True" : "False") + "); render()");
      if (box.checked !== (d.level === "easy")) box.click();   // the game's own listener keeps the setting
    });
    document.addEventListener("click", function (event) {
      if (event.target.closest && event.target.closest("#hardcore-switch-button, #always-mc-checkbox") && api.has("champ-de-mots")) {
        setTimeout(function () { if (!mirroring) mirror(); }, 0);
      }
    });
  }
  window.addEventListener("load", watchDifficulty);
})();
