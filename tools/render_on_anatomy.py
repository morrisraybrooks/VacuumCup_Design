"""Render the cup in clear acrylic standing on the anatomy picture.

The picture becomes a lit plane at the skin plane (z = 0), scaled and placed so
the drawing's clitoral glans falls exactly on the cup's bore centre, at the
chosen pixels-per-millimetre. The cup is then rendered over it in Cycles with
real transmission, so the anatomy is seen *through* the cup, refracted.

usage:
  blender -b -y vacuum_cup.blend -P render_on_anatomy.py -- OUT_DIR [PX_PER_MM] [SAMPLES] [SCALE]
"""
import bpy, os, sys, math
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0] if argv else '/tmp/anat_render'
PXMM = float(argv[1]) if len(argv) > 1 else 5.20        # the chosen size
SAMPLES = int(argv[2]) if len(argv) > 2 else 64
UPSCALE = float(argv[3]) if len(argv) > 3 else 1.3      # render bigger than the source
DENSITY = float(argv[4]) if len(argv) > 4 else 0.22     # how strongly the glass tints with thickness
TINT = (0.42, 0.72, 0.92, 1.0)                          # the colour it tints toward
EMIT_MIX = float(argv[5]) if len(argv) > 5 else 0.88    # 1 = flat picture, lower = real shadows
os.makedirs(OUT, exist_ok=True)

IMG = '/home/morris/Desktop/clit pix/the goods.jpeg'
IMG_W_PX, IMG_H_PX = 945, 1581
GLANS_PX = (478, 545)          # the clitoral glans in the drawing
BORE_MM = (0.0, 93.0)          # the cup's bore centre in the model

sc = bpy.context.scene

# ---------------------------------------------------------------- the cup
try:
    bpy.ops.vacuumcup.rebuild()
    print("REBUILT from the sidebar parameters")
except Exception as e:
    print("rebuild failed:", e)

shell = bpy.data.objects['Shell']
ins = bpy.data.objects['Chamber']
off = bpy.data.objects['Cylinder']
for o in (shell, ins):
    o.hide_viewport = False; o.hide_render = False
    try: o.hide_set(False)
    except Exception: pass
off.hide_viewport = True; off.hide_render = True
parts = [shell, ins]

acr = bpy.data.materials.new("Acrylic")
acr.use_nodes = True
b = acr.node_tree.nodes['Principled BSDF']


def S(k, v):
    if k in b.inputs:
        b.inputs[k].default_value = v


S('Base Color', (1.0, 1.0, 1.0, 1))
S('Metallic', 0.0)
S('Roughness', 0.045)
S('IOR', 1.52)
S('Transmission Weight', 1.0)
S('Coat Weight', 0.6)
S('Coat Roughness', 0.04)
S('Specular IOR Level', 0.75)

# The cup was invisible against the picture when the glass was perfectly
# clear: with nothing to absorb, a wall and a gap look identical. A volume
# absorption inside the solid makes the result depend on how far light
# travels through it, so the 3.5 mm wall, the rim and every curved edge go
# noticeably darker than the open middle. That is what draws the outline.
nt_a = acr.node_tree
vol = nt_a.nodes.new('ShaderNodeVolumeAbsorption')
vol.inputs['Color'].default_value = TINT
vol.inputs['Density'].default_value = DENSITY
nt_a.links.new(vol.outputs['Volume'],
               nt_a.nodes['Material Output'].inputs['Volume'])

for o in parts:
    o.data.materials.clear(); o.data.materials.append(acr)

# ------------------------------------------------------- the picture plane
img = bpy.data.images.load(IMG)
w_mm = IMG_W_PX / PXMM
h_mm = IMG_H_PX / PXMM

# where the plane's centre lands, so that the glans sits on the bore centre
cx_mm = BORE_MM[0] + (IMG_W_PX / 2.0 - GLANS_PX[0]) / PXMM
cy_mm = BORE_MM[1] - (IMG_H_PX / 2.0 - GLANS_PX[1]) / PXMM
print("PLANE %.2f x %.2f mm at (%.2f, %.2f)" % (w_mm, h_mm, cx_mm, cy_mm))

bpy.ops.mesh.primitive_plane_add(size=1.0, location=(cx_mm, cy_mm, -0.06))
plane = bpy.context.active_object
plane.name = "AnatomyPlate"
plane.scale = (w_mm, h_mm, 1.0)

pm = bpy.data.materials.new("AnatomyPlate")
pm.use_nodes = True
nt = pm.node_tree; nt.nodes.clear()
tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img
tex.interpolation = 'Cubic'
# a little diffuse so the cup can cast a soft shadow, mostly emission so the
# drawing keeps its own colour
dif = nt.nodes.new('ShaderNodeBsdfDiffuse')
emi = nt.nodes.new('ShaderNodeEmission')
emi.inputs['Strength'].default_value = 0.85
mix = nt.nodes.new('ShaderNodeMixShader')
mix.inputs['Fac'].default_value = EMIT_MIX     # 0 = all diffuse, 1 = all emission
out = nt.nodes.new('ShaderNodeOutputMaterial')
nt.links.new(tex.outputs['Color'], dif.inputs['Color'])
nt.links.new(tex.outputs['Color'], emi.inputs['Color'])
nt.links.new(dif.outputs[0], mix.inputs[1])
nt.links.new(emi.outputs[0], mix.inputs[2])
nt.links.new(mix.outputs[0], out.inputs['Surface'])
plane.data.materials.append(pm)

# ------------------------------------------------------------------ world
w = bpy.data.worlds.new("W"); sc.world = w
w.use_nodes = True
wnt = w.node_tree; wnt.nodes.clear()
bg = wnt.nodes.new('ShaderNodeBackground')
bg.inputs['Color'].default_value = (0.55, 0.57, 0.60, 1)
bg.inputs['Strength'].default_value = 0.9
wnt.links.new(bg.outputs['Background'], wnt.nodes.new('ShaderNodeOutputWorld').inputs['Surface'])


def area(name, loc, rot, size, power):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.size = size; ld.energy = power
    ob = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(ob)
    ob.location = loc; ob.rotation_euler = rot
    return ob


R = math.radians
_k = area("Key", (-90, 150, 230), (R(32), R(-16), R(10)), 220, 420000)
_f = area("Fill", (130, 40, 190), (R(40), R(26), 0), 260, 240000)
_r = area("Rim", (0, -140, 160), (R(-45), 0, 0), 200, 300000)
for _l in (_k, _f, _r):
    _l.data.diffuse_factor = 0.18

# Narrow, bright strips raking across the cup. Glass only shows its shape
# where something bright reflects off it, so these draw the silhouette and
# the rim as highlights rather than relying on the backdrop showing through.
_s1 = area("StripL", (-150, 40, 120), (R(62), R(-52), 0), 55, 110000)
_s2 = area("StripR", (150, 40, 120), (R(62), R(52), 0), 55, 110000)
_s3 = area("StripTop", (0, 190, 150), (R(52), 0, 0), 55, 100000)
for _l in (_s1, _s2, _s3):
    _l.data.shape = 'RECTANGLE'
    _l.data.size_y = 320.0
    # these are here to put highlights on the glass; letting them light the
    # drawing as well just washed it out, so they are taken off diffuse
    _l.data.diffuse_factor = 0.0

# ----------------------------------------------------------------- camera
cd = bpy.data.cameras.new("AnatCam")
cd.type = 'ORTHO'
cd.sensor_fit = 'VERTICAL'
cd.ortho_scale = h_mm
cam = bpy.data.objects.new("AnatCam", cd)
sc.collection.objects.link(cam)
cam.location = (cx_mm, cy_mm, 520.0)
cam.rotation_euler = (0.0, 0.0, 0.0)
sc.camera = cam

sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 16
sc.cycles.transmission_bounces = 12
sc.cycles.transparent_max_bounces = 16
sc.cycles.caustics_refractive = True
sc.cycles.blur_glossy = 2.0
sc.cycles.sample_clamp_indirect = 6.0
sc.render.film_transparent = False
# Standard, not AgX: the drawing should come out the colour it went in
sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x = int(round(IMG_W_PX * UPSCALE))
sc.render.resolution_y = int(round(IMG_H_PX * UPSCALE))
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'

print("RENDER %dx%d at %.2f px/mm, %d samples"
      % (sc.render.resolution_x, sc.render.resolution_y, PXMM, SAMPLES))

sc.render.filepath = os.path.join(OUT, "clear_on_anatomy.png")
bpy.ops.render.render(write_still=True)
print("WROTE clear_on_anatomy")

# the shell on its own
ins.hide_render = True
sc.render.filepath = os.path.join(OUT, "clear_shell_only.png")
bpy.ops.render.render(write_still=True)
ins.hide_render = False
print("WROTE clear_shell_only")

# and a tilted three-quarter look at the same scene
cam.rotation_euler = (R(22), 0.0, 0.0)
cam.location = (cx_mm, cy_mm - 190.0, 480.0)
cd.ortho_scale = h_mm * 0.92
sc.render.filepath = os.path.join(OUT, "clear_on_anatomy_tilt.png")
bpy.ops.render.render(write_still=True)
print("WROTE clear_on_anatomy_tilt")
print("DONE")
