# Ports — not built yet

Both vacuum zones need a port and a hose. **Neither is modelled.** As it
stands the shell and the inserts are sealed solids with no way to draw air
out of either zone, so nothing here holds vacuum yet.

This note records what has to be added and the numbers it has to meet, so
the work does not start from a blank sheet. The figures are taken from the
controller's own specification in the `apps` repo, not invented here:
`docs/Plan.md`, `docs/check-list.md`,
`docs/cup-cleaning-and-entrapment-safety.md`.

## The two zones

| Zone | What it is | Needs |
|---|---|---|
| **Leg zone** | The horseshoe channel under the shell, sealing on the labia majora. One connected volume: both legs join around the front arch. | Primary vacuum port |
| **Clitoral zone** | Inside the insert — the bore of the plain cylinder, or the hollow of the corona chamber. | Auxiliary port, kept separate |

They must stay **separately plumbed**. The whole point of the two-part design
is independent vacuum in each. The collar already seals the bore, so the two
volumes do not share air; the ports must not reconnect them.

## Target numbers

From `docs/Plan.md`:

| | Primary (leg zone) | Auxiliary (clitoral zone) |
|---|---|---|
| Lumen ID | 3.0 – 4.0 mm | 2.0 – 3.0 mm |
| Barb for tubing | 4 – 6 mm ID | 3 – 4 mm barb |
| Valve it serves | downstream of SOL1 | SOL3 |
| Isolation | — | must stay physically isolated from the primary lumen, or the AVL pressure reading is corrupted |

Other requirements that affect the geometry:

- **Barb form**: integrated moulded barb, 15–30° taper, 1 or 2 barbs. Or a
  female Luer-lock for quick servicing.
- **Sensor lumen**: a short rigid 1.5–2.5 mm ID path from the main cavity for
  the AVL tee, placed away from any pulse jet so it reads static pressure.
  The AVL tee sits 30–80 mm from the cup.
- **Fluid protection**: inline hydrophobic filter or PTFE vented disk at
  **both** ports. The open channel between the legs already drains most fluid
  away from the ports, which is a reason to keep the ports high on the shell.
- **Strain relief** at each port so a hose pull cannot crack it.
- **Relief path**: a duckbill or calibrated leak cracking at 85–100 mmHg, as a
  passive cap if the electronics fail closed. The controller caps at 75 mmHg.

## Where they go on this geometry

Nothing below is built. These are the obvious candidate positions, with the
problems each one carries.

### Leg zone port

The roof of the channel is the only surface with room. Highest and furthest
from draining fluid is somewhere on the outer flank of the arch, away from
the bore and the collar. v6 put its side port at x 24, y 5 for reference.

Watch out for: the collar patch already occupies a disc around the bore, and
the roof is only `WALL` = 3.5 mm thick, so a 3–4 mm lumen needs a local boss
rather than a bare hole.

### Clitoral zone port — the hard one

This is where the two-part design costs something. The insert is meant to be
**interchangeable, and able to slide and turn** in the bore. A hose attached
directly to the insert fights all three.

Three ways out, none free:

1. **Port out of the insert's dome.** Simplest to model. The hose then holds
   the insert, so sliding and turning are lost unless the hose is slack.
2. **Port through the collar, into an annular groove.** The insert keeps its
   freedom and the hose stays on the shell. Needs a sealed running groove
   between the insert and the bore — more parts, and a leak path to prove.
3. **Sleeve the clitoral line through the leg zone**, which is what v6 does
   (port at the glans tip, sleeved through the leg chamber's air). Proven in
   that design, but it means a tube crossing the other zone.

v6 is the one to read first here: `hardware/cup/v6/README.md` in the `apps`
repo describes the two-port arrangement that already works.

## Before any of it

Two things should come first, because they change where the ports can go:

1. **Fix the seal.** At the default flat rim the measured gap is mean 1.83 mm,
   worst 6.23 mm, with the rim off the tissue along 72% of its length. Ports
   on a cup that cannot seal prove nothing. The rim height curve
   (`RIM_REAR_Z`, `RIM_APEX_Z`) brings that to mean 0.71 mm and 28%.
2. **Get real measurements.** The tissue reference in `anatomy.py` is built
   from assumed dimensions. Length front to back, width at the widest point,
   and how far the tissue stands proud would replace all of them.
