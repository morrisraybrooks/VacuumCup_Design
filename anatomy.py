"""
Anatomical reference form for the vacuum cup
============================================

A soft-tissue reference body for checking SEAL CONTACT: does the shell's
sealing rim stay on raised tissue all the way round, or does it ride off
onto flat skin where it cannot hold vacuum?

This is a smooth parametric surface, not a scan. It exists to answer one
geometric question, and it is driven by the same horseshoe centreline the
shell is, so the two are directly comparable.

The surface is a height field over a base plate, closed into a solid:

    z = MOUNS_RISE(y) + CREST_H(y) * exp(-(d/CREST_W)^2)

where d is the distance from the shell's own centreline path. The two
ridges are therefore exactly under the sealing rim by construction, and
CREST_OFFSET slides them inboard or outboard of it.

UNITS: millimetres, matching vacuum_cup.py.

    blender -b -y vacuum_cup.blend -P anatomy.py
"""

import bpy
import bmesh
import math
import sys
from mathutils import Vector

# ============================================================
# PARAMETERS (millimetres) - all assumptions, change freely
# ============================================================

PATH_RADIUS   = 38.0   # must match the shell
LEG_LENGTH    = 55.0   # must match the shell
LEG_SWING     = 11.0   # must match the shell

CREST_OFFSET  = 0.0    # + moves the mound crest OUTBOARD of the rim line
CREST_W_REAR  = 20.0   # half-width of the mound at the rear
CREST_W_APEX  = 17.0   # half-width at the front, tissue is narrower there
CREST_H_REAR  = 26.0   # how proud the tissue stands at the rear
CREST_H_APEX  = 17.0   # how proud at the front apex

MONS_RISE     = 9.0    # general rise of the whole area toward the front
MONS_SPAN     = 120.0  # over what length that rise happens

CLEFT_DEPTH   = 7.0    # how far the centre cleft sits below the base
CLEFT_W       = 9.0    # half-width of the cleft

CLIT_BUMP_H   = 5.0    # small prominence at the front apex
CLIT_BUMP_W   = 9.0

PLATE_X       = 190.0  # overall size of the skin plate
PLATE_Y       = 230.0
PLATE_Z       = -26.0  # underside of the solid

GRID_X        = 150    # resolution of the height field
GRID_Y        = 180


# ============================================================
# The shell's centreline, copied exactly from vacuum_cup.py
# ============================================================

def centreline(samples=400):
    """Points along the horseshoe the sealing rim follows."""
    th = math.radians(LEG_SWING)
    ct, st = math.cos(th), math.sin(th)
    cy = LEG_LENGTH

    root_l = Vector((-PATH_RADIUS * ct, cy - PATH_RADIUS * st, 0.0))
    root_r = Vector((PATH_RADIUS * ct, cy - PATH_RADIUS * st, 0.0))
    dir_l = Vector((st, -ct, 0.0))
    dir_r = Vector((-st, -ct, 0.0))

    pts = []
    n = samples // 3

    # left leg, tip back to the arch
    for i in range(n, -1, -1):
        pts.append(root_l + dir_l * (LEG_LENGTH * i / float(n)))
    # the front arch, tangent to both legs
    span = math.pi + 2.0 * th
    start = math.pi - th
    for i in range(1, samples - 2 * n):
        a = start - span * i / float(samples - 2 * n)
        pts.append(Vector((PATH_RADIUS * math.cos(a),
                           cy + PATH_RADIUS * math.sin(a), 0.0)))
    # right leg, arch out to the tip
    for i in range(0, n + 1):
        pts.append(root_r + dir_r * (LEG_LENGTH * i / float(n)))
    return pts


PATH = centreline()
Y_MIN = min(p.y for p in PATH)
Y_MAX = max(p.y for p in PATH)


def dist_to_path(x, y):
    """Shortest distance from (x,y) to the centreline, and the y it met it at."""
    best = 1e9
    besty = 0.0
    for p in PATH:
        dx = x - p.x
        dy = y - p.y
        d = dx * dx + dy * dy
        if d < best:
            best = d
            besty = p.y
    return math.sqrt(best), besty


def lerp(a, b, t):
    t = max(0.0, min(1.0, t))
    return a + (b - a) * t


def height(x, y):
    d, py = dist_to_path(x, y)
    d = abs(d - CREST_OFFSET)

    # front-to-back blend: 0 at the rear leg tips, 1 at the front apex
    t = (py - Y_MIN) / max(1e-6, (Y_MAX - Y_MIN))

    w = lerp(CREST_W_REAR, CREST_W_APEX, t)
    h = lerp(CREST_H_REAR, CREST_H_APEX, t)

    z = h * math.exp(-(d / w) ** 2)

    # the whole mons rises toward the front
    z += MONS_RISE * max(0.0, min(1.0, (y - Y_MIN) / MONS_SPAN)) ** 2

    # central cleft, only between the legs
    inside = abs(x) < PATH_RADIUS and y < Y_MAX
    if inside:
        z -= CLEFT_DEPTH * math.exp(-(x / CLEFT_W) ** 2)

    # clitoral prominence at the front apex
    cy_b = Y_MAX - 6.0
    rb = math.hypot(x, y - cy_b)
    z += CLIT_BUMP_H * math.exp(-(rb / CLIT_BUMP_W) ** 2)

    return z


def build():
    old = bpy.data.objects.get("Tissue")
    if old:
        bpy.data.objects.remove(old, do_unlink=True)

    bm = bmesh.new()
    rows = []
    for j in range(GRID_Y + 1):
        y = -PLATE_Y / 2.0 + PLATE_Y * j / float(GRID_Y) + (Y_MIN + Y_MAX) / 2.0
        row = []
        for i in range(GRID_X + 1):
            x = -PLATE_X / 2.0 + PLATE_X * i / float(GRID_X)
            # fade the form out to flat skin at the edges of the plate
            fx = max(0.0, 1.0 - (abs(x) / (PLATE_X / 2.0)) ** 4)
            fy = max(0.0, 1.0 - (abs(y - (Y_MIN + Y_MAX) / 2.0)
                                 / (PLATE_Y / 2.0)) ** 4)
            row.append(bm.verts.new((x, y, height(x, y) * fx * fy)))
        rows.append(row)
    bm.verts.ensure_lookup_table()

    for j in range(GRID_Y):
        for i in range(GRID_X):
            bm.faces.new((rows[j][i], rows[j][i + 1],
                          rows[j + 1][i + 1], rows[j + 1][i]))

    # close it into a solid: a flat underside plus side walls
    bot = []
    for j in range(GRID_Y + 1):
        r = []
        for i in range(GRID_X + 1):
            v = rows[j][i]
            r.append(bm.verts.new((v.co.x, v.co.y, PLATE_Z))
                     if (i in (0, GRID_X) or j in (0, GRID_Y)) else None)
        bot.append(r)

    for i in range(GRID_X):
        bm.faces.new((rows[0][i + 1], rows[0][i], bot[0][i], bot[0][i + 1]))
        bm.faces.new((rows[GRID_Y][i], rows[GRID_Y][i + 1],
                      bot[GRID_Y][i + 1], bot[GRID_Y][i]))
    for j in range(GRID_Y):
        bm.faces.new((rows[j][0], rows[j + 1][0], bot[j + 1][0], bot[j][0]))
        bm.faces.new((rows[j + 1][GRID_X], rows[j][GRID_X],
                      bot[j][GRID_X], bot[j + 1][GRID_X]))

    # the underside must use EVERY perimeter vertex the side walls used,
    # or each skipped one leaves a T-junction and a non-manifold edge
    peri = []
    peri += [bot[0][i] for i in range(GRID_X + 1)]
    peri += [bot[j][GRID_X] for j in range(1, GRID_Y + 1)]
    peri += [bot[GRID_Y][i] for i in range(GRID_X - 1, -1, -1)]
    peri += [bot[j][0] for j in range(GRID_Y - 1, 0, -1)]
    bm.faces.new(peri[::-1])

    bm.normal_update()
    bad = sum(1 for e in bm.edges if not e.is_manifold)

    me = bpy.data.meshes.new("Tissue")
    bm.to_mesh(me)
    ob = bpy.data.objects.new("Tissue", me)
    bpy.context.scene.collection.objects.link(ob)
    bm.free()

    for p in me.polygons:
        p.use_smooth = True

    # Rest the cup ON the tissue, do not bury it. The sealing rim lies in the
    # z = 0 plane, so drop the whole form until its highest point just touches
    # that plane. Everything below is then a real gap, not an assumption.
    top = max(v.co.z for v in me.vertices)
    ob.location.z = -top
    bpy.context.view_layer.update()

    # Report the gap under the sealing rim: the leak test.
    # Taken straight from the surface function, not from a BVH tree, because
    # a tree built before the drop reports the old coordinates.
    gaps = []
    for pt in PATH[::4]:
        fx = max(0.0, 1.0 - (abs(pt.x) / (PLATE_X / 2.0)) ** 4)
        fy = max(0.0, 1.0 - (abs(pt.y - (Y_MIN + Y_MAX) / 2.0)
                             / (PLATE_Y / 2.0)) ** 4)
        gaps.append(top - height(pt.x, pt.y) * fx * fy)
    print("RIM GAP  min %.2f  max %.2f  mean %.2f mm   (0 = touching)"
          % (min(gaps), max(gaps), sum(gaps) / len(gaps)))
    leak = sum(1 for g in gaps if g > 1.0) / float(len(gaps)) * 100.0
    print("RIM OFF TISSUE by >1mm along %.0f%% of its length" % leak)

    d = ob.dimensions
    print("TISSUE  %.1f x %.1f x %.1f mm   verts %d  faces %d  non-manifold %d"
          % (d.x, d.y, d.z, len(me.vertices), len(me.polygons), bad))
    return ob


if __name__ == "__main__":
    build()
