// Z-3f: "Compare with the site median" under the Timeline chart. Nothing is fetched until the box is ticked. The server
// sends one line (the middle value, tick by tick, of other players' saved best sessions on normal settings); it is kept
// only while the box is ticked. canopy_ghost.py / canopy_charts.py draw it and write #site-median-note.
(function () {
  const API = "https://noyvjgames.fastapicloud.dev";
  const after = document.getElementById("ghost-note");
  if (!after) return;

  const label = document.createElement("label");
  label.className = "ghost-toggle-label";
  const box = document.createElement("input");
  box.type = "checkbox";
  box.id = "site-median-toggle";
  label.append(box, " Compare with the site median");

  const status = document.createElement("p");
  status.id = "site-median-status";
  status.className = "timeline-legend";
  status.setAttribute("role", "status");
  const note = document.createElement("p");
  note.id = "site-median-note";
  note.className = "timeline-legend ghost-note";
  note.setAttribute("role", "status");
  note.hidden = true;
  after.after(label, status, note);

  function hand(text) {
    const fn = window.pyodide.globals.get("set_site_median");
    const kept = fn(text);
    fn.destroy();
    return kept;
  }

  function give_up(message) {
    box.checked = false;
    status.textContent = message;
  }

  box.addEventListener("change", async () => {
    status.textContent = "";
    if (!window.pyodide || !window.pyodide.globals.get("set_site_median")) {
      give_up("The forest is still starting up. Try again in a moment.");
      return;
    }
    if (!box.checked) {
      hand("");
      return;
    }
    status.textContent = "Loading...";
    try {
      const res = await fetch(API + "/stats/games/canopy/ghost");
      if (!res.ok) throw new Error("status " + res.status);
      const body = await res.json();
      if (!box.checked) return; // unticked while loading
      if (body.suppressed) {
        give_up("Not enough saved best sessions yet for a site median (it needs " + Number(body.min_bucket) + " or more).");
        return;
      }
      if (!hand(JSON.stringify(body.trace))) throw new Error("unusable line");
      status.textContent = "Site median from " + Number(body.count) + " saved best sessions.";
    } catch (err) {
      give_up("The site median isn't available right now.");
    }
  });
})();
