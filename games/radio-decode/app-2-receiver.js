/* Radio Decode, part 2: the receiver (band tabs, scope, knob, the tuning slider, the stations) and the stats strip. Glue only: the engine says how clean
   the signal is and what locks. */
(function () {
  "use strict";

  var A = window.RadioDecodeApp;
  var $ = A.$, el = A.el, send = A.send, setText = A.setText, changed = A.changed;

  function renderStats() {
    var t = A.view.totals;
    A.bumpStat("stat-decoded", t.decoded + "/" + t.total);
    A.bumpStat("stat-decoders", t.decoders + "/" + t.decoders_total);
    A.bumpStat("stat-bands", t.bands + "/" + t.bands_total);
    A.bumpStat("stat-hints", t.hints);
  }

  function renderBands() {
    var r = A.view.receiver;
    var tabs = $("band-tabs");
    var sig = r.bands.map(function (b) { return b.number + ":" + b.open + b.current + b.decoded; }).join(",");
    if (!changed(tabs, sig)) return;
    r.bands.forEach(function (b) {
      var btn = el("button", "band-tab" + (b.current ? " current" : ""), b.number + ". " + b.name);
      btn.type = "button";
      btn.setAttribute("data-band", b.number);
      btn.setAttribute("aria-pressed", String(b.current));
      btn.appendChild(el("span", "band-count", b.open ? b.decoded + "/" + b.total : "shut"));
      if (!b.open) btn.setAttribute("aria-disabled", "true");
      tabs.appendChild(btn);
    });
  }

  function renderStations() {
    var r = A.view.receiver;
    var list = $("station-list");
    var sig = r.stations.map(function (s) { return s.id + s.filed + s.current; }).join(",");
    if (!changed(list, sig)) return;
    r.stations.forEach(function (s) {
      var li = el("li");
      var btn = el("button", "station" + (s.filed ? " filed" : "") + (s.current ? " current" : ""), (s.filed ? "✓ " : "") + s.number);
      btn.type = "button";
      btn.setAttribute("data-id", s.id);
      btn.setAttribute("data-testid", "radio-decode-station-" + s.id);
      btn.setAttribute("aria-label", "Station " + s.number + (s.filed ? ", decoded: " + s.title : ", not decoded yet") + (s.current ? ", on the bench" : ""));
      btn.title = s.filed ? s.title : "Not decoded yet";
      li.appendChild(btn);
      list.appendChild(li);
    });
  }

  function renderReceiver() {
    var r = A.view.receiver;
    setText($("band-blurb"), r.blurb);
    var scope = $("scope-holder");
    if (scope.dataset.svg !== r.scope) { scope.innerHTML = r.scope; scope.dataset.svg = r.scope; }
    var knob = $("knob-holder");
    if (knob.dataset.svg !== r.knob) { knob.innerHTML = r.knob; knob.dataset.svg = r.knob; }
    setText($("strength"), r.strength);
    setText($("preview"), r.preview);
    setText($("khz"), r.band_name + " · " + r.khz);
    var dial = $("dial");
    if (Number(dial.value) !== r.pos) dial.value = r.pos;
    dial.setAttribute("aria-valuetext", r.khz + ". " + r.strength);
  }

  function onStation(e) {
    var node = e.target.closest ? e.target.closest("[data-id]") : null;
    if (!node || node.getAttribute("aria-disabled") === "true") return;
    A.sound("click_low");
    send({ action: "jump", id: node.getAttribute("data-id") });
  }
  A.onStation = onStation;

  A.turn = function (by) { A.sound("click_low"); send({ action: "turn", by: by }); };

  A.wireReceiver = function () {
    $("band-tabs").addEventListener("click", function (e) {
      var node = e.target.closest ? e.target.closest("[data-band]") : null;
      if (node) send({ action: "band", band: Number(node.getAttribute("data-band")) });
      if (node && A.view && !A.view.ok) A.showToast(A.view.message);
    });
    $("station-list").addEventListener("click", onStation);
    $("next-button").addEventListener("click", function () { A.sound("click_low"); send({ action: "next" }); });
    Array.prototype.forEach.call(document.querySelectorAll(".turn-btn"), function (btn) {
      btn.addEventListener("click", function () { A.turn(Number(btn.getAttribute("data-by"))); });
    });
    // While the slider is dragged the picture follows (live, not counted); letting go counts one turn.
    $("dial").addEventListener("input", function () { send({ action: "tune", pos: Number($("dial").value), live: true }); });
    $("dial").addEventListener("change", function () { send({ action: "tune", pos: Number($("dial").value) }); });
  };
  A.renderers.push(renderStats, renderBands, renderStations, renderReceiver);
})();
