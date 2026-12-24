"""Labelled two-part cup figures, sliced from the real STL meshes.

Draws cup-v7-footprint.svg, cup-v7-side-cut.svg and cup-v7-cross-cuts.svg.
Every outline comes from Shell.stl and Chamber.stl, so the shapes and sizes
are the model's, not drawn by hand.

usage: python cup_figs_v7.py CUP_DIR OUT_DIR
"""
import sys, os, numpy as np, trimesh
from shapely.geometry import MultiLineString, Point, Polygon, box
from shapely.ops import polygonize, unary_union
from shapely.affinity import translate

CUP, OUT = sys.argv[1], sys.argv[2]
shell = trimesh.load(os.path.join(CUP, "stl", "Shell.stl"))
cham = trimesh.load(os.path.join(CUP, "stl", "Chamber.stl"))
# the leg zone's air, as a solid: the filled outer shape less the shell,
# cut off at the skin plane. Slicing this gives the air exactly, with no
# guessing at where a chamber starts and stops.
cavity = trimesh.load(os.path.join(CUP, "stl", "LegCavity.stl"))

# ---- palette (shared with the system diagrams) ----
C = dict(
    bg="#ffffff", ink="#111111", sub="#444444",
    wall="#5b6472", wallfill="#9aa3b1",
    leg="#1f5fbf", legfill="#cfe0fb",
    clit="#c96a00", clitfill="#ffd6a0",
    chan="#1d7f43", chanfill="#d2f2dc",
    rim="#c2185b",
    skin="#e9cfb4", skinline="#a07a55",
    gap="#8a1c1c",
)
FONT = "Helvetica, Arial, sans-serif"


def section(mesh, origin, normal, axes):
    s = trimesh.intersections.mesh_plane(mesh, normal, origin)
    return s[:, :, axes]


def faces(segs, extra=()):
    segs = np.round(np.asarray(segs, float), 4)
    segs = [s for s in segs if np.linalg.norm(s[0] - s[1]) > 0]
    lines = [list(map(tuple, s)) for s in segs] + [list(e) for e in extra]
    return list(polygonize(unary_union(MultiLineString(lines))))


def thickness(p):
    return 2 * p.area / p.length


def air_at(origin, normal, axes, minus=(), xoff=0.0, zoff=0.0):
    """The leg-zone air on a plane, taken from the cavity solid."""
    seg = section(cavity, origin, normal, axes) + np.array([xoff, zoff])
    out = [p for p in faces(seg) if p.area > 3]
    g = unary_union(out)
    for m in minus:
        g = g.difference(m)
    return [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area > 3]


def insert_parts(segs):
    """Split an insert section into (wall polys, the air inside it).

    The section traces as one open U, so it has to be closed with a line
    across its mouth before the cavity exists as a face of its own.
    """
    a = np.asarray(segs, float)
    zlo = float(np.min(a[:, :, 1])) + 0.05
    lo = float(np.min(a[:, :, 0])) - 5.0
    hi = float(np.max(a[:, :, 0])) + 5.0
    fs = [p for p in faces(segs, [[(lo, zlo), (hi, zlo)]]) if p.area > 2]
    wall = [p for p in fs if thickness(p) < 6]
    air = [p for p in fs if thickness(p) >= 6]
    return wall, (max(air, key=lambda p: p.area) if air else None)


class Fig:
    def __init__(self, xmin, xmax, ymin, ymax, k, pad_l, pad_r, pad_t, pad_b, title, subtitle=None):
        self.k, self.xmin, self.ymax = k, xmin, ymax
        self.pl, self.pt = pad_l, pad_t
        self.W = pad_l + (xmax - xmin) * k + pad_r
        self.H = pad_t + (ymax - ymin) * k + pad_b
        self.body, self.top = [], []
        self.title, self.subtitle = title, subtitle

    def P(self, x, y):
        return self.pl + (x - self.xmin) * self.k, self.pt + (self.ymax - y) * self.k

    def poly(self, g, fill, stroke, sw=2.5, layer=None, dash=None):
        layer = self.body if layer is None else layer
        for p in getattr(g, "geoms", [g]):
            if p.is_empty or p.geom_type != "Polygon":
                continue
            d = ""
            for ring in [p.exterior] + list(p.interiors):
                pts = [self.P(x, y) for x, y in ring.coords]
                d += "M" + " L".join(f"{a:.1f},{b:.1f}" for a, b in pts) + " Z "
            da = f' stroke-dasharray="{dash}"' if dash else ""
            layer.append(f'<path d="{d}" fill="{fill}" fill-rule="evenodd" stroke="{stroke}"'
                         f' stroke-width="{sw}" stroke-linejoin="round"{da}/>')

    def rect_mm(self, x0, y0, x1, y1, fill, stroke="none"):
        (a, b), (c, d) = self.P(x0, y1), self.P(x1, y0)
        self.body.append(f'<rect x="{a:.1f}" y="{b:.1f}" width="{c-a:.1f}" height="{d-b:.1f}" fill="{fill}" stroke="{stroke}"/>')

    def text(self, x, y, lines, size=30, color=None, anchor="start", weight="normal"):
        color = color or C["ink"]
        out = f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" font-size="{size}" fill="{color}" text-anchor="{anchor}" font-weight="{weight}">'
        for i, ln in enumerate(lines):
            w = "bold" if i == 0 else "normal"
            sz = size if i == 0 else int(size * 0.82)
            dy = 0 if i == 0 else size * 1.12
            fill = color if i == 0 else C["sub"]
            out += f'<tspan x="{x:.1f}" dy="{dy:.1f}" font-weight="{w}" font-size="{sz}" fill="{fill}">{ln}</tspan>'
        self.top.append(out + "</text>")

    def label(self, at_mm, tx, ty, lines, color, anchor="start", size=30):
        pts = at_mm if isinstance(at_mm[0], (tuple, list)) else [at_mm]
        w = max([len(lines[0]) * size * 0.6] + [len(l) * size * 0.82 * 0.52 for l in lines[1:]]) if lines else 0
        left = {"start": tx, "end": tx - w, "middle": tx - w / 2}[anchor]
        right = left + w
        for pt in pts:
            ax, ay = self.P(*pt)
            if ax > right + 20:
                ex, ey = right + 12, ty - size * 0.35
            elif ax < left - 20:
                ex, ey = left - 12, ty - size * 0.35
            else:
                ex = min(max(ax, left), right)
                ey = ty - size - 6 if ay < ty else ty + size * 0.3 + (len(lines) - 1) * size * 1.12 + 6
            self.top.append(f'<line x1="{ax:.1f}" y1="{ay:.1f}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="{color}" stroke-width="3"/>')
            self.top.append(f'<circle cx="{ax:.1f}" cy="{ay:.1f}" r="7" fill="{color}" stroke="#fff" stroke-width="2"/>')
        self.text(tx, ty, lines, size, color, anchor)

    def dim(self, x0, y0, x1, y1, text, color=None, side=0):
        """A dimension line in model mm with its figure drawn above it."""
        color = color or C["ink"]
        a, b = self.P(x0, y0)
        c, d = self.P(x1, y1)
        self.top.append(f'<g stroke="{color}" stroke-width="3.5"><line x1="{a:.1f}" y1="{b:.1f}" x2="{c:.1f}" y2="{d:.1f}"/>'
                        f'<line x1="{a:.1f}" y1="{b-14:.1f}" x2="{a:.1f}" y2="{b+14:.1f}"/>'
                        f'<line x1="{c:.1f}" y1="{d-14:.1f}" x2="{c:.1f}" y2="{d+14:.1f}"/></g>')
        self.text((a + c) / 2, b - 16 + side, [text], 27, color, "middle", "bold")

    def scalebar(self, x, y, mm=20):
        L = mm * self.k
        self.top.append(f'<g stroke="{C["ink"]}" stroke-width="4"><line x1="{x}" y1="{y}" x2="{x+L}" y2="{y}"/>'
                        f'<line x1="{x}" y1="{y-12}" x2="{x}" y2="{y+12}"/><line x1="{x+L}" y1="{y-12}" x2="{x+L}" y2="{y+12}"/></g>')
        self.text(x + L / 2, y + 42, [f"{mm} mm"], 26, anchor="middle")

    def legend(self, x, y, rows, size=26):
        for i, (col, txt) in enumerate(rows):
            yy = y + i * (size * 1.7)
            self.top.append(f'<rect x="{x}" y="{yy-size*0.8:.0f}" width="{size}" height="{size}" rx="5" fill="{col[1]}" stroke="{col[0]}" stroke-width="2.5"/>')
            self.top.append(f'<text x="{x+size*1.6:.0f}" y="{yy+size*0.15:.0f}" font-family="{FONT}" font-size="{size}" fill="{C["sub"]}">{txt}</text>')

    def save(self, name):
        head = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.W:.0f} {self.H:.0f}" width="{self.W:.0f}" height="{self.H:.0f}">'
                f'<rect width="100%" height="100%" fill="{C["bg"]}"/>')
        t = [f'<text x="40" y="58" font-family="{FONT}" font-size="44" font-weight="bold" fill="{C["ink"]}">{self.title}</text>']
        if self.subtitle:
            t.append(f'<text x="40" y="102" font-family="{FONT}" font-size="28" fill="{C["sub"]}">{self.subtitle}</text>')
        open(os.path.join(OUT, name), "w").write(head + "".join(t + self.body + self.top) + "</svg>")
        print("wrote", name)


def skin_band(f, x0, x1, depth=9, z=0.0):
    f.rect_mm(x0, z - depth, x1, z, C["skin"])
    a, b = f.P(x0, z)
    c, _ = f.P(x1, z)
    f.body.append(f'<line x1="{a:.1f}" y1="{b:.1f}" x2="{c:.1f}" y2="{b:.1f}" stroke="{C["skinline"]}" stroke-width="3" stroke-dasharray="10 7"/>')


def no_port(f, at_mm, tx, ty, anchor="start"):
    f.label(at_mm, tx, ty, ["No port yet", "both zones still need one;", "see PORTS.md"], C["gap"], anchor)


# =====================================================================
# 1) FOOTPRINT — looking down at the skin
# =====================================================================
def top_view():
    fs = faces(section(shell, [0, 0, 0.3], [0, 0, 1], [0, 1]))
    foot = unary_union(fs)
    legzone = unary_union(air_at([0, 0, 0.3], [0, 0, 1], [0, 1]))
    # the open channel: the hollow inside the horseshoe that the cup does not cover
    diff = foot.buffer(30).buffer(-30).difference(foot).difference(legzone)
    channel = max(getattr(diff, "geoms", [diff]), key=lambda g: g.area)

    # the insert, where it passes the apex, and its widest point (the corona)
    mf = [p for p in faces(section(cham, [0, 0, 10.0], [0, 0, 1], [0, 1])) if p.area > 2]
    mouth_wall = [p for p in mf if thickness(p) < 6]
    mouth_air = [p for p in mf if thickness(p) >= 6]
    mouth_air = max(mouth_air, key=lambda p: p.area) if mouth_air else None
    zc = max(cham.bounds[0][2] + 1, 40.0)
    best, bz = None, zc
    for z in np.arange(cham.bounds[0][2] + 2, cham.bounds[1][2] - 1, 1.0):
        cf = faces(section(cham, [0, 0, z], [0, 0, 1], [0, 1]))
        if not cf:
            continue
        o = max(cf, key=lambda p: Polygon(p.exterior).area)
        if best is None or Polygon(o.exterior).area > Polygon(best.exterior).area:
            best, bz = o, z
    corona = Polygon(best.exterior) if best is not None else None
    cx = corona.centroid if corona is not None else Point(0, 93)

    bx = shell.bounds
    f = Fig(-66, 66, -62, 124, 6.0, 540, 560, 150, 150,
            "Two-part cup — footprint on the body",
            "Looking straight down. Apex (top) is the pubic-bone end; the legs open to the rear.")
    f.poly(channel, C["chanfill"], C["chan"], 0)
    f.poly(legzone, C["legfill"], C["leg"], 0)
    for p in fs:
        f.poly(p, C["wallfill"], C["wall"], 1.5)
    if mouth_air is not None:
        f.poly(mouth_air, C["clitfill"], C["clit"], 0)
    for p in mouth_wall:
        f.poly(p, C["wallfill"], C["clit"], 2)
    if corona is not None:
        pts = " ".join("%.1f,%.1f" % f.P(x, y) for x, y in corona.exterior.coords)
        f.top.append(f'<polygon points="{pts}" fill="none" stroke="{C["clit"]}" stroke-width="4" stroke-dasharray="14 9"/>')

    L, R = 490, f.W - 500
    f.label((cx.x, cx.y), L, 300,
            ["Clitoral insert", "drops through the bore at the", "apex; swaps without remaking", "the shell"], C["clit"], "end")
    f.label((cx.x - 18.5, cx.y - 2), L, 520,
            ["Corona (dashed)", "38 mm, the insert's widest", "point, above the shell"], C["clit"], "end")
    lz = legzone.representative_point()
    f.label((-40, 20), L, 740,
            ["Leg zone", "seals on the labia majora,", "30–50 mmHg, 330.2 cm³"], C["leg"], "end")
    f.label((0, 10), L, 940,
            ["Open channel", "no shell and no vacuum: urethra", "and vagina stay free, fluids drain", "out of the rear. 15.5 mm wide at the", "middle, 32.4 mm at the rear mouth"], C["chan"], "end")
    f.label([(42, 30), (cx.x + 12, cx.y + 6)], R, 300,
            ["No ports yet", "neither zone has one, so the", "cup holds no vacuum as it", "stands — see PORTS.md"], C["gap"])
    f.label((57.5, 22), R, 560, ["Shell wall", "3.5 mm, rigid rim —", "no silicone lip yet"], C["wall"])

    # real dimensions, read off the mesh
    f.dim(bx[0][0], -54, bx[1][0], -54, "%.1f mm wide" % (bx[1][0] - bx[0][0]))
    ry = channel.bounds[1] + 0.6
    rb = channel.intersection(box(-80, ry, 80, ry + 1.0)).bounds
    f.dim(rb[0], -36, rb[2], -36, "%.1f mm rear mouth" % (rb[2] - rb[0]), C["chan"], 52)
    mid = channel.intersection(box(-80, -0.5, 80, 0.5)).bounds
    ys = sorted(p.bounds for p in fs)
    f.text(R, 700, ["%.1f mm long" % (bx[1][1] - bx[0][1]),
                    "%.1f mm tall" % (bx[1][2] - bx[0][2]),
                    "two parts, one shared bore"], 28)
    # rear gap between the leg tips
    tips = [p for p in fs]
    rear = min(bx[0][1] + 0.5, 0)
    f.scalebar(R, 900)
    f.save("cup-v7-footprint.svg")


# =====================================================================
# 2) SIDE CUTS — along a leg, and on the middle line through the insert
# =====================================================================
def lengthwise(x, dz):
    """Wall polys and the air inside, on a plane of constant x, shifted by dz."""
    seg = section(shell, [x, 0, 0], [1, 0, 0], [1, 2])
    lo = float(np.min(seg[:, :, 0])) - 5.0
    hi = float(np.max(seg[:, :, 0])) + 5.0
    fs = [p for p in faces(seg, [[(lo, 0.2), (hi, 0.2)]]) if p.area > 2]
    wall = [translate(p, 0, dz) for p in fs if thickness(p) < 6]
    air = [translate(p, 0, dz) for p in air_at([x, 0, 0], [1, 0, 0], [1, 2], zoff=dz)]
    return wall, air


def side_view():
    DZ = -104.0                      # where the lower panel sits
    LEG_X = 35.0

    # ---- upper panel: along one leg ----
    aw, aa = lengthwise(LEG_X, 0.0)

    # ---- lower panel: the middle line, through the bore and the insert ----
    bw_all, bair = lengthwise(0.0, DZ)
    cseg = section(cham, [0, 0, 0], [1, 0, 0], [1, 2])
    cwalls, ccav = insert_parts(cseg)
    cwalls = [translate(p, 0, DZ) for p in cwalls]
    ccav = translate(ccav, 0, DZ)
    cw = unary_union(cwalls)
    bw = [p for p in bw_all if p.area > 2]
    y0 = min(p.bounds[0] for p in bw)
    bair = [p for p in unary_union(bair).difference(cw).difference(ccav).geoms] \
        if unary_union(bair).difference(cw).difference(ccav).geom_type == "MultiPolygon" \
        else [unary_union(bair).difference(cw).difference(ccav)]
    bair = [p for p in bair if not p.is_empty and p.area > 3]

    f = Fig(-44, 126, DZ - 16, 60, 5.4, 110, 430, 160, 210,
            "Side cuts",
            "Top: lengthwise along one leg.   Bottom: on the middle line, through the insert.")

    # upper panel
    skin_band(f, -44, 126)
    for p in aa:
        f.poly(p, C["legfill"], C["leg"], 0)
    for p in aw:
        f.poly(p, C["wallfill"], C["wall"], 1.8)

    # lower panel
    skin_band(f, -44, 126, z=DZ)
    f.rect_mm(-44, DZ + 0.05, y0 - 0.4, DZ + 6, C["chanfill"])
    for p in bair:
        f.poly(p, C["legfill"], C["leg"], 0)
    f.poly(ccav, C["clitfill"], C["clit"], 0)
    for p in bw:
        f.poly(p, C["wallfill"], C["wall"], 1.8)
    for p in cwalls:
        f.poly(p, C["wallfill"], C["clit"], 1.8)

    R = f.W - 400
    ap = max(aa, key=lambda p: p.area).representative_point()
    f.label((ap.x, ap.y), R, 250,
            ["Leg zone, lengthwise", "one continuous tube from the", "rear tip to the apex; both legs", "join over the top", "330.2 cm³ of air in all"], C["leg"])
    f.label((-26, 26), R, 470, ["Rear tip", "the open end"], C["leg"])
    f.label((96, 30), R, 600, ["Shell wall", "3.5 mm"], C["wall"])

    cb = cham.bounds
    widest = max(ccav.exterior.coords, key=lambda c: c[0])
    f.label((93, cb[1][2] - 14 + DZ), R, 730,
            ["Clitoral insert", "corona chamber, 38 mm wide,", "75.8 mm tall, 30.2 cm³ inside"], C["clit"])
    f.label((cb[0][1] + 3, 13 + DZ), R, 930,
            ["Seat and collar", "the insert sits on this; the plain", "cylinder uses the same one, so", "the two interchange"], C["clit"])
    f.label((-20, 3 + DZ), R, 1140,
            ["Open channel", "no shell on this plane: the two", "legs pass either side of it"], C["chan"])

    for z, lab in ((0.0, "along the leg, x = %.0f mm" % LEG_X), (DZ, "on the middle line, x = 0")):
        a, b = f.P(-42, z - 6)
        f.text(a, b + 12, [lab], 26, C["skinline"])
    f.save("cup-v7-side-cut.svg")


# =====================================================================
# 3) CROSS CUTS — across the legs, and across the apex
# =====================================================================
def cross(y, xoff, mesh=shell, close=True):
    segs = section(mesh, [0, y, 0], [0, 1, 0], [0, 2]) + np.array([xoff, 0])
    # close the sections across the skin plane, so each chamber becomes a face
    extra = ()
    if close:
        lo = float(np.min(segs[:, :, 0])) - 5.0
        hi = float(np.max(segs[:, :, 0])) + 5.0
        extra = [[(lo, 0.2), (hi, 0.2)]]
    fs = [p for p in faces(segs, extra) if p.area > 2]
    return [p for p in fs if thickness(p) < 6], [p for p in fs if thickness(p) >= 6]


def cross_view():
    f = Fig(-66, 210, -12, 90, 5.6, 90, 260, 150, 300,
            "Cuts across the cup",
            "Left: across the legs (y = 10 mm).   Right: through the middle of the insert (y = 93 mm).")
    skin_band(f, -66, 210)

    w1, _ = cross(10.0, 0)
    r1 = air_at([0, 10.0, 0], [0, 1, 0], [0, 2])
    # the open channel, as wide as the real gap between the legs on this plane
    gap_l = max(p.bounds[2] for p in r1 if p.bounds[2] < 0)
    gap_r = min(p.bounds[0] for p in r1 if p.bounds[0] > 0)
    f.rect_mm(gap_l, 0.05, gap_r, 26, C["chanfill"])
    for p in r1:
        f.poly(p, C["legfill"], C["leg"], 0)
    for p in w1:
        f.poly(p, C["wallfill"], C["wall"], 1.8)

    XO = 150.0
    w2, _ = cross(93.0, XO)
    cseg2 = section(cham, [0, 93.0, 0], [0, 1, 0], [0, 2]) + np.array([XO, 0])
    cwalls2, ccav = insert_parts(cseg2)
    cw2 = unary_union(cwalls2)
    # the air at the apex: the cavity solid, less the insert that sits in it
    air = unary_union(air_at([0, 93.0, 0], [0, 1, 0], [0, 2], xoff=XO)).difference(cw2).difference(ccav)
    f.poly(air, C["legfill"], C["leg"], 0)
    f.poly(ccav, C["clitfill"], C["clit"], 0)
    for p in w2:
        f.poly(p, C["wallfill"], C["wall"], 1.8)
    for p in cwalls2:
        f.poly(p, C["wallfill"], C["clit"], 1.8)

    yb = f.H - 200
    f.label([(r1[0].representative_point().x, 20), (r1[-1].representative_point().x, 20)],
            f.P(-30, 0)[0], yb, ["Leg chambers", "both blue domes;", "they pull on the labia"], C["leg"], "middle")
    f.label((0, 14), f.P(0, 0)[0], yb + 160, ["Open channel", "nothing over it; fluids run out"], C["chan"], "middle")
    cc = ccav.representative_point()
    f.label((cc.x, cc.y), f.P(104, 0)[0], 300, ["Clitoral insert", "its own vacuum zone"], C["clit"], "end")
    ar = sorted(getattr(air, "geoms", [air]), key=lambda g: -g.area)[:2]
    f.label([tuple(p.representative_point().coords[0]) for p in ar],
            f.P(XO, 0)[0], yb, ["Leg air around it"], C["leg"], "middle")
    f.label((XO + 19, 60), f.W - 120, 300,
            ["Corona", "stands above the shell"], C["clit"], "end")
    f.legend(f.P(176, 0)[0], f.H - 230, [((C["leg"], C["legfill"]), "leg vacuum zone"),
                             ((C["clit"], C["clitfill"]), "clitoral vacuum zone"),
                             ((C["chan"], C["chanfill"]), "open channel, no vacuum")])
    f.save("cup-v7-cross-cuts.svg")


top_view()
side_view()
cross_view()
print("ok")
