# VacuumCup_Design

Parametric two-part vacuum cup, modelled in Blender.

- `vacuum_cup.py` - geometry engine. Builds both parts from explicit vertex maths with bmesh. Both come out watertight.
- `vacuum_cup_panel.py` - Blender sidebar panel. Every dimension is a slider.
- `vacuum_cup.blend` - open this, press N, choose the Vacuum Cup tab.
- `stl/` - exported meshes.
- `renders/` - views, including a cutaway section.

All dimensions are millimetres. Change a slider and the parts rebuild.
