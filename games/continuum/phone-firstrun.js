/* Continuum, phone layout -- R4-COMO-5: a first-run picker for text size and 3D detail (small, standard, large).
 * Only a new player sees it, it is a small sheet (nothing is blocked), and both choices can be changed in Settings.
 * "Standard" is the phone-friendly default already in force. Loaded before the shared last-played script, so a
 * returning player is recognised.
 */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT === "pc") return;
  const KEY = "continuum-first-run";
  const DETAIL = { small: { ratio: 1, fps: 30 }, standard: { ratio: 1.5, fps: 45 }, large: { ratio: 2, fps: 60 } };
  const TEXT = { small: 0.9, standard: 1, large: 1.2 };
  const get = (k) => { try { return localStorage.getItem(k); } catch (err) { return "blocked"; } };
  const isNew = !get(KEY) && !get("last-played:continuum") && !get("savecode:continuum") && !get("continuum-text-scale");

  function finish(card) {
    try { localStorage.setItem(KEY, "done"); } catch (err) { /* it may show again */ }
    card.remove();
  }

  function group(UI, title, name, chosen, onPick) {
    const set = UI.el("fieldset", "cx-pick");
    set.appendChild(UI.el("legend", null, title));
    ["small", "standard", "large"].forEach((value) => {
      const label = UI.el("label", "cx-pick-option");
      const input = document.createElement("input");
      input.type = "radio";
      input.name = name;
      input.value = value;
      input.checked = value === chosen;
      input.addEventListener("change", () => onPick(value));
      label.append(input, UI.el("span", null, value[0].toUpperCase() + value.slice(1)));
      set.appendChild(label);
    });
    return set;
  }

  document.addEventListener("continuum-ready", () => {
    const UI = window.ContinuumUI;
    const Phone = window.ContinuumPhone;
    if (!UI || !Phone || !isNew || !Phone.active()) return;
    const card = UI.el("div", "cx-firstrun");
    card.id = "cx-firstrun";
    card.setAttribute("role", "dialog");
    card.setAttribute("aria-label", "First-time display choices");
    card.appendChild(UI.el("h2", null, "Make it comfortable"));
    card.appendChild(group(UI, "Text size", "cx-text", "standard", (v) => window.ContinuumSettings.applyScale(TEXT[v])));
    card.appendChild(group(UI, "3D detail", "cx-detail", window.ContinuumQuality.get().detail,
      (v) => window.ContinuumQuality.set(Object.assign({ detail: v }, DETAIL[v]))));
    card.appendChild(UI.el("p", "cx-dim", "You can change both later in Settings."));
    card.appendChild(UI.button("Done", () => finish(card), "cx-firstrun-done"));
    document.body.appendChild(card);
    const sync = () => { card.hidden = !Phone.active() || Phone.tutorialOpen(); }; // the tutorial speaks first
    Phone.onChange(sync);
    sync();
  });
})();
