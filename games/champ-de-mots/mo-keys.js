// Phone keyboard: the full-screen card shrinks to the part of the screen the on-screen keyboard leaves, so the question
// and accent keys stay in view, and a Done key puts the keyboard away.
(function () {
  "use strict";
  const isText = (node) => !!node && node.tagName === "INPUT" && /^(text|search|)$/.test(node.getAttribute("type") || "");

  window.ChampUI.ready(() => {
    const root = document.documentElement;
    const done = window.ChampUI.button("Done", () => { document.activeElement.blur(); }, "champ-done");
    done.id = "champ-done-button";
    done.hidden = true;
    done.setAttribute("aria-label", "Done: close the keyboard");
    // Keep the box focused until the click itself, or the button would vanish under the finger.
    done.addEventListener("pointerdown", (e) => e.preventDefault());
    document.body.appendChild(done);

    function fit() {
      const view = window.visualViewport;
      if (!view || !window.ChampPhone.on) return;
      root.style.setProperty("--champ-view-height", view.height + "px");
      root.style.setProperty("--champ-view-top", view.offsetTop + "px");
      root.style.setProperty("--champ-keyboard", Math.max(0, window.innerHeight - view.height - view.offsetTop) + "px");
    }
    if (window.visualViewport) {
      window.visualViewport.addEventListener("resize", fit);
      window.visualViewport.addEventListener("scroll", fit);
    }
    function show(box) {
      const typing = window.ChampPhone.on && isText(box);
      done.hidden = !typing;
      root.classList.toggle("champ-typing", typing);
      if (!typing) return;
      box.setAttribute("enterkeyhint", "go");
      fit();
      // Once the keyboard has slid up, make sure the question and the box are both on screen.
      setTimeout(() => { if (document.activeElement === box) box.scrollIntoView({ block: "nearest" }); }, 300);
    }
    document.addEventListener("focusin", (e) => { if (isText(e.target)) show(e.target); });
    // Leaving a box: wait for the tap that did it to finish, or the tab bar would reappear under the finger.
    document.addEventListener("focusout", () => setTimeout(() => show(document.activeElement), 350));
    window.ChampPhone.watch(() => { fit(); show(document.activeElement); });
  });
})();
