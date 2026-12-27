/*
 * R4-PW-4: finds. A find is a name for an unusual way of playing, noticed from the game's own get_state(): closing a
 * loop without ever trading, say. Finds are kept on this device (pw "finds"), listed in the game's Tools and on your
 * corner, and can be switched off. They score nothing and nothing is required of them.
 *
 *   NoyvjFinds.RULES                 {slug: [{id, name, what, test(state)}]}
 *   NoyvjFinds.check(slug, state)    ids whose test holds for that state
 *   NoyvjFinds.found(slug)           ids kept on this device
 *   NoyvjFinds.keep(slug, ids)       returns the ids that were new
 */
(function () {
  "use strict";
  const pw = window.NoyvjPW;
  if (!pw || window.NoyvjFinds) return;

  const num = (v) => (typeof v === "number" && Number.isFinite(v) ? v : 0);
  const closed = (s) => num(s.first_loop_closed_cycle) > 0;
  const noTrade = (s) => !num(s.trade_link_investment) && !num(s.regional_trade_investment) && !num(s.overseas_trade_investment);
  const built = (s, type) => num(s.cumulative_built && s.cumulative_built[type]);
  const clean = (s) => s.renewable_50_reached === true;

  const RULES = {
    loop: [
      { id: "local-loop", name: "Local loop", what: "Closed the loop without any trade.", test: (s) => closed(s) && noTrade(s) },
      { id: "one-lever", name: "One lever", what: "Closed the loop putting money into only one kind of circularity.",
        test: (s) => closed(s) && Object.values(s.circularity_investment || {}).filter((n) => num(n) > 0).length === 1 },
      { id: "open-hand", name: "Open hand", what: "Closed the loop and gave surplus away.", test: (s) => closed(s) && num(s.lifetime_pool_donated) > 0 },
    ],
    grid: [
      { id: "sun-and-wind", name: "Sun and wind", what: "Went half clean with no nuclear and no hydro.",
        test: (s) => clean(s) && !built(s, "nuclear") && !built(s, "hydro") },
      { id: "no-batteries", name: "No batteries", what: "Went half clean without building storage.", test: (s) => clean(s) && !built(s, "battery") },
      { id: "no-spanner", name: "Untouched spanner", what: "Went half clean without one maintenance visit.",
        test: (s) => clean(s) && s.maintenance_actions_count === 0 },
    ],
    canopy: [
      { id: "left-to-itself", name: "Left to itself", what: "Earned well without replanting a single plot.",
        test: (s) => num(s.total_income) >= 500 && s.total_replants === 0 },
      { id: "open-door", name: "Open door", what: "Said yes three times or more and never said no.",
        test: (s) => num(s.stakeholder_grants_count) >= 3 && s.stakeholder_declines_count === 0 },
    ],
    tide: [
      { id: "open-shore", name: "Open shore", what: "Fifteen seasons without building any defence.",
        test: (s) => num(s.season) >= 15 && s.capacity && s.capacity.adaptation === 0 },
      { id: "quiet-harbour", name: "Quiet harbour", what: "Fifteen seasons with a very small fleet.",
        test: (s) => num(s.season) >= 15 && s.capacity && num(s.capacity.output) <= 2 },
    ],
    herd: [
      { id: "old-breeds", name: "Old breeds", what: "Certified without any genetics programme.",
        test: (s) => s.certified === true && !num(s.genetics_active) },
      { id: "cattle-only", name: "Just the cows", what: "Certified without ever keeping poultry.",
        test: (s) => s.certified === true && !num(s.poultry_size) },
      { id: "no-pivot", name: "No pivot", what: "Certified without moving into plant foods.",
        test: (s) => s.certified === true && !num(s.plant_pivot_investment) },
    ],
  };

  function check(slug, state) {
    if (!state || typeof state !== "object" || !RULES[slug]) return [];
    return RULES[slug].filter((rule) => { try { return Boolean(rule.test(state)); } catch (e) { return false; } }).map((r) => r.id);
  }

  const all = () => { const v = pw.get("finds", {}); return v && typeof v === "object" ? v : {}; };
  const found = (slug) => (Array.isArray(all()[slug]) ? all()[slug] : []);
  function keep(slug, ids) {
    const have = found(slug);
    const fresh = ids.filter((id) => have.indexOf(id) < 0);
    if (fresh.length) pw.set("finds", Object.assign(all(), { [slug]: have.concat(fresh) }));
    return fresh;
  }

  window.NoyvjFinds = { RULES, check, found, keep };

  // ---- inside a game -------------------------------------------------------------------------------------------
  const extras = window.NoyvjExtras;
  if (!extras || !RULES[extras.slug]) return;
  const slug = extras.slug;
  const on = () => pw.get("finds-on", true);

  function look() {
    if (!on()) return;
    const state = window.NoyvjRuns && window.NoyvjRuns.state();
    const fresh = keep(slug, check(slug, state));
    if (!fresh.length) return;
    const names = RULES[slug].filter((r) => fresh.indexOf(r.id) >= 0).map((r) => r.name);
    pw.notice("find", { heading: names.length > 1 ? "New finds" : "New find", text: names.join(", ") + ". It is listed under Tools." });
  }
  let queued = null;
  const soon = () => { if (!queued) queued = setTimeout(() => { queued = null; look(); }, 2500); };
  document.addEventListener("click", soon, true);
  document.addEventListener("keyup", soon, true);
  window.NoyvjFinds.look = look;

  function open() {
    const dialog = extras.dialog("Finds");
    const mine = found(slug);
    dialog.body.appendChild(pw.el("p", {}, `Unusual ways of playing that this game notices. ${mine.length} of ${RULES[slug].length} found.`));
    const list = pw.el("ul", { class: "noyvj-finds" });
    RULES[slug].forEach((rule) => {
      const got = mine.indexOf(rule.id) >= 0;
      const item = pw.el("li", { "data-find": rule.id }, got ? `${rule.name}: ${rule.what}` : "Not found yet. ");
      if (!got) {
        const hint = pw.el("button", { type: "button" }, "Show what it takes");
        hint.addEventListener("click", () => { item.textContent = `Not found yet: ${rule.what}`; });
        item.appendChild(hint);
      }
      list.appendChild(item);
    });
    dialog.body.appendChild(list);
  }
  extras.tool({ id: "finds", label: "Finds", order: 46, run: open });
  extras.toggle({ id: "finds-notice", label: "Notice unusual ways of playing", order: 74, key: "pw-finds-on", fallback: true });
})();
