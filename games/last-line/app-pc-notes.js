/* Last Line, Desktop: the wave notes docked beside the garden: every wave sent so far with what it was made of, and what is coming. */
(function () {
  "use strict";

  var A = window.LastLineApp;
  if (!A.isPc) return;
  var $ = A.$, el = A.el;

  A.renderers.push(function () {
    if (A.replay) return;                        // the wave on screen joins the notes once it has walked
    var list = $("wave-notes-list");
    var sig = JSON.stringify([A.view.run.seed, A.view.run.mode, A.view.notes.length && A.view.notes[0].wave, Boolean(A.view.wave)]);
    if (list.dataset.sig === sig) return;
    list.dataset.sig = sig;
    list.textContent = "";
    A.view.notes.forEach(function (row) {
      var li = el("li", row.coming ? "coming" : "");
      li.value = row.wave;
      var parts = row.kinds.map(function (k) { return k.count === null ? k.plural + " (number unknown)" : k.count + " " + (k.count === 1 ? k.name : k.plural); });
      li.appendChild(el("strong", null, (row.coming ? "Coming, wave " : "Wave ") + row.wave + ": "));
      li.appendChild(document.createTextNode(parts.join(", ") + "."));
      li.title = row.kinds.map(function (k) { return k.name + ": " + k.blurb; }).join("\n");
      list.appendChild(li);
    });
  });
})();
