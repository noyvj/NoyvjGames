// Phone night study: a switch on the Me tab that dims the farm, enlarges the question card and shows one question at a
// time with nothing else round it. Remembered on this device.
(function () {
  "use strict";
  const api = window.ChampUI;
  const KEY = "champ-night-study";
  const read = () => { try { return localStorage.getItem(KEY) === "on"; } catch (e) { return false; } };
  let on = read(), chip = null;

  function apply() {
    document.documentElement.classList.toggle("champ-night", on && window.ChampPhone.on);
    if (chip) chip.hidden = !(on && window.ChampPhone.on);
  }

  function set(value) {
    on = value;
    try { localStorage.setItem(KEY, on ? "on" : "off"); } catch (e) { /* this visit only */ }
    apply();
  }

  api.phone.extraMe.push({
    label: "🌙 Night study on / off",
    run: () => {
      set(!on);
      if (on) document.getElementById("water-next-button").click(); // straight to one question
    },
  });

  api.ready(() => {
    chip = api.button("🌙 Night study on · turn off", () => set(false), "champ-night-chip");
    chip.id = "champ-night-chip";
    document.body.appendChild(chip);
    window.ChampPhone.watch(apply);
  });
  apply();
})();
