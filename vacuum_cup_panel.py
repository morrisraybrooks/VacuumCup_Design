"""
Vacuum Cup - sidebar panel
==========================

Puts every adjustment on a slider in Blender's sidebar.

    Open vacuum_cup.blend, press N in the 3D viewport,
    click the "Vacuum Cup" tab.

Change a number, press Rebuild. Or tick Auto rebuild and just drag.

This file drives vacuum_cup.py, which must sit in the same folder as
the .blend. All sizes are millimetres.
"""

import bpy
import os
import sys
import importlib

bl_info = {
    "name": "Vacuum Cup",
    "category": "Object",
    "blender": (4, 0, 0),
}


# ------------------------------------------------------------
# find and load the geometry engine that sits next to the .blend
# ------------------------------------------------------------

def engine():
    here = os.path.dirname(bpy.data.filepath)
    for d in (here, os.getcwd()):
        if d and d not in sys.path:
            sys.path.insert(0, d)
    import vacuum_cup
    importlib.reload(vacuum_cup)
    return vacuum_cup


# ------------------------------------------------------------
# every adjustment:  (attribute, label, min, max, is_integer)
# ------------------------------------------------------------

GROUPS = [
    ("Shell", [
        ("LEG_LENGTH",   "Leg length",        20.0, 140.0, False),
        ("PATH_RADIUS",  "Front radius",      12.0,  80.0, False),
        ("HW_REAR",      "Half width, rear",   6.0,  45.0, False),
        ("HW_APEX",      "Half width, clit",   6.0,  45.0, False),
        ("HT_REAR",      "Height, rear",       8.0,  90.0, False),
        ("HT_APEX",      "Height, clit",       8.0,  90.0, False),
        ("WALL",         "Wall thickness",     1.0,   8.0, False),
        ("LEG_SWING",     "Leg swing (deg)",    0.0,  26.0, False),
    ]),
    ("Rim height curve", [
        ("RIM_REAR_Z",   "Rim at rear",      -30.0,  10.0, False),
        ("RIM_APEX_Z",   "Rim at clit",      -30.0,  20.0, False),
        ("RIM_SHAPE",    "Rim blend",          0.5,   4.0, False),
    ]),
    ("Bulbous leg ends", [
        ("END_BULGE",    "Width swell",        1.0,   3.0, False),
        ("END_BULGE_H",  "Height swell",       1.0,   3.0, False),
        ("BULGE_START",  "Swell starts at",    2.0, 140.0, False),
        ("BULB_STRAIGHTEN", "Turn back parallel", 0.0, 1.5, False),
        ("BULB_OUT",     "Bulge outward",      0.0,   1.0, False),
        ("BULB_ROUND",   "Roundness",          2.0,   4.0, False),
        ("BULB_LENGTH",  "Dome length",        0.6,   2.0, False),
    ]),
    ("Cylinder", [
        ("CYL_OD",       "Outer diameter",    10.0,  60.0, False),
        ("CYL_ID",       "Inner diameter",     6.0,  56.0, False),
        ("CYL_LENGTH",   "Length",            20.0, 160.0, False),
        ("CYL_BASE_Z",   "Mouth height",     -15.0,  45.0, False),
        ("FLARE_OD",     "Mouth flare dia",   10.0,  75.0, False),
        ("FLARE_HEIGHT", "Mouth flare high",   2.0,  40.0, False),
        ("DOME_HEIGHT",  "Dome height",        2.0,  40.0, False),
        ("TOP_WALL",     "Top wall",           1.0,  16.0, False),
    ]),
    ("Clitoral chamber (corona)", [
        ("CHAM_HEIGHT",  "Chamber height",    20.0, 140.0, False),
        ("CHAM_OD",      "Shaft diameter",    10.0,  70.0, False),
        ("CORONA_OD",    "Corona diameter",   10.0,  80.0, False),
        ("CHAM_TIP",     "Tip taper",          0.1,   1.0, False),
        ("CORONA_POS",   "Corona position",    0.0,   1.0, False),
        ("GROOVE_DEPTH", "Groove depth",       0.0,  12.0, False),
        ("GROOVE_DROP",  "Groove below",       1.0,  30.0, False),
        ("CHAM_DOME",    "Chamber dome",       2.0,  40.0, False),
        ("CHAM_WALL",    "Chamber wall",       1.0,   8.0, False),
        ("CHAM_SEAT",    "Seat length",        0.0,  30.0, False),
        ("CHAM_RISE",    "Shaft rise",         2.0,  40.0, False),
        ("CHAM_CLEAR",   "Clear of shell",     0.0,  10.0, False),
    ]),
    ("Seat and O-ring", [
        ("SEAT_BORE",    "Shell bore",        20.0,  40.0, False),
        ("SEAT_OD",      "Insert band",       20.0,  40.0, False),
        ("SEAT_Z0",      "Hub underside",      0.0,  60.0, False),
        ("SEAT_Z1",      "Hub top",           10.0,  80.0, False),
        ("HUB_WALL",     "Hub wall",           1.0,   8.0, False),
        ("COLLAR_FLANGE_OD", "Collar diameter", 20.0, 60.0, False),
        ("ORING_GROOVE_OD", "Groove diameter", 15.0,  40.0, False),
        ("ORING_GROOVE_W",  "Groove width",    1.0,   8.0, False),
        ("ORING_Z",      "Groove height",      5.0,  60.0, False),
        ("COLLAR_THICK", "Chamber swell offset", 1.0, 12.0, False),
        ("BORE_CLEARANCE", "Chamber swell clearance", 0.0, 2.0, False),
    ]),
    ("Ports", [
        ("PORT_BORE",      "Bore",             1.0,   5.0, False),
        ("PORT_TAP_D",     "Tapping drill",    2.0,  10.0, False),
        ("PORT_TAP_DEPTH", "Tapped depth",     2.0,  15.0, False),
        ("PORT_BOSS_OD",   "Boss diameter",    8.0,  24.0, False),
        ("PORT_BOSS_CLIT", "Boss height, clit", 1.0, 15.0, False),
        ("PORT_BOSS_LEG",  "Boss height, leg",  1.0, 15.0, False),
        ("LEG_PORT_X",     "Leg port x",      -80.0,  80.0, False),
        ("LEG_PORT_Y",     "Leg port y",      -40.0, 120.0, False),
    ]),
    ("Mesh quality", [
        ("PATH_SEGS",    "Steps along path",  24, 300, True),
        ("PROFILE_SEGS", "Steps round arch",  12, 120, True),
        ("END_SEGS",     "Steps over bulb",    4,  48, True),
        ("REV_SEGS",     "Steps round cyl",   16, 160, True),
        ("CHAM_SEGS",    "Steps up glans",    24, 400, True),
    ]),
]

ALL = [item for _, items in GROUPS for item in items]


def seal_report(vc):
    """Gap between the sealing rim and the tissue reference, if present.

    Returns "" when anatomy.py is missing, so the panel still works
    without it. Nothing here changes the model; it only measures.
    """
    import os, importlib.util
    here = os.path.dirname(os.path.abspath(bpy.data.filepath)) or os.getcwd()
    path = os.path.join(here, "anatomy.py")
    if not os.path.exists(path):
        return ""
    try:
        sp = importlib.util.spec_from_file_location("vc_anatomy", path)
        an = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(an)

        pts = an.PATH[::3]
        hs = []
        for pt in pts:
            fx = max(0.0, 1.0 - (abs(pt.x) / (an.PLATE_X / 2.0)) ** 4)
            fy = max(0.0, 1.0 - (abs(pt.y - (an.Y_MIN + an.Y_MAX) / 2.0)
                                 / (an.PLATE_Y / 2.0)) ** 4)
            hs.append(an.height(pt.x, pt.y) * fx * fy)
        ys = [pt.y for pt in pts]
        lo, hi = min(ys), max(ys)
        rz = [vc.rim_z(y, lo, hi) for y in ys]
        # drop the tissue until it just touches the rim somewhere
        off = max(h - r for h, r in zip(hs, rz))
        gaps = [r - (h - off) for h, r in zip(hs, rz)]
        mean = sum(gaps) / len(gaps)
        worst = max(gaps)
        leak = sum(1 for g in gaps if g > 1.0) / float(len(gaps)) * 100.0
        return ("  |  SEAL gap mean %.2f max %.2f mm, off tissue %.0f%%"
                % (mean, worst, leak))
    except Exception as e:
        return "  |  seal check failed: %s" % e


_pending = [False]


def _deferred_rebuild():
    """
    Run the rebuild one tick later. Blender refuses to run an operator
    straight from a property's update callback in the UI, which is why
    dragging a slider appeared to do nothing.
    """
    _pending[0] = False
    try:
        bpy.ops.vacuumcup.rebuild()
    except Exception as e:
        print("Vacuum Cup: rebuild failed -", e)
    return None


def on_insert_change(self, context):
    """Show one insert, hide the other. No rebuild: both already exist.

    This is only a shortcut for the eye icons in the outliner, which do
    exactly the same thing.
    """
    want = str(self.INSERT).upper()
    for name, kind in (("Cylinder", "CYLINDER"), ("Chamber", "CHAMBER")):
        ob = bpy.data.objects.get(name)
        if not ob:
            continue
        off = (kind != want)
        ob.hide_viewport = off
        ob.hide_render = off
        try:
            ob.hide_set(off)
        except Exception:
            pass


def on_change(self, context):
    sc = getattr(context, "scene", None) or bpy.context.scene
    if not sc.vacuum_cup.auto_rebuild:
        return
    if _pending[0]:
        return
    _pending[0] = True
    bpy.app.timers.register(_deferred_rebuild, first_interval=0.01)


def make_props():
    ann = {}
    vc = engine_safe()
    for name, label, lo, hi, is_int in ALL:
        default = getattr(vc, name, lo) if vc else lo
        if is_int:
            ann[name] = bpy.props.IntProperty(
                name=label, default=int(default), min=int(lo), max=int(hi),
                update=on_change)
        else:
            ann[name] = bpy.props.FloatProperty(
                name=label, default=float(default), min=lo, max=hi,
                step=10, precision=2, unit='NONE', update=on_change)
    ann["INSERT"] = bpy.props.EnumProperty(
        name="Insert",
        description="Which clitoral part is fitted. Both use the same "
                    "bore, seat and collar, so they are interchangeable",
        items=[('CYLINDER', "Plain cylinder", "Straight tube, domed top"),
               ('CHAMBER', "Corona chamber", "Shaft, groove and corona ring")],
        default=str(getattr(vc, "INSERT", "CHAMBER")).upper()
        if vc else 'CHAMBER',
        update=on_insert_change)
    ann["auto_rebuild"] = bpy.props.BoolProperty(
        name="Auto rebuild", default=True,
        description="Rebuild as soon as a value changes. "
                    "Turn off if it feels slow on a fine mesh")
    ann["last_report"] = bpy.props.StringProperty(
        name="Last build", default="not built yet")
    ann["build_count"] = bpy.props.IntProperty(name="Builds", default=0)
    ann["stl_dir"] = bpy.props.StringProperty(
        name="STL folder", subtype='DIR_PATH', default="//stl")
    return ann


def engine_safe():
    try:
        return engine()
    except Exception as e:
        print("Vacuum Cup: cannot load vacuum_cup.py -", e)
        return None


class VC_Props(bpy.types.PropertyGroup):
    pass


# ------------------------------------------------------------
# operators
# ------------------------------------------------------------

class VC_OT_rebuild(bpy.types.Operator):
    bl_idname = "vacuumcup.rebuild"
    bl_label = "Rebuild"
    bl_description = "Regenerate both parts from the values above"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        vc = engine_safe()
        if vc is None:
            self.report({'ERROR'},
                        "vacuum_cup.py must sit next to the .blend file")
            return {'CANCELLED'}
        p = context.scene.vacuum_cup
        for name, _, _, _, _ in ALL:
            setattr(vc, name, getattr(p, name))
        vc.INSERT = p.INSERT
        try:
            vc.main()
        except Exception as e:
            self.report({'ERROR'}, "Build failed: %s" % e)
            return {'CANCELLED'}
        try:
            gap = vc.rear_gap(vc.build_stations(vc.PATH_SEGS))
            p.build_count += 1
            seal = seal_report(vc)
            p.last_report = ("build %d  |  swing %.0f deg  |  rear gap "
                             "%.1f mm (%.2f in)%s"
                             % (p.build_count, p.LEG_SWING, gap,
                                gap / 25.4, seal))
        except Exception:
            p.last_report = "rebuilt"
        self.report({'INFO'}, "Rebuilt: " + p.last_report)
        return {'FINISHED'}


class VC_OT_reset(bpy.types.Operator):
    bl_idname = "vacuumcup.reset"
    bl_label = "Reset to defaults"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        p = context.scene.vacuum_cup
        for name, _, _, _, _ in ALL:
            p.property_unset(name)
        return {'FINISHED'}


class VC_OT_export(bpy.types.Operator):
    bl_idname = "vacuumcup.export"
    bl_label = "Export STL"
    bl_description = "Write Shell.stl, Cylinder.stl and Chamber.stl"

    def execute(self, context):
        folder = bpy.path.abspath(context.scene.vacuum_cup.stl_dir)
        os.makedirs(folder, exist_ok=True)
        done = []
        for name in ("Shell", "Cylinder", "Chamber"):
            ob = bpy.data.objects.get(name)
            if not ob:
                continue
            # A hidden object cannot be selected, so show it to export it.
            # hide_viewport (the monitor icon) must be cleared too: clearing
            # only hide_get() leaves it unselectable and writes an EMPTY stl.
            was_hidden = ob.hide_get()
            was_off = ob.hide_viewport
            ob.hide_viewport = False
            ob.hide_set(False)
            context.view_layer.update()
            for o in bpy.data.objects:
                if not o.hide_get():
                    o.select_set(False)
            ob.select_set(True)
            context.view_layer.objects.active = ob
            path = os.path.join(folder, name + ".stl")
            bpy.ops.wm.stl_export(filepath=path,
                                  export_selected_objects=True,
                                  global_scale=1.0)
            ob.hide_set(was_hidden)
            ob.hide_viewport = was_off
            size = os.path.getsize(path) if os.path.exists(path) else 0
            if size < 1000:
                self.report({'WARNING'},
                            "%s.stl came out empty (%d bytes)" % (name, size))
            done.append("%s (%.0f KB)" % (name, size / 1024.0))
        self.report({'INFO'}, "Exported: " + ", ".join(done))
        return {'FINISHED'}


# ------------------------------------------------------------
# the sidebar itself
# ------------------------------------------------------------

class VC_PT_main(bpy.types.Panel):
    bl_label = "Vacuum Cup"
    bl_idname = "VC_PT_main"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Vacuum Cup"

    def draw(self, context):
        lay = self.layout
        p = context.scene.vacuum_cup

        col = lay.column(align=True)
        col.scale_y = 2.0
        col.operator("vacuumcup.rebuild", icon='FILE_REFRESH')
        row = lay.row()
        row.scale_y = 1.3
        row.prop(p, "auto_rebuild")
        if not p.auto_rebuild:
            lay.label(text="Press Rebuild to apply changes", icon='INFO')

        box = lay.box()
        box.label(text="Clitoral insert")
        box.prop(p, "INSERT", expand=True)
        box.label(text="Both are built; this just shows one", icon='HIDE_OFF')

        for title, items in GROUPS:
            box = lay.box()
            box.label(text=title)
            c = box.column(align=True)
            for name, _, _, _, _ in items:
                c.prop(p, name)

        lay.separator()
        box = lay.box()
        box.label(text="Output")
        box.prop(p, "stl_dir")
        box.operator("vacuumcup.export", icon='EXPORT')
        lay.operator("vacuumcup.reset", icon='LOOP_BACK')


class VC_PT_readout(bpy.types.Panel):
    bl_label = "Measured"
    bl_idname = "VC_PT_readout"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Vacuum Cup"
    bl_parent_id = "VC_PT_main"

    def draw(self, context):
        lay = self.layout
        box = lay.box()
        box.label(text=context.scene.vacuum_cup.last_report)
        for name in ("Shell", "Cylinder", "Chamber"):
            ob = bpy.data.objects.get(name)
            box = lay.box()
            if not ob:
                box.label(text=name + ": not built")
                continue
            d = ob.dimensions
            box.label(text=name)
            box.label(text="%.1f x %.1f x %.1f mm" % (d.x, d.y, d.z))
            box.label(text="%.2f x %.2f x %.2f in"
                           % (d.x / 25.4, d.y / 25.4, d.z / 25.4))


CLASSES = (VC_Props, VC_OT_rebuild, VC_OT_reset, VC_OT_export,
           VC_PT_main, VC_PT_readout)


def register():
    VC_Props.__annotations__ = make_props()
    for c in CLASSES:
        bpy.utils.register_class(c)
    bpy.types.Scene.vacuum_cup = bpy.props.PointerProperty(type=VC_Props)


def unregister():
    del bpy.types.Scene.vacuum_cup
    for c in reversed(CLASSES):
        bpy.utils.unregister_class(c)


if __name__ == "__main__":
    try:
        unregister()
    except Exception:
        pass
    register()
