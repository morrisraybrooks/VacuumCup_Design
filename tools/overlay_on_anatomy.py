"""Lay the cup over the anatomy illustration at a matched scale.

The only assumption is the scale: how many millimetres the drawing's
clitoral-glans-to-vaginal-opening distance stands for. Everything else
follows from the model.
"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ANAT = '/home/morris/Desktop/clit pix/the goods.jpeg'
REND = '/tmp/claude-1000/s/520551023852/scratchpad/overlay'
OUT = '/tmp/claude-1000/s/520551023852/scratchpad/overlay_out'
os.makedirs(OUT, exist_ok=True)

# ---- landmarks read off the illustration, in its own pixels ----
GLANS = (478, 545)        # the clitoral glans, where the gloved finger points
INTROITUS_Y = 905         # anterior rim of the vaginal opening
URETHRA_Y = 880           # urethral opening, just above it
MIDLINE = 478

# ---- the one assumption: set per run ----
GLANS_TO_INTROITUS_MM = 40.0
PX_PER_MM_IMG = (INTROITUS_Y - GLANS[1]) / GLANS_TO_INTROITUS_MM
SCALE_NOTE = ""


def set_scale(px_per_mm, note):
    global PX_PER_MM_IMG, SCALE_NOTE
    PX_PER_MM_IMG = px_per_mm
    SCALE_NOTE = note

# ---- how the render maps to millimetres (printed by the Blender script) ----
HALF, CX, CY, PXMM = 80.0, 0.0, 42.7, 9.0


def load(name):
    return Image.open(os.path.join(REND, name)).convert('RGBA')


def cup_to_img(x_mm, y_mm):
    """model millimetres -> illustration pixels"""
    return (GLANS[0] + x_mm * PX_PER_MM_IMG,
            GLANS[1] - (y_mm - 93.0) * PX_PER_MM_IMG)


def render_to_img(layer):
    """Scale a render so its millimetres match the illustration's, and give
    back the layer plus where its top-left corner belongs."""
    s = PX_PER_MM_IMG / PXMM
    w = int(round(layer.width * s))
    lay = layer.resize((w, w), Image.LANCZOS)
    # the render's centre pixel is model (CX, CY)
    cx_img, cy_img = cup_to_img(CX, CY)
    return lay, (cx_img - w / 2.0, cy_img - w / 2.0)


def outline(layer, colour, width=3):
    a = layer.split()[3]
    edge = a.filter(ImageFilter.FIND_EDGES)
    edge = edge.filter(ImageFilter.MaxFilter(width if width % 2 else width + 1))
    out = Image.new('RGBA', layer.size, colour + (0,))
    out.putalpha(edge.point(lambda v: 255 if v > 40 else 0))
    return out


def canvas_for(layers_with_pos, anat):
    xs = [p[0] for _, p in layers_with_pos] + [0]
    ys = [p[1] for _, p in layers_with_pos] + [0]
    xe = [p[0] + l.width for l, p in layers_with_pos] + [anat.width]
    ye = [p[1] + l.height for l, p in layers_with_pos] + [anat.height]
    pad_l = int(max(0, -min(xs))) + 10
    pad_t = int(max(0, -min(ys))) + 10
    W = int(max(xe) + pad_l) + 10
    H = int(max(ye) + pad_t) + 10
    return W, H, pad_l, pad_t


def font(sz):
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
              '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def build(name, fill_alpha, show_insert=True, show_shell=True, notes=True):
    anat = Image.open(ANAT).convert('RGBA')
    shell = load('shell_top.png')
    ins = load('insert_top.png')

    layers = []
    if show_shell:
        layers.append(render_to_img(shell))
    if show_insert:
        layers.append(render_to_img(ins))
    W, H, px, py = canvas_for(layers, anat)

    base = Image.new('RGBA', (W, H), (255, 255, 255, 255))
    base.paste(anat, (px, py), anat)

    for lay, pos in layers:
        f = lay.copy()
        al = f.split()[3].point(lambda v: int(v * fill_alpha))
        f.putalpha(al)
        base.alpha_composite(f, (int(pos[0] + px), int(pos[1] + py)))

    cols = []
    if show_shell:
        cols.append((render_to_img(shell), (10, 110, 220)))
    if show_insert:
        cols.append(((render_to_img(ins)), (235, 110, 10)))
    for (lay, pos), col in cols:
        o = outline(lay, col, 3)
        base.alpha_composite(o, (int(pos[0] + px), int(pos[1] + py)))

    d = ImageDraw.Draw(base)

    def P(x_mm, y_mm):
        a, b = cup_to_img(x_mm, y_mm)
        return (a + px, b + py)

    # landmarks the fit depends on
    fl = font(19)
    for (gx, gy), lab, col in (
            ((GLANS[0] + px, GLANS[1] + py), "clitoral glans", (210, 0, 130)),
            ((MIDLINE + px, URETHRA_Y + py), "urethra", (210, 0, 130)),
            ((MIDLINE + px, INTROITUS_Y + py), "vaginal opening", (210, 0, 130))):
        d.ellipse([gx - 7, gy - 7, gx + 7, gy + 7], fill=col, outline=(255, 255, 255), width=2)
        tb = d.textbbox((0, 0), lab, font=fl)
        lx = gx + 14 if lab != "urethra" else gx - 24 - tb[2]
        d.rectangle([lx - 4, gy - 12, lx + 6 + tb[2], gy + 10], fill=(255, 255, 255, 225))
        d.text((lx, gy - 10), lab, font=fl, fill=col)
        d.line([(gx, gy), (lx + (0 if lab != "urethra" else tb[2] + 4), gy)], fill=col, width=2)

    # the numbers that actually decide the fit
    f18 = font(18)
    for xmm, lab, col in ((-38.0, "leg centre", (10, 110, 220)),
                          (38.0, "leg centre", (10, 110, 220))):
        x0, y0 = P(xmm, 110.0)
        x1, y1 = P(xmm, -28.0)
        for yy in range(int(y0), int(y1), 22):
            d.line([(x0, yy), (x0, yy + 11)], fill=col, width=2)
        d.text((x0 + 5, y0 - 26), lab, font=f18, fill=col)
    for xmm in (-7.75, 7.75):
        x0, y0 = P(xmm, 60.0)
        x1, y1 = P(xmm, -26.0)
        for yy in range(int(y0), int(y1), 18):
            d.line([(x0, yy), (x0, yy + 9)], fill=(20, 140, 70), width=2)
    gx, gy = P(0.0, -6.0)
    tb = d.textbbox((0, 0), "open channel, 15.5 mm wide", font=f18)
    d.rectangle([gx - tb[2] / 2 - 5, gy - 4, gx + tb[2] / 2 + 5, gy + tb[3] + 6],
                fill=(255, 255, 255, 225))
    d.text((gx - tb[2] / 2, gy), "open channel, 15.5 mm wide", font=f18, fill=(20, 140, 70))

    if notes:
        f20, f26, f34 = font(18), font(26), font(34)
        bar_mm = 20
        bx, by = px + 30, H - 60
        d.line([(bx, by), (bx + bar_mm * PX_PER_MM_IMG, by)], fill=(0, 0, 0), width=5)
        for xx in (bx, bx + bar_mm * PX_PER_MM_IMG):
            d.line([(xx, by - 10), (xx, by + 10)], fill=(0, 0, 0), width=5)
        d.text((bx, by + 14), "%d mm" % bar_mm, font=f26, fill=(0, 0, 0))

        txt = ("Cup over the drawing, matched scale.  %s\n"
               "That sets %.2f px/mm. The cup's own size is measured off the model, not assumed.\n"
               "Blue = shell, 120.2 x 147.4 mm outside, leg centres 76 mm apart.\n"
               "Orange = clitoral insert, 38 mm corona through a 25.4 mm bore.\n"
               "The drawing is a teaching illustration and is NOT to scale with itself:\n"
               "see the other overlay for what the opposite scale assumption looks like."
               % (SCALE_NOTE, PX_PER_MM_IMG))
        tw = d.multiline_textbbox((0, 0), txt, font=f20)
        d.rectangle([8, 8, 20 + tw[2], 20 + tw[3]], fill=(255, 255, 255, 230))
        d.multiline_text((14, 14), txt, font=f20, fill=(10, 10, 10), spacing=5)

    base.convert('RGB').save(os.path.join(OUT, name), quality=95)
    print("wrote", name, base.size)


set_scale((INTROITUS_Y - GLANS[1]) / 40.0,
          "SCALE A: glans to vaginal opening = 40 mm (vulva-anchored).")
build('A_cup_on_anatomy.jpg', 0.40)
build('A_outline.jpg', 0.0)

build('A_shell_only.jpg', 0.40, show_insert=False)

set_scale(945.0 / 180.0,
          "SCALE B: drawing = 180 mm across (body-anchored).")
build('B_cup_on_anatomy.jpg', 0.40)
build('B_outline.jpg', 0.0)
build('B_shell_only.jpg', 0.40, show_insert=False)
build('B_insert_only.jpg', 0.40, show_shell=False)
print("px/mm on the drawing: %.3f" % PX_PER_MM_IMG)
print("cup 120.2 mm spans %.0f px of a %d px wide drawing"
      % (120.16 * PX_PER_MM_IMG, Image.open(ANAT).width))
