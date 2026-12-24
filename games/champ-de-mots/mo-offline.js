// Phone offline set: keep next week's words on this device and study them with no connection. The quiz is plain
// JavaScript, so it works even if the farm itself cannot load; its answers are counted the next time the farm is open.
(function () {
  "use strict";
  const api = window.ChampUI;
  const SET_KEY = "champ-offline-set", QUEUE_KEY = "champ-offline-results";
  let dialog = null, body = null, ready = false, acted = false;

  const read = (key) => { try { return JSON.parse(localStorage.getItem(key) || "null"); } catch (e) { return null; } };
  const write = (key, value) => { try { localStorage.setItem(key, JSON.stringify(value)); return true; } catch (e) { return false; } };
  const saved = () => { const set = read(SET_KEY); return set && Array.isArray(set.words) && set.words.length ? set : null; };
  const say = (text, cls) => { const p = api.el("p", cls, text); body.appendChild(p); return p; };
  const add = (text, run, cls) => { const b = api.button(text, run, cls || "secondary"); body.appendChild(b); return b; };
  const shuffled = (list) => list.map((x) => [Math.random(), x]).sort((a, b) => a[0] - b[0]).map((x) => x[1]);

  // Hand queued answers to the farm once it is loaded and past its opening screen.
  function flush() {
    const queue = read(QUEUE_KEY);
    if (!ready || !queue || !queue.total || document.getElementById("opening-screen")) return;
    write(QUEUE_KEY, { right: 0, total: 0 });
    api.py("desk_offline_results", queue.right, queue.total);
  }

  function count(right) {
    const queue = read(QUEUE_KEY) || { right: 0, total: 0 };
    write(QUEUE_KEY, { right: queue.right + (right ? 1 : 0), total: queue.total + 1 });
  }

  function home() {
    body.textContent = "";
    const set = saved();
    if (set) {
      say(set.words.length + " words saved on this device: " + set.label);
      add("Quiz me", () => quiz(set, shuffled(set.words), 0, 0), "primary");
      add("Read the words", () => list(set));
    } else {
      say("No words saved yet.");
    }
    if (!ready) { say("Load the farm once while you are online to save a week.", "champ-offline-note"); return; }
    const info = api.json("desk_weeks");
    const label = api.el("label", "champ-offline-pick", "Week to keep ");
    const pick = api.el("select", "");
    pick.id = "champ-offline-week";
    info.weeks.forEach((week) => {
      const option = api.el("option", "", week.label + (week.seq === info.next ? " (next)" : ""));
      option.value = String(week.seq);
      pick.appendChild(option);
    });
    pick.value = String(info.next);
    label.appendChild(pick);
    body.appendChild(label);
    add("Save this week for offline", () => {
      const fresh = api.json("desk_week_words", Number(pick.value));
      if (write(SET_KEY, fresh)) home();
      else say("This browser would not keep the words (storage is full or switched off).");
    }, set ? "secondary" : "primary");
  }

  function list(set) {
    body.textContent = "";
    say(set.label);
    const table = api.el("dl", "champ-offline-list");
    set.words.forEach((word) => {
      const fr = api.el("dt", "", word.fr);
      fr.lang = "fr";
      table.appendChild(fr);
      table.appendChild(api.el("dd", "", word.en));
    });
    body.appendChild(table);
    add("Back", home);
  }

  function quiz(set, order, at, right) {
    body.textContent = "";
    if (at >= order.length) {
      say(right + " of " + order.length + " right.");
      say("Counted in your practice score under Offline set" + (ready ? "." : " the next time the farm is open."));
      add("Again", () => quiz(set, shuffled(set.words), 0, 0), "primary");
      add("Back", home);
      flush();
      return;
    }
    const word = order[at];
    say((at + 1) + " of " + order.length, "champ-offline-note");
    say(word.fr, "champ-offline-prompt").lang = "fr";
    const others = shuffled([...new Set(set.words.map((w) => w.en))].filter((en) => en !== word.en)).slice(0, 3);
    const choices = api.el("div", "champ-offline-choices");
    body.appendChild(choices);
    const feedback = say("", "champ-offline-feedback");
    feedback.setAttribute("role", "status");
    shuffled(others.concat([word.en])).forEach((en) => {
      choices.appendChild(api.button(en, () => {
        if (choices.dataset.done) return;
        choices.dataset.done = "1";
        const good = en === word.en;
        count(good);
        feedback.textContent = good ? "✓ Right." : "✗ It means: " + word.en;
        const next = add(at + 1 >= order.length ? "See the total" : "Next", () => quiz(set, order, at + 1, right + (good ? 1 : 0)), "primary");
        next.focus({ preventScroll: true });
      }, "champ-offline-choice"));
    });
  }

  function open() {
    flush();
    home();
    dialog.hidden = false;
    const first = dialog.querySelector("button");
    if (first) first.focus({ preventScroll: true });
  }

  dialog = api.el("div", "champ-offline champ-overlay");
  dialog.id = "champ-offline";
  dialog.hidden = true;
  dialog.setAttribute("role", "dialog");
  dialog.setAttribute("aria-label", "Offline set");
  const close = api.button("Close", () => { dialog.hidden = true; }, "secondary champ-offline-close");
  dialog.appendChild(close);
  dialog.appendChild(api.el("h2", "", "📦 Offline set"));
  body = api.el("div", "champ-offline-body");
  dialog.appendChild(body);
  dialog.addEventListener("keydown", (e) => { e.stopPropagation(); if (e.key === "Escape") dialog.hidden = true; });
  document.body.appendChild(dialog);

  api.phone.openOffline = open;
  api.phone.extraStudy.push({ label: "📦 Offline set", run: open });
  const card = document.getElementById("champ-home");
  if (card && saved()) {
    const button = api.button("📦 Study offline set", (e) => { e.preventDefault(); open(); }, "secondary champ-home-offline");
    button.type = "button";
    card.insertBefore(button, card.firstChild); // top: stays reachable if a load error panel shows below
  }

  api.ready(() => {
    ready = true;
    document.addEventListener("pointerdown", () => { acted = true; }, true);
    api.onRender(() => { if (acted) flush(); });
    if (!dialog.hidden) home();
  });
})();
