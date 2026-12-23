// GH-9: the autopilot's clock. Python decides how many cycles are due from the time it is given, so a tab that slept
// simply catches up on its next tick.
setInterval(() => {
  const tick = window.pyodide && window.pyodide.globals.get("autopilot_tick");
  if (tick) tick(Date.now());
}, 1000);
