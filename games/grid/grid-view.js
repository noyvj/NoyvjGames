// The page scripts' view of the grid: Python writes the numbers as JSON into #grid-view-data on every redraw
// (grid_viewdata.py) and this hands each new copy to whoever asked. Actions press the page's own buttons, so every
// rule, confirmation and announcement stays in one place.
(function () {
  "use strict";
  let data = null;
  const listeners = [];

  function read() {
    const holder = document.getElementById("grid-view-data");
    if (!holder || !holder.textContent) return;
    try {
      data = JSON.parse(holder.textContent);
    } catch (error) {
      return;
    }
    listeners.forEach((listener) => listener(data));
  }

  const holder = document.getElementById("grid-view-data");
  if (holder) new MutationObserver(read).observe(holder, { childList: true, characterData: true, subtree: true });

  window.GridView = {
    get data() { return data; },
    on(listener) { listeners.push(listener); if (data) listener(data); },
    // Press one of the page's buttons; false when it is missing or disabled.
    press(id) {
      const button = document.getElementById(id);
      if (!button || button.disabled) return false;
      button.click();
      return true;
    },
    number(value) { return Math.round(value).toLocaleString("en-US"); },
    el(tag, className, text) {
      const node = document.createElement(tag);
      if (className) node.className = className;
      if (text !== undefined) node.textContent = text;
      return node;
    },
    isPc: document.documentElement.dataset.layout === "pc",
  };
  read();
})();
