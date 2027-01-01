"""
Build the cup without opening Blender's window, and export its three STLs.

    blender -b -P tools/build_stl.py -- <out_dir>
    python tools/build_stl.py -- <out_dir>        (with the `bpy` pip package)

The slider values saved in vacuum_cup.blend are used, not the defaults at the
top of vacuum_cup.py: the two differ, and the published STLs come from the
saved ones. The .blend is only read, never written.
"""
import os
import sys

import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = os.path.abspath(sys.argv[sys.argv.index("--") + 1])

bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "vacuum_cup.blend"),
                         use_scripts=False)
sys.path.insert(0, ROOT)
import vacuum_cup as vc            # noqa: E402
import vacuum_cup_panel as panel   # noqa: E402

panel.register()
props = bpy.context.scene.vacuum_cup
for name, *_ in panel.ALL:
    setattr(vc, name, getattr(props, name))
vc.INSERT = props.INSERT

vc.main()
for name in ("Shell", "Cylinder", "Chamber"):
    ob = bpy.data.objects[name]
    ob.hide_viewport = False
    ob.hide_set(False)
os.makedirs(out, exist_ok=True)
for name in ("Shell", "Cylinder", "Chamber"):
    for o in bpy.data.objects:
        o.select_set(o.name == name)
    path = os.path.join(out, name + ".stl")
    bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True)
    print("wrote", path, os.path.getsize(path), "bytes")
