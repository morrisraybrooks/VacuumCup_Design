# VacuumCup_Design

Parametric **two-part** vacuum cup, modelled in Blender.

A horseshoe **shell** that seals on the labia majora, and an **interchangeable
clitoral insert** that drops through a bore at the front apex. Two separate
vacuum zones, each with its own port.

## Part of the A-Contour system

This cup is the physical part driven by the vacuum controller in
**[morrisraybrooks/apps](https://github.com/morrisraybrooks/apps)**.

A copy of this design lives there as
**[`hardware/cup/v7/`](https://github.com/morrisraybrooks/apps/tree/main/hardware/cup/v7)**,
alongside the older one-piece cup,
[`hardware/cup/v6/`](https://github.com/morrisraybrooks/apps/tree/main/hardware/cup/v6)
(cup_020), which is still the cup the controller is specified against.

## Ports, seat and seal

Each zone has a port with a 3 mm bore, and one O-ring seals the insert in the
shell. The insert now drops in from above, and can be turned and lifted out.
[`PORTS.md`](PORTS.md) has the sizes, the parts to buy and what is still to do.

**Not ready to wear.** There is no hand-operated vent or relief valve yet, and
nothing has been printed or pressure tested.

## Leg ends

Both legs sweep out into a round bulb, with the sealing rim unbroken all the
way round. Until this version each end was pinched to a point, which left a
5 mm nick in the rim and a wall 0.01 mm thick at the tip. The end wall is now
at least 3.5 mm. The sliders are under **Bulbous leg ends**.

![Before and after](renders/round_legs/before-after.png)

## Files

| File | What it is |
|---|---|
| `vacuum_cup.py` | Geometry engine. Both parts built from explicit vertex maths with bmesh, checked watertight on every build. |
| `vacuum_cup_panel.py` | Blender sidebar. Every dimension is a slider; the insert selector shows one part or the other. |
| `anatomy.py` | Soft-tissue reference form, used to measure the gap under the sealing rim. |
| `vacuum_cup.blend` | Open this, press **N**, choose the **Vacuum Cup** tab. |
| `drawings/` | The original hand sketches. |
| `stl/` | Exported meshes. |
| `renders/` | Grey, clear-acrylic, tissue-fit and glans renders. |
| `PORTS.md` | The ports, the seat and seal, parts to buy, what is still to do. |
| `tools/build_stl.py` | Rebuilds the three STLs from the saved slider values, no window needed. |

## The two inserts

Both are built every time and share one bore, seat and collar, so swapping is a
visibility toggle rather than a rebuild.

- **Cylinder** — plain tube, domed top.
- **Chamber** — glans form: shaft, sulcus, corona ring, tapered tip.

## Fit checking

The sealing rim does not have to lie in a flat plane. `RIM_REAR_Z`, `RIM_APEX_Z`
and `RIM_SHAPE` lift or drop it around the horseshoe, and the sidebar reports
the gap against the tissue reference on every rebuild:

```
SEAL gap mean 1.83 max 6.23 mm, off tissue 72%     flat rim
SEAL gap mean 0.71 max 3.74 mm, off tissue 28%     rim curved to fit
```

**The tissue reference dimensions are assumptions, not measurements.** Treat the
seal figure as a way to compare one rim against another, not as an absolute.

All dimensions are millimetres. Change a slider and the parts rebuild.

`vacuum_cup.blend` opens with the current cup already built. The other
`renders/`, `diagrams/`, `stl/LegCavity.stl` and the leg volume below still
show the cup before the ports and the round leg ends.

## Drawings

Measured drawings of the cup, sliced straight from the exported meshes so they
match the model rather than being drawn by hand:

![Footprint on the body](diagrams/cup-v7-footprint.svg)

![Side cuts](diagrams/cup-v7-side-cut.svg)

![Cuts across the cup](diagrams/cup-v7-cross-cuts.svg)

Rebuild them with:

```bash
blender -b -y vacuum_cup.blend -P tools/export_leg_cavity.py -- <stl_dir>
python tools/cup_figs.py <dir_holding_stl/> diagrams/
```

`tools/export_leg_cavity.py` writes `LegCavity.stl`, the leg zone's air as a
solid — the filled outer shape less the shell, cut off at the skin plane. It is
what the 330.2 cm³ leg volume is measured from, and what the coloured air
regions in the drawings are sliced from. It needs `numpy`, `trimesh` and
`shapely`.

## Measured

| | |
|---|---|
| Shell | 120.2 × 147.4 × 55.8 mm, 104.3 cm³ of material |
| Leg zone air | 330.2 cm³, measured before the hub was added, so slightly less now |
| Corona insert | 38.0 × 38.0 × 79.8 mm, 30.2 cm³ inside |
| Plain cylinder insert | 36.0 × 36.0 × 65.8 mm, 16.0 cm³ inside |
| Open channel | 32.4 mm at the rear mouth, 15.5 mm at the middle |
| Watertight | Shell, Cylinder and Chamber all pass, 0 non-manifold edges |
