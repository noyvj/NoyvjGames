// Phone home card: words due today, words known and the exam countdown, shown at once from the last visit's numbers
// (before the farm has loaded), then brought up to date. Nothing here needs the Python engine to appear.
(function () {
  "use strict";
  const KEY = "champ-home-summary";
  let card = null, due = null, known = null, exam = null, when = null, dismissed = false;

  const read = () => { try { return JSON.parse(localStorage.getItem(KEY) || "null"); } catch (e) { return null; } };
  const write = (info) => { try { localStorage.setItem(KEY, JSON.stringify(info)); } catch (e) { /* convenience only */ } };

  // Whole days from today (this device's date) to a YYYY-MM-DD exam date.
  function daysUntil(date) {
    const parts = /^(\d{4})-(\d\d)-(\d\d)$/.exec(date || "");
    if (!parts) return null;
    const now = new Date();
    return Math.round((Date.UTC(+parts[1], parts[2] - 1, +parts[3]) - Date.UTC(now.getFullYear(), now.getMonth(), now.getDate())) / 86400000);
  }

  function fill(info, live) {
    const days = info && daysUntil(info.exam_date);
    due.textContent = info ? String(info.due) : "–";
    known.textContent = info ? String(info.known) : "–";
    exam.textContent = days === null || days === undefined || days < 0 ? "–" : String(days);
    card.querySelector(".champ-home-exam-label").textContent = days === null || days === undefined || days < 0 ? "no exam date set" : days === 1 ? "day to the exam" : "days to the exam";
    when.textContent = live ? "Up to date." : info ? "From your last visit. Loading the farm…" : "Loading your farm…";
  }

  // Sit inside the opening screen while it is up (above its buttons), otherwise float over the loading page.
  function seat() {
    if (dismissed || !window.ChampPhone.on) { card.remove(); return; }
    const opening = document.querySelector("#opening-screen .opening-card");
    const home = opening || document.body;
    if (card.parentNode !== home) home.insertBefore(card, opening ? opening.querySelector(".opening-menu") : null);
    card.classList.toggle("champ-home--floating", !opening);
  }

  function build() {
    const el = (tag, cls, text) => {
      const node = document.createElement(tag);
      node.className = cls;
      if (text) node.textContent = text;
      return node;
    };
    card = el("aside", "champ-home");
    card.id = "champ-home";
    card.setAttribute("aria-label", "Study status");
    const row = el("div", "champ-home-row");
    const stat = (label, cls) => {
      const box = el("div", "champ-home-stat");
      const number = el("strong", "champ-home-number " + cls);
      box.appendChild(number);
      box.appendChild(el("span", cls + "-label", label));
      row.appendChild(box);
      return number;
    };
    due = stat("words due today", "champ-home-due");
    known = stat("words known", "champ-home-known");
    exam = stat("days to the exam", "champ-home-exam");
    when = el("p", "champ-home-when");
    when.setAttribute("role", "status");
    const close = el("button", "secondary champ-home-close", "Hide");
    close.type = "button";
    close.addEventListener("click", (e) => { e.preventDefault(); dismissed = true; card.remove(); });
    card.appendChild(row);
    card.appendChild(when);
    card.appendChild(close);
    fill(read(), false);
  }

  build();
  // Floating over the farm it is only a glance: the first touch anywhere else puts it away.
  document.addEventListener("pointerdown", (e) => {
    if (dismissed || !card.classList.contains("champ-home--floating") || !card.isConnected) return;
    if (card.contains(e.target) || (e.target.closest && e.target.closest("#opening-screen"))) return;
    dismissed = true;
    card.remove();
  }, true);
  new MutationObserver(seat).observe(document.body, { childList: true });
  window.ChampPhone.watch(seat);

  window.ChampUI.ready(() => {
    const update = () => {
      const info = window.ChampUI.json("desk_summary");
      write(info);
      fill(info, true);
    };
    window.ChampUI.onRender(update);
    update();
  });
})();
