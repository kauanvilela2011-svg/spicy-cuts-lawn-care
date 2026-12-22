# Spicy Cuts Lawn Care

One-page site for a lawn care company in Cape Coral, Florida.
Static HTML, CSS and JavaScript — no build step, no framework, no dependencies.

## How it is laid out

| Path | What it is |
| --- | --- |
| `index.html` | The whole page: hero, about, services, reviews, hours, visit, footer |
| `assets/css/site.css` | Everything visual, including the reveal and parallax hooks |
| `assets/js/site.js` | Reveals, parallax, open/closed status, the hero film |
| `assets/media/` | The hero film, its poster and a 720p variant (generated) |
| `assets/art/bed-glow.svg` | Warm bloom layer over the about image |
| `og.html` | The 1200×630 share card, screenshotted to `assets/og-image.png` |

## The hero film

`assets/media/hero.mp4` is not stock footage. It is drawn and rendered by
`build/make-scene.py` + `build/render.sh`, which run in GitHub Actions on any
push that touches `build/`:

1. **Four plates** are generated as SVG at 3200×1800 — sky, distant tree line,
   lawn, lens fringe. Art direction is a high-contrast first-light silhouette,
   so the layers read as depth rather than as detail.
2. Each plate is rasterised with `rsvg-convert`.
3. `ffmpeg` films them through a 2560×1440 window that drifts at a different
   amplitude per plate. Every displacement is a whole-period sine, so the last
   frame runs back into the first one and the loop is seamless by construction.
4. A `zoompan` push, then a lanczos downsample to 1920×1080, a grade, a
   vignette and film grain.
5. The master, its poster frame and a 720p variant are committed back to the
   branch by the workflow.

To change the look, edit the plate functions in `build/make-scene.py` and push;
`build-log.txt` and `build/preview/*.jpg` come back with every render so the
result can be reviewed without a local toolchain.

The video is only started from JavaScript, muted and inline, and it is paused
when the hero leaves the screen. With `prefers-reduced-motion` the poster frame
is used and nothing moves.

## Motion

`[data-reveal]` elements fade and rise once, on first entry.
`[data-parallax]` and the about stack's `[data-depth]` layers are moved with a
transform on a `requestAnimationFrame` tick, clamped to ±56px so no layer can
leave its oversized frame. Everything is disabled under
`prefers-reduced-motion: reduce`.

## Things that are deliberately absent

No prices, no years in business, no awards, no invented service area — the
source listing didn't have them. Reviews are verbatim.
