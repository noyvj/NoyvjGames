/*
 * Movie shelf, the door of the 3D den (the "#den" view). This is the only den file the flat page loads: the
 * rest, and Three.js (the same copy Continuum uses), are fetched when the den is first opened. The den's
 * files and their content hashes are the <link rel="shelf-den-asset"> lines of index.html.
 */
(function () {
  "use strict";
  const Shelf = window.Shelf;
  const { el, $, button } = Shelf;
  const THREE_URL = "https://cdn.jsdelivr.net/npm/three@0.128.0/build/three.min.js";

  let loading = null, visit = 0;

  function add(tag, attrs) {
    return new Promise((resolve, reject) => {
      const node = el(tag, attrs);
      node.addEventListener("load", resolve);
      node.addEventListener("error", () => { node.remove(); reject(new Error("load")); });
      document.head.append(node);
    });
  }

  const done = new Set();
  const once = async (key, tag, attrs) => {
    if (done.has(key)) return;
    await add(tag, attrs);
    done.add(key);
  };

  function fetchDen() {
    if (loading) return loading;
    const assets = [...document.querySelectorAll('link[rel="shelf-den-asset"]')].map((l) => l.getAttribute("href"));
    loading = (async () => {
      const styles = assets.filter((a) => a.split("?")[0].endsWith(".css"));
      await Promise.all(styles.map((href) => once(href, "link", { rel: "stylesheet", href })));
      await once(THREE_URL, "script", { src: THREE_URL });
      for (const src of assets) if (!styles.includes(src)) await once(src, "script", { src });
    })();
    loading.catch(() => { loading = null; });
    return loading;
  }

  function hasWebGL() {
    try {
      const canvas = document.createElement("canvas");
      const gl = canvas.getContext("webgl2") || canvas.getContext("webgl");
      if (!gl) return false;
      const lose = gl.getExtension("WEBGL_lose_context");
      if (lose) lose.loseContext();
      return true;
    } catch (e) { return false; }
  }

  function message(text, retry) {
    $("view-den").replaceChildren(el("div", { class: "den-message" },
      el("p", { role: "status" }, text),
      el("p", {}, retry ? button("Try again", show) : null, " ",
        button("Back to the shelf", () => Shelf.show("shelf"), { class: "primary" }))));
  }

  async function show() {
    const host = $("view-den"), run = ++visit;
    document.documentElement.classList.add("den-open");
    if (!hasWebGL()) {
      message("The 3D den needs WebGL, and this browser does not have it on. Everything in the den is on the flat shelf too.");
      return;
    }
    if (!host.firstChild) message("Opening the den…");
    try { await fetchDen(); }
    catch (e) {
      if (run === visit) message("The 3D engine did not load. Check the connection and try again.", true);
      return;
    }
    if (run !== visit || Shelf.current !== "den") return;
    Shelf.den.open(host);
  }

  function leave() {
    visit += 1;
    document.documentElement.classList.remove("den-open");
    if (Shelf.den && Shelf.den.close) Shelf.den.close();
    $("view-den").replaceChildren();
  }

  Shelf.views.den = { show, refresh: () => { if (Shelf.den && Shelf.den.refresh) Shelf.den.refresh(); } };
  Shelf.listenViews.push((name) => { if (name !== "den" && document.documentElement.classList.contains("den-open")) leave(); });
})();
