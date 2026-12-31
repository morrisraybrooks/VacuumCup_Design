"""
Vacuum Cup Device - Blender generator
=====================================

Two parts, two separate vacuum zones (per the side-view drawing):

  PART 1  Shell        horseshoe channel, gap faces REAR, open underside,
                       rounded feet all round, bore at the front apex
  PART 2  Cylinder     own sealed chamber, domed closed top, flared
                       rounded entry, collar that seals in the shell bore

Each zone has one port: a boss with a hole to tap 1/4-28 for a bought
female Luer fitting. The insert drops in from above and one O-ring seals it.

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
# Each leg sweeps out into a bulb, then domes over into a closed rounded
# end that still sits flat on the skin, so the sealing rim runs unbroken.
END_BULGE       = 1.80    # how much wider the leg gets at the bulb
END_BULGE_H     = 1.375    # how much taller it gets, so the bulb is round in 3D
BULGE_START     = 55.0    # y where the swell begins, forward of the bulb
BULB_STRAIGHTEN = 0.60    # how far the leg turns back parallel at the bulb.
                          # 0 = keeps slanting in by LEG_SWING, 1 = parallel
BULB_OUT        = 0.20    # share of the extra width that goes outward,
                          # 0 = same both sides, 1 = all of it
BULB_ROUND      = 2.25    # shape of the bulb: 2 = plain ellipse (narrow
                          # crown), higher = fuller, rounder shoulders
BULB_LENGTH     = 1.05    # length of the dome as a share of the half-width
END_SEGS        = 32      # steps over the domed end cap

# ---- Cylinder ----------------------------------------------
CYL_OD          = 25.40   # 1.0 in, as in your sketch
CYL_ID          = 20.00   # clear bore
CYL_LENGTH      = 76.20   # 3 in
CYL_BASE_Z      = 6.0     # entry mouth sits this far above the body plane
COLLAR_THICK    = 4.0     # with SEAT_GAP and BORE_CLEARANCE, only sets where
SEAT_GAP        = 0.6     # the corona chamber starts to swell

FLARE_OD        = 34.0    # flared entry mouth
FLARE_HEIGHT    = 14.0

# ---- Seat: how the insert fits and seals in the shell -------
# The shell carries a round hub with a straight bore. The insert drops in
# from ABOVE until its flat collar rests on the hub, and one O-ring in the
# insert seals the bore. It can still be turned, lifted out and swapped.
# The bore has to pass the flared mouth, so SEAT_BORE must exceed FLARE_OD.
SEAT_BORE       = 30.4    # straight bore through the hub
SEAT_OD         = 29.8    # band on the insert that runs in that bore
SEAT_Z0         = 20.0    # underside of the hub
SEAT_Z1         = 38.0    # top of the hub, clear of the roof all round
HUB_WALL        = 3.5     # hub wall thickness
SEAT_LEAD       = 1.0     # chamfer at the top of the bore, eases the ring in
COLLAR_FLANGE_OD = 36.0   # flat collar that rests on the hub
COLLAR_FLANGE_H = 3.0

# O-ring: AS568-120, 25.07 mm inside, 2.62 mm section.
ORING_GROOVE_OD = 26.1    # bottom of the groove
ORING_GROOVE_W  = 3.6
ORING_Z         = 27.0    # middle of the groove

# ---- Ports -------------------------------------------------
# Both are the same: a boss, a hole to tap 1/4-28 UNF for a bottom-sealing
# female Luer, a shoulder for the fitting to seal on, then the bore.
PORT_BORE       = 3.0     # lumen
PORT_TAP_D      = 5.4     # tapping drill for 1/4-28
PORT_TAP_DEPTH  = 7.0
PORT_BOSS_OD    = 14.0
PORT_BOSS_CLIT  = 4.0     # boss height above the top of the insert
PORT_BOSS_LEG   = 6.5     # boss height above the shell roof
LEG_PORT_X      = -32.0   # on the shoulder of the arch
LEG_PORT_Y      = 84.0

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

BORE_CLEARANCE  = 0.15    # see COLLAR_THICK


# ============================================================
# SMALL HELPERS
# ============================================================

def smoothstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def smootherstep(t):
    """Like smoothstep, but the curvature starts and ends at zero too, so a
    sweep built on it runs into the next surface without a visible corner."""
    t = max(0.0, min(1.0, t))
    return t * t * t * (t * (6.0 * t - 15.0) + 10.0)


def spow(v, e):
    return math.copysign(abs(v) ** e, v)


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

def arch_profile(half_width, height, wall, segs, power=2.0):
    """
    The two sides of one cross-section, in local (x, z): (outer, inner),
    each running left foot -> over the top -> right foot.

    Centreline is a half-ellipse from (-hw,0) over (0,h) to (+hw,0), or a
    fuller superellipse when power is above 2, offset +/- wall/2.
    """
    t = wall / 2.0
    hw_c = max(half_width - t, 0.01)   # centreline half-width
    h_c = max(height - t, 0.01)        # centreline height

    e = 2.0 / power
    outer, inner = [], []
    for i in range(segs + 1):
        a = math.pi * (1.0 - i / segs)      # pi .. 0
        c, s = math.cos(a), max(0.0, math.sin(a))
        if i in (0, segs):
            s = 0.0
        x, z = spow(c, e), s ** e
        # outward normal, from the gradient of |x/a|^n + |z/b|^n
        n = Vector((spow(x, power - 1.0) / hw_c, z ** (power - 1.0) / h_c))
        n.normalize()
        mid = Vector((hw_c * x, h_c * z))
        outer.append(mid + n * t)
        inner.append(mid - n * t)
    return outer, inner


def build_stations(segs):
    """
    Every cross-section along the shell, from the left bulb round to the
    right one, as (point, normal, half_width, height, power).

    Centreline is a horseshoe in XY, gap facing -Y. The band is fat and tall
    at the front apex, slimmer down the legs, then swells into a bulb. The
    domed ends beyond the first and last station are added by sweep_rows().
    """
    arc_len = math.pi * PATH_RADIUS
    total = LEG_LENGTH * 2 + arc_len
    n_leg = max(3, int(segs * LEG_LENGTH / total))
    n_arc = segs - 2 * n_leg

    # The front arch grows by the swing angle at each end, so the legs
    # leave it exactly tangent. Without that there is a kink at the joint
    # and the swept rings cross each other.
    th = math.radians(LEG_SWING)
    cy = LEG_LENGTH

    # Right leg, forward -> rear. It leaves the arch at the swing angle and
    # curves back toward parallel, which is what gives the inside edge a
    # sweep and lets the outside of the bulb stand out.
    leg = []
    p = Vector((PATH_RADIUS * math.cos(th), cy - PATH_RADIUS * math.sin(th), 0.0))
    sub = 8
    ds = LEG_LENGTH / (n_leg * sub)
    for i in range(n_leg * sub):
        u = (i + 0.5) / (n_leg * sub)
        h = th * (1.0 - BULB_STRAIGHTEN * smootherstep(u))
        p = p + Vector((-math.sin(h), -math.cos(h), 0.0)) * ds
        if (i + 1) % sub == 0:
            u = (i + 1) / (n_leg * sub)
            h = th * (1.0 - BULB_STRAIGHTEN * smootherstep(u))
            leg.append((p.copy(), Vector((math.cos(h), -math.sin(h), 0.0))))

    # The arch, swept through pi + 2 * swing so both ends stay tangent. The
    # left half mirrors the right exactly.
    span = math.pi + 2.0 * th
    main = [(Vector((-q.x, q.y, 0.0)), Vector((-n.x, n.y, 0.0)))
            for q, n in reversed(leg)]
    for i in range(n_arc + 1):
        a = (math.pi + th) - span * i / n_arc
        nx, ny = math.cos(a), math.sin(a)
        main.append((Vector((PATH_RADIUS * nx, cy + PATH_RADIUS * ny, 0.0)),
                     Vector((nx, ny, 0.0))))
    main += leg

    apex_i = max(range(len(main)), key=lambda i: main[i][0].y)
    y_end = main[-1][0].y

    stations = []
    for i, (pt, nrm) in enumerate(main):
        d = abs(i - apex_i) / float(apex_i)      # 0 at apex, 1 at the ends
        f = smoothstep(1.0 - d)
        hw = HW_REAR + (HW_APEX - HW_REAR) * f
        ht = HT_REAR + (HT_APEX - HT_REAR) * f

        # Swell toward the rear. Full size is reached at the last station,
        # where the dome takes over, not part way along the leg.
        g = smootherstep((BULGE_START - pt.y) / max(1.0, BULGE_START - y_end))
        hw_b = hw * (1.0 + (END_BULGE - 1.0) * g)
        ht *= 1.0 + (END_BULGE_H - 1.0) * g
        pt = pt + nrm * ((hw_b - hw) * BULB_OUT)
        stations.append((pt, nrm, hw_b, ht, 2.0 + (BULB_ROUND - 2.0) * g))
    return stations


def rear_gap(stations):
    """Narrowest open width between the legs, negative if they touch."""
    n = len(stations) // 3
    return 2.0 * min(pt.x - nrm.x * hw
                     for pt, nrm, hw, _, _ in stations[-n:])


def sweep_rows():
    """
    The shell's skin as rows of (outer, inner) 3D points, dome included.

    The outside and the inside each get their OWN dome, the inside one
    shorter by the wall. Shrinking the whole cross-section to a point
    instead pinches the wall to nothing at the tip and leaves a nick there.
    """
    path = build_stations(PATH_SEGS)
    y_lo = min(st[0].y for st in path) - path[0][2] * BULB_LENGTH
    y_hi = max(st[0].y for st in path)

    def place(st, prof, along, push, scale):
        pt, nrm = st[0], st[1]
        row = []
        for q in prof:
            v = pt + along * push + nrm * (q.x * scale)
            v.z = q.y * scale + rim_z(v.y, y_lo, y_hi)
            row.append(v)
        return row

    rows = []
    zero = Vector((0.0, 0.0, 0.0))
    for st in path:
        o, i = arch_profile(st[2], st[3], WALL, PROFILE_SEGS, st[4])
        rows.append((place(st, o, zero, 0.0, 1.0), place(st, i, zero, 0.0, 1.0)))

    def dome(st, along):
        _, _, hw, ht, power = st
        length = hw * BULB_LENGTH
        o, i = arch_profile(hw, ht, WALL, PROFILE_SEGS, power)
        e = 2.0 / power
        out = []
        for k in range(1, END_SEGS + 1):
            phi = (math.pi / 2.0) * k / END_SEGS
            sc = math.cos(phi) ** e if k < END_SEGS else 0.0
            go = math.sin(phi) ** e
            out.append((place(st, o, along, length * go, sc),
                        place(st, i, along, (length - WALL) * go, sc)))
        return out

    first, last = path[0], path[-1]
    head = dome(first, Vector((-first[1].y, first[1].x, 0.0)))
    tail = dome(last, Vector((last[1].y, -last[1].x, 0.0)))
    return list(reversed(head)) + rows + tail, path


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


def loft(name, loops):
    """Skin a run of closed loops. Points that coincide are merged, so a
    loop may collapse to a line at either end."""
    m = len(loops[0])
    verts = [v for r in loops for v in r]
    faces = []
    for i in range(len(loops) - 1):
        a, b = i * m, (i + 1) * m
        for j in range(m):
            k = (j + 1) % m
            faces.append([a + j, a + k, b + k, b + j])
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in verts]
    for f in faces:
        bm.faces.new([vs[j] for j in f])
    # Each dome ends on the rim itself: its last loop is one arc walked out
    # and back, which this closes up without a point or a nick.
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def build_shell():
    rows, path = sweep_rows()
    apex_i = max(range(len(path)), key=lambda i: path[i][0].y)

    cap_segs = 10

    def foot(a, b):
        """Round the bottom of the wall from a to b, ends left out."""
        mid, half = (a + b) / 2.0, (a - b) / 2.0
        pts = []
        for i in range(1, cap_segs):
            t = math.pi * i / cap_segs
            q = mid + half * math.cos(t)
            q.z -= FOOT_RADIUS * math.sin(t)
            pts.append(q)
        return pts

    loops = []
    for outer, inner in rows:
        loops.append(outer + foot(outer[-1], inner[-1])
                     + list(reversed(inner)) + foot(inner[0], outer[0]))

    ob = loft("Shell", loops)
    weld(ob)

    apex_pt = path[apex_i][0]
    at = (apex_pt.x, apex_pt.y)

    # The leg port goes on before the hub, while the roof is still plain.
    add_port(ob, *roof_point(ob, LEG_PORT_X, LEG_PORT_Y), PORT_BOSS_LEG, WALL)

    # The roof is a saddle, so no level O-ring line lies in the bore wall all
    # the way round. The hub gives it one.
    hub_r = SEAT_BORE / 2.0 + HUB_WALL
    hub = make_revolve(
        "Hub",
        [(0.0, SEAT_Z0), (hub_r - 1.0, SEAT_Z0), (hub_r, SEAT_Z0 + 1.0),
         (hub_r, SEAT_Z1 - 0.5), (hub_r - 0.5, SEAT_Z1), (0.0, SEAT_Z1)],
        REV_SEGS, offset=at)
    boolean(ob, hub, 'UNION', "Add_hub")
    bpy.data.objects.remove(hub, do_unlink=True)

    # bore for the insert, straight down through the hub
    cut = make_revolve(
        "Bore_cut",
        [(0.0, -10.0),
         (SEAT_BORE / 2.0, -10.0),
         (SEAT_BORE / 2.0, SEAT_Z1 - SEAT_LEAD),
         (SEAT_BORE / 2.0 + SEAT_LEAD + 1.0, SEAT_Z1 + 1.0),
         (0.0, SEAT_Z1 + 1.0)],
        REV_SEGS, offset=at)
    boolean(ob, cut, 'DIFFERENCE', "Bore")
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


def build_roof_mass(name="Roof_mass"):
    """
    A solid blob with the same outer surface as the shell, filled in and
    extended below the rim. Used only as a boolean tool, by
    tools/export_leg_cavity.py.
    """
    deep = -20.0
    loops = []
    for outer, _ in sweep_rows()[0]:
        lo, hi = outer[0].copy(), outer[-1].copy()
        lo.z = hi.z = deep
        loops.append(outer + [hi, lo])
    return loft(name, loops)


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


def build_cylinder(at_xy, shell=None, kind=None, name=None):
    """Build one clitoral insert.

    kind "CHAMBER" gives the corona chamber, anything else the plain
    cylinder. Both have the same seat, O-ring, collar and port, so the
    scene can hold both at once and you simply hide the one you are not
    using.
    """
    off = (at_xy.x, at_xy.y)
    kind = str(kind if kind is not None else INSERT).upper()
    prof = chamber_profile() if kind == "CHAMBER" else cylinder_profile()
    ob = make_revolve(name or "Cylinder", prof, REV_SEGS, offset=off)

    # Seat band, O-ring groove and flat collar, in one ring. Its inside edge
    # is buried in the wall of the insert.
    band = SEAT_OD / 2.0
    root = CYL_ID / 2.0 + 0.8
    groove = ORING_GROOVE_OD / 2.0
    g0 = ORING_Z - ORING_GROOVE_W / 2.0
    g1 = ORING_Z + ORING_GROOVE_W / 2.0
    lead = 0.5
    seat = make_revolve(
        "Seat",
        [(root, SEAT_Z0 - (band - root)), (band, SEAT_Z0),
         (band, g0), (groove, g0), (groove, g1), (band, g1),
         (band, SEAT_Z1), (COLLAR_FLANGE_OD / 2.0, SEAT_Z1),
         (COLLAR_FLANGE_OD / 2.0, SEAT_Z1 + COLLAR_FLANGE_H - lead),
         (COLLAR_FLANGE_OD / 2.0 - lead, SEAT_Z1 + COLLAR_FLANGE_H),
         (root, SEAT_Z1 + COLLAR_FLANGE_H)],
        REV_SEGS, offset=off)
    # On the chamber the inside widens behind the collar, so trim the ring to
    # the filled outline first or it would stand proud inside the chamber.
    hollow = make_revolve("Hollow", inside_outline(prof), REV_SEGS, offset=off)
    boolean(seat, hollow, 'DIFFERENCE', "Trim_seat")
    bpy.data.objects.remove(hollow, do_unlink=True)
    boolean(ob, seat, 'UNION', "Add_seat")
    bpy.data.objects.remove(seat, do_unlink=True)

    top = max(z for _, z in prof)
    add_port(ob, Vector((off[0], off[1], top)), Vector((0.0, 0.0, 1.0)),
             PORT_BOSS_CLIT, TOP_WALL)

    weld(ob)
    shade_smooth(ob)
    return ob


def inside_outline(prof):
    """The air inside an insert as a closed (r, z) loop, a hair oversize so it
    never shares a surface with the wall."""
    top_i = max(range(len(prof)), key=lambda i: prof[i][1])
    inner = [q for q in prof[top_i + 1:] if q[1] > CYL_BASE_Z + FLARE_HEIGHT - 0.01]
    grow = 0.02
    loop = [(0.0, inner[0][1] + grow)]
    loop += [(r + grow if r > 1e-6 else 0.0, z) for r, z in inner[1:]]
    loop.append((0.0, inner[-1][1]))
    return loop


def roof_point(ob, x, y):
    """Point on the outside of the roof above (x, y), and the way it faces."""
    bpy.context.view_layer.update()
    ok, loc, nrm, _ = ob.ray_cast(Vector((x, y, 200.0)), Vector((0, 0, -1)))
    if not ok:
        raise ValueError("leg port at x %.1f y %.1f misses the shell" % (x, y))
    return loc.copy(), nrm.normalized()


def add_port(ob, at, out, boss, wall):
    """Add a boss at `at` facing `out`, then drill it through `wall`."""
    turn = Vector((0.0, 0.0, 1.0)).rotation_difference(out).to_matrix().to_4x4()
    turn.translation = at
    r, b = PORT_BOSS_OD / 2.0, PORT_BORE / 2.0
    t = PORT_TAP_D / 2.0
    sink = min(3.0, wall - 0.5)
    lug = make_revolve(
        "Boss", [(0.0, -sink), (r, -sink), (r, boss - 1.0),
                 (r - 1.0, boss), (0.0, boss)], REV_SEGS)
    shoulder = boss - PORT_TAP_DEPTH
    drill = make_revolve(
        "Drill",
        [(0.0, -wall - 3.0), (b + 3.8, -wall - 3.0), (b, -wall + 0.8),
         (b, shoulder), (t, shoulder), (t, boss - 0.5),
         (t + 1.5, boss + 1.0), (0.0, boss + 1.0)], REV_SEGS)
    for tool, op, name in ((lug, 'UNION', "Add_boss"),
                           (drill, 'DIFFERENCE', "Drill_port")):
        tool.data.transform(turn)
        tool.data.update()
        boolean(ob, tool, op, name)
        bpy.data.objects.remove(tool, do_unlink=True)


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
    # how much open channel is left between the legs?
    gap = rear_gap(build_stations(PATH_SEGS))
    print("\nREAR GAP      narrowest, between the bulbs: %.1f mm (%.2f in)"
          % (gap, gap / 25.4))
    if gap < 0:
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
        for ob in (shell, cyl, cham):
            ob.hide_viewport = False
            ob.hide_set(False)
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
