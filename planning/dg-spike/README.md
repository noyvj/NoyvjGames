# DG-3 spike: side-view cross-section renderer

Open `index.html` (works from disk or on the site). Spike only: not linked from the hub, nothing saved.

## What it shows
- Cabin, then the builder's workshop, then a second floor, all cut open.
- Constant night, four seasons (spring petals, fireflies, leaf fall with orange trees, snow).
- Faint fog always; two unexplored areas that clear when explored (button or tap). East holds the caretaker machine, west a broken well.
- Drag, arrow keys or Left/Right to scroll. Effects switch (off by default with reduced motion).

## Choice: canvas, not SVG
- Still things are drawn once into small cached pictures, then laid into one backdrop.
- A standing frame is the backdrop plus fire, weather and fog, so cost does not grow with the number of buildings.
- Canvas has no built-in tap targets: the real game needs real HTML buttons over each building. The spike only has a text description and buttons.

## Cost (headless Chromium, 393 px wide, 3x screen drawn at 2x, CPU slowed; 2026-12-24)

| CPU slowdown | First draw | Standing frame | Scrolling frame | Town of 40 extra houses (standing / scrolling) |
|---|---|---|---|---|
| none | 9 ms | 0.9 ms | 5 ms | 1 / 5 ms |
| 4x | 38 ms | 4 ms | 20 ms | 4 / 21 ms |
| 6x | 54 ms | 6 ms | 30 ms | 5 / 29 ms |

- Cached pictures: about 6 MB. Budget at 30 frames a second is 33 ms.
- **Not measured on a real phone.** Press Measure on the iPhone to get its figures.
- Scrolling is the dear part (the backdrop is repainted). If a full town is slow there, cache the backdrop wider than the screen.

## Check
`/usr/bin/python3 planning/dg-spike/check.py [screenshot-folder]`
