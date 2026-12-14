# Notes — Loaf Achieved

## Three concepts considered

### Variant A — "Trophy Lift" (chosen)
A tiny teal kitchen robot stands dead-centre and hoists an oversized,
lopsided sourdough loaf overhead on a tilted wooden board, like a
weightlifter who has just won a trophy. The loaf is far too big for the
robot and is visibly sliding toward the low end of the board; the robot's
arms are at different heights to compensate. One glowing eye is a round,
sparkling dot; the other is squeezed shut in a proud squint. Flour dusts
the robot's forehead, cheek, apron and the floor, with a tipped flour sack
at its feet telling the "lost the war with the flour bag" story. Warm
cream/wood kitchen: glowing window on the left, a shelf of jars on the
right, soft shadows, no clutter. Palette: warm cream, honey wood, golden
crust, with the robot's mint-teal body as the single cool accent so the
character pops at thumbnail size.

### Variant B — "Counter Presentation"
The robot stands behind a kitchen counter presenting the loaf on a board
at chest height, chef's-hat style, with a proud bow. Charming, but the
counter hides half the robot (apron, feet, flour mess) and the loaf sits
at the same height as the face, so the size joke — tiny robot, huge loaf —
reads weaker at a glance. The bow also fights the "both arms lifting"
brief.

### Variant C — "Close-Up Portrait"
A big close-up of the robot's flour-dusted face with the loaf balanced on
its head like a hat. Maximum facial charm, but it loses the lifting pose,
the tilted board, and most of the warm kitchen; the comedy becomes "hat"
rather than "triumph", and the brief's two-arm lift disappears.

## Choice and why

Variant A wins on all three judging axes, in order:
1. **Character charm** — the whole robot is visible: round head, glowing
   mismatched eyes, blush, flour on the face and apron, stubby feet.
2. **Comedic timing** — the frozen instant just before disaster: loaf too
   big, board tilted, loaf sliding, arms uneven, yet the robot is beaming
   with pride. The tipped flour sack explains the mess in one glance.
3. **Visual clarity** — one centred silhouette (loaf / board / robot)
   against a calm warm background; the teal body and golden loaf separate
   cleanly from the cream wall even as a thumbnail.

## Technique

- Python 3 standard library only; no Pillow/NumPy.
- Hand-written RGB canvas with scanline ellipse / polygon / rounded-rect /
  thick-line / arc helpers, alpha blending, and vertical gradients.
- Drawn at 2048×2048 and box-downscaled to 1024×1024 (2× supersampling)
  for soft, anti-aliased, 3D-ish edges.
- Layered translucent ellipses for soft shadows and flour-dust clouds;
  deterministic pseudo-random speckles (fixed-seed LCG) for crust texture
  and scattered flour — no `random`, clock, or network.
- PNG encoded directly with `zlib` + `struct`. No text in the image.

## Verification

Rendered locally with `python3 main.py` (twice) and inspected visually
after each of two revision rounds (sourdough scoring/texture, dust-puff
and flour-smear softening, sack shape, rug, sparkles, steam).

- Output: `/output/entry.png` plus a copy at `entry.png` in this directory
- Dimensions: 1024×1024 (read back from the PNG IHDR)
- Size: 102,474 bytes (limit 1,048,576 — well under)
- Determinism: two consecutive runs both produced SHA-256
  `f0111b5feb9a12cafd26ff27b18c6d3b49d1595157b95a8be26782e4e743e312`
- No text/caption anywhere in the image; stdlib only
  (`math`, `os`, `struct`, `zlib`)
