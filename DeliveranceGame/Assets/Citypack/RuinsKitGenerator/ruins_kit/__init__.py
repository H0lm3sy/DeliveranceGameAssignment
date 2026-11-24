# -*- coding: utf-8 -*-
"""
Low Poly Post-Apocalyptic City — генератор разрушенного района в Blender.
Панель: 3D-вид → боковая панель (клавиша N) → вкладка "Ruins".

В аддоне только примитивы (lowpoly_core) и генератор этого пака
(ruin_generator). Исходников других паков здесь нет и быть не должно.
"""

bl_info = {
    "name": "Low Poly Post-Apocalyptic City — District Generator",
    "author": "EH98",
    "version": (1, 0, 0),
    "blender": (4, 0, 0),
    "location": "3D View > Sidebar (N) > Ruins",
    "description": "Spawns ruined city assets and generates whole districts",
    "category": "Add Mesh",
}

import bpy, os, sys, time
from bpy.props import (IntProperty, BoolProperty, EnumProperty,
                       FloatProperty, PointerProperty)
from bpy.types import Panel, Operator, PropertyGroup

_DIR = os.path.dirname(os.path.abspath(__file__))
if _DIR not in sys.path:
    sys.path.insert(0, _DIR)

import lowpoly_core as lc               # noqa: E402
import ruin_generator as rg             # noqa: E402

COLL = "Ruined District"


def ensure_materials():
    """Материалы строятся заново, если ссылки в словаре умерли.

    После File > New словарь M остаётся заполненным, но объекты Blender
    в нём удалены, и первое обращение падает с ReferenceError.
    """
    try:
        alive = bool(lc.M) and all(m.name in bpy.data.materials
                                   for m in list(lc.M.values())[:4])
    except ReferenceError:
        alive = False
    if not alive:
        rg.build_materials()


def asset_items(self, ctx):
    return [(n, n.replace("_", " ").title(), "") for n in rg.ASSETS]


def _activate_collection(ctx, name, clear=False):
    """Всё сгенерированное складывается в одну коллекцию.

    Повторное нажатие Generate ЗАМЕНЯЕТ район, а не строит второй поверх:
    иначе после трёх попыток в сцене три наложенных города и три солнца.
    """
    coll = bpy.data.collections.get(name)
    if coll is None:
        coll = bpy.data.collections.new(name)
        ctx.scene.collection.children.link(coll)
    elif clear:
        for ob in list(coll.objects):
            bpy.data.objects.remove(ob, do_unlink=True)
    def find(lc_):
        if lc_.collection == coll:
            return lc_
        for ch in lc_.children:
            r = find(ch)
            if r:
                return r
        return None
    layer = find(ctx.view_layer.layer_collection)
    if layer:
        ctx.view_layer.active_layer_collection = layer
    return coll


class RKProps(PropertyGroup):
    asset: EnumProperty(name="Asset", items=asset_items)

    avenues: IntProperty(name="Avenues", default=5, min=1, max=7,
                         description="Streets running along Y")
    crossings: IntProperty(name="Cross streets", default=5, min=0, max=6,
                           description="Streets running along X")
    spacing: IntProperty(
        name="Block size", default=4, min=3, max=7,
        description="Distance between avenues in road tiles (1 tile = 12 m). "
                    "Whole tiles keep every junction aligned")
    cross_step: IntProperty(
        name="Cross street step", default=4, min=2, max=8,
        description="Distance between cross streets in road tiles")
    length: IntProperty(name="Street length", default=16, min=3, max=20,
                        description="Built-up length of each avenue, in tiles")
    overhang: IntProperty(
        name="Road overhang", default=6, min=0, max=16,
        description="Road tiles past the blocks, so streets run off into "
                    "the distance instead of stopping at the last house")

    buildings: BoolProperty(name="Buildings", default=True)
    fill: FloatProperty(name="Density", default=1.0, min=0.2, max=1.0,
                        description="How much of each street front is built up")
    yards: BoolProperty(name="Overgrown yards", default=True,
                        description="Rubble, trees and grass inside the blocks")

    wrecks: IntProperty(name="Car wrecks", default=50, min=0, max=150)
    junk: IntProperty(name="Street debris", default=300, min=0, max=600)
    trees: IntProperty(name="Street trees", default=90, min=0, max=300)
    bushes: IntProperty(name="Bushes", default=110, min=0, max=400)
    poles: BoolProperty(name="Leaning power poles", default=True)

    checkpoint: BoolProperty(
        name="Survivor checkpoint", default=True,
        description="Sandbags, barriers, scrap walls and a watchtower "
                    "across the central avenue")
    camp: BoolProperty(name="Survivor camp", default=True,
                       description="Tents, campfire and a shack behind the "
                                   "checkpoint")
    landmarks: BoolProperty(name="Landmarks", default=True,
                            description="Water tower, gas station, billboard")

    backdrop: BoolProperty(
        name="Outer city", default=True,
        description="The street grid continues to the edge of the city with "
                    "blocks of cheap ruins. Without it the district reads as "
                    "an island in an empty desert")
    backdrop_rings: IntProperty(
        name="Outer city rings", default=4, min=1, max=8,
        description="How many rings of city blocks surround the district")
    wasteland: BoolProperty(name="Overgrown wasteland", default=True,
                            description="Meadows, trees and rubble between "
                                        "the skyline ruins")
    roads: BoolProperty(name="Roads", default=True)
    lights: BoolProperty(name="Dusty daylight", default=True)
    haze: BoolProperty(name="Dust haze", default=True)
    seed: IntProperty(name="Seed", default=11, min=0, max=9999)


class RK_OT_spawn(Operator):
    bl_idname = "ruins.spawn"
    bl_label = "Add asset"
    bl_description = "Add the selected asset at the 3D cursor"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, ctx):
        ensure_materials()
        p = ctx.scene.ruins_props
        ob = rg.build_one(p.asset)
        ob.location = ctx.scene.cursor.location
        for o in ctx.selected_objects:
            o.select_set(False)
        ob.select_set(True)
        ctx.view_layer.objects.active = ob
        self.report({'INFO'}, "Added %s" % p.asset)
        return {'FINISHED'}


class RK_OT_generate(Operator):
    bl_idname = "ruins.generate"
    bl_label = "Generate district"
    bl_description = ("Build a ruined district on a street grid. Pressing it "
                      "again replaces the previous district")
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, ctx):
        t0 = time.time()
        ensure_materials()
        p = ctx.scene.ruins_props
        _activate_collection(ctx, COLL, clear=True)
        # Кэш общих мешей и пул фоновых руин чистятся: после удаления
        # прошлого района ссылки в них битые.
        rg._CACHE.clear()
        rg._BD_POOL.clear()
        made = rg.district(
            avenues=p.avenues, crossings=p.crossings, spacing=p.spacing,
            length=p.length, overhang=p.overhang, buildings=p.buildings,
            fill=p.fill, wrecks=p.wrecks, junk=p.junk, trees=p.trees,
            bushes=p.bushes, checkpoint=p.checkpoint, camp=p.camp,
            landmarks=p.landmarks, poles=p.poles, backdrop=p.backdrop,
            backdrop_rings=p.backdrop_rings, wasteland=p.wasteland,
            roads=p.roads, lights=p.lights, haze=p.haze, seed=p.seed,
            cross_step=p.cross_step, yards=p.yards,
            camp_y=(p.cross_step * 12.0 if p.crossings >= 3 else None))
        # Показать район сразу со светом и небом сцены, а не серыми
        # коробками Solid-режима.
        if p.lights:
            rg.set_viewport_lit()
        self.report({'INFO'}, "District: %d objects in %.1f s"
                    % (len(made), time.time() - t0))
        return {'FINISHED'}


class RK_OT_lights(Operator):
    bl_idname = "ruins.lights"
    bl_label = "Add dusty daylight"
    bl_description = "Warm sun at 45 degrees, dusty sky and haze"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, ctx):
        ensure_materials()
        rg.dust_lights(sun=4.4, elev=45.0, azim=-32.0)
        ctx.scene.view_settings.exposure = -0.2
        self.report({'INFO'}, "Daylight added")
        return {'FINISHED'}


class RK_OT_demo(Operator):
    bl_idname = "ruins.demo"
    bl_label = "Open demo scene"
    bl_description = "Open the demo district that ships with the add-on"
    bl_options = {'REGISTER'}

    def execute(self, ctx):
        f = os.path.join(_DIR, "demo_scene", "ruins_demo.blend")
        if not os.path.exists(f):
            self.report({'ERROR'}, "demo_scene/ruins_demo.blend not found "
                                   "next to the add-on")
            return {'CANCELLED'}
        bpy.ops.wm.open_mainfile(filepath=f)
        return {'FINISHED'}


class RK_PT_panel(Panel):
    bl_label = "Low Poly Post-Apocalyptic City"
    bl_idname = "RK_PT_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Ruins"

    def draw(self, ctx):
        p = ctx.scene.ruins_props
        lay = self.layout

        b = lay.box()
        b.label(text="Single asset", icon='MESH_CUBE')
        b.prop(p, "asset", text="")
        b.operator("ruins.spawn", icon='ADD')

        b = lay.box()
        b.label(text="District", icon='HOME')
        col = b.column(align=True)
        for k in ("avenues", "crossings", "spacing", "cross_step", "length",
                  "overhang"):
            col.prop(p, k)
        col = b.column(align=True)
        col.prop(p, "buildings")
        sub = col.column(align=True)
        sub.active = p.buildings
        sub.prop(p, "fill")
        sub.prop(p, "yards")
        col = b.column(align=True)
        for k in ("wrecks", "junk", "trees", "bushes"):
            col.prop(p, k)
        col = b.column(align=True)
        for k in ("checkpoint", "camp", "landmarks", "poles", "roads"):
            col.prop(p, k)
        col = b.column(align=True)
        col.prop(p, "backdrop")
        sub = col.column(align=True)
        sub.active = p.backdrop
        sub.prop(p, "backdrop_rings")
        sub.prop(p, "wasteland")
        col = b.column(align=True)
        col.prop(p, "lights")
        col.prop(p, "haze")
        col.prop(p, "seed")
        b.operator("ruins.generate", icon='MOD_BUILD')
        b.label(text="Default city takes 3-5 min.", icon='TIME')
        b.label(text="Dust haze shows in the render (F12).", icon='INFO')

        b = lay.box()
        b.label(text="Scene", icon='LIGHT_SUN')
        b.operator("ruins.lights", icon='LIGHT_SUN')
        b.operator("ruins.demo", icon='FILE_BLEND')


CLASSES = (RKProps, RK_OT_spawn, RK_OT_generate, RK_OT_lights, RK_OT_demo,
           RK_PT_panel)


def register():
    for c in CLASSES:
        bpy.utils.register_class(c)
    bpy.types.Scene.ruins_props = PointerProperty(type=RKProps)


def unregister():
    del bpy.types.Scene.ruins_props
    for c in reversed(CLASSES):
        bpy.utils.unregister_class(c)


if __name__ == "__main__":
    register()
