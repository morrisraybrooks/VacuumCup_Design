# Ports, seat and seal

Both zones have a port in the model as of 2026-12-31. **Nothing here has been
printed or pressure tested.** All sizes are millimetres.

## Ports

| | Leg zone | Clitoral zone |
|---|---|---|
| Where | Shoulder of the arch, x −32, y 84, square to the roof | Top of the insert, on its axis |
| Bore | 3.0 | 3.0 |
| Boss | 14 across, 6.5 above the roof | 14 across, 4 above the dome |
| Hole to tap | 5.4 across, 7 deep, for 1/4-28 UNF | Same |

Both inserts carry the clitoral port. It is on the axis the insert turns about,
so turning the insert only twists the hose. The two zones stay separately
plumbed.

**Printed threads are not modelled.** Tap the hole after printing.

## Seat and seal

The first version could not be assembled: the bore was 25.7, with a 30 flare
below it and a 27 collar above. It also had no seal, only a gap of about 0.13
all round.

- The shell now has a **round hub** with a straight 30.4 bore, from z 20 to 38.
  The roof is a saddle, so without the hub no level O-ring line stays in the
  bore wall all the way round.
- The insert **drops in from above** until its 36 collar rests on the hub.
- One **O-ring, AS568-120** (25.07 inside, 2.62 section), sits in a groove in
  the insert. By calculation it is stretched about 4% and squeezed about 16%.
- The mouth, the sealing rim and the inside of the inserts are unchanged, apart
  from up to 0.5 mm where the corona chamber passes the collar. The hub does take some room in the leg zone, down to z 20 around the insert.

Only the collar and vacuum hold the insert down. Nothing stops it lifting out
when there is no vacuum.

## Parts to buy

| Part | For | Notes |
|---|---|---|
| Female Luer, 1/4-28 UNF, bottom sealing | Both ports | Check its bore and thread length against the 7 mm hole |
| Male Luer lock to 1/8 in barb | Both hoses | Two colours, since either hose fits either port |
| O-ring AS568-120, body-safe silicone | One per insert | Silicone rings need a lubricant that is not silicone based |

## Still to do

1. **Hand-operated vent and relief valve.** A vent that needs no power, and a
   relief cracking at 85 to 100 mmHg. The controller caps at 75 mmHg. The cup
   should not be worn without them.
2. **Hydrophobic filter** at both ports.
3. **Fix the rim.** At the default flat rim the measured gap is mean 1.83 mm,
   worst 6.23 mm, off the tissue along 72% of its length. The rim height curve
   (`RIM_REAR_Z`, `RIM_APEX_Z`) brings that to mean 0.71 mm and 28%.
4. **Get real measurements.** The tissue reference in `anatomy.py` is assumed.
5. **Test print** the hub, one insert and the O-ring first. The fit has 0.3 mm
   of clearance each side, and the flare passes the bore with 0.2 mm.

## Notes for the controller

An earlier version of this file gave SOL3 as the clitoral valve. The controller
docs use SOL3 as the tank vent, with SOL4 and SOL5 for the clitoral line. The
pressure sensors tee into the hoses at the controller, not at the cup.
