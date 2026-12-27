/*
 * R4-PW-24: the host, an optional voice on the hub with dry, dark remarks about your total progress. Off until you
 * switch it on (corner.html). It only ever talks about the count of things done: never about you, your mood, your
 * sleep, your health or how long you have been playing, and never about anyone coming to harm on purpose.
 *
 *   NoyvjHost.on() / setOn(bool)
 *   NoyvjHost.line(totals, turn)   totals: {earned, actions, levels}; a different line for each turn
 */
(function () {
  "use strict";
  const pw = window.NoyvjPW;
  if (!pw || window.NoyvjHost) return;

  const BANDS = [
    { from: 0, lines: [
      "Zero achievements on record. A spotless file. The auditors are suspicious.",
      "Nothing logged yet. I have prepared a medal. It is for a different person, but it is a very nice one.",
      "Welcome, test subject. I am legally required to say subject. I would have gone with \"guest\".",
    ] },
    { from: 1, lines: [
      "{earned} achievements. The committee is impressed by exactly that amount and no more.",
      "{actions} actions performed. I counted each one. There is not much else to do in here.",
      "{earned} down. The remaining ones have been told you are coming. They did not take it well.",
    ] },
    { from: 25, lines: [
      "{earned} achievements. At this rate the museum will need a second plinth, and the first is already a crate.",
      "{actions} actions. Several of them were on purpose. I could tell which.",
      "You have {earned} achievements. The last record holder was a maintenance robot, and it cheated.",
    ] },
    { from: 100, lines: [
      "{earned} achievements. I have run out of small trophies and started issuing spoons.",
      "{actions} actions. Somewhere a button is being rebuilt because of you.",
      "{earned}. I would applaud, but whoever designed me saved money on hands.",
    ] },
    { from: 300, lines: [
      "{earned} achievements. The games have started discussing you. Briefly, and with concern for the furniture.",
      "{actions} actions. The counter asked for a longer number. We compromised.",
      "{earned}. At this point it is your station and I merely water the plants. Badly.",
    ] },
  ];

  const on = () => Boolean(pw.get("host", false));
  const setOn = (value) => pw.set("host", Boolean(value));
  const fmt = (n) => Number(n || 0).toLocaleString("en-US");

  function line(totals, turn) {
    const t = totals || { earned: 0, actions: 0 };
    const band = BANDS.filter((b) => (t.earned || 0) >= b.from).pop();
    const text = band.lines[Math.abs(turn || 0) % band.lines.length];
    return text.replace("{earned}", fmt(t.earned)).replace("{actions}", fmt(t.actions));
  }

  window.NoyvjHost = { on, setOn, line, BANDS };
})();
