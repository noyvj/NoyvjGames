/*
 * Hub weekly challenge card (TODO Z-6), loaded on index.html after hub-today.js.
 *
 * One calm card just under the Today strip: this week's game and rule, how to tell it is done, about how long it takes and
 * what this device has done with it (not taken on, taken on, done). The pick comes from shared/weekly-schedule.json through
 * shared/weekly.js (which this file loads itself, so the hub page needs only this one script tag): a pure function of the
 * UTC date, the same for everybody. The device record is localStorage["noyvj-weekly-v1"], written by the games' own cards and
 * only read here. There is no streak and no word about a missed week; if the schedule cannot be read the card stays away.
 *
 * It styles itself (one injected <style>), so the hub's style.css is untouched. ?event-date=YYYY-MM-DD overrides today.
 * window.HubWeekly: render(), cardModel(week, nextWeek, state, names) (the pure text the card shows).
 */
(function () {
  "use strict";

  const SCRIPT = document.currentScript;
  const WEEKLY_SRC = (SCRIPT && SCRIPT.src ? SCRIPT.src.replace(/hub-weekly\.js(\?.*)?$/, "") : "") + "shared/weekly.js";

  const CSS = `
    .weekly-card { max-width: 72rem; margin: 0 auto 1rem; padding: 0.85rem 1rem; box-sizing: border-box; border: 1px solid rgba(140, 160, 255, 0.28);
      border-radius: 14px; background: rgba(12, 16, 34, 0.55); text-align: left; font-size: 0.88rem; line-height: 1.5; }
    .weekly-card[hidden] { display: none !important; }
    .weekly-heading { margin: 0 0 0.45rem; font-size: 0.95rem; letter-spacing: 0.08em; font-weight: 600; }
    .weekly-week { font-size: 0.8rem; font-weight: 400; opacity: 0.75; letter-spacing: 0.02em; margin-left: 0.4rem; }
    .weekly-title { margin: 0 0 0.3rem; font-weight: 600; }
    .weekly-card p { margin: 0 0 0.4rem; overflow-wrap: anywhere; }
    .weekly-meta { font-size: 0.8rem; opacity: 0.85; }
    .weekly-state { font-weight: 600; }
    .weekly-actions { margin: 0.5rem 0 0.2rem; }
    .weekly-play { display: inline-flex; align-items: center; justify-content: center; min-height: 44px; min-width: 44px; padding: 0.4rem 1rem; box-sizing: border-box;
      border: 1px solid rgba(140, 160, 255, 0.55); border-radius: 10px; background: rgba(58, 78, 168, 0.55); color: #eef0ff; font-weight: 600; text-decoration: none; }
    .weekly-play:focus-visible { outline: 3px solid #ffd666; outline-offset: 2px; }
    html[data-theme="light"] .weekly-card { background: rgba(255, 255, 255, 0.85); border-color: rgba(70, 95, 170, 0.3); }
    html[data-theme="light"] .weekly-play { background: #dfe7ff; color: #1b2340; border-color: rgba(70, 95, 170, 0.6); }
    html[data-theme="light"] .weekly-play:focus-visible { outline-color: #8a4b00; }
    @media (max-width: 600px) { .weekly-card { margin-left: 1rem; margin-right: 1rem; padding: 0.85rem 0.9rem; } }
  `;

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function gameNames() {
    const names = {};
    document.querySelectorAll(".title-card").forEach((card) => {
      const w = card.querySelector(".review-widget");
      const n = card.querySelector(".title-card-name");
      if (w && n && w.dataset.gameSlug) names[w.dataset.gameSlug] = n.textContent.trim();
    });
    return names;
  }
  function nameOf(slug, names) {
    return names[slug] || slug.split("-").map((p) => p.charAt(0).toUpperCase() + p.slice(1)).join(" ");
  }
  function shortDate(iso) {
    return new Date(iso + "T00:00:00Z").toLocaleDateString(undefined, { day: "numeric", month: "short", timeZone: "UTC" });
  }
  function duration(minutes) {
    return minutes >= 60 ? (minutes % 60 ? (minutes / 60).toFixed(1) : String(minutes / 60)) + (minutes > 60 ? " hours" : " hour") : minutes + " minutes";
  }

  /** The words on the card, as plain data (so a test can pin them). `state` is { accepted, done } on this device. */
  function cardModel(week, nextWeek, state, names) {
    names = names || {};
    const game = nameOf(week.game, names);
    let status;
    if (state.done) status = "✓ Done this week on this device. Well played.";
    else if (state.accepted) status = "Taken on. Open " + game + " to see how it is going.";
    else status = "Not taken on yet. Open " + game + " and tap “Take it on” on its card whenever you like, or skip it; nothing depends on it.";
    return {
      heading: "This week’s challenge",
      range: shortDate(week.start) + " to " + shortDate(week.end) + " (UTC)",
      title: week.title,
      rules: week.rules,
      doneWhen: "Done when: " + week.done_when,
      meta: "In " + game + ". About " + duration(week.minutes) + ", this week only. Nothing is timed and nothing is lost.",
      status,
      play: "Play " + game,
      href: "games/" + week.game + "/index.html",
      next: nextWeek ? "Next week: " + nameOf(nextWeek.game, names) + ", " + nextWeek.title.replace(/^[^:]+:\s*/, "") + "." : "",
    };
  }

  function ensureStyles() {
    if (document.getElementById("hub-weekly-styles")) return;
    const style = el("style");
    style.id = "hub-weekly-styles";
    style.textContent = CSS;
    document.head.appendChild(style);
  }

  function ensureCard() {
    let card = document.getElementById("weekly-card");
    if (card) return card;
    const anchor = document.getElementById("today-strip");
    if (!anchor || !anchor.parentNode) return null;
    card = el("section", "weekly-card");
    card.id = "weekly-card";
    card.setAttribute("aria-labelledby", "weekly-heading");
    card.tabIndex = -1;
    card.hidden = true;
    anchor.parentNode.insertBefore(card, anchor.nextSibling);
    return card;
  }

  function render() {
    const W = window.NoyvjWeekly;
    const card = ensureCard();
    if (!card) return;
    const week = W ? W.current() : null;
    if (!week) { card.hidden = true; return; }
    ensureStyles();
    const model = cardModel(week, W.next(W.currentSchedule(), W.utcToday()), W.state(week), gameNames());
    card.textContent = "";
    const heading = el("h2", "weekly-heading", model.heading);
    heading.id = "weekly-heading";
    heading.appendChild(el("span", "weekly-week", model.range));
    card.appendChild(heading);
    card.appendChild(el("p", "weekly-title", model.title));
    card.appendChild(el("p", "", model.rules));
    card.appendChild(el("p", "weekly-meta", model.doneWhen));
    card.appendChild(el("p", "weekly-meta", model.meta));
    const status = el("p", "weekly-state", model.status);
    status.setAttribute("role", "status");
    card.appendChild(status);
    const actions = el("p", "weekly-actions");
    const play = el("a", "weekly-play", model.play);
    play.href = model.href;
    actions.appendChild(play);
    card.appendChild(actions);
    if (model.next) card.appendChild(el("p", "weekly-meta", model.next));
    card.hidden = false;
    window.dispatchEvent(new CustomEvent("hub-weekly-rendered"));
  }

  function whenLoaded(callback) {
    if (window.NoyvjWeekly) { callback(); return; }
    const tag = document.createElement("script");
    tag.src = WEEKLY_SRC;
    tag.onload = callback;
    tag.onerror = () => {};
    document.head.appendChild(tag);
  }

  window.HubWeekly = { render, cardModel };

  function start() {
    whenLoaded(() => {
      window.NoyvjWeekly.load().then(render);
      document.addEventListener("noyvj-weekly-change", render);
      window.addEventListener("storage", (ev) => { if (ev.key === window.NoyvjWeekly.KEY) render(); });
      document.addEventListener("visibilitychange", () => { if (!document.hidden) render(); });
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
