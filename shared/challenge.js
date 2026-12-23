/*
 * Shared challenge links (TODO Z-2): "beat my score on this seed".
 *
 *   <script src="../../shared/challenge.js" data-game-id="signal"></script>
 *
 *   const dare = NoyvjChallenge.init({
 *     game: "signal", order: "asc",            // "asc": lower score is better
 *     unit: "pings", unitOne: "ping",
 *     banner: element,                         // shows "beat 4 pings" when the page was opened from a link
 *     slot: element,                           // inside the end-of-run panel
 *   });
 *   if (dare.challenge) openSeed(dare.challenge.seed);      // the game opens the seed itself
 *   dare.result({ seed, won: true, score: 3 });             // whenever a finished run is on screen; null clears
 *
 * The link alone carries the seed and the score to beat (?challenge=SEED&beat=N), so it works signed
 * out and with no server. Only if the player ticks the box is it also stored (POST /challenges), which
 * adds &c=CODE, shows the dare on their friends' Friends page and tells them who beat it. A recipient's
 * score is sent only when they press "Send my result". Opening a link with a code only reads the stored
 * challenge. A missing or
 * older server leaves the plain link working. All text is written with textContent.
 *
 * Also: NoyvjChallenge.read(search) -> {seed, beat, code} or null, and
 * NoyvjChallenge.link({base, seed, score, code}) -> the URL string.
 */
(function () {
  "use strict";
  if (window.NoyvjChallenge) return;

  const API_BASE = "https://noyvjgames.fastapicloud.dev";
  const SEED_RE = /^[A-Za-z0-9:_-]{1,64}$/;
  const CODE_RE = /^[A-Za-z0-9_-]{8,24}$/;
  const SCRIPT = document.currentScript;
  const DEFAULT_GAME = (SCRIPT && SCRIPT.dataset.gameId) || "";

  function token() { try { return localStorage.getItem("hub_bearer_token"); } catch (e) { return null; } }

  function read(search) {
    let params;
    try { params = new URLSearchParams(search === undefined ? location.search : search); } catch (e) { return null; }
    const seed = params.get("challenge") || "";
    const beat = Number(params.get("beat"));
    if (!SEED_RE.test(seed) || params.get("beat") === null || !Number.isFinite(beat) || beat < 0 || beat > 1e9) return null;
    const code = params.get("c") || "";
    return { seed, beat, code: CODE_RE.test(code) ? code : null };
  }

  // The link always points at the game's Classic page (the Desktop choice redirects from there), and
  // "#play" skips the opening screen.
  function link(opts) {
    const base = opts.base || (location.origin + location.pathname.replace(/pc\.html$/, "index.html"));
    const params = new URLSearchParams({ challenge: opts.seed, beat: String(opts.score) });
    if (opts.code) params.set("c", opts.code);
    return base + "?" + params.toString() + "#play";
  }

  async function api(method, path, body) {
    const headers = {};
    if (token()) headers.Authorization = "Bearer " + token();
    if (body) headers["Content-Type"] = "application/json";
    try {
      const res = await fetch(API_BASE + path, { method, headers, cache: "no-store", body: body ? JSON.stringify(body) : undefined });
      let data = null;
      try { data = await res.json(); } catch (e) { data = null; }
      return { ok: res.ok, status: res.status, data };
    } catch (e) {
      return { ok: false, status: 0, data: null };
    }
  }

  function injectStyles() {
    if (document.getElementById("noyvj-challenge-styles")) return;
    const style = document.createElement("style");
    style.id = "noyvj-challenge-styles";
    style.textContent = [
      ".nc-box { border: 1px dashed currentColor; border-radius: 10px; padding: 0.5rem 0.75rem; margin: 0.5rem auto; max-width: 34rem;",
      "  box-sizing: border-box; width: 100%; text-align: left; font-size: 0.9rem; line-height: 1.4; overflow-wrap: anywhere; }",
      ".nc-box[hidden] { display: none !important; }",
      ".nc-box p { margin: 0.25rem 0; }",
      ".nc-box label { display: flex; gap: 0.5rem; align-items: center; min-height: 44px; cursor: pointer; }",
      ".nc-box input[type=checkbox] { flex: none; width: 1.3rem; height: 1.3rem; margin: 0; }",
      ".nc-box input[type=text] { width: 100%; min-width: 0; min-height: 44px; box-sizing: border-box; font: inherit; font-size: 0.8rem;",
      "  color: inherit; background: transparent; border: 1px solid currentColor; border-radius: 8px; padding: 0 0.5rem; }",
      ".nc-button { min-height: 44px; padding: 0 1rem; margin: 0.25rem 0; font: inherit; color: inherit; background: transparent;",
      "  border: 1px solid currentColor; border-radius: 8px; cursor: pointer; width: auto; }",
      ".nc-row { display: flex; gap: 0.5rem; align-items: center; justify-content: space-between; }",
      ".nc-row .nc-button { flex: none; }",
    ].join("\n");
    document.head.appendChild(style);
  }

  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function button(text, onClick) {
    const b = el("button", "nc-button", text);
    b.type = "button";
    b.addEventListener("click", onClick);
    return b;
  }

  function copy(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(text).then(() => true, () => false);
    }
    return Promise.resolve(false);
  }

  function init(options) {
    const game = options.game || DEFAULT_GAME;
    const order = options.order === "asc" ? "asc" : "desc";
    const unit = options.unit || "points";
    const unitOne = options.unitOne || unit;
    const bannerEl = options.banner || null;
    const slot = options.slot || null;
    const challenge = read();
    let from = null;
    let canAnswer = true;
    let shownKey = "";
    let last = null;
    injectStyles();

    const amount = (n) => n + " " + (n === 1 ? unitOne : unit);
    const beats = (mine, target) => (order === "asc" ? mine < target : mine > target);

    function drawBanner() {
      if (!bannerEl || !challenge) return;
      bannerEl.textContent = "";
      bannerEl.classList.add("nc-box");
      bannerEl.setAttribute("role", "status");
      const row = el("div", "nc-row");
      row.append(el("span", "", (from ? from + " challenged you" : "Challenge") + ": beat " + amount(challenge.beat) + " on this puzzle."));
      row.append(button("Hide", () => { bannerEl.hidden = true; }));
      bannerEl.append(row);
      bannerEl.hidden = false;
    }

    async function lookUp() {
      if (!challenge || !challenge.code) return;
      const res = await api("GET", "/challenges/" + encodeURIComponent(challenge.code));
      const data = res.ok && res.data;
      if (!data || data.game !== game || data.seed !== challenge.seed) {
        challenge.code = null;               // unknown, deleted or an older server: the plain link still counts
      } else {
        challenge.beat = data.score;
        from = typeof data.from === "string" ? data.from : null;
        canAnswer = Boolean(data.can_answer);
        if (!bannerEl.hidden) drawBanner();
      }
      if (last) { shownKey = ""; result(last); }
    }

    function outcomeText(run) {
      const theirs = from ? from + "'s " : "their ";
      if (!run.won) return "No score this time. The target was " + amount(challenge.beat) + ".";
      if (beats(run.score, challenge.beat)) return "You beat it: " + amount(run.score) + " to " + theirs + amount(challenge.beat) + ".";
      if (run.score === challenge.beat) return "A tie: " + amount(run.score) + " each.";
      return "Not this time: you took " + amount(run.score) + ", the target was " + amount(challenge.beat) + ".";
    }

    function drawOutcome(box, run) {
      box.append(el("p", "nc-outcome", outcomeText(run)));
      if (!run.won || !challenge.code || !token() || !canAnswer) return;
      const status = el("p", "nc-status");
      status.setAttribute("role", "status");
      const send = button("Send my result" + (from ? " to " + from : ""), async () => {
        send.disabled = true;
        status.textContent = "Sending…";
        const res = await api("POST", "/challenges/" + encodeURIComponent(challenge.code) + "/results", { score: run.score, opt_in: true });
        status.textContent = res.ok ? "Sent. They will see it next time they visit."
          : res.status === 403 ? "Only their friends can send a result."
            : res.status === 404 ? "That challenge does not exist any more."
              : "Could not send it just now.";
        send.disabled = res.ok;
      });
      box.append(el("p", "nc-hint", "They will see your username and this score. Nothing is sent unless you press the button."), send, status);
    }

    function drawOffer(box, run) {
      const signedIn = Boolean(token());
      let tell = null;
      let anyone = null;
      if (signedIn) {
        const tellLabel = el("label");
        tell = el("input");
        tell.type = "checkbox";
        tellLabel.append(tell, el("span", "", "Show it to my friends and tell me if someone beats it"));
        const anyoneLabel = el("label");
        anyone = el("input");
        anyone.type = "checkbox";
        anyone.disabled = true;
        anyoneLabel.append(anyone, el("span", "", "Let anyone with the link send a result, not only friends"));
        tell.addEventListener("change", () => { anyone.disabled = !tell.checked; });
        box.append(tellLabel, anyoneLabel);
      }
      const out = el("input");
      out.type = "text";
      out.readOnly = true;
      out.hidden = true;
      out.setAttribute("aria-label", "Challenge link");
      const status = el("p", "nc-status");
      status.setAttribute("role", "status");
      const make = button("Challenge a friend", async () => {
        make.disabled = true;
        let code = null;
        let note = "";
        if (tell && tell.checked) {
          status.textContent = "Saving…";
          const res = await api("POST", "/challenges", {
            game, seed: run.seed, score: run.score, opt_in: true, audience: anyone.checked ? "link" : "friends",
          });
          if (res.ok && res.data && CODE_RE.test(res.data.code || "")) code = res.data.code;
          else note = " The server could not save it, so you will not be told who beats it.";
        }
        const url = link({ seed: run.seed, score: run.score, code });
        out.value = url;
        out.hidden = false;
        const copied = await copy(url);
        status.textContent = (copied ? "Link copied." : "Copy the link from the box.") + note;
        if (!copied) { out.focus(); out.select(); }
        make.disabled = false;
      });
      box.append(make, out, status);
      if (!signedIn) box.append(el("p", "nc-hint", "Sign in on the hub if you want to be told when a friend beats it."));
    }

    // run = {seed, won, score} for the finished run on screen, or null.
    function result(run) {
      last = run;
      if (!slot) return;
      const key = run ? [run.seed, run.won, run.score].join("|") : "";
      if (key === shownKey) return;
      shownKey = key;
      slot.textContent = "";
      slot.hidden = true;
      if (!run || !SEED_RE.test(run.seed || "")) return;
      const answering = Boolean(challenge) && challenge.seed === run.seed;
      if (!answering && !run.won) return;
      const box = el("div", "nc-box");
      if (answering) drawOutcome(box, run);
      if (run.won) drawOffer(box, run);
      slot.append(box);
      slot.hidden = false;
    }

    drawBanner();
    lookUp();
    return { challenge, result };
  }

  window.NoyvjChallenge = { init, read, link };
})();
