// Desktop page only. R4-GRPC-7: a bottom bar of F1 to F8 keys that works by key or by click.
(function () {
  "use strict";
  const View = window.GridView;
  const game = document.getElementById("game");
  if (!View || !View.isPc || !game) return;

  // A window's own toggle button opens and closes it.
  const toggle = (buttonId) => () => View.press(buttonId);

  function picked() {
    const plants = window.GridPcPlants;
    return plants && plants.selected;
  }

  function withPicked(action) {
    return () => {
      const type = picked();
      if (type) View.press(`${type}-${action}-button`);
      else say("Pick a plant first: press 1 to 7, or click a plant's name.");
    };
  }

  function showChart() {
    const panel = document.getElementById("supplychart-panel");
    panel.open = true;
    panel.scrollIntoView({ block: "nearest" });
    panel.querySelector("summary").focus({ preventScroll: true });
  }

  const actions = [
    { key: "F3", label: "Build", run: withPicked("build") },
    { key: "F4", label: "Retire", run: withPicked("retire") },
    { key: "F5", label: "Chart", run: showChart },
    { key: "F6", label: "Weather", run: toggle("weather-log-toggle-button") },
    { key: "F7", label: "Career", run: toggle("career-toggle-button") },
    { key: "F8", label: "Advance", run: () => View.press("advance-round-button") },
  ];

  // R4-GRPC-8: the wide Plan Table window (a click anywhere on a row builds one of that plant).
  const planWindow = document.getElementById.bind(document, "pc-plantable-panel");
  const planButton = View.el("button", "secondary pc-fkey", "📋 Plan table");
  planButton.type = "button";
  planButton.id = "pc-plan-open";
  planButton.addEventListener("click", () => {
    const panel = planWindow();
    if (panel) panel.hidden = !panel.hidden;
  });

  const extras = [];
  const bar = View.el("nav", "pc-fkeys");
  bar.id = "pc-fkeys";
  bar.setAttribute("aria-label", "Function keys");
  const note = View.el("span", "pc-fkeys-note");
  note.setAttribute("role", "status");
  let noteTimer = null;

  function say(text) {
    note.textContent = text;
    clearTimeout(noteTimer);
    noteTimer = setTimeout(() => { note.textContent = ""; }, 5000);
  }

  function button(action) {
    const node = View.el("button", "secondary pc-fkey");
    node.type = "button";
    node.id = `pc-fkey-${action.key.toLowerCase()}`;
    node.append(View.el("kbd", null, action.key), View.el("span", null, action.label));
    node.addEventListener("click", (event) => action.run(event));
    return node;
  }

  function render() {
    actions.sort((a, b) => a.key.localeCompare(b.key));
    bar.replaceChildren(...actions.map(button), ...extras, note);
  }
  extras.push(planButton);
  render();
  game.appendChild(bar);

  const planBody = document.getElementById("plan-body");
  const planDetails = document.getElementById("plan-table");
  if (planBody && planDetails) {
    planDetails.open = true; // in its own window the table needs no fold-away heading
    planBody.addEventListener("click", (event) => {
      if (event.target.closest("button")) return; // the row's own Build button already builds
      const item = event.target.closest("tr");
      const build = item && item.querySelector(".plan-build");
      if (build && !build.disabled) build.click();
    });
  }

  document.addEventListener("keydown", (event) => {
    if (event.ctrlKey || event.metaKey || event.altKey) return;
    const action = actions.find((item) => item.key === event.key);
    if (!action) return;
    // A confirm dialog or the opening screen keeps the board still.
    if (document.querySelector('[aria-modal="true"]:not([hidden]), #confirm-dialog-overlay:not([hidden])')) return;
    event.preventDefault();
    if (!event.repeat) action.run(event);
  });

  window.GridPcKeys = {
    say,
    add(action) { actions.push(action); render(); },
    extra(node) { extras.push(node); render(); },
  };
})();
