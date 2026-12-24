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
window.submitAnswerReport = function (jsonPayload) {
  fetch("https://noyvjgames.fastapicloud.dev/answer-reports", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: jsonPayload,
  }).catch(function () {});
};
