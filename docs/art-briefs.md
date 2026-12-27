# Art briefs: tablet frame and desktop landscapes

The app already has placeholders for both. When the files below exist, the app uses them automatically; no code changes are needed. After adding them, run `python3 scripts/build_data.py` so installed copies refresh their offline cache.

## Tablet frame: Nakshi Kantha

Shown on touch tablets (at least 700×700 CSS px) as a frame around the whole screen. The idea comes from the classic kantha layout:
- **the card** is the central lotus;
- **kalka (paisley) corners** point inward toward it;
- **a sari-par style band** of running stitches runs around the edge;
- **the space between** is a cream field with soft quilting lines.

The frame thickness adapts to the screen, between 32 and 56 px: 38 px on a 768×1024 iPad, 41 on 820×1180, 51 on 1024×1366.

| File | Size | What it is |
|---|---|---|
| `assets/img/frame/kantha-frame.svg` | 384×384 px canvas, cut into a 3×3 grid of 128 px cells | **The band** (CSS `border-image`, repeated with `round`).<br>**Corner cells:** a small knot of crossed running stitches.<br>**Edge cells**, from outside to inside:<br>1. a 6 px indigo line;<br>2. a double row of red running stitch (6 px dash, 4 px gap);<br>3. a fish-and-wave par, repeating every 64 px;<br>4. a green creeper with turmeric buds;<br>5. a single black running-stitch line.<br>The centre cell is empty. Each edge tile must join seamlessly with the next. The vertical edges are the horizontal one turned 90°, so the fish swim around the screen. |
| `assets/img/frame/kalka-corner.svg` | 256×256 px | One kalka (paisley) in the top-left corner, curling inward along the diagonal. Red running-stitch outline, pink and turmeric mat-stitch filling. It is mirrored for the other corners and shown at 84–112 px, so keep details at least 3 px. |
| `assets/img/frame/kantha-field.svg` | 256×256 px, seamless on all sides | Cream `#F6EEDC` with 5 or 6 gently wavy running-stitch lines in `#C9B89A` at about 35 % opacity (the rippling quilting). |

**Palette:**

| Colour | Hex |
|---|---|
| Cotton ground | `#F6EEDC` |
| Madder red | `#B3261E` |
| Indigo | `#23395B` |
| Lamp-black | `#2B2B2B` |
| Turmeric | `#E0A526` |
| Leaf green | `#3F7D3A` |
| Kantha pink | `#D9658B` |
| Optional jamdani gold | `#C9A13B` |

Keep strong colour in the band; the word pictures should stay the most colourful thing on screen.

**Style:** flat colour with hand-stitched irregularity (±1 px), no gradients and no photo textures. The frame SVG should be at most about 12 KB gzipped.

A starting prompt for an image generator (then trace and trim to the grid):

> Flat vector Nakshi Kantha embroidered border strip from Bangladesh, cream cotton ground #F6EEDC, madder red and indigo running-stitch lines, small fish and wave border motif, green creeper with yellow buds, hand-stitched dashed lines, seamless horizontal repeat, no text, no shading, top-down flat textile.

## Desktop: two landscape paintings

Shown on desktops (a mouse, and at least 1024 px wide) to the left and right of the centred card, in the same watercolour style as the word pictures.

| File | Size | Scene |
|---|---|---|
| `assets/img/bg/left-1080.webp` | 1080×1440 px (3:4) | **নদীর দেশ** (land of rivers): a wide calm river with two or three wooden nouka boats (one with a patched sail), golden paddy on the near bank, a distant village tree line, morning sun at the far left. |
| `assets/img/bg/right-1080.webp` | 1080×1440 px (3:4) | **আমার গ্রাম** (my village): a thatched mud hut under a big banyan or mango tree, a small pond with pink shapla, coconut and date palms, a cow grazing, a child flying a kite, afternoon sun at the far right. |

**Optional sharper versions** for high-resolution laptops: `left-1350.webp` and `right-1350.webp` at 1350×1800. Paint the masters at 1800×2400.

**Composition rules**, so the card stays the focus:
- **Horizon:** the same line in both paintings, 58 % from the top, so the card seems to float in one landscape.
- **Focal elements:** boats, hut, trees and animals within 0–430 px of the **outer** edge (on the 1080 version). Secondary things can reach 650 px.
- **Inner side:** the side toward the card (the inner 35 %) fades to a pale, low-detail wash near `#EFE7D2`.
- **Top:** the top 12 % is plain sky.
- **Content:** no text, no logos, no close-up faces.

The pictures are scaled to the window height and anchored to the outer edges, so the inner part slides under the card on narrower windows.

**File size:** aim for 200 KB or less per 1080 WebP (quality about 70).

Starting prompts:

> **Left:** Watercolor children's-book illustration, Bangladesh river landscape, wooden nouka boats with patched sails on a wide calm river, golden paddy field in foreground, distant village trees, morning sun at far left, soft pastel sky, composition weighted to the left edge, right side fading to pale cream wash, portrait 3:4, no text.
>
> **Right:** Watercolor children's-book illustration, Bangladeshi village, thatched mud hut under a big banyan tree, small pond with pink shapla water lilies, coconut and date palms, a cow grazing, a child flying a kite, afternoon sun at far right, composition weighted to the right edge, left side fading to pale cream wash, portrait 3:4, no text.

## Word pictures (reminder)

Square pictures, named exactly like the word's audio file (`assets/img/words/c01.png` for `words/c01.m4a`). They fill the card edge to edge, so paint to the edges.

| | Size |
|---|---|
| Master | 1254×1254 px, like the peacock |
| Suggested exports | 960×960 WebP (quality about 78, ≤ 110 KB) |

The checklist of names is `assets/img/words/README.md`.
