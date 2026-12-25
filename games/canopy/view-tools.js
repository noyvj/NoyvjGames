/* R4-CA-10: "Tree ages" tints every plot by how old its trees are and prints the age (seasons stood). */
(function () {
  "use strict";
  const panel = document.getElementById("action-panel");
  if (!panel || !window.pyodide || document.getElementById("age-toggle")) return;
  const call = (name, ...args) => {
    const fn = window.pyodide.globals.get(name);
    if (!fn) return null;
    const out = fn(...args);
    fn.destroy();
    return out;
  };
  const button = document.createElement("button");
  button.type = "button";
  button.id = "age-toggle";
  button.className = "secondary view-toggle";
  button.textContent = "Tree ages";
  button.title = "Tint each plot by how old its trees are and print the age in seasons";
  button.setAttribute("aria-pressed", String(!!call("age_overlay_on")));
  button.addEventListener("click", () => {
    const on = button.getAttribute("aria-pressed") !== "true";
    call("set_age_overlay", on);
    button.setAttribute("aria-pressed", String(on));
  });
  panel.appendChild(button);
})();
