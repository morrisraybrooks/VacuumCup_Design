"""Fit the cup to the anatomy drawing and write overlays at the drawing's own size.

The scale is not assumed here: it is taken from the drawing itself, by making
the cup's own apex-to-rear-tip length span the drawing's clitoral glans to its
posterior commissure. The cup then fits the picture by construction, and the
millimetre scale that follows is reported rather than imposed.
"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ANAT = '/home/morris/Desktop/clit pix/the goods.jpeg'
REND = '/tmp/claude-1000/s/520551023852/scratchpad/overlay'
OUT = '/home/morris/Desktop/VacuumCup_Design/overlays'
os.makedirs(OUT, exist_ok=True)

# ---- landmarks read off the drawing, in its own pixels ----
MIDLINE = 478
GLANS_Y = 545          # clitoral glans, where the gloved finger points
URETHRA_Y = 880
INTROITUS_Y = 905      # anterior rim of the vaginal opening
REAR_Y = 1190          # posterior commissure, where the vulva ends

# ---- the cup's own geometry, in millimetres ----
BORE_Y_MM = 93.0       # the bore centre, on the model's Y axis
REAR_TIP_Y_MM = -31.0  # the open end of the legs
CUP_W_MM = 120.16
LEG_CENTRE_MM = 38.0
CHANNEL_HALF_MM = 7.75

# the fit: by default the cup's length spans glans -> posterior commissure,
# but set_scale() overrides it, which is how the size ladder is made
PX_PER_MM = (REAR_Y - GLANS_Y) / (BORE_Y_MM - REAR_TIP_Y_MM)


def set_scale(px_per_mm):
    global PX_PER_MM
    PX_PER_MM = px_per_mm


def fit_to_width(x_left, x_right):
    """Scale so the cup's outside width spans those two pixel columns."""
    set_scale((x_right - x_left) / CUP_W_MM)
    return PX_PER_MM

# ---- how the render maps to millimetres (printed by overlay_render.py) ----
HALF, CX, CY, PXMM = 80.0, 0.0, 42.7, 9.0


def cup_to_img(x_mm, y_mm):
    return (MIDLINE + x_mm * PX_PER_MM,
            GLANS_Y - (y_mm - BORE_Y_MM) * PX_PER_MM)


def placed(name):
    lay = Image.open(os.path.join(REND, name)).convert('RGBA')
    s = PX_PER_MM / PXMM
    w = int(round(lay.width * s))
    lay = lay.resize((w, w), Image.LANCZOS)
    cx, cy = cup_to_img(CX, CY)
    return lay, (int(round(cx - w / 2.0)), int(round(cy - w / 2.0)))


def outline(layer, colour, width=3):
    a = layer.split()[3]
    e = a.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(width if width % 2 else width + 1))
    out = Image.new('RGBA', layer.size, colour + (0,))
    out.putalpha(e.point(lambda v: 255 if v > 40 else 0))
    return out


def font(sz):
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
              '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def build(name, fill, shell_on=True, insert_on=True, labels=True):
    base = Image.open(ANAT).convert('RGBA')          # the drawing's own frame
    layers = []
    if shell_on:
        layers.append((placed('shell_top.png'), (10, 110, 220)))
    if insert_on:
        layers.append((placed('insert_top.png'), (235, 110, 10)))

    for (lay, pos), _ in layers:
        if fill > 0:
            f = lay.copy()
            f.putalpha(f.split()[3].point(lambda v: int(v * fill)))
            base.alpha_composite(f, pos)
    for (lay, pos), col in layers:
        base.alpha_composite(outline(lay, col, 3), pos)

    d = ImageDraw.Draw(base)
    f16, f18, f20 = font(16), font(18), font(20)

    if labels:
        # leg centres and the open channel, the two numbers the fit turns on
        for sx in (-1, 1):
            x0, y0 = cup_to_img(sx * LEG_CENTRE_MM, 108.0)
            _, y1 = cup_to_img(0, -28.0)
            for yy in range(int(y0), int(y1), 20):
                d.line([(x0, yy), (x0, yy + 10)], fill=(10, 110, 220), width=2)
        for sx in (-1, 1):
            x0, y0 = cup_to_img(sx * CHANNEL_HALF_MM, 58.0)
            _, y1 = cup_to_img(0, -26.0)
            for yy in range(int(y0), int(y1), 16):
                d.line([(x0, yy), (x0, yy + 8)], fill=(20, 150, 75), width=2)

        def tag(xy, text, col, side=1):
            x, y = xy
            tb = d.textbbox((0, 0), text, font=f18)
            lx = x + 16 if side > 0 else x - 22 - tb[2]
            d.rectangle([lx - 5, y - 13, lx + 7 + tb[2], y + 11], fill=(255, 255, 255, 230))
            d.line([(x, y), (lx + (0 if side > 0 else tb[2] + 6), y)], fill=col, width=2)
            d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=col, outline=(255, 255, 255), width=2)
            d.text((lx, y - 11), text, font=f18, fill=col)

        tag((MIDLINE, GLANS_Y), "clitoral glans", (205, 0, 125), 1)
        tag((MIDLINE, URETHRA_Y), "urethra", (205, 0, 125), -1)
        tag((MIDLINE, INTROITUS_Y), "vaginal opening", (205, 0, 125), 1)
        tag((MIDLINE, REAR_Y), "posterior commissure", (205, 0, 125), -1)

        cx, cy = cup_to_img(0, 4.0)
        t = "open channel 15.5 mm"
        tb = d.textbbox((0, 0), t, font=f18)
        d.rectangle([cx - tb[2] / 2 - 5, cy - 3, cx + tb[2] / 2 + 5, cy + tb[3] + 5],
                    fill=(255, 255, 255, 225))
        d.text((cx - tb[2] / 2, cy), t, font=f18, fill=(20, 150, 75))

        lx, ly = cup_to_img(-LEG_CENTRE_MM, 104.0)
        d.text((lx - 34, ly - 24), "leg centre", font=f16, fill=(10, 110, 220))
        rx, ry = cup_to_img(LEG_CENTRE_MM, 104.0)
        d.text((rx + 6, ry - 24), "leg centre", font=f16, fill=(10, 110, 220))

        # a scale bar, and what the fit implies
        bar = 20 * PX_PER_MM
        bx, by = 28, base.height - 54
        d.rectangle([14, by - 96, 14 + max(bar + 30, 430), base.height - 14],
                    fill=(255, 255, 255, 232))
        d.line([(bx, by), (bx + bar, by)], fill=(0, 0, 0), width=5)
        for xx in (bx, bx + bar):
            d.line([(xx, by - 9), (xx, by + 9)], fill=(0, 0, 0), width=5)
        d.text((bx + bar + 10, by - 11), "20 mm", font=f20, fill=(0, 0, 0))
        d.multiline_text((bx - 6, by - 88),
                         "Cup over the drawing at %.2f px/mm.\n"
                         "Shell %.0f mm wide spans %.0f px here; leg centres %.0f mm apart.\n"
                         "At this size the whole drawing is %.0f mm across."
                         % (PX_PER_MM, CUP_W_MM, CUP_W_MM * PX_PER_MM,
                            LEG_CENTRE_MM * 2, base.width / PX_PER_MM),
                         font=f16, fill=(15, 15, 15), spacing=4)

    base.convert('RGB').save(os.path.join(OUT, name), quality=95)
    print("wrote %-26s %s" % (name, base.size))


if __name__ == '__main__':
    build('fit_outline.jpg', 0.0)
    build('fit_cup.jpg', 0.38)
    build('fit_shell_only.jpg', 0.38, insert_on=False)
    build('fit_insert_only.jpg', 0.38, shell_on=False)
    build('fit_clean.jpg', 0.0, labels=False)
    print("scale from the fit: %.3f px/mm" % PX_PER_MM)
    print("cup %.1f mm wide spans %.0f px of a 945 px drawing"
          % (CUP_W_MM, CUP_W_MM * PX_PER_MM))
    print("that makes the drawing %.0f mm across and glans->vagina %.0f mm"
          % (945 / PX_PER_MM, (INTROITUS_Y - GLANS_Y) / PX_PER_MM))
