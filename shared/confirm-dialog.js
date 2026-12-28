/*
 * Shared confirmation dialog — a "are you sure?" step with a persistent
 * "don't ask again" opt-out, for any action a game wants to guard against
 * an accidental click (planning/TODO.md's shared confirmation-dialog
 * goal: C14/F16/J19 all separately asked for this same shape).
 *
 * One script, included unchanged by every game via:
 *   <script src="../../shared/confirm-dialog.js"></script>
 * then, wherever a game currently does:
 *   button.addEventListener("click", () => pythonHandler());
 * wrap the call instead:
 *   button.addEventListener("click", () => {
 *     ConfirmDialog.ask({
 *       id: "gamename-some-action",   // unique per action, used as the
 *                                     // localStorage key for "don't ask
 *                                     // again" — pick something that
 *                                     // won't collide with another
 *                                     // game's or action's id
 *       message: "Retire the last Coal Plant? You can't undo this.",
 *       confirmLabel: "Retire it",   // optional, defaults to "Confirm"
 *       cancelLabel: "Cancel",       // optional
 *       allowSkip: true,             // optional; false hides "don't ask
 *                                    // again" for a destructive action
 *       onConfirm: () => pythonHandler(),
 *     });
 *   });
 *
 * If the player has already checked "don't ask again" for this exact
 * `id`, onConfirm() fires immediately with no dialog shown at all — the
 * whole point of the opt-out. That choice is per-browser (localStorage),
 * matching every other per-browser-only preference on this site (text
 * -scale, reduced-motion, personal-best stats) rather than being part of
 * portable save state.
 *
 * This file owns its own modal markup/styling (injected once, reused for
 * every ask() call) so a game integrating it needs zero new CSS of its
 * own — same self-contained-styling approach save-widget.js already uses.
 * Deliberately NOT a native browser confirm()/alert(): those block the
 * whole page (including Pyodide's event loop) and can't carry a "don't
 * ask again" checkbox or this site's own visual language.
 *
 * The <script> tag above is meant to sit in <head> unmodified, alongside
 * this hub's other un-deferred shared scripts (tutorial.js, mobile-hud.js,
 * mobile-dock.js) -- so the actual overlay DOM is built lazily, on the
 * first real ask()/resetSkip() call, rather than eagerly at script-load
 * time when <body> doesn't exist yet.
 */
(function () {
  if (window.ConfirmDialog) return;   // a second copy would only replace a working one
  const STORAGE_PREFIX = "confirm-dialog:skip:";

  // Z-13: the words in this dialog come from shared/i18n.js when it is on the page and a language other
  // than English is chosen; the English text passed here is the default and the fallback.
  function tr(key, english, vars) {
    const i18n = window.NoyvjI18n;
    if (i18n) return i18n.t(key, english, vars);
    return vars ? english.replace(/\{(\w+)\}/g, (m, name) => (name in vars ? String(vars[name]) : m)) : english;
  }

  // Storage can throw (blocked site data). A blocked read means "no skip flag", a blocked write
  // just means the opt-out is not remembered: the guarded action itself must still go ahead.
  function lsGet(key) { try { return localStorage.getItem(key); } catch (err) { return null; } }
  function lsSet(key, value) { try { localStorage.setItem(key, value); } catch (err) { /* not remembered */ } }
  function lsRemove(key) { try { localStorage.removeItem(key); } catch (err) { /* nothing to forget */ } }

  // Injected on the first real use, not while <head> is still parsing: most page loads never ask.
  function injectStyles() {
    if (document.getElementById("confirm-dialog-styles")) return;
    const style = document.createElement("style");
    style.id = "confirm-dialog-styles";
    style.textContent = `
      #confirm-dialog-overlay {
        position: fixed;
        inset: 0;
        z-index: 10000;
        background: rgba(6, 7, 12, 0.72);
        display: flex;
        align-items: center;
        justify-content: center;
        padding: 16px;
        font-family: system-ui, -apple-system, sans-serif;
      }
      #confirm-dialog-overlay[hidden] { display: none !important; }
      #confirm-dialog-skip-row[hidden] { display: none !important; }
      #confirm-dialog-box {
        background: #14161f;
        border: 1px solid rgba(140, 160, 255, 0.18);
        border-radius: 12px;
        padding: 20px;
        max-width: 360px;
        width: 100%;
        box-shadow: 0 12px 32px rgba(0, 0, 0, 0.5);
        color: #eaeaf0;
      }
      #confirm-dialog-message {
        margin: 0 0 14px;
        font-size: 0.92rem;
        line-height: 1.4;
      }
      #confirm-dialog-skip-row {
        display: flex;
        align-items: center;
        gap: 8px;
        margin-bottom: 16px;
        font-size: 0.8rem;
        color: #b9bec9;
      }
      #confirm-dialog-skip-row input { margin: 0; }
      #confirm-dialog-actions {
        display: flex;
        gap: 10px;
        justify-content: flex-end;
      }
      #confirm-dialog-actions button {
        border: none;
        border-radius: 8px;
        padding: 0.55rem 1rem;
        font-size: 0.85rem;
        font-weight: 600;
        cursor: pointer;
        font-family: inherit;
      }
      #confirm-dialog-cancel { background: #2a3a4c; color: #eaeaf0; }
      #confirm-dialog-confirm { background: #d1483c; color: white; }
    `;
    document.head.appendChild(style);
  }

  // The tag sits in <head>, so this runs before <body> exists: building the overlay here threw on
  // document.body and killed the whole dialog. The DOM is built lazily in ensureBuilt(), on the
  // first ask()/resetSkip().
  let overlay = null;
  let messageEl = null;
  let skipCheckbox = null;
  let cancelButton = null;
  let confirmButton = null;

  // Set fresh on every ask() call so cancelButton/confirmButton's click
  // handlers always act on the CURRENT request, not a stale one from an
  // earlier ask() -- only one dialog is ever open at a time, so reusing
  // one overlay/one set of buttons is simpler than creating a new DOM
  // subtree per call.
  let pendingId = null;
  let pendingOnConfirm = null;
  let returnTo = null; // what had the keyboard before the dialog opened

  function close() {
    const inside = overlay.contains(document.activeElement) || document.activeElement === document.body;
    overlay.hidden = true;
    pendingId = null;
    pendingOnConfirm = null;
    // Hand the keyboard back, so Enter/Space and a board's own shortcuts act where they did before.
    if (inside && returnTo && returnTo !== document.body && returnTo.isConnected && returnTo.focus) {
      returnTo.focus({ preventScroll: true });
    } else if (overlay.contains(document.activeElement)) {
      document.activeElement.blur(); // nothing to hand back to: do not leave the keyboard on a hidden button
    }
    returnTo = null;
  }

  function ensureBuilt() {
    if (overlay) return;
    injectStyles();

    overlay = document.getElementById("confirm-dialog-overlay");
    if (!overlay) {
      overlay = document.createElement("div");
      overlay.id = "confirm-dialog-overlay";
      overlay.hidden = true;
      overlay.innerHTML = `
        <div id="confirm-dialog-box" role="alertdialog" aria-modal="true">
          <p id="confirm-dialog-message"></p>
          <label id="confirm-dialog-skip-row">
            <input type="checkbox" id="confirm-dialog-skip-checkbox">
            Don't ask me again for this
          </label>
          <div id="confirm-dialog-actions">
            <button type="button" id="confirm-dialog-cancel">Cancel</button>
            <button type="button" id="confirm-dialog-confirm">Confirm</button>
          </div>
        </div>
      `;
      document.body.appendChild(overlay);
    }

    messageEl = overlay.querySelector("#confirm-dialog-message");
    skipCheckbox = overlay.querySelector("#confirm-dialog-skip-checkbox");
    cancelButton = overlay.querySelector("#confirm-dialog-cancel");
    confirmButton = overlay.querySelector("#confirm-dialog-confirm");

    // data-testid hooks for automated tests (convention in planning/game-template.md, Z-30).
    // Set here rather than in the template so a game that ships its own overlay markup gets them too.
    [[overlay, "confirm-dialog"], [overlay.querySelector("#confirm-dialog-box"), "confirm-dialog-box"],
      [messageEl, "confirm-dialog-message"], [skipCheckbox, "confirm-dialog-skip"],
      [cancelButton, "confirm-dialog-cancel"], [confirmButton, "confirm-dialog-confirm"]]
      .forEach(([el, id]) => { if (el && !el.hasAttribute("data-testid")) el.setAttribute("data-testid", id); });

    cancelButton.addEventListener("click", close);
    // Keys pressed in the dialog are the dialog's own: the game behind must not act on them,
    // and Tab stays among its controls.
    overlay.addEventListener("keydown", (event) => {
      if (overlay.hidden) return;
      event.stopPropagation();
      if (event.key !== "Tab") return;
      const stops = [skipCheckbox, cancelButton, confirmButton].filter((el) => !el.closest("[hidden]"));
      const next = stops.indexOf(document.activeElement) + (event.shiftKey ? -1 : 1);
      event.preventDefault();
      stops[(next + stops.length) % stops.length].focus();
    });
    // Escape is Cancel. Capture phase, and the key goes no further, so a game's own Escape handler
    // does not also close whatever sits behind the dialog.
    window.addEventListener("keydown", (event) => {
      if (overlay.hidden || (event.key !== "Escape" && event.key !== "Esc")) return;
      event.preventDefault();
      event.stopImmediatePropagation();
      close();
    }, true);
    overlay.addEventListener("click", (event) => {
      if (event.target === overlay) close(); // click on the dim backdrop
    });
    confirmButton.addEventListener("click", () => {
      if (pendingId && skipCheckbox.checked && !skipCheckbox.closest('#confirm-dialog-skip-row').hidden) {
        lsSet(STORAGE_PREFIX + pendingId, "true");
      }
      const onConfirm = pendingOnConfirm;
      close();
      if (onConfirm) onConfirm();
    });
  }

  window.ConfirmDialog = {
    // `allowSkip: false` (default true) hides the "don't ask again" checkbox
    // and ignores any stored skip flag for this id -- for a rare, destructive
    // action (e.g. Trade Empire's "found a new corporation" reset) that must
    // always be confirmed.
    ask({ id, message, confirmLabel, cancelLabel, onConfirm, allowSkip = true }) {
      if (!id) {
        console.error("ConfirmDialog.ask() requires a unique `id`");
        return;
      }
      if (allowSkip && lsGet(STORAGE_PREFIX + id) === "true") {
        if (onConfirm) onConfirm();
        return;
      }
      ensureBuilt();
      if (overlay.hidden) returnTo = document.activeElement;
      pendingId = id;
      pendingOnConfirm = onConfirm;
      messageEl.textContent = message || tr("confirm.areYouSure", "Are you sure?");
      confirmButton.textContent = confirmLabel || tr("confirm.confirm", "Confirm");
      cancelButton.textContent = cancelLabel || tr("confirm.cancel", "Cancel");
      skipCheckbox.checked = false;
      const skipRow = overlay.querySelector("#confirm-dialog-skip-row");
      if (skipRow) {
        skipRow.hidden = !allowSkip;
        // The label's own text sits after the checkbox; keep the markup's English until a translation exists.
        const skipText = skipRow.lastChild;
        if (skipText && skipText.nodeType === 3) {
          if (skipText.__english === undefined) skipText.__english = skipText.textContent;
          const english = skipText.__english.trim();
          const label = tr("confirm.skip", "Don't ask me again for this");
          skipText.textContent = label === english ? skipText.__english : "\n            " + label + "\n          ";
        }
      }
      overlay.hidden = false;
      // Cancel takes the keyboard. Inside a keydown that waits a tick, or the same Enter would press it.
      const takeFocus = () => { if (!overlay.hidden) cancelButton.focus({ preventScroll: true }); };
      if (window.event && window.event.type === "keydown") setTimeout(takeFocus, 0);
      else takeFocus();
    },

    // Lets a settings/reset UI clear a specific "don't ask again" flag,
    // or every one this module has ever set, without a player needing to
    // know the exact localStorage key shape.
    resetSkip(id) {
      if (id) {
        lsRemove(STORAGE_PREFIX + id);
        return;
      }
      try {
        Object.keys(localStorage)
          .filter((key) => key.startsWith(STORAGE_PREFIX))
          .forEach((key) => lsRemove(key));
      } catch (err) { /* storage blocked: no flags to clear */ }
    },
  };
})();
