# PWA + Ad Banner Setup

Site-shell level — same manifest, service worker, and ad bar shared across the hub page and every game page. Written up after the fact (the shell was already built when this doc was requested); kept here as the durable reference for future changes.

## 1. Manifest (`manifest.json`, site root)

`manifest.json` in the repo root is the reference for its fields. Every path in it is relative (`"start_url": "."`, `icons/icon-192.png`), because GitHub Pages serves the site under `/NoyvjGames/` and a `/`-rooted path 404s there. Pages link it relatively too (`manifest.json` from the hub, `../../manifest.json` from a game).

Icons are placeholder solid-color PNGs (`icons/icon-192.png`, `icons/icon-512.png`) — swap for real art later.

## 2. Service worker (`sw.js`, site root)

First built cache-first, then stale-while-revalidate; now (the site-level milestone 10 rework, see the dev logs):

- **Same-origin files are network-first.** The request revalidates with the server; the cached copy is used when the network fails, takes more than 4 seconds or answers with a server error (500 and up). Offline, a link with a query (an invite, a run code) or a folder address gets the page cached without it.
- **The Pyodide runtime and other exact-versioned jsDelivr files are cache-first** in their own cache (`runtime-cdn-cache-v1`, at most 24 files), which survives site updates.
- **Other cross-origin requests** (the ad script) are served from the cache and refreshed behind. The backend and anything with an `Authorization` header are never cached.
- **Every hub game is precached at install** (`PRECACHE_URLS`, checked by `shared/tests/test_sw_precache.py`). Bump `SW_VERSION` when the list or the worker's behaviour changes; `scripts/sw-precache-game.py <slug>` does both for new files.
- Files a player downloaded for offline (`hub-offline.js`) are carried over to the new cache on a version bump.

Registered with a relative path (never `/sw.js`, for the same subpath reason):

```html
<script>
  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("../../sw.js");   // the hub: register("sw.js", { updateViaCache: "none" })
  }
</script>
```

Requires HTTPS (or localhost) to function — confirmed as part of the GitHub Pages setup.

## 3. Ad bar (shared partial, `ad-bar.css` at site root, included on hub + every game page)

Fixed-height bar (bottom of viewport), reserved space to avoid layout jump.

**Labeling requirements (added after initial build, before any real ad unit goes live):**
- Visible "Advertisement — not part of the game" label inside the bar, so it reads as clearly separate from game UI.
- Background color (`#14161f`) distinct from every button/interactive background color used anywhere on the site — checked against both `style.css` (hub) and `games/sol/style.css` at time of writing.
- A `border-top` separating the bar from page content.
- A few pixels of dead space (margin) between the ad bar's edge and the nearest real interactive element on every page it appears on.

```html
<div class="ad-bar ad-bar--bottom">
  <span class="ad-bar-label">Advertisement — not part of the game</span>
  <!-- Google AdSense manual display ad unit -->
  <ins class="adsbygoogle"
       style="display:block; width:320px; height:50px;"
       data-ad-client="ca-pub-XXXXXXXXXXXXXXXX"
       data-ad-slot="XXXXXXXXXX"></ins>
  <script>(adsbygoogle = window.adsbygoogle || []).push({});</script>
</div>
```

Once per page, near the top of `<head>` (loads the AdSense library):

```html
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-XXXXXXXXXXXXXXXX" crossorigin="anonymous"></script>
```

`ca-pub-XXXXXXXXXXXXXXXX` and the ad slot ID are placeholders until AdSense approval — see Open Item below.

## Setup order

1. Apply for Google AdSense early — approval can take days to weeks.
2. Confirm HTTPS via hosting (GitHub Pages provides this automatically).
3. Add `ads.txt` to the site root once AdSense gives the exact line.
4. Manifest + service worker + ad bar shell — **done**.
5. Ad-bar labeling (color/border/spacing/disclosure) — **done**, ahead of any real ad unit going live.
6. Once AdSense approves: drop in real client/slot IDs — ad bar goes live everywhere at once since it's shared.

## Open item

`ads.txt` content and the real `data-ad-client` / `data-ad-slot` values only exist once the AdSense application is approved — everything above works with placeholders until then. See `planning/LATER.md`'s L9 entry for the actual next-steps answer once you're ready to apply.
