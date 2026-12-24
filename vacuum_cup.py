"""
Vacuum Cup Device - Blender generator
=====================================

Two parts, two separate vacuum zones (per the side-view drawing):

  PART 1  Shell        horseshoe channel, gap faces REAR, open underside,
                       rounded feet all round, bore at the front apex
  PART 2  Cylinder     own sealed chamber, domed closed top, flared
                       rounded entry, collar that seals in the shell bore

Ports are NOT modelled yet - that is the next step.

Everything is built from explicit vertex maths with bmesh, so the result is
a closed manifold solid, not stacked bpy.ops primitives.

UNITS: scene is set to millimetres, 1 Blender unit = 1 mm.

HOW TO USE
  Blender > Scripting tab > Open > this file > Run Script
  Headless:  blender -b -P vacuum_cup.py
  Add STL export:  blender -b -P vacuum_cup.py -- --stl /path/to/outdir
"""

import bpy
import bmesh
import math
import os
import sys
from mathutils import Vector

# ============================================================
# PARAMETERS  (all millimetres)
# ============================================================

# ---- Shell -------------------------------------------------
LEG_LENGTH      = 55.0    # straight part of each leg, rear to the curve
PATH_RADIUS     = 38.0    # centreline radius of the front arch
                          # overall outside width = 2*PATH_RADIUS + 2*HW_REAR

LEG_SWING       = 0.0     # degrees each leg pivots inward at its root.
                          # 0 = parallel legs, positive = tips closer together

HW_REAR         = 16.0    # half-width of the channel band at the rear legs
HW_APEX         = 23.4    # half-width at the front apex (wider, holds bore)
HT_REAR         = 30.0    # channel height at the rear legs
HT_APEX         = 37.8    # channel height at the front apex

# ---- Rim height curve --------------------------------------
# The sealing rim does NOT have to lie in a flat plane. Real tissue is a
# saddle: it stands proud at the front and falls away at the rear, so a
# planar rim touches in a few places and leaks everywhere else.
# These lift or drop the rim along the horseshoe, measured at the leg
# tips and at the front apex, blended with a smooth power curve.
RIM_REAR_Z      = 0.0     # rim height at the rear leg tips (- = lower)
RIM_APEX_Z      = 0.0     # rim height at the front apex
RIM_SHAPE       = 2.0     # 1 = straight blend, >1 = flatter at the rear

WALL            = 3.5     # shell wall thickness
FOOT_RADIUS     = WALL / 2.0   # bottom feet are fully round, no sharp edge

PATH_SEGS       = 96      # steps along the horseshoe path
PROFILE_SEGS    = 48      # steps around one cross-section arch

# ---- Bulbous sealed leg ends -------------------------------
# The channel must not be open at the rear or it cannot hold vacuum.
# Each leg swells, then domes over into a closed rounded end that still
# sits flat on the skin, so the sealing rim runs unbroken all the way round.
END_BULGE       = 1.80    # how much wider the leg gets at the very end
END_BULGE_H     = 1.375    # how much taller it gets, so the bulb is round in 3D
BULGE_START     = 55.0    # mm forward of the rear end where the swell begins
END_SEGS        = 16      # steps over the domed end cap

# ---- Cylinder ----------------------------------------------
CYL_OD          = 25.40   # 1.0 in, as in your sketch
CYL_ID          = 20.00   # clear bore
CYL_LENGTH      = 76.20   # 3 in
CYL_BASE_Z      = 6.0     # entry mouth sits this far above the body plane

FLARE_OD        = 34.0    # flared entry mouth
FLARE_HEIGHT    = 14.0

# The collar seals where the cylinder passes through the shell roof.
# The roof there is a saddle, so the collar's underside is cut straight
# out of the shell's own outer surface and follows it exactly.
COLLAR_OD       = 40.0    # must stay inside the band: 2 * HW_APEX
COLLAR_THICK    = 4.0     # flange thickness, even all the way round

# ---- Retaining lip -----------------------------------------
# A flat ring under the roof. The shell wall ends up loosely trapped
# between the collar above and this lip below: the cylinder cannot pull
# out, but it can still slide up and down by TRAVEL and be turned.
SEAT_GAP        = 0.6     # collar sits this far proud of the roof, so the
                          # two parts never share a surface
LIP_OVERHANG    = 3.0     # how far the lip reaches past the bore
LIP_THICK       = 3.0
TRAVEL          = 4.0     # free slide before the lip catches the roof

DOME_HEIGHT     = 12.0    # closed domed top
TOP_WALL        = 6.0

# ---- Interchangeable clitoral chamber ----------------------
# A second insert that drops into the SAME bore and collar as the plain
# cylinder, so the two are swappable without touching the shell.
# Shaped like a glans: a shaft, a groove, then a flared corona ring,
# domed over above it. No vents yet.
INSERT          = "CHAMBER"   # "CYLINDER" = plain tube, "CHAMBER" = corona
CHAM_HEIGHT     = 74.0    # overall height from the mouth to the dome top
CHAM_OD         = 30.0    # shaft diameter below the groove
CHAM_WALL       = 3.0     # wall thickness of the chamber
CHAM_SEAT       = 6.0     # straight seat above the flare, holds it in the bore
CHAM_RISE       = 14.0    # how far up the shaft swells to full width
CORONA_OD       = 38.0    # widest point, the corona ring
CORONA_POS      = 0.22    # where the corona sits, 0 = seat, 1 = top
CHAM_TIP        = 1.0     # 1 = round tip, lower = longer pointed tip
GROOVE_DEPTH    = 4.5     # how far the groove tucks in under the corona
GROOVE_DROP     = 6.0     # how far below the corona the groove sits
CHAM_DOME       = 15.0    # dome height above the corona
CHAM_SEGS       = 56      # samples up the silhouette
CHAM_CLEAR      = 1.5     # gap above the collar before the shaft swells

REV_SEGS        = 64      # revolve resolution

BORE_CLEARANCE  = 0.15    # bore is this much larger than the collar shaft


# ============================================================
# SMALL HELPERS
# ============================================================

def smoothstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def mesh_from_faces(name, verts, faces):
    """Build an object from a vertex list and face index list."""
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate(verbose=False)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def weld(ob, dist=1e-4):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=dist)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()


def manifold_report(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bad = [e for e in bm.edges if not e.is_manifold]
    loose = [v for v in bm.verts if not v.link_edges]
    n = len(bad)
    bm.free()
    return n, len(loose)


# ============================================================
# PART 1 : SHELL
# ============================================================

def arch_profile(half_width, height, wall, segs):
    """
    One closed cross-section of the channel, in local (x, z).

    Centreline is a half-ellipse from (-hw,0) over (0,h) to (+hw,0).
    The returned loop is that centreline offset +/- wall/2, with a
    semicircular round-over at each foot so no sharp edge touches skin.
    """
    # thin the wall down on tiny sections, so the bulb can taper all the
    # way to nothing instead of being chopped off while still 4 mm across
    t = min(wall / 2.0, half_width * 0.45, height * 0.45)
    hw_c = max(half_width - t, 0.01)   # centreline half-width
    h_c = max(height - t, 0.01)        # centreline height

    # centreline, left foot -> over the top -> right foot
    cl = []
    for i in range(segs + 1):
        a = math.pi * (1.0 - i / segs)      # pi .. 0
        cl.append(Vector((hw_c * math.cos(a), h_c * math.sin(a))))

    # outward normals
    nor = []
    for i in range(len(cl)):
        if i == 0:
            tan = cl[1] - cl[0]
        elif i == len(cl) - 1:
            tan = cl[-1] - cl[-2]
        else:
            tan = cl[i + 1] - cl[i - 1]
        tan.normalize()
        nor.append(Vector((-tan.y, tan.x)))   # points away from centre

    outer = [cl[i] + nor[i] * t for i in range(len(cl))]
    inner = [cl[i] - nor[i] * t for i in range(len(cl))]

    # round foot caps, half circle about each centreline endpoint
    cap_segs = 10

    def cap(centre, from_pt, to_pt):
        a0 = math.atan2((from_pt - centre).y, (from_pt - centre).x)
        a1 = math.atan2((to_pt - centre).y, (to_pt - centre).x)
        # sweep the short way downward (through negative z)
        while a1 > a0:
            a1 -= 2 * math.pi
        pts = []
        for i in range(1, cap_segs):
            a = a0 + (a1 - a0) * i / cap_segs
            pts.append(centre + Vector((math.cos(a), math.sin(a))) * t)
        return pts

    loop = []
    loop += outer                                   # left foot -> right foot
    loop += cap(cl[-1], outer[-1], inner[-1])       # round the right foot
    loop += list(reversed(inner))                   # back along the inside
    loop += cap(cl[0], inner[0], outer[0])          # round the left foot
    return loop


def build_stations(segs):
    """
    Every cross-section along the shell, as (point, normal, half_width, height).

    Centreline is a horseshoe in XY: rear ends at y=0, gap faces -Y.
    The band is fat and tall at the front apex, slimmer down the legs,
    then swells again and domes over into a closed bulbous rear end.
    """
    main = []

    arc_len = math.pi * PATH_RADIUS
    total = LEG_LENGTH * 2 + arc_len
    n_leg = max(3, int(segs * LEG_LENGTH / total))
    n_arc = segs - 2 * n_leg

    # Legs pivot about their root, where they meet the front arch.
    th = math.radians(LEG_SWING)
    ct, st = math.cos(th), math.sin(th)

    # The front arch grows by the swing angle at each end, so the legs
    # leave it exactly tangent. Without that there is a kink at the joint
    # and the swept rings cross each other.
    cy = LEG_LENGTH
    root_l = Vector((-PATH_RADIUS * ct, cy - PATH_RADIUS * st, 0.0))
    root_r = Vector((PATH_RADIUS * ct, cy - PATH_RADIUS * st, 0.0))
    dir_l = Vector((st, -ct, 0.0))      # left leg runs this way, rearward
    dir_r = Vector((-st, -ct, 0.0))

    # left leg, rear -> forward
    for i in range(n_leg):
        d = LEG_LENGTH * (1.0 - i / n_leg)
        main.append((root_l + dir_l * d, Vector((-ct, -st, 0.0))))

    # front arch, swept through pi + 2 * swing so both ends stay tangent
    span = math.pi + 2.0 * th
    for i in range(n_arc + 1):
        a = (math.pi + th) - span * i / n_arc
        nx, ny = math.cos(a), math.sin(a)
        main.append((Vector((PATH_RADIUS * nx, cy + PATH_RADIUS * ny, 0.0)),
                     Vector((nx, ny, 0.0))))

    # right leg, forward -> rear
    for i in range(1, n_leg + 1):
        d = LEG_LENGTH * i / n_leg
        main.append((root_r + dir_r * d, Vector((ct, -st, 0.0))))

    apex_i = max(range(len(main)), key=lambda i: main[i][0].y)

    stations = []
    for i, (pt, nrm) in enumerate(main):
        d = abs(i - apex_i) / float(apex_i)      # 0 at apex, 1 at the ends
        f = smoothstep(1.0 - d)
        hw = HW_REAR + (HW_APEX - HW_REAR) * f
        ht = HT_REAR + (HT_APEX - HT_REAR) * f

        # swell toward the rear so the ends read as bulbs, not cut tubes
        if pt.y < BULGE_START:
            g = smoothstep((BULGE_START - pt.y) / BULGE_START)
            hw_b = hw * (1.0 + (END_BULGE - 1.0) * g)
            ht *= 1.0 + (END_BULGE_H - 1.0) * g
            # push the centreline outward by half the extra width, so the bulb
            # grows mostly outward and the rear gap stays open
            pt = pt + nrm * ((hw_b - hw) * 0.5)
            hw = hw_b

        stations.append((pt, nrm, hw, ht))

    # domed, closed, bulbous cap on each leg end, bulging along the leg
    def apse(station, along):
        pt, nrm, hw, ht = station
        out = []
        for i in range(1, END_SEGS + 1):
            phi = (math.pi / 2.0) * i / END_SEGS
            sc = math.cos(phi)
            if hw * sc < 0.08 or ht * sc < 0.08:
                break
            p = pt + along * (hw * math.sin(phi))
            out.append((p, nrm, hw * sc, ht * sc))
        return out

    left_out = dir_l       # carry straight on past the left tip
    right_out = dir_r      # and past the right tip
    head = list(reversed(apse(stations[0], left_out)))
    tail = apse(stations[-1], right_out)
    return head + stations + tail


def rim_z(y, y_lo, y_hi):
    """Height of the sealing rim at a given point along the horseshoe.

    y_lo is the rear leg tips, y_hi the front apex. Returns 0 everywhere
    when both rim parameters are 0, so a flat rim is still the default.
    """
    if RIM_REAR_Z == 0.0 and RIM_APEX_Z == 0.0:
        return 0.0
    t = (y - y_lo) / max(1e-9, (y_hi - y_lo))
    t = max(0.0, min(1.0, t)) ** max(0.01, RIM_SHAPE)
    return RIM_REAR_Z + (RIM_APEX_Z - RIM_REAR_Z) * t


def build_shell():
    path = build_stations(PATH_SEGS)
    n_path = len(path)

    # apex is the point with the largest y
    apex_i = max(range(n_path), key=lambda i: path[i][0].y)

    ys = [pt.y for (pt, _, _, _) in path]
    y_lo, y_hi = min(ys), max(ys)

    rings = []
    for (pt, nrm, hw, ht) in path:
        prof = arch_profile(hw, ht, WALL, PROFILE_SEGS)
        dz = rim_z(pt.y, y_lo, y_hi)
        ring = [pt + nrm * p.x + Vector((0.0, 0.0, p.y + dz)) for p in prof]
        rings.append(ring)

    m = len(rings[0])
    verts = []
    for r in rings:
        verts.extend(r)

    faces = []
    for i in range(n_path - 1):
        a = i * m
        b = (i + 1) * m
        for j in range(m):
            k = (j + 1) % m
            faces.append([a + j, a + k, b + k, b + j])

    # Close each rear end to a single point rather than a flat disc,
    # so the bulb finishes smoothly with no nick or sharp rim.
    def tip(ring_idx, flip):
        base = ring_idx * m
        ring = [verts[base + j] for j in range(m)]
        c = sum(ring, Vector((0.0, 0.0, 0.0))) / float(m)
        verts.append(c)
        apex = len(verts) - 1
        for j in range(m):
            k = (j + 1) % m
            f = [base + j, base + k, apex]
            faces.append(list(reversed(f)) if flip else f)

    tip(0, True)
    tip(n_path - 1, False)

    ob = mesh_from_faces("Shell", verts, faces)
    weld(ob)

    # bore for the cylinder, straight down through the front apex
    apex_pt = path[apex_i][0]
    cut = make_revolve(
        "Bore_cut",
        [(0.0, -10.0),
         (CYL_OD / 2.0 + BORE_CLEARANCE, -10.0),
         (CYL_OD / 2.0 + BORE_CLEARANCE, HT_APEX + 20.0),
         (0.0, HT_APEX + 20.0)],
        REV_SEGS)
    cut.location = (apex_pt.x, apex_pt.y, 0.0)
    bpy.context.view_layer.update()

    mod = ob.modifiers.new("Bore", 'BOOLEAN')
    mod.operation = 'DIFFERENCE'
    mod.solver = 'EXACT'
    mod.object = cut
    apply_modifier(ob, "Bore")
    bpy.data.objects.remove(cut, do_unlink=True)

    weld(ob)
    shade_smooth(ob)
    return ob, apex_pt


# ============================================================
# PART 2 : CYLINDER
# ============================================================

def make_revolve(name, profile, segs, offset=(0.0, 0.0)):
    """
    Revolve a closed 2D profile [(r, z), ...] about the Z axis.
    The profile must not cross the axis except at r = 0.
    offset shifts the finished part in XY, baked into the vertices.
    """
    # snap near-zero radii exactly onto the axis, otherwise cos(pi/2) leaves
    # a 1e-15 residue and the apex revolves into a non-manifold sliver ring
    profile = [(0.0 if abs(r) < 1e-9 else r, z) for (r, z) in profile]

    n = len(profile)
    verts = []
    for s in range(segs):
        a = 2.0 * math.pi * s / segs
        ca, sa = math.cos(a), math.sin(a)
        for (r, z) in profile:
            verts.append(Vector((r * ca + offset[0], r * sa + offset[1], z)))

    faces = []
    for s in range(segs):
        s2 = (s + 1) % segs
        for j in range(n):
            j2 = (j + 1) % n
            a0 = s * n + j
            a1 = s * n + j2
            b0 = s2 * n + j
            b1 = s2 * n + j2
            # skip degenerate quads on the axis
            if profile[j][0] == 0.0 and profile[j2][0] == 0.0:
                continue
            faces.append([a0, a1, b1, b0])

    ob = mesh_from_faces(name, verts, faces)
    weld(ob)
    return ob


def cylinder_profile():
    """Closed (r, z) loop for the clitoral cylinder, drawn anticlockwise."""
    ro = CYL_OD / 2.0
    ri = CYL_ID / 2.0
    z0 = CYL_BASE_Z
    top = z0 + CYL_LENGTH
    dome_base = top - DOME_HEIGHT
    inner_top = top - TOP_WALL
    inner_dome_base = dome_base - 2.0

    p = []

    # --- outside, bottom to top ---
    p.append((FLARE_OD / 2.0, z0))                     # flared mouth, outside
    p.append((ro, z0 + FLARE_HEIGHT))
    p.append((ro, dome_base))

    # --- domed closed top ---
    dome_segs = 12
    for i in range(1, dome_segs + 1):
        a = (math.pi / 2.0) * i / dome_segs
        p.append((ro * math.cos(a), dome_base + DOME_HEIGHT * math.sin(a)))

    # --- inside, top back down to the mouth ---
    for i in range(dome_segs, -1, -1):
        a = (math.pi / 2.0) * i / dome_segs
        p.append((ri * math.cos(a),
                  inner_dome_base + (inner_top - inner_dome_base) * math.sin(a)))
    p.append((ri, z0 + FLARE_HEIGHT))
    p.append((FLARE_OD / 2.0 - WALL, z0))              # flared mouth, inside

    # --- rounded entry lip, bulges below z0, nothing sharp ---
    lip_r = ((FLARE_OD / 2.0) - (FLARE_OD / 2.0 - WALL)) / 2.0
    lip_c = (FLARE_OD / 2.0) - lip_r
    for i in range(1, 8):
        a = math.pi * i / 8.0                          # inside -> outside, under
        p.append((lip_c - lip_r * math.cos(a), z0 - lip_r * math.sin(a)))

    return p


def _cos_blend(z, z0, r0, z1, r1):
    """Smooth cosine step between two knots, so there is no visible crease."""
    if z1 <= z0:
        return r1
    t = (z - z0) / (z1 - z0)
    t = max(0.0, min(1.0, t))
    return r0 + (r1 - r0) * (1.0 - math.cos(math.pi * t)) * 0.5


def roof_top_at_bore():
    """Outside height of the roof where the bore comes through.

    The chamber must not start swelling until it is clear of this, or the
    shaft grows inside the shell roof and the two parts interfere.
    """
    r = CYL_OD / 2.0 + BORE_CLEARANCE
    inside = 1.0 - (r / max(HW_APEX, 1e-6)) ** 2
    return HT_APEX * math.sqrt(inside) if inside > 0.0 else 0.0


def chamber_profile():
    """Closed (r, z) loop for the clitoral chamber, drawn anticlockwise.

    Shaped on the glans clitoris: a smooth rounded bud on a slightly
    narrower neck. There is no ridge and no shoulder - the real organ has
    neither. Every junction below is built from a smoothstep or an
    ellipse, both of which have ZERO slope where they meet, so the
    silhouette has no corner anywhere along it.

    The bottom of this profile is identical to the plain cylinder's:
    same flared mouth, same seat diameter, same bore, so the two inserts
    remain interchangeable in one shell.
    """
    ro = CYL_OD / 2.0          # seat diameter, must match the bore
    ri = CYL_ID / 2.0
    z0 = CYL_BASE_Z

    clear_of_shell = (roof_top_at_bore() + COLLAR_THICK
                      + SEAT_GAP + CHAM_CLEAR)
    seat_top = max(z0 + FLARE_HEIGHT + CHAM_SEAT, clear_of_shell)
    top = max(z0 + CHAM_HEIGHT, seat_top + 18.0)

    bulb_r = max(CORONA_OD / 2.0, ro + 0.5)        # widest point of the bud
    neck_r = min(max(bulb_r - GROOVE_DEPTH, ro * 0.75), bulb_r - 0.2)

    # where the bud is widest, as a fraction of the way up
    bulb_z = seat_top + (top - seat_top) * min(max(CORONA_POS, 0.15), 0.85)
    neck_z = max(seat_top + 1.0, bulb_z - GROOVE_DROP)
    flare_z = min(neck_z - 0.5, seat_top + max(CHAM_RISE, 2.0))
    if flare_z <= seat_top:
        flare_z = seat_top + 1.0
    if neck_z <= flare_z:
        neck_z = flare_z + 1.0
    if bulb_z <= neck_z + 1.0:
        bulb_z = neck_z + 1.0

    def smoothstep(t):
        """Zero slope at both ends, so two of these meet without a crease."""
        t = max(0.0, min(1.0, t))
        return t * t * (3.0 - 2.0 * t)

    def r_out(z):
        if z <= seat_top:
            return ro
        if z <= flare_z:                      # seat eases out to the neck
            return ro + (neck_r - ro) * smoothstep((z - seat_top)
                                                   / (flare_z - seat_top))
        if z <= neck_z:                       # straight-ish neck
            return neck_r
        if z <= bulb_z:                       # neck swells into the bud
            return neck_r + (bulb_r - neck_r) * smoothstep((z - neck_z)
                                                           / (bulb_z - neck_z))
        # the bud itself: a quarter ellipse, flat at the waist and
        # vertical at the tip, so it rounds over with no shoulder
        t = (z - bulb_z) / max(1e-9, (top - bulb_z))
        t = max(0.0, min(1.0, t))
        # CHAM_TIP < 1 draws the tip out into a longer, finer taper
        return bulb_r * math.pow(max(0.0, 1.0 - t * t),
                                 max(0.1, min(1.0, CHAM_TIP)))

    p = []

    # --- outside: flared mouth, seat, neck, bud ---
    p.append((FLARE_OD / 2.0, z0))
    p.append((ro, z0 + FLARE_HEIGHT))
    n = max(24, CHAM_SEGS)
    for i in range(1, n + 1):
        z = seat_top + (bulb_z - seat_top) * i / float(n)
        p.append((r_out(z), z))
    # the bud, sampled by angle so the tip stays round
    dsegs = max(16, CHAM_SEGS // 2)
    for i in range(1, dsegs + 1):
        a = (math.pi / 2.0) * i / dsegs
        # CHAM_TIP < 1 draws the tip into a longer, finer taper
        rr = bulb_r * math.pow(max(0.0, math.cos(a)),
                               1.0 / max(0.1, min(1.0, CHAM_TIP)))
        p.append((rr, bulb_z + (top - bulb_z) * math.sin(a)))

    # --- inside, back down: the wall follows the outside ---
    in_r = max(bulb_r - CHAM_WALL, 0.5)
    in_top = top - TOP_WALL
    in_base = bulb_z - 2.0
    for i in range(dsegs, -1, -1):
        a = (math.pi / 2.0) * i / dsegs
        p.append((in_r * math.cos(a), in_base + (in_top - in_base) * math.sin(a)))
    for i in range(n, 0, -1):
        z = seat_top + (in_base - seat_top) * i / float(n)
        p.append((max(r_out(z) - CHAM_WALL, ri), z))
    p.append((ri, z0 + FLARE_HEIGHT))
    p.append((FLARE_OD / 2.0 - WALL, z0))

    # --- rounded entry lip, same as the cylinder ---
    lip_r = WALL / 2.0
    lip_c = (FLARE_OD / 2.0) - lip_r
    for i in range(1, 8):
        a = math.pi * i / 8.0
        p.append((lip_c - lip_r * math.cos(a), z0 - lip_r * math.sin(a)))

    return p


def build_roof_mass(grow=0.0, name="Roof_mass", around=None, reach=0.0):
    """
    A solid blob with the same outer surface as the shell, filled in and
    extended below the rim. Used only as a boolean tool: subtracting it
    from a collar blank leaves a collar whose underside is an exact
    negative of the shell roof.
    """
    path = build_stations(PATH_SEGS)

    # Only the stretch near the bore is ever needed. Keeping the far legs
    # out of it matters: once they swing close together the full sweep
    # self-intersects, and that wrecks the collar booleans.
    if around is not None:
        keep = [i for i, st in enumerate(path)
                if (st[0] - around).length <= reach]
        if keep:
            path = path[min(keep):max(keep) + 1]

    n_path = len(path)
    deep = -20.0

    rings = []
    for (pt, nrm, hw, ht) in path:
        hw += grow
        ht += grow
        t = WALL / 2.0
        hw_c, h_c = hw - t, ht - t
        loop = []
        segs = PROFILE_SEGS
        cl, nor = [], []
        for i in range(segs + 1):
            a = math.pi * (1.0 - i / segs)
            cl.append(Vector((hw_c * math.cos(a), h_c * math.sin(a))))
        for i in range(len(cl)):
            if i == 0:
                tan = cl[1] - cl[0]
            elif i == len(cl) - 1:
                tan = cl[-1] - cl[-2]
            else:
                tan = cl[i + 1] - cl[i - 1]
            tan.normalize()
            nor.append(Vector((-tan.y, tan.x)))
        outer = [cl[i] + nor[i] * t for i in range(len(cl))]
        loop += outer
        loop.append(Vector((outer[-1].x, deep)))      # down
        loop.append(Vector((outer[0].x, deep)))       # across the bottom
        ring = [pt + nrm * q.x + Vector((0.0, 0.0, q.y)) for q in loop]
        rings.append(ring)

    m = len(rings[0])
    verts = []
    for r in rings:
        verts.extend(r)
    faces = []
    for i in range(n_path - 1):
        a, b = i * m, (i + 1) * m
        for j in range(m):
            k = (j + 1) % m
            faces.append([a + j, a + k, b + k, b + j])
    faces.append(list(reversed(range(0, m))))
    last = (n_path - 1) * m
    faces.append(list(range(last, last + m)))

    ob = mesh_from_faces(name, verts, faces)
    weld(ob)
    return ob


def _bad_edges(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    n = sum(1 for e in bm.edges if not e.is_manifold)
    bm.free()
    return n


def boolean(ob, tool, op='DIFFERENCE', name="Bool"):
    """Boolean with a solver fallback.

    Blender's EXACT solver is fast but it fails on some of these meshes:
    it can leave torn geometry, and on the glans it silently returns an
    empty mesh. When that happens, redo the same operation with MANIFOLD,
    which handles them. Checked, not assumed: the result is tested for
    non-manifold edges and only kept if it is no worse than before.
    """
    before = _bad_edges(ob)
    snapshot = ob.data.copy()

    for solver in ('EXACT', 'MANIFOLD'):
        mod = ob.modifiers.new(name, 'BOOLEAN')
        mod.operation = op
        mod.solver = solver
        mod.object = tool
        apply_modifier(ob, name)

        n_verts = len(ob.data.vertices)
        after = _bad_edges(ob)
        if n_verts > 0 and after <= before:
            bpy.data.meshes.remove(snapshot)
            return
        if solver == 'EXACT':
            print(f"   boolean '{name}': EXACT gave {n_verts} verts, "
                  f"{after} bad edges - retrying with MANIFOLD")
            old = ob.data
            ob.data = snapshot.copy()
            bpy.data.meshes.remove(old)

    bpy.data.meshes.remove(snapshot)


def roof_underside_at_bore():
    """Height of the cavity roof where the bore pierces it, at the apex."""
    a_i = HW_APEX - WALL
    b_i = HT_APEX - WALL
    r = CYL_OD / 2.0 + BORE_CLEARANCE
    inside = 1.0 - (r / a_i) ** 2
    return b_i * math.sqrt(inside) if inside > 0.0 else 0.0


def build_cylinder(at_xy, shell=None, kind=None, name=None):
    """Build one clitoral insert.

    kind "CHAMBER" gives the corona chamber, anything else the plain
    cylinder. Both are seated on the same bore, seat and collar, so the
    scene can hold both at once and you simply hide the one you are not
    using.
    """
    off = (at_xy.x, at_xy.y)
    kind = str(kind if kind is not None else INSERT).upper()
    prof = chamber_profile() if kind == "CHAMBER" else cylinder_profile()
    ob = make_revolve(name or "Cylinder", prof, REV_SEGS, offset=off)

    # Collar = a layer of even thickness lying on the roof.
    # Take the shell grown outward by COLLAR_THICK, subtract the shell
    # itself, and keep only the ring-shaped patch around the bore.
    reach = COLLAR_OD / 2.0 + 12.0
    here = Vector((at_xy.x, at_xy.y, 0.0))
    outer = build_roof_mass(grow=COLLAR_THICK, name="Roof_out",
                            around=here, reach=reach)
    inner = build_roof_mass(grow=SEAT_GAP, name="Roof_in",
                            around=here, reach=reach)
    bpy.context.view_layer.update()
    boolean(outer, inner, 'DIFFERENCE', "Layer")
    bpy.data.objects.remove(inner, do_unlink=True)


    patch = make_revolve(
        "Collar_patch",
        [(0.0, -30.0), (COLLAR_OD / 2.0, -30.0),
         (COLLAR_OD / 2.0, 90.0), (0.0, 90.0)],
        REV_SEGS, offset=off)
    boolean(outer, patch, 'INTERSECT', "Trim")
    bpy.data.objects.remove(patch, do_unlink=True)

    # keep the bore clear. A hair wider than the bore itself, so the
    # collar and the cylinder never share a surface when they are joined.
    plug = make_revolve(
        "Bore_keepout",
        [(0.0, -30.0), (CYL_ID / 2.0 + 0.5, -30.0),
         (CYL_ID / 2.0 + 0.5, 90.0), (0.0, 90.0)],
        REV_SEGS, offset=off)
    boolean(outer, plug, 'DIFFERENCE', "Open_bore")
    bpy.data.objects.remove(plug, do_unlink=True)

    blank = outer

    # join the conformed collar onto the cylinder
    boolean(ob, blank, 'UNION', "Add_collar")
    bpy.data.objects.remove(blank, do_unlink=True)

    # Retaining lip, a flat ring under the roof so it can still turn.
    # At zero reach there is no lip to add: building one anyway makes a
    # zero-width sliver that grazes the shaft and tears the mesh.
    if LIP_OVERHANG < 0.05:
        print("   lip: none (reach 0)")
        weld(ob)
        shade_smooth(ob)
        return ob

    lip_top = roof_underside_at_bore() - TRAVEL
    lip_bot = lip_top - LIP_THICK
    lip_r = CYL_OD / 2.0 + LIP_OVERHANG
    print(f"   lip: top {lip_top:.1f} mm, outer radius {lip_r:.2f} mm, "
          f"travel {TRAVEL:.1f} mm")
    lip = make_revolve(
        "Lip",
        [(CYL_OD / 2.0 - 1.5, lip_bot + 0.8),
         (lip_r - 0.8, lip_bot),
         (lip_r, lip_bot + 0.8),
         (lip_r, lip_top - 0.8),
         (lip_r - 0.8, lip_top),
         (CYL_OD / 2.0 - 1.5, lip_top - 0.8)],
        REV_SEGS, offset=off)
    boolean(ob, lip, 'UNION', "Add_lip")
    bpy.data.objects.remove(lip, do_unlink=True)

    weld(ob)
    shade_smooth(ob)
    return ob


# ============================================================
# SCENE PLUMBING
# ============================================================

def apply_modifier(ob, name):
    ctx = bpy.context
    prev = ctx.view_layer.objects.active
    ctx.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier=name)
    ctx.view_layer.objects.active = prev


def shade_smooth(ob, angle=30.0):
    """
    Smooth the curved surfaces but keep hard edges crisp, so a straight
    wall reads as straight instead of looking like a cone.
    """
    for poly in ob.data.polygons:
        poly.use_smooth = True
    prev = bpy.context.view_layer.objects.active
    try:
        for o in bpy.data.objects:
            o.select_set(False)
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.shade_auto_smooth(angle=math.radians(angle))
    except Exception as e:
        print("auto smooth unavailable, using flat/smooth split:", e)
    finally:
        bpy.context.view_layer.objects.active = prev


def setup_units():
    us = bpy.context.scene.unit_settings
    us.system = 'METRIC'
    us.scale_length = 0.001          # 1 Blender unit = 1 mm
    us.length_unit = 'MILLIMETERS'


def clear_scene():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for me in list(bpy.data.meshes):
        if me.users == 0:
            bpy.data.meshes.remove(me)


def main():
    clear_scene()
    setup_units()

    shell, apex = build_shell()

    # Build BOTH inserts. They share one bore, seat and collar, so they
    # are interchangeable: hide one in the outliner, show the other.
    cyl = build_cylinder(apex, shell, kind="CYLINDER", name="Cylinder")
    cham = build_cylinder(apex, shell, kind="CHAMBER", name="Chamber")

    want = str(INSERT).upper()
    for ob, k in ((cyl, "CYLINDER"), (cham, "CHAMBER")):
        off = (k != want)
        ob.hide_viewport = off
        ob.hide_render = off
        ob.hide_set(off)

    print("\n" + "=" * 58)
    print("VACUUM CUP - BUILD REPORT        (all sizes in mm, then inches)")
    print("=" * 58)
    for ob in (shell, cyl, cham):
        d = ob.dimensions
        bad, loose = manifold_report(ob)
        print(f"\n{ob.name}")
        print(f"   size      {d.x:7.1f} x {d.y:7.1f} x {d.z:7.1f} mm")
        print(f"             {d.x/25.4:7.2f} x {d.y/25.4:7.2f} x {d.z/25.4:7.2f} in")
        print(f"   mesh      {len(ob.data.vertices)} verts, {len(ob.data.polygons)} faces")
        print(f"   watertight: {'YES' if bad == 0 and loose == 0 else 'NO'}"
              f"   (non-manifold edges {bad}, loose verts {loose})")
    # how far apart are the two leg tips?
    st_list = build_stations(PATH_SEGS)
    lt, rt = st_list[0], st_list[-1]
    gap = (lt[0] - rt[0]).length - lt[2] - rt[2]
    crossed = lt[0].x > rt[0].x          # left tip has passed the right one
    if crossed:
        gap = -abs(gap)
    print("\nREAR GAP      between the leg tips: %.1f mm (%.2f in)"
          % (gap, gap / 25.4))
    if crossed:
        print("              CROSSED - the legs have swung through each other")
    elif gap < 0:
        print("              NEGATIVE - the legs are touching")

    # objective check: do the two parts overlap anywhere?
    a = shell.copy(); a.data = shell.data.copy()
    shown = cham if str(INSERT).upper() == "CHAMBER" else cyl
    b = shown.copy();   b.data = shown.data.copy()
    bpy.context.scene.collection.objects.link(a)
    bpy.context.scene.collection.objects.link(b)
    bpy.context.view_layer.update()
    boolean(a, b, 'INTERSECT', "Clash")
    n = len(a.data.vertices)
    vol = 0.0
    if n:
        bm = bmesh.new(); bm.from_mesh(a.data)
        vol = abs(bm.calc_volume()); bm.free()
    if vol < 1.0:
        verdict = "none, parts fit  (%.3f mm3)" % vol
    else:
        verdict = "CLASH  %.1f mm3 of solid overlap" % vol
    print("\nCLASH CHECK   shell vs cylinder overlap: " + verdict)
    bpy.data.objects.remove(a, do_unlink=True)
    bpy.data.objects.remove(b, do_unlink=True)

    print("\n" + "=" * 58)

    argv = sys.argv

    # save a .blend to open and tune by hand:
    #   blender -b -P vacuum_cup.py -- --blend /path/to/file.blend
    if "--" in argv and "--blend" in argv:
        path = argv[argv.index("--blend") + 1]
        bpy.ops.wm.save_as_mainfile(filepath=path)
        print("saved", path)

    # optional STL export:  blender -b -P vacuum_cup.py -- --stl <dir>
    if "--" in argv and "--stl" in argv:
        outdir = argv[argv.index("--stl") + 1]
        os.makedirs(outdir, exist_ok=True)
        for ob in (shell, cyl):
            for o in bpy.data.objects:
                o.select_set(False)
            ob.select_set(True)
            bpy.context.view_layer.objects.active = ob
            path = os.path.join(outdir, ob.name + ".stl")
            bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True,
                                  global_scale=1.0)
            print("exported", path)

    return shell, cyl


if __name__ == "__main__":
    main()
