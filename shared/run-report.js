/*
 * R4-XG-4: the run report card. For the run being played or a finished one: the best moment, the worst moment and up
 * to three turns you might play differently, worked out from the run's own numbers (shared/runs.js). From the card a
 * run can be kept, noted and compared. When a game records a finished run, a small offer appears once; it can be
 * closed, and switched off under Tools. The card only reports: it changes nothing in the game.
 */
(function () {
  "use strict";
  const extras = window.NoyvjExtras;
  const runs = window.NoyvjRuns;
  if (!extras || !runs || window.NoyvjReportCard) return;

  const round1 = (v) => Math.round(v * 10) / 10;
  const enabled = () => Boolean(extras.get("reportoffer", true));

  // {best, worst, redo: [..]} from a run's series. A "change" series judges each step by how far the number moved;
  // a "level" series (damage per event) judges each step by the number itself. Step 0 of a level series is not a step.
  function analyse(run) {
    const series = run && run.series;
    const empty = { best: null, worst: null, redo: [] };
    if (!series || series.values.length < 2) return empty;
    const sign = series.better === "lower" ? -1 : 1;
    const name = series.step || "step";
    const steps = series.values.slice(1).map((value, i) => {
      const before = series.values[i];
      const level = series.kind === "level";
      return { step: i + 1, value, before, gain: sign * (level ? value : value - before), action: (run.actions || {})[i + 1] || "" };
    });
    const sentence = (s) => {
      const where = `${name.charAt(0).toUpperCase()}${name.slice(1)} ${s.step}: `;
      const what = series.kind === "level" ? `${series.label.toLowerCase()} of ${s.value}`
        : s.value === s.before ? `${series.label.toLowerCase()} stayed at ${s.value}`
          : `${series.label.toLowerCase()} went ${s.value > s.before ? "up" : "down"} from ${s.before} to ${s.value}`;
      return where + what + (s.action ? ` (you ${s.action})` : "") + ".";
    };
    const sorted = steps.slice().sort((a, b) => b.gain - a.gain || a.step - b.step);
    const worstSteps = (series.kind === "level" ? sorted.slice().reverse() : sorted.filter((s) => s.gain < 0).reverse()).slice(0, 3);
    const best = sorted[0];
    const worst = sorted[sorted.length - 1];
    return {
      best: series.kind === "level" || best.gain > 0 ? sentence(best) : null,
      worst: series.kind === "level" || worst.gain < 0 ? sentence(worst) : null,
      redo: worstSteps.map(sentence),
    };
  }

  function fill(body, run) {
    body.textContent = "";
    const found = analyse(run);
    const section = (title, content) => { body.append(extras.el("h3", {}, title), content); };
    const numbers = extras.el("ul");
    run.metrics.forEach((m) => numbers.appendChild(extras.el("li", {}, `${m.label}: ${m.value}`)));
    section("Where it stands", numbers);
    if (!run.series) body.appendChild(extras.el("p", { class: "noyvj-nosteps" }, "This game keeps no turn-by-turn record, so there are no best or worst moments to pick out."));
    else {
      section("Best moment", extras.el("p", { class: "noyvj-best" }, found.best || "No step stands out yet."));
      section("Worst moment", extras.el("p", { class: "noyvj-worst" }, found.worst || "No step went backwards."));
      if (found.redo.length) {
        const redo = extras.el("ol", { class: "noyvj-redo" });
        found.redo.forEach((text) => redo.appendChild(extras.el("li", {}, text)));
        section(found.redo.length === 1 ? "One choice you might redo" : `${found.redo.length} choices you might redo`, redo);
      } else {
        section("Choices you might redo", extras.el("p", {}, "Nothing obvious: no step went backwards."));
      }
    }
    // A run still being played has no lasting id, so a note on it belongs to the copy you keep.
    if (run.source === "now") {
      const keep = extras.el("button", { type: "button", id: "noyvj-keep-run" }, "Keep this run");
      const after = extras.el("div");
      keep.addEventListener("click", () => {
        const copy = runs.keep(run);
        keep.disabled = true;
        keep.textContent = "Kept";
        after.textContent = "";
        after.appendChild(runs.noteField(copy.id, "Note"));
      });
      body.append(extras.el("div", { class: "noyvj-row" }, ""), keep, after);
    } else {
      body.appendChild(runs.noteField(run.id, "Note"));
    }
    if (run.source === "kept") {
      const drop = extras.el("button", { type: "button", id: "noyvj-forget-run" }, "Remove this kept run");
      drop.addEventListener("click", () => { runs.forget(run.id); open(); });
      body.appendChild(drop);
    }
    if (window.NoyvjCompare) {
      const compare = extras.el("button", { type: "button", id: "noyvj-compare-from-report" }, "Compare with another run");
      compare.addEventListener("click", () => window.NoyvjCompare.open(run.id));
      body.appendChild(compare);
    }
    if (window.NoyvjNext) window.NoyvjNext.card(body);
  }

  function open(startId) {
    const panel = extras.dialog("Run report card");
    const list = runs.list();
    if (!list.length) {
      panel.body.appendChild(extras.el("p", {}, "There is nothing to report yet. Play a few turns first."));
      if (window.NoyvjNext) window.NoyvjNext.card(panel.body);
      return;
    }
    const row = extras.el("div", { class: "noyvj-row" });
    const select = extras.el("select", { id: "noyvj-report-run" });
    list.forEach((run) => select.appendChild(extras.el("option", { value: run.id }, run.title)));
    if (startId && list.some((run) => run.id === startId)) select.value = startId;
    row.append(extras.el("label", { for: "noyvj-report-run" }, "Run"), select);
    const body = extras.el("div");
    panel.body.append(row, body);
    const paint = () => fill(body, list.filter((run) => run.id === select.value)[0]);
    select.addEventListener("change", paint);
    paint();
  }

  // ---- the one-time offer when a run finishes -------------------------------------------------------------------
  let chip = null;
  const hide = () => { if (chip) chip.remove(); chip = null; };

  function offer(run) {
    hide();
    chip = extras.el("div", { id: "noyvj-report-offer", role: "status" });
    const show = extras.el("button", { type: "button", id: "noyvj-report-offer-open" }, "Run finished: see the report");
    const close = extras.el("button", { type: "button", id: "noyvj-report-offer-close", "aria-label": "Close" }, "\u2715");
    show.addEventListener("click", () => { hide(); open(run.id); });
    close.addEventListener("click", hide);
    chip.append(show, close);
    document.body.appendChild(chip);
  }

  let known = null;                       // ids of the finished runs already seen on this visit
  function check() {
    const past = runs.read().past;
    if (known === null) {
      if (runs.state() === null) return;  // still loading: nothing to compare with yet
      known = new Set(past.map((run) => run.id));
      return;
    }
    const fresh = past.filter((run) => !known.has(run.id));
    past.forEach((run) => known.add(run.id));
    // R4-XG-9: a finished run's score is the best result on the difficulty it was played at, if it beats it.
    const difficulty = window.NoyvjDifficulty;
    if (fresh.length === 1 && difficulty) {
      const score = fresh[0].metrics.filter((m) => m.label === "Score")[0];
      if (score) difficulty.recordBest(extras.slug, difficulty.get(extras.slug), score.value, { label: `score ${score.value}` });
    }
    if (fresh.length === 1 && enabled()) offer(fresh[0]);      // a loaded save brings many at once: no offer then
  }

  extras.ready(() => {
    const style = extras.el("style", { id: "noyvj-report-card-style" });
    style.textContent = "#noyvj-report-offer { position: fixed; left: 50%; bottom: 62px; transform: translateX(-50%); z-index: 790;" +
      " display: flex; gap: 0.3rem; width: max-content; max-width: calc(100vw - 16px); }\n" +
      "#noyvj-report-offer button { font: inherit; font-size: 0.85rem; min-height: 44px; min-width: 44px; width: auto; margin: 0;" +
      " padding: 0.4rem 0.8rem; border-radius: 999px; border: 1px solid rgba(140, 160, 255, 0.5); background: #252a45; color: #eaeaf0; cursor: pointer; }\n" +
      "html[data-theme=\"light\"] #noyvj-report-offer button { background: #e7ecfb; color: #1b2033; }\n" +
      "html.noyvj-photo #noyvj-report-offer { visibility: hidden; }";
    document.head.appendChild(style);
    if (!runs.finishes()) return;
    document.addEventListener("noyvj-save-loaded", () => { known = null; hide(); check(); });
    let timer = 0;
    const later = () => { clearTimeout(timer); timer = setTimeout(check, 900); };
    document.addEventListener("click", later, true);
    document.addEventListener("keyup", later, true);
    let tries = 0;
    const first = setInterval(() => { check(); tries += 1; if (known !== null || tries > 60) clearInterval(first); }, 1000);
  });

  window.NoyvjReportCard = { open, analyse, check };
  extras.tool({ id: "report", label: "Run report card", order: 20, run: () => open(), when: runs.supported });
  extras.toggle({ id: "reportoffer", label: "Offer a report when a run finishes", order: 89.5, key: "reportoffer", fallback: true,
    onChange: (on) => { if (!on) hide(); } });
})();
