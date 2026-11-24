# -*- coding: utf-8 -*-
"""
Общие примитивы low-poly генераторов: коробка, цилиндр, призма, стойка,
материал, склейка, камера, свет.

ЗАЧЕМ ОТДЕЛЬНЫЙ МОДУЛЬ. Раньше генераторы импортировали друг друга
целиком ради пары функций, и аддон каждого пака вёз внутри исходники
ДРУГИХ паков. Аддон киберпанка содержал полный village_generator.py:
его флаг --export собирает весь пак деревни, то есть покупатель одного
пака бесплатно получал другой. Здесь лежат только примитивы — ни одного
ассета, сцены или экспорта. Аддон обязан везти этот файл и свой
генератор, и больше ничего.

Функции скопированы дословно из исходных генераторов, с ОДНИМ
исключением: strut() исправлен — в оригинале наклон по оси Y зеркалился
(подробности в самой функции). Остальная геометрия совпадает с уже
выпущенными паками.
"""

import bpy, random
from math import radians, degrees, sin, cos, tan, pi, hypot, atan2, atan, sqrt

# Общий реестр материалов: ключ -> bpy material. Заполняет build_materials()
# конкретного пака.
M = {}


# ============================================================  из vehicle_generator.py


def clean_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.lights,
                  bpy.data.cameras, bpy.data.objects):
        for item in list(block):
            if item.users == 0:
                block.remove(item)


def principled(mat):
    n = mat.node_tree.nodes.get("Principled BSDF")
    return n or next(x for x in mat.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')


def make_mat(name, color, metallic=0.0, rough=0.4, coat=0.0,
             emission=None, emit_strength=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    b = principled(mat)
    def put(k, v):
        if k in b.inputs:
            b.inputs[k].default_value = v
    put("Base Color", (*color, 1.0))
    put("Metallic", metallic); put("Roughness", rough); put("Coat Weight", coat)
    if emission:
        put("Emission Color", (*emission, 1.0)); put("Emission Strength", emit_strength)
    mat.diffuse_color = (*color, 1.0)
    return mat


def add_box(name, x0, x1, y0, y1, z0, z1, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.rotation_euler = [radians(a) for a in rot]
    ob.location = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return ob


def add_cyl(name, radius, depth, loc, rot=(0, 0, 0), verts=16):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth,
                                        location=loc, rotation=[radians(a) for a in rot])
    ob = bpy.context.active_object
    ob.name = name
    return ob


def shade(ob, angle=28):
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    for op in ("shade_auto_smooth", "shade_smooth_by_angle"):
        if hasattr(bpy.ops.object, op):
            try:
                getattr(bpy.ops.object, op)(angle=radians(angle)); return
            except Exception:
                pass
    bpy.ops.object.shade_smooth()


def recalc_normals(ob):
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode='OBJECT')


def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:                 # join одного объекта только сыплет предупреждением
        bpy.ops.object.join()
    ob = bpy.context.active_object
    ob.name = name
    return ob


def make_camera(target_loc=(0, 0, 0.7), lens=60):
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = lens
    cam = bpy.data.objects.new("Cam", cam_data)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    target = bpy.data.objects.new("Target", None)
    target.location = target_loc
    bpy.context.collection.objects.link(target)
    c = cam.constraints.new('TRACK_TO')
    c.target, c.track_axis, c.up_axis = target, 'TRACK_NEGATIVE_Z', 'UP_Y'
    return cam


# ============================================================  из city_generator.py


def box(name, x0, x1, y0, y1, z0, z1, mat, parts):
    if x1 - x0 < 1e-4 or y1 - y0 < 1e-4:
        return
    ob = add_box(name, x0, x1, y0, y1, z0, z1)
    ob.data.materials.clear()
    ob.data.materials.append(M[mat])
    parts.append(ob)


def cyl(name, r, h, x, y, z0, mat, p, verts=12, rot=(0, 0, 0)):
    ob = add_cyl(name, r, h, (x, y, z0 + h / 2), rot, verts)
    ob.data.materials.clear(); ob.data.materials.append(M[mat]); p.append(ob)
    return ob


def ico(name, r, x, y, z, mat, p, sz=1.0):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=r, location=(x, y, z))
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = (1, 1, sz)
    bpy.ops.object.transform_apply(scale=True)
    ob.data.materials.clear(); ob.data.materials.append(M[mat]); p.append(ob)
    return ob


def mesh_obj(name, verts, faces, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(M[mat])
    return ob


def bake_origin(ob):
    """Точка отсчёта — в мировой ноль, где объект и собирался (основание)."""
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


# ============================================================  из village_generator.py


def xbox(name, xa, xb, ya, yb, za, zb, mat, parts):
    """box() с сортировкой границ.

    Оригинальный box() молча ничего не создаёт, если x0 > x1. На зеркальных
    деталях это даёт пропавшую половину — проверено на воротах ангара.
    """
    return box(name, min(xa, xb), max(xa, xb), min(ya, yb), max(ya, yb),
               min(za, zb), max(za, zb), mat, parts)


def prism3(name, tri, off, mat, parts):
    """Треугольная призма: три точки, выдавленные на вектор off."""
    v = [tuple(t) for t in tri] + [(t[0] + off[0], t[1] + off[1], t[2] + off[2])
                                   for t in tri]
    f = [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)]
    ob = mesh_obj(name, v, f, mat)
    parts.append(ob)
    return ob


def solid(name, quad, off, mat, parts):
    """Объём: четырёхугольник quad, выдавленный на вектор off.

    Универсальнее box(): все четыре угла задаются независимо, поэтому им
    делаются и скаты крыш, и подкосы каркаса, и трапециевидные паруса.
    """
    v = [tuple(p) for p in quad] + [(p[0] + off[0], p[1] + off[1], p[2] + off[2])
                                    for p in quad]
    f = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4),
         (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    ob = mesh_obj(name, v, f, mat)
    parts.append(ob)
    return ob


def strut(name, r, a, b, mat, parts, verts=6):
    """Стойка между двумя точками: длина и наклон считаются из концов."""
    dx, dy, dz = (b[k] - a[k] for k in range(3))
    L = max(1e-3, (dx * dx + dy * dy + dz * dz) ** 0.5)
    mid = [(a[k] + b[k]) / 2 for k in range(3)]
    pitch = degrees(atan2(hypot(dx, dy), dz))
    yaw = degrees(atan2(dy, dx)) - 90.0
    # ИСПРАВЛЕНО относительно village_generator: там стоит rot=(pitch, 0,
    # -yaw), и наклон по оси Y зеркалится — стойка из (0,0,0) в (0,4,3)
    # рисуется из (0,4,0) в (0,0,3). По X ошибка не видна (там знак
    # случайно совпадает), поэтому её не заметили на симметричных парах
    # раскосов. Вылезла на стропилах: они легли ПОВЕРХ ската крест-накрест.
    # Цилиндр после поворота по X смотрит в (0, -sin p, cos p); чтобы его
    # горизонтальная проекция совпала с (dx, dy), поворот по Z = yaw + 180.
    return cyl(name, r, L, mid[0], mid[1], mid[2] - L / 2, mat, parts, verts,
               rot=(pitch, 0, yaw + 180.0))


def cone_z(name, r0, r1, z0, z1, x, y, mat, parts, seg=7, rot0=0.0):
    """Усечённый конус с осью Z. Нужен кронам, шпилям и стогам."""
    verts = [(x + r0 * cos(2 * pi * k / seg + rot0),
              y + r0 * sin(2 * pi * k / seg + rot0), z0) for k in range(seg)]
    tip = r1 < 1e-4
    if tip:
        verts.append((x, y, z1))
    else:
        verts += [(x + r1 * cos(2 * pi * k / seg + rot0),
                   y + r1 * sin(2 * pi * k / seg + rot0), z1) for k in range(seg)]
    faces = [tuple(range(seg - 1, -1, -1))]
    if tip:
        faces += [(k, (k + 1) % seg, seg) for k in range(seg)]
    else:
        faces += [(k, (k + 1) % seg, seg + (k + 1) % seg, seg + k) for k in range(seg)]
        faces.append(tuple(range(seg, 2 * seg)))
    ob = mesh_obj(name, verts, faces, mat)
    parts.append(ob)
    return ob


def cyl_at(name, r, L, cx, cy, cz, mat, p, verts=8, rot=(0, 0, 0)):
    """Цилиндр, заданный ЦЕНТРОМ, а не низом.

    cyl() ставит центр в z0 + h/2 и поворачивает ВОКРУГ ЦЕНТРА. Значит у
    любой лежащей детали «низ» z0 — это не её положение: бревно длиной 2.6 м,
    заданное как z0 = 0.18, уезжает на высоту 1.48 м. Так всплыли поленница,
    оси телег, перекладины лестницы и ворот колодца.
    """
    return cyl(name, r, L, cx, cy, cz - L / 2.0, mat, p, verts, rot)


def tube_z(name, rings, mat, parts, seg=8, x=0.0, y=0.0, twist=0.0):
    """Тело вращения по оси Z: список (z, радиус). Нужен колодцам и башням.

    cone_z() даёт только один сегмент — для профиля с перехватами пришлось бы
    стыковать конусы и ловить щели на стыках.
    """
    verts, idx = [], []
    for (z, r) in rings:
        if r < 1e-4:
            idx.append([len(verts)]); verts.append((x, y, z)); continue
        ring = []
        for k in range(seg):
            a = 2 * pi * k / seg + twist * z
            ring.append(len(verts))
            verts.append((x + r * cos(a), y + r * sin(a), z))
        idx.append(ring)
    faces = []
    for i in range(len(idx) - 1):
        A, Bb = idx[i], idx[i + 1]
        if len(A) == 1:
            faces += [(A[0], Bb[(k + 1) % seg], Bb[k]) for k in range(seg)]
        elif len(Bb) == 1:
            faces += [(A[k], A[(k + 1) % seg], Bb[0]) for k in range(seg)]
        else:
            faces += [(A[k], A[(k + 1) % seg], Bb[(k + 1) % seg], Bb[k])
                      for k in range(seg)]
    if len(idx[0]) > 1:
        faces.append(tuple(reversed(idx[0])))
    if len(idx[-1]) > 1:
        faces.append(tuple(idx[-1]))
    ob = mesh_obj(name, verts, faces, mat)
    parts.append(ob)
    return ob


def spin(parts, i0, ax=0.0, ay=0.0, az=0.0, pivot=(0.0, 0.0, 0.0)):
    """Поворот уже созданных деталей parts[i0:] вокруг точки pivot."""
    import mathutils
    R = mathutils.Euler((radians(ax), radians(ay), radians(az)),
                        'XYZ').to_matrix().to_4x4()
    P = mathutils.Vector(pivot)
    T, Ti = mathutils.Matrix.Translation(P), mathutils.Matrix.Translation(-P)
    for ob in parts[i0:]:
        ob.matrix_world = T @ R @ Ti @ ob.matrix_world


def _move(parts, i0, dx=0.0, dy=0.0, dz=0.0):
    import mathutils
    T = mathutils.Matrix.Translation((dx, dy, dz))
    for ob in parts[i0:]:
        ob.matrix_world = T @ ob.matrix_world


def _orient(p, i0, face, a0, a1, plane, t):
    """Разворот стены, построенной вдоль X, на нужную сторону дома.

    tf_wall() всегда строит стену вдоль X «лицом на -Y»: ставни, отливы и
    петли висят с этой стороны. Поэтому остальные три стены — повороты,
    а не отдельный код. Сдвиг после поворота подобран так, чтобы диапазон
    a0..a1 и толщина t сохранялись.
    """
    if face == "front":                      # лицо на -Y
        _move(p, i0, dy=plane)
    elif face == "back":                     # лицо на +Y
        spin(p, i0, 0, 0, 180, (0, 0, 0))
        _move(p, i0, dx=a0 + a1, dy=plane + t)
    elif face == "right":                    # лицо на +X
        spin(p, i0, 0, 0, 90, (0, 0, 0))
        _move(p, i0, dx=plane + t)
    elif face == "left":                     # лицо на -X
        spin(p, i0, 0, 0, -90, (0, 0, 0))
        _move(p, i0, dx=plane, dy=a0 + a1)
    return p


# ============================================================  из cyber_generator.py


def cable_sag(p, a, b, mat="cable", r=0.022, sag=0.55, seg=7):
    """Провисающий кабель: парабола между точками.

    Прямой кабель выглядит как прут. Провис — единственное, что отличает
    живую улицу от чертежа.
    """
    pts = []
    for i in range(seg + 1):
        t = i / seg
        x = a[0] + (b[0] - a[0]) * t
        y = a[1] + (b[1] - a[1]) * t
        z = a[2] + (b[2] - a[2]) * t - sag * 4 * t * (1 - t)
        pts.append((x, y, z))
    for i in range(seg):
        strut("Cab", r, pts[i], pts[i + 1], mat, p, verts=4)
    return p


def aim_light(ob, target=(0.0, 0.0, 0.0)):
    """Развернуть лампу так, чтобы она смотрела в точку.

    Площадные лампы светят вдоль своей -Z, и задавать их углы на глаз —
    верный способ осветить воздух рядом с моделью: именно так фасад
    оставался в тени, пока боковая стена была пересвечена.
    """
    import mathutils
    d = mathutils.Vector(target) - mathutils.Vector(ob.location)
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return ob


def _set_engine():
    scene = bpy.context.scene
    for want in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE', 'CYCLES'):
        if want in [e.identifier for e in
                    bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]:
            scene.render.engine = want
            break
    return scene


def add_glare(strength=0.28, size=0.11, threshold=1.0):
    """Bloom вокруг неона — через компоузер.

    В EEVEE Next встроенного bloom больше нет, он вырезан в 4.2. Без узла
    Glare эмиссия остаётся плоским цветным пятном: светится материал, но
    не светится ВОЗДУХ вокруг него, а весь киберпанк держится как раз на
    этом ореоле.
    """
    sc = bpy.context.scene
    # Blender 5.x: компоузер переехал в отдельную node group, а
    # Scene.node_tree удалён. Старый путь через sc.node_tree падает с
    # AttributeError, поэтому строим группу руками.
    ng = bpy.data.node_groups.new("NeonComp", "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out='OUTPUT',
                            socket_type='NodeSocketColor')
    # Источник кадра — узел Render Layers ВНУТРИ группы. Через Group Input
    # рендер не приходит: замер средней яркости дал 0.000 против 0.313 на
    # том же кадре, то есть группа отдавала пустоту вместо картинки.
    rl = ng.nodes.new("CompositorNodeRLayers")
    go = ng.nodes.new("NodeGroupOutput")
    gl = ng.nodes.new("CompositorNodeGlare")
    rl.location, gl.location, go.location = (-320, 0), (0, 0), (320, 0)

    def put(sock, val):
        """Тип и качество в 5.x — сокеты-меню со строковым значением,
        а не enum-свойства узла."""
        if sock in gl.inputs:
            try:
                gl.inputs[sock].default_value = val
                return True
            except Exception:
                return False
        return False

    # Имена вариантов регистрозависимы: 'Bloom' проходит, 'BLOOM' — нет.
    for want in ("Bloom", "Fog Glow"):
        if put("Type", want):
            break
    put("Quality", "High")
    put("Strength", strength)
    put("Threshold", threshold)
    # Size здесь — ДОЛЯ КАДРА, а не пиксели. На 0.75 ореол одной вывески
    # накрывал весь кадр и рендер выходил сплошь белым. Рабочий предел
    # примерно 0.15; дальше картинка превращается в туман.
    put("Size", max(0.0, min(0.35, size)))
    put("Smoothness", 0.30)
    ng.links.new(rl.outputs["Image"], gl.inputs[0])
    # У Glare несколько выходов: нужен именно композит «изображение плюс
    # ореол», а не слой свечения отдельно.
    out_sock = gl.outputs.get("Image") or gl.outputs[0]
    ng.links.new(out_sock, go.inputs[0])
    sc.compositing_node_group = ng
    print("GLARE outputs=%s type=%r size=%.3f strength=%.3f"
          % ([o.name for o in gl.outputs],
             gl.inputs["Type"].default_value,
             gl.inputs["Size"].default_value,
             gl.inputs["Strength"].default_value))
    return gl


def haze_cube(x0, x1, y0, y1, z0, z1, dens=0.0045, col=(0.30, 0.42, 0.65)):
    """Дымка КУБОМ, а не объёмом мира.

    Volume мира гасит всё и кадр уходит в чёрный — проверено на лесе,
    аэродроме и парке. Куб действует только внутри своих границ.
    """
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1) / 2,
                                                      (y0 + y1) / 2,
                                                      (z0 + z1) / 2))
    ob = bpy.context.active_object
    ob.name = "Haze"
    ob.scale = (x1 - x0, y1 - y0, z1 - z0)
    bpy.ops.object.transform_apply(scale=True)
    m = bpy.data.materials.new("Haze"); m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL':
            nt.nodes.remove(n)
    sc = nt.nodes.new("ShaderNodeVolumeScatter")
    sc.inputs["Density"].default_value = dens
    sc.inputs["Color"].default_value = (*col, 1.0)
    nt.links.new(sc.outputs[0], nt.nodes["Material Output"].inputs["Volume"])
    ob.data.materials.append(m)
    # В Solid-режиме объём рисуется СПЛОШНЫМ БОКСОМ и закрывает всю
    # сцену: открыв демо-файл, покупатель видит серый ящик вместо
    # города. Показывать только габаритную рамку — на рендер это не
    # влияет, объём считается как раньше.
    ob.display_type = 'BOUNDS'
    ob.hide_select = True
    return ob


def set_viewport_rendered():
    """Открывать демо-файл сразу в режиме Rendered.

    Сцена ночная и держится на эмиссии. В стандартном Solid-режиме
    эмиссия не показывается вообще: покупатель открывает файл и видит
    серые коробки без единой вывески, то есть ровно противоположное
    тому, что он купил. Режим сохраняется внутри .blend, поэтому
    задать его один раз здесь важнее, чем писать об этом в README.
    """
    n = 0
    for scr in bpy.data.screens:
        for area in scr.areas:
            if area.type != 'VIEW_3D':
                continue
            for sp in area.spaces:
                if sp.type != 'VIEW_3D':
                    continue
                try:
                    sp.shading.type = 'RENDERED'
                    sp.overlay.show_overlays = True
                    sp.clip_end = 4000.0
                    n += 1
                except Exception as e:
                    print("viewport skip", e)
    print("VIEWPORT rendered mode set on %d space(s)" % n)
    return n
