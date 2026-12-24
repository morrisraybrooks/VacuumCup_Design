"""Render the cup straight down, at an exact pixels-per-millimetre scale,
on a transparent background, so it can be laid over an anatomy image.

usage: blender -b -y file.blend -P overlay_render.py -- OUT_DIR PX_PER_MM [INSERT]
"""
import bpy, sys, os, math
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
OUT = argv[0]
PXMM = float(argv[1]) if len(argv) > 1 else 9.0
INSERT = (argv[2] if len(argv) > 2 else 'CHAMBER').upper()
os.makedirs(OUT, exist_ok=True)

# the square of model space this render covers, in mm
HALF = 80.0
CX, CY = 0.0, 42.7

sc = bpy.context.scene
try:
    bpy.ops.vacuumcup.rebuild()
    print("REBUILT from the sidebar parameters")
except Exception as e:
    print("rebuild failed:", e)

ins = bpy.data.objects['Chamber' if INSERT == 'CHAMBER' else 'Cylinder']
off = bpy.data.objects['Cylinder' if INSERT == 'CHAMBER' else 'Chamber']
shell = bpy.data.objects['Shell']
for o in (shell, ins):
    o.hide_viewport = False; o.hide_render = False
    try: o.hide_set(False)
    except Exception: pass
off.hide_viewport = True; off.hide_render = True
parts = [shell, ins]
print("INSERT SHOWN:", ins.name)

# flat, unshaded colour: this is a diagram, not a photograph, so an emission
# shader keeps the colour even and the outline honest
def flat(name, rgb, alpha):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*rgb, 1.0)
    em.inputs['Strength'].default_value = 1.0
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix = nt.nodes.new('ShaderNodeMixShader')
    mix.inputs['Fac'].default_value = alpha
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    return m

shell.data.materials.clear(); shell.data.materials.append(flat("ShellFlat", (0.10, 0.55, 0.95), 1.0))
ins.data.materials.clear();   ins.data.materials.append(flat("InsFlat",   (0.95, 0.45, 0.05), 1.0))

for o in bpy.data.objects:
    if o.type in ('LIGHT', 'CAMERA') and o.name.startswith(('Ovl',)):
        bpy.data.objects.remove(o)

cd = bpy.data.cameras.new("OvlCam")
cd.type = 'ORTHO'
cd.ortho_scale = HALF * 2.0
cam = bpy.data.objects.new("OvlCam", cd)
sc.collection.objects.link(cam)
cam.location = (CX, CY, 400.0)
cam.rotation_euler = (0.0, 0.0, 0.0)      # straight down -Z: image x = +X, image y = -Y
sc.camera = cam

sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = 16
sc.cycles.use_denoising = False
sc.render.film_transparent = True
sc.view_settings.view_transform = 'Standard'
res = int(round(HALF * 2.0 * PXMM))
sc.render.resolution_x = res
sc.render.resolution_y = res
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'

# hide everything that is not the cup
keep = set(o.name for o in parts)
hidden = []
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name not in keep and not o.hide_render:
        o.hide_render = True; hidden.append(o.name)

sc.render.filepath = os.path.join(OUT, "cup_top.png")
bpy.ops.render.render(write_still=True)

# the shell on its own, so the insert can be drawn over the anatomy separately
ins.hide_render = True
sc.render.filepath = os.path.join(OUT, "shell_top.png")
bpy.ops.render.render(write_still=True)
ins.hide_render = False
shell.hide_render = True
sc.render.filepath = os.path.join(OUT, "insert_top.png")
bpy.ops.render.render(write_still=True)
shell.hide_render = False

print("GEOM half=%.3f cx=%.3f cy=%.3f pxmm=%.4f res=%d" % (HALF, CX, CY, PXMM, res))
print("DONE")
