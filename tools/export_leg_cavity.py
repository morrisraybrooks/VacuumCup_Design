import bpy, bmesh, sys, os, importlib.util
out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.vacuumcup.rebuild()
p = bpy.context.scene.vacuum_cup
sp = importlib.util.spec_from_file_location('vc', '/home/morris/Desktop/VacuumCup_Design/vacuum_cup.py')
vc = importlib.util.module_from_spec(sp); sp.loader.exec_module(vc)
for k in p.bl_rna.properties.keys():
    if k not in ('rna_type', 'name') and hasattr(vc, k):
        setattr(vc, k, getattr(p, k))
sc = bpy.context.scene
solid = vc.build_roof_mass(grow=0.0, name="LegCavity")
bpy.context.view_layer.update()
vc.boolean(solid, bpy.data.objects['Shell'], 'DIFFERENCE', "Hollow")
me = bpy.data.meshes.new("clipbox"); bm = bmesh.new()
bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(me); bm.free()
clip = bpy.data.objects.new("clipbox", me); sc.collection.objects.link(clip)
clip.scale = (800, 800, 300); clip.location = (0, 0, 150)
bpy.context.view_layer.update()
vc.boolean(solid, clip, 'INTERSECT', "AboveSkin")
bm = bmesh.new(); bm.from_mesh(solid.data)
bad = sum(1 for e in bm.edges if not e.is_manifold)
print("CAVITY verts %d  bad edges %d  volume %.1f cm3"
      % (len(solid.data.vertices), bad, abs(bm.calc_volume()) / 1000.0)); bm.free()
for o in bpy.data.objects:
    o.hide_viewport = False; o.hide_set(False); o.select_set(False)
bpy.context.view_layer.update()
solid.select_set(True); bpy.context.view_layer.objects.active = solid
os.makedirs(out, exist_ok=True)
bpy.ops.wm.stl_export(filepath=os.path.join(out, "LegCavity.stl"), export_selected_objects=True)
print("WROTE", os.path.join(out, "LegCavity.stl"))
