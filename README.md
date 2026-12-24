# VacuumCup_Design

Parametric **two-part** vacuum cup, modelled in Blender.

A horseshoe **shell** that seals on the labia majora, and an **interchangeable
clitoral insert** that drops through a bore at the front apex. Two separate
vacuum zones, each with its own port. Ports are not modelled yet.

## Part of the A-Contour system

This cup is the physical part driven by the vacuum controller in
**[morrisraybrooks/apps](https://github.com/morrisraybrooks/apps)**.

A copy of this design lives there as
**[`hardware/cup/v7/`](https://github.com/morrisraybrooks/apps/tree/main/hardware/cup/v7)**,
alongside the older one-piece cup,
[`hardware/cup/v6/`](https://github.com/morrisraybrooks/apps/tree/main/hardware/cup/v6)
(cup_020), which is still the cup the controller is specified against.

## Ports — still to do

**Neither vacuum zone has a port yet.** Both parts are sealed solids, so
nothing holds vacuum as it stands. [`PORTS.md`](PORTS.md) records what has to
be added, the lumen and barb sizes it has to meet, and the one genuinely hard
problem: the clitoral insert is meant to slide and turn, and a hose attached
to it fights that.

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
| `PORTS.md` | What the two vacuum ports need, and where they could go. |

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
