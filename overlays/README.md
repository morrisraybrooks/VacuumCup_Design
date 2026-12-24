# Cup over the anatomy drawing

The cup from `vacuum_cup.blend`, rendered straight down in Blender at an exact
pixels-per-millimetre scale and laid over an anatomy illustration. Every output
is the drawing's own frame, 945 x 1581, no border.

## Chosen: SIZE 1 — 5.20 px/mm

Picked 2026-12-23. At this scale the cup's apex sits on the clitoral glans and
its leg tips reach the posterior commissure, and the whole drawing works out
182 mm across.

| File | What it is |
|---|---|
| `CHOSEN_outline.jpg` | outline only, fully labelled — the clearest read |
| `CHOSEN_cup.jpg` | filled, both parts, labelled |
| `CHOSEN_shell_only.jpg` | shell alone, no insert |
| `CHOSEN_insert_only.jpg` | the clitoral part alone |
| `CHOSEN_clean.jpg` | outline, no labels or notes |
| `CHOSEN_clean_filled.jpg` | filled, no labels or notes |

Blue = shell, 120.2 x 147.4 mm outside, **leg centres 76 mm apart**.
Orange = clitoral insert, 38 mm corona through a 25.4 mm bore.
Green dashes = the open channel, 15.5 mm clear, over urethra and vagina.

## The other sizes

`SIZE_LADDER.jpg` compares five scales side by side; `size_1.jpg` ... `size_5.jpg`
are the full-size versions. Size 1 is the one chosen above.

```
SIZE 1  5.20 px/mm   drawing = 182 mm across
SIZE 2  4.40 px/mm   drawing = 215 mm
SIZE 3  3.80 px/mm   drawing = 249 mm
SIZE 4  3.30 px/mm   drawing = 286 mm
SIZE 5  2.90 px/mm   drawing = 326 mm
```

Each size is a statement about how big the **drawing** is, not about the cup.
The cup is a fixed, measured 120.2 mm wide whatever the ladder says.

The earlier `A_*`, `B_*`, `fit_*` and `cup_on_anatomy*` files are kept too.

## What this does and does not show

It shows the cup's parts landing where they are meant to: bore on the glans,
open channel clear of urethra and vagina, legs down the labial folds.

It does not prove the cup fits a person. The illustration is a teaching drawing
and is not to scale with itself — at this scale its glans-to-vagina distance
works out 69 mm, where a real one is nearer 35-45 mm. One tape measure across
the labia majora, and glans to vaginal opening, replaces all of this.

## Rebuilding

```bash
blender -b -y vacuum_cup.blend -P tools/overlay_render.py -- <tmp_dir> 9.0 CHAMBER
python tools/overlay_fit.py          # or import it and call set_scale()
```

Landmarks and the cup's own dimensions are constants at the top of
`tools/overlay_fit.py`.

## Provenance

The background illustration is watermarked **3D Anatomy Studio**. It is used here
as design reference for fitting the cup, and is not our artwork.
