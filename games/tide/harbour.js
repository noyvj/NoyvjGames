// Page-side helpers for the harbour panels (the panels themselves are drawn by the tide_*.py modules).
(function () {
  "use strict";

  // R4-PI-3: read the newest Wikipedia summary for a specimen jar, only when asked.
  document.addEventListener("click", async (event) => {
    const button = event.target.closest && event.target.closest("[data-wiki]");
    if (!button) return;
    const out = document.getElementById("jar-live");
    if (!out) return;
    const title = button.getAttribute("data-wiki");
    out.textContent = "Reading Wikipedia...";
    try {
      const response = await fetch("https://en.wikipedia.org/api/rest_v1/page/summary/" + encodeURIComponent(title.replace(/ /g, "_")));
      if (!response.ok) throw new Error(String(response.status));
      const body = await response.json();
      out.textContent = "Latest from Wikipedia (CC BY-SA), read just now: " + body.extract;
    } catch (error) {
      out.textContent = "Could not reach Wikipedia just now; the dated text above still applies.";
    }
  });
})();
