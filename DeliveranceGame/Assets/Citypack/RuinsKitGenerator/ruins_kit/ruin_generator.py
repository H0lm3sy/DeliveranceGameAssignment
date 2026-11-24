# -*- coding: utf-8 -*-
"""
Генератор постапокалиптического города: разрушенные дома, обломки,
лагерь выживших, ржавые машины и природа, забравшая улицы.

  Blender --background --factory-startup --python ruin_generator.py -- \
      --out ./pack_ruins [--closeup NAME | --sheet CAT | --scene --shot N |
                          --export | --demoblend]

Руины читаются не цветом, а тремя вещами. Все три здесь строятся
параметрически:

  1. РАЗРУШЕНИЕ  — дом собирается НЕ коробкой, а перекрытиями, простенками
                   и ригелями по ячейкам. Зона обрушения просто не строит
                   свои ячейки, и наружу выходят торцы плит, висящие куски
                   и арматура. Из сплошного куба так не сделать: у него
                   нечего убрать, можно только наклеить «трещину».
  2. ПРИРОДА     — плющ по фасадам, трава в стыках, деревья из крыш и
                   асфальта. Без зелени разрушенный город читается как
                   стройка или зона боевых действий, а не как «после».
  3. ВЫЖИВШИЕ    — мешки, баррикады из досок и профлиста, вышка, костёр.
                   Это то, что продаёт пак под игру: в пустых руинах
                   нечего делать, в руинах с лагерем — есть сюжет.

Свет дневной, пыльный и тёплый. Палитра приглушённая: серый бетон,
ржавчина, выцветшая краска — и зелень как единственный живой цвет.
"""

import bpy, sys, os, random
from math import radians, degrees, sin, cos, tan, pi, hypot, atan2, atan, sqrt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly_core as lc
from lowpoly_core import (M, box, xbox, cyl, ico, mesh_obj, bake_origin,
                          prism3, solid, strut, cone_z, cyl_at, tube_z, spin,
                          _move, _orient, cable_sag, aim_light, haze_cube)

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(flag, default=None):
    return ARGS[ARGS.index(flag) + 1] if flag in ARGS else default
OUT_DIR = os.path.abspath(arg("--out", "./pack_ruins"))


# ================================================================ материалы

def build_materials():
    """Палитра руин.

    Альбедо выставлено так, чтобы модель читалась в ЛЮБОМ движке при
    стандартном свете, а не только в моей пыльной сцене. На киберпанке
    первая версия бетона была подобрана по ночному кадру и в Unity
    открывалась чёрной коробкой. Настроение делает свет, а не краска.
    """
    M.clear()
    mm = lc.make_mat

    # --- бетон и штукатурка. Несколько оттенков обязательны: город из
    #     одного серого читается макетом из картона.
    M["cc"]      = mm("Concrete",      (0.430, 0.418, 0.395), rough=0.94)
    M["cc_d"]    = mm("ConcreteDark",  (0.300, 0.292, 0.280), rough=0.95)
    M["cc_l"]    = mm("ConcreteLight", (0.560, 0.548, 0.520), rough=0.92)
    M["cc_in"]   = mm("ConcreteInner", (0.235, 0.228, 0.218), rough=0.96)
    M["cc_raw"]  = mm("ConcreteRaw",   (0.505, 0.480, 0.440), rough=0.97)
    M["brick"]   = mm("Brick",         (0.430, 0.215, 0.150), rough=0.93)
    M["brick_d"] = mm("BrickDark",     (0.310, 0.160, 0.118), rough=0.94)
    M["pl_y"]    = mm("PlasterOchre",  (0.600, 0.520, 0.360), rough=0.93)
    M["pl_b"]    = mm("PlasterBlue",   (0.380, 0.450, 0.480), rough=0.93)
    M["pl_r"]    = mm("PlasterRose",   (0.560, 0.400, 0.360), rough=0.93)
    M["pl_g"]    = mm("PlasterSage",   (0.440, 0.480, 0.400), rough=0.93)
    M["pl_w"]    = mm("PlasterWhite",  (0.640, 0.620, 0.580), rough=0.92)
    # Копоть и провалы окон. Не чистый чёрный: в движке без GI чёрный
    # проём читается дыркой в текстуре, а не тенью внутри.
    M["char"]    = mm("Soot",          (0.070, 0.064, 0.058), rough=0.98)
    # Потёки под отливами — тёмные, но не копоть: вода, а не огонь.
    M["stain"]   = mm("Stain",         (0.300, 0.282, 0.245), rough=0.97)
    M["void"]    = mm("Void",          (0.050, 0.048, 0.046), rough=0.98)

    # --- металл. Чистый металл здесь запрещён: всё ржавое или крашеное
    #     и облупленное.
    M["rust"]    = mm("Rust",          (0.420, 0.205, 0.110), rough=0.93)
    M["rust_d"]  = mm("RustDark",      (0.270, 0.145, 0.090), rough=0.94)
    M["rust_l"]  = mm("RustLight",     (0.560, 0.330, 0.170), rough=0.92)
    M["rebar"]   = mm("Rebar",         (0.300, 0.175, 0.110), metallic=0.4,
                      rough=0.85)
    M["steel"]   = mm("SteelOld",      (0.380, 0.380, 0.385), metallic=0.55,
                      rough=0.62)
    M["steel_d"] = mm("SteelOldDark",  (0.230, 0.230, 0.235), metallic=0.5,
                      rough=0.70)
    M["tin"]     = mm("Corrugated",    (0.470, 0.480, 0.480), metallic=0.45,
                      rough=0.60)
    M["tin_g"]   = mm("CorrugatedGreen", (0.300, 0.380, 0.330), metallic=0.3,
                      rough=0.70)
    M["tin_b"]   = mm("CorrugatedBlue",  (0.260, 0.330, 0.420), metallic=0.3,
                      rough=0.70)
    M["cable"]   = mm("Cable",         (0.080, 0.080, 0.085), rough=0.88)

    # --- краска машин: только выцветшая. Сочный красный на ржавом кузове
    #     выглядит свежей покраской и ломает весь сюжет.
    M["car_r"]   = mm("PaintRed",      (0.430, 0.180, 0.140), rough=0.80)
    M["car_b"]   = mm("PaintBlue",     (0.230, 0.300, 0.360), rough=0.80)
    M["car_y"]   = mm("PaintBeige",    (0.560, 0.500, 0.370), rough=0.82)
    M["car_g"]   = mm("PaintOlive",    (0.300, 0.340, 0.250), rough=0.82)
    M["car_w"]   = mm("PaintWhite",    (0.600, 0.590, 0.560), rough=0.80)
    M["bus_y"]   = mm("PaintBusYellow", (0.640, 0.480, 0.160), rough=0.82)

    # --- стекло. Альфа обязательна: тёмный Principled без прозрачности —
    #     это не стекло, а глухая панель (проверено на витрине киберпанка).
    def glass(key, name, col, alpha, rough=0.12):
        m = mm(name, col, rough=rough)
        b = lc.principled(m)
        if "Alpha" in b.inputs:
            b.inputs["Alpha"].default_value = alpha
        for attr, val in (("surface_render_method", "BLENDED"),
                          ("blend_method", "BLEND"),
                          ("shadow_method", "NONE"),
                          ("use_transparent_shadow", True)):
            try: setattr(m, attr, val)
            except Exception: pass
        M[key] = m
    glass("glass", "GlassDirty", (0.420, 0.480, 0.440), 0.38)
    # Стекло башни плотнее и темнее: навесной фасад обязан читаться
    # СТЕКЛОМ. С полупрозрачным первая версия башни выглядела лесами.
    glass("glass_t", "GlassTower", (0.250, 0.330, 0.350), 0.82, rough=0.06)
    glass("mesh", "ChainMesh", (0.300, 0.300, 0.300), 0.42, rough=0.6)

    # --- дерево, ткань, мешки
    M["wood"]    = mm("WoodOld",       (0.400, 0.310, 0.210), rough=0.92)
    M["wood_d"]  = mm("WoodDark",      (0.270, 0.205, 0.140), rough=0.93)
    M["wood_g"]  = mm("WoodGrey",      (0.430, 0.400, 0.360), rough=0.94)
    M["tarp_b"]  = mm("TarpBlue",      (0.200, 0.300, 0.420), rough=0.90)
    M["tarp_g"]  = mm("TarpOlive",     (0.320, 0.350, 0.220), rough=0.92)
    M["tarp_o"]  = mm("TarpOrange",    (0.580, 0.340, 0.140), rough=0.90)
    M["cloth"]   = mm("ClothFaded",    (0.460, 0.420, 0.360), rough=0.95)
    # Мешки темнее грунта: при 0.52 они сливались с пыльной землёй и
    # бруствер читался россыпью гальки.
    M["sand"]    = mm("Sandbag",       (0.430, 0.370, 0.240), rough=0.97)
    M["rubber"]  = mm("Rubber",        (0.075, 0.075, 0.080), rough=0.86)
    M["bag"]     = mm("TrashBag",      (0.065, 0.075, 0.072), rough=0.45)
    M["bag_g"]   = mm("TrashBagGreen", (0.120, 0.200, 0.140), rough=0.45)

    # --- природа. Единственный насыщенный цвет пака — и именно поэтому
    #     его держим в оттенках, а не одним «зелёным».
    M["leaf"]    = mm("Leaf",          (0.205, 0.330, 0.105), rough=0.90)
    M["leaf_d"]  = mm("LeafDark",      (0.120, 0.215, 0.080), rough=0.90)
    M["leaf_y"]  = mm("LeafYellow",    (0.420, 0.420, 0.140), rough=0.90)
    M["moss"]    = mm("Moss",          (0.230, 0.300, 0.120), rough=0.97)
    M["grass"]   = mm("Grass",         (0.330, 0.410, 0.150), rough=0.92)
    M["grass_y"] = mm("GrassDry",      (0.540, 0.500, 0.270), rough=0.94)
    M["bark"]    = mm("Bark",          (0.260, 0.205, 0.155), rough=0.95)
    M["deadwood"] = mm("DeadWood",     (0.400, 0.360, 0.310), rough=0.95)
    M["dirt"]    = mm("Dirt",          (0.360, 0.300, 0.220), rough=0.98)
    M["stone"]   = mm("Stone",         (0.420, 0.410, 0.390), rough=0.95)

    # --- дорога
    M["asph"]    = mm("Asphalt",       (0.205, 0.205, 0.212), rough=0.90)
    M["asph_d"]  = mm("AsphaltPatch",  (0.140, 0.140, 0.148), rough=0.92)
    M["walk"]    = mm("Pavement",      (0.470, 0.455, 0.430), rough=0.93)
    # Мощение кварталов. Без него между домами лежал голый песок, и
    # разрушенный город читался посёлком в пустыне.
    M["lot"]     = mm("LotConcrete",   (0.395, 0.380, 0.350), rough=0.95)
    M["mark"]    = mm("MarkFaded",     (0.640, 0.620, 0.540), rough=0.85)
    M["mark_y"]  = mm("MarkYellowFaded", (0.640, 0.540, 0.260), rough=0.85)
    M["sign_r"]  = mm("SignRedFaded",  (0.520, 0.180, 0.150), rough=0.75)
    M["sign_w"]  = mm("SignWhiteFaded", (0.650, 0.640, 0.600), rough=0.75)
    M["sign_b"]  = mm("SignBlueFaded", (0.200, 0.320, 0.450), rough=0.75)

    # --- огонь. Сила эмиссии разная, как у неона в киберпанке: язык
    #     пламени узкий и должен давать ореол, угли — широкие и при той
    #     же силе ушли бы в белое пятно.
    M["fire"]    = mm("Fire",  (1.00, 0.46, 0.10), rough=0.5,
                      emission=(1.00, 0.46, 0.10), emit_strength=9.0)
    M["fire_y"]  = mm("FireCore", (1.00, 0.78, 0.30), rough=0.5,
                      emission=(1.00, 0.78, 0.30), emit_strength=7.0)
    M["ember"]   = mm("Ember", (0.90, 0.22, 0.05), rough=0.6,
                      emission=(0.90, 0.22, 0.05), emit_strength=2.4)
    M["lamp"]    = mm("LampWarm", (1.00, 0.84, 0.55), rough=0.4,
                      emission=(1.00, 0.84, 0.55), emit_strength=3.0)


# ======================================================= примитивы разрушения

# Икосаэдр: 12 вершин, 20 граней. Основа всего «рваного» в паке — камней,
# обломков, крон, кустов, мешков с мусором. Сфера ico() из ядра даёт 80
# треугольников и идеальную форму; здесь нужно наоборот — дёшево и криво.
_T = (1.0 + 5 ** 0.5) / 2.0
_ICO_V = [(-1, _T, 0), (1, _T, 0), (-1, -_T, 0), (1, -_T, 0),
          (0, -1, _T), (0, 1, _T), (0, -1, -_T), (0, 1, -_T),
          (_T, 0, -1), (_T, 0, 1), (-_T, 0, -1), (-_T, 0, 1)]
_ICO_F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11),
          (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
          (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9),
          (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]


def blob(name, x, y, z, rx, ry, rz, mat, p, seed=0, jit=0.28, flat=0.0):
    """Кривой икосаэдр: камень, ком листвы, мешок.

    flat > 0 срезает низ: обломок лежит на земле гранью, а не стоит на
    вершине, как воздушный шар.
    """
    rnd = random.Random(seed)
    n = (1 + _T * _T) ** 0.5
    v = []
    for a, b, c in _ICO_V:
        k = 1.0 + rnd.uniform(-jit, jit)
        zz = c / n * rz * k
        if flat > 0 and zz < -rz * (1 - flat):
            zz = -rz * (1 - flat)
        v.append((x + a / n * rx * k, y + b / n * ry * k, z + zz))
    ob = mesh_obj(name, v, list(_ICO_F), mat)
    p.append(ob)
    return ob


def chunk(name, x, y, z, sx, sy, sz, mat, p, seed=0, jit=0.22, rot=None):
    """Кусок бетона: коробка со сбитыми углами и случайным поворотом.

    Обломок плиты угловатый — в отличие от камня. Если строить обломки
    из того же икосаэдра, завал читается кучей гальки.
    """
    rnd = random.Random(seed)
    v = []
    for dx in (-1, 1):
        for dy in (-1, 1):
            for dz in (-1, 1):
                v.append((dx * sx / 2 * (1 + rnd.uniform(-jit, jit)),
                          dy * sy / 2 * (1 + rnd.uniform(-jit, jit)),
                          dz * sz / 2 * (1 + rnd.uniform(-jit, jit))))
    rx, ry, rz = rot if rot else (rnd.uniform(-25, 25), rnd.uniform(-25, 25),
                                  rnd.uniform(0, 360))
    import mathutils
    R = mathutils.Euler((radians(rx), radians(ry), radians(rz)), 'XYZ')
    v = [tuple(mathutils.Vector(q) @ R.to_matrix().transposed() +
               mathutils.Vector((x, y, z))) for q in v]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6),
         (0, 2, 6, 4), (1, 5, 7, 3)]
    ob = mesh_obj(name, v, f, mat)
    p.append(ob)
    return ob


def obb(name, c, ax, ay, az, mat, p):
    """Коробка по центру и трём полуосям — для всего наклонного.

    Висящая плита перекрытия, доска баррикады, рухнувший столб: у всех
    оси повёрнуты, и xbox() с границами по мировым осям их не строит.
    """
    v = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                v.append(tuple(c[k] + sx * ax[k] + sy * ay[k] + sz * az[k]
                               for k in range(3)))
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6),
         (0, 2, 6, 4), (1, 5, 7, 3)]
    ob = mesh_obj(name, v, f, mat)
    p.append(ob)
    return ob


def plank(name, a, b, w, t, mat, p, up=(0.0, 0.0, 1.0)):
    """Доска между двумя точками: ширина w поперёк, толщина t.

    up задаёт, куда смотрит ширина. Для доски на стене это нормаль
    стены, для ступени — вертикаль.
    """
    import mathutils
    A, B = mathutils.Vector(a), mathutils.Vector(b)
    d = B - A
    L = d.length
    if L < 1e-4:
        return None
    ex = d / L
    U = mathutils.Vector(up)
    ey = U.cross(ex)
    if ey.length < 1e-4:
        ey = mathutils.Vector((0, 1, 0)).cross(ex)
    ey.normalize()
    ez = ex.cross(ey)
    c = (A + B) / 2
    return obb(name, tuple(c), tuple(ex * L / 2), tuple(ey * w / 2),
               tuple(ez * t / 2), mat, p)


def spike(name, base, tip, r, mat, p, seg=3, rot0=0.0):
    """Пирамидка от основания к вершине: травинка, язык пламени, кол."""
    import mathutils
    B, T = mathutils.Vector(base), mathutils.Vector(tip)
    d = T - B
    if d.length < 1e-5:
        return None
    ax = d.normalized()
    a = ax.orthogonal().normalized()
    b = ax.cross(a)
    v = [tuple(B + (a * cos(2 * pi * k / seg + rot0) +
                    b * sin(2 * pi * k / seg + rot0)) * r) for k in range(seg)]
    v.append(tuple(T))
    f = [tuple(range(seg))[::-1]] + [(k, (k + 1) % seg, seg) for k in range(seg)]
    ob = mesh_obj(name, v, f, mat)
    p.append(ob)
    return ob


def ngon_flat(name, x, y, z, r, mat, p, seed=0, n=7, jit=0.35, th=0.0):
    """Плоское рваное пятно: заплатка, яма, копоть, мох на плите."""
    rnd = random.Random(seed)
    top = [(x + cos(2 * pi * i / n) * r * rnd.uniform(1 - jit, 1),
            y + sin(2 * pi * i / n) * r * rnd.uniform(1 - jit, 1), z)
           for i in range(n)]
    if th <= 0:
        ob = mesh_obj(name, top, [tuple(range(n))], mat)
    else:
        bot = [(a, b, z - th) for a, b, _ in top]
        f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
        f += [(i, n + i, n + (i + 1) % n, (i + 1) % n)[::-1] for i in range(n)]
        ob = mesh_obj(name, top + bot, f, mat)
    p.append(ob)
    return ob


def bite(cx, cy, top, r, depth, seed=0, lean=(0.0, 0.0)):
    """Воронка обрушения: три эллипсоида, сужающиеся книзу.

    Один эллипсоид вырезает из дома ровный столб — так выглядит снос, а
    не обрушение. Настоящий провал шире наверху (там рухнуло всё) и
    уже внизу (там устояли несущие стены), а ещё он кривой.
    """
    rnd = random.Random(seed)
    out = []
    for k, (zk, rk) in enumerate(((0.0, 1.0), (0.42, 0.72), (0.78, 0.46))):
        out.append((cx + lean[0] * zk * depth + rnd.uniform(-0.6, 0.6) * r * 0.25,
                    cy + lean[1] * zk * depth + rnd.uniform(-0.6, 0.6) * r * 0.25,
                    top - zk * depth, r * rk * rnd.uniform(0.9, 1.15),
                    r * rk * rnd.uniform(0.9, 1.15), depth * 0.42))
    return out


def patch_wall(name, xc, zc, rw, rh, mat, p, seed=0, n=6, y=-0.006, th=0.006):
    """Рваное пятно НА стене (в плоскости XZ): обвал штукатурки, копоть.

    Строится тонкой пластиной, а не одной гранью: одиночную грань
    recalc_normals может развернуть внутрь, и в движке с отсечением
    задних граней пятно пропадает с фасада.
    """
    rnd = random.Random(seed)
    pts = [(xc + cos(2 * pi * i / n) * rw * rnd.uniform(0.6, 1.0),
            zc + sin(2 * pi * i / n) * rh * rnd.uniform(0.6, 1.0))
           for i in range(n)]
    v = [(a, y, b) for a, b in pts] + [(a, y + th, b) for a, b in pts]
    f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    f += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    ob = mesh_obj(name, v, f, mat)
    p.append(ob)
    return ob


def ground_parts(p, i0=0):
    """Опустить собранные детали так, чтобы низ лёг ровно на z = 0.

    Нужен перевёрнутой машине и всему, что после поворота уходит в пол
    или зависает: считать сдвиг руками на каждой модели — гарантированно
    ошибиться на одной из них.
    """
    lo = min((ob.matrix_world @ v.co).z for ob in p[i0:]
             for v in ob.data.vertices)
    _move(p, i0, dz=-lo)
    return lo


# ============================================================ поверх руин

def grass_tuft(p, x, y, z, s=1.0, seed=0, mat=None, n=None):
    """Пучок травы: несколько наклонных травинок из одной точки."""
    rnd = random.Random(seed)
    mat = mat or rnd.choice(("grass", "grass", "grass_y", "leaf"))
    for k in range(n or rnd.randint(3, 5)):
        a = rnd.uniform(0, 2 * pi)
        lean = rnd.uniform(0.05, 0.22) * s
        h = rnd.uniform(0.22, 0.48) * s
        spike("Grass", (x + cos(a) * 0.03 * s, y + sin(a) * 0.03 * s, z),
              (x + cos(a) * lean, y + sin(a) * lean, z + h),
              0.035 * s, mat, p, seg=3, rot0=a)
    return p


def grass_line(p, x0, y0, x1, y1, z, seed=0, step=0.5, s=0.8):
    """Трава вдоль трещины или стыка плит — так растёт настоящий бурьян."""
    rnd = random.Random(seed)
    L = hypot(x1 - x0, y1 - y0)
    for i in range(max(1, int(L / step))):
        if rnd.random() < 0.35:
            continue
        t = (i + rnd.uniform(0.2, 0.8)) / max(1, int(L / step))
        grass_tuft(p, x0 + (x1 - x0) * t + rnd.uniform(-0.08, 0.08),
                   y0 + (y1 - y0) * t + rnd.uniform(-0.08, 0.08), z,
                   s=s * rnd.uniform(0.7, 1.2), seed=seed * 31 + i)
    return p


def ivy_curtain(p, x, z0, z1, w=1.2, seed=0):
    """Плющ на стене: вертикальная занавесь, построенная лицом на -Y.

    Собирается из ступенек разной ширины со смещением, а сверху
    расползается шире — так плющ и растёт, от корня к свету. Ставится
    в «стеновых» координатах и разворачивается через _orient вместе со
    стеной.
    """
    rnd = random.Random(seed)
    z = z0
    cx = x
    while z < z1:
        hh = rnd.uniform(0.35, 0.62)
        t = (z - z0) / max(0.1, z1 - z0)
        ww = w * rnd.uniform(0.45, 0.9) * (0.65 + 0.7 * t)
        cx += rnd.uniform(-0.18, 0.18)
        xbox("Ivy", cx - ww / 2, cx + ww / 2, -0.10 - rnd.uniform(0, 0.06),
             -0.01, z, min(z1, z + hh),
             "leaf" if rnd.random() < 0.6 else "leaf_d", p)
        z += hh * 0.85
    # клочья по краям и на верхушке — без них занавесь читается доской
    for k in range(rnd.randint(2, 4)):
        zz = rnd.uniform(z0 + (z1 - z0) * 0.3, z1)
        blob("IvyClump", x + rnd.uniform(-w * 0.7, w * 0.7), -0.12, zz,
             rnd.uniform(0.28, 0.48), 0.14, rnd.uniform(0.22, 0.4),
             "leaf" if k % 2 else "leaf_d", p, seed=seed * 7 + k)
    return p


def rebar_fan(p, a, out, n=3, L=0.9, seed=0, droop=0.25):
    """Пучок арматуры из торца плиты: прутья наружу с провисом.

    Торчащая арматура — главный маркер «рухнуло, а не снесли». Прямые
    прутья читаются антенной; поэтому каждый чуть загнут вниз.
    """
    rnd = random.Random(seed)
    for k in range(n):
        sx = a[0] + rnd.uniform(-0.25, 0.25) * (1 - abs(out[0]))
        sy = a[1] + rnd.uniform(-0.25, 0.25) * (1 - abs(out[1]))
        sz = a[2] + rnd.uniform(-0.06, 0.06)
        ll = L * rnd.uniform(0.6, 1.2)
        mid = (sx + out[0] * ll * 0.55, sy + out[1] * ll * 0.55,
               sz - droop * ll * 0.3)
        # прут не уходит в землю: в завале он ложится на неё
        end = (sx + out[0] * ll, sy + out[1] * ll,
               max(0.02, sz - droop * ll * rnd.uniform(0.6, 1.2)))
        mid = (mid[0], mid[1], max(0.03, mid[2]))
        # 0.016 на рендере дома целиком не видно вовсе — арматура
        # должна читаться с улицы, это главный признак обрушения
        strut("Rebar", 0.024, (sx, sy, sz), mid, "rebar", p, verts=4)
        strut("Rebar", 0.024, mid, end, "rebar", p, verts=4)
    return p


def rubble_mound(p, cx, cy, rx, ry, h, seed=0, mats=("cc", "cc_d", "cc_l"),
                 bits=14, slabs=2):
    """Завал: низкий холм обломков, а не одна куча-конус.

    Конус в одиночку читается песочной горкой. Холм собирается из
    сплюснутого основания, угловатых кусков плит и пары крупных
    обломков с арматурой — тогда понятно, что это было зданием.
    """
    rnd = random.Random(seed)
    # основание бетонное, а не земляное: грунт под цвет земли сливался
    # с ней, и от завала оставались три кубика на ровном месте
    blob("RubbleBase", cx, cy, h * 0.30, rx, ry, h * 0.55, "cc_d", p,
         seed=seed, jit=0.18, flat=0.45)
    for k in range(bits):
        a = rnd.uniform(0, 2 * pi)
        rr = rnd.uniform(0.0, 0.85)
        x = cx + cos(a) * rx * rr
        y = cy + sin(a) * ry * rr
        top = h * (1.0 - rr * rr) * 0.75
        s = rnd.uniform(0.25, 0.75) * min(1.6, max(rx, ry) * 0.45)
        chunk("Rubble", x, y, max(0.08, top), s, s * rnd.uniform(0.5, 1.0),
              s * rnd.uniform(0.25, 0.5), rnd.choice(mats), p, seed=seed * 3 + k)
    for k in range(slabs):
        a = rnd.uniform(0, 2 * pi)
        x = cx + cos(a) * rx * 0.35
        y = cy + sin(a) * ry * 0.35
        L = min(2.6, max(rx, ry) * 0.9)
        tilt = rnd.uniform(18, 42)
        yaw = rnd.uniform(0, 360)
        i0 = len(p)
        xbox("RubSlab", -L / 2, L / 2, -L * 0.3, L * 0.3, -0.11, 0.11, "cc",
             p)
        rebar_fan(p, (L / 2, 0.0, 0.0), (1.0, 0.0, 0.0), n=3, L=0.55,
                  seed=seed + k * 5, droop=0.1)
        spin(p, i0, 0, tilt, yaw)
        _move(p, i0, dx=x, dy=y, dz=h * 0.55)
    return p


def debris_scatter(p, x0, x1, y0, y1, n, z=0.0, seed=0, big=1.0,
                   mats=("cc", "cc_d", "cc_l", "brick")):
    """Мелочь по земле: куски бетона и кирпича, без которых улица чистая."""
    rnd = random.Random(seed)
    for k in range(n):
        s = rnd.uniform(0.10, 0.34) * big
        chunk("Debris", rnd.uniform(x0, x1), rnd.uniform(y0, y1), z + s * 0.2,
              s, s * rnd.uniform(0.6, 1.0), s * rnd.uniform(0.3, 0.6),
              rnd.choice(mats), p, seed=seed * 11 + k)
    return p


# ================================================================ здания

def _face_world(face, a, a0, a1, plane):
    """Точка стены в мировых XY.

    _orient разворачивает «стеновые» координаты, и у задней и левой
    стены ось a идёт НАОБОРОТ. Если брать номер пролёта как номер
    ячейки, обрушение на фасаде оказывается в зеркальном углу дома —
    провал на задней стене не совпадает с провалом перекрытий.
    """
    if face == "front":
        return a, plane
    if face == "back":
        return a0 + a1 - a, plane
    if face == "right":
        return plane, a
    return plane, a0 + a1 - a


def _win_fill(p, xc, zb, ww, wh, T, kind, seed, soot=False):
    """Что осталось в проёме окна. Строится в стеновых координатах.

    Разнообразие тут важнее детальности: фасад, где все окна одинаково
    пустые, читается сеткой дырок, а не домом, в котором жили.
    """
    rnd = random.Random(seed)
    x0, x1 = xc - ww / 2, xc + ww / 2
    z0, z1 = zb, zb + wh
    if kind == "shards":
        # осколки торчат из рамы клиньями
        for k in range(rnd.randint(2, 3)):
            side = rnd.choice(("b", "t", "l", "r"))
            yy = T * 0.45
            if side == "b":
                a = rnd.uniform(x0, x1 - 0.2)
                tri = [(a, yy, z0), (a + rnd.uniform(0.18, 0.45), yy, z0),
                       (a + rnd.uniform(0.0, 0.3), yy, z0 + rnd.uniform(0.25, 0.6))]
            elif side == "t":
                a = rnd.uniform(x0, x1 - 0.2)
                tri = [(a, yy, z1), (a + rnd.uniform(0.18, 0.45), yy, z1),
                       (a + rnd.uniform(0.0, 0.3), yy, z1 - rnd.uniform(0.2, 0.5))]
            elif side == "l":
                c = rnd.uniform(z0, z1 - 0.3)
                tri = [(x0, yy, c), (x0, yy, c + rnd.uniform(0.25, 0.5)),
                       (x0 + rnd.uniform(0.15, 0.4), yy, c + rnd.uniform(0.0, 0.3))]
            else:
                c = rnd.uniform(z0, z1 - 0.3)
                tri = [(x1, yy, c), (x1, yy, c + rnd.uniform(0.25, 0.5)),
                       (x1 - rnd.uniform(0.15, 0.4), yy, c + rnd.uniform(0.0, 0.3))]
            prism3("Shard", tri, (0.0, 0.012, 0.0), "glass", p)
    elif kind == "boards":
        n = rnd.randint(2, 4)
        for k in range(n):
            zz = z0 + wh * (k + 0.5) / n + rnd.uniform(-0.08, 0.08)
            tilt = rnd.uniform(-0.14, 0.14)
            plank("Board", (x0 - 0.12, -0.05, zz - tilt), (x1 + 0.12, -0.05, zz + tilt),
                  rnd.uniform(0.16, 0.24), 0.03,
                  rnd.choice(("wood", "wood_g", "wood_d")), p, up=(0, -1, 0))
    elif kind == "frame":
        mat = "steel_d" if rnd.random() < 0.5 else "wood_d"
        xbox("WFrm", xc - 0.03, xc + 0.03, T * 0.4, T * 0.55, z0, z1, mat, p)
        zm = z0 + wh * 0.6
        xbox("WFrm", x0, x1, T * 0.4, T * 0.55, zm - 0.03, zm + 0.03, mat, p)
    elif kind == "glass":
        xbox("WGlass", x0, x1, T * 0.45, T * 0.5, z0, z1, "glass", p)
        xbox("WFrm", xc - 0.03, xc + 0.03, T * 0.4, T * 0.55, z0, z1, "steel_d", p)
    elif kind == "sheet":
        # заколочено листом железа — следы выживших
        xbox("WSheet", x0 - 0.08, x1 + 0.08, -0.04, -0.01, z0 - 0.05,
             z1 + 0.05, rnd.choice(("tin", "rust", "tin_g")), p)
    if soot:
        # Копоть над окном: след пожара, который выходил через проём.
        # Сужается кверху — так огонь и лизал фасад.
        h = rnd.uniform(0.6, 1.3)
        xbox("Soot", x0 + 0.04, x1 - 0.04, -0.012, -0.004, z1, z1 + h * 0.5,
             "char", p)
        xbox("Soot", xc - ww * 0.30, xc + ww * 0.30, -0.012, -0.004,
             z1 + h * 0.5, z1 + h, "char", p)
    return p


# Доли вариантов заполнения окна по «состоянию» дома.
WIN_MIX = {
    "abandoned": [("open", 0.42), ("shards", 0.30), ("frame", 0.12),
                  ("glass", 0.06), ("boards", 0.07), ("sheet", 0.03)],
    "burned":    [("open", 0.70), ("shards", 0.12), ("frame", 0.18)],
    "held":      [("boards", 0.38), ("sheet", 0.22), ("open", 0.18),
                  ("shards", 0.12), ("glass", 0.10)],
    # у башни уцелела большая часть стекла: иначе от неё остаётся каркас
    "glass":     [("open", 0.22), ("shards", 0.18), ("glass", 0.60)],
}


def _pick(rnd, mix):
    r = rnd.random()
    acc = 0.0
    for k, w in mix:
        acc += w
        if r < acc:
            return k
    return mix[-1][0]


def bld_ruin_block(p, W=16.0, D=10.0, floors=6, fh=3.0, bay=2.8, seed=0,
                   wall="pl_y", band="cc_l", base="cc", holes=(),
                   state="abandoned", skin="wall", shops=False,
                   balconies=False, slabs=True, roof=True, core=True,
                   soot=0.15, ivy=2, roof_kit=True, rubble=True,
                   ww_k=0.48, wh=1.45, sill=0.9, doors=None):
    """Модульный разрушенный дом.

    Дом — это сетка ячеек (пролёт × пролёт × этаж). holes — эллипсоиды
    обрушения в метрах: (cx, cy, cz, rx, ry, rz). Ячейка, центр которой
    попал внутрь, не строится вовсе, и вместе с ней пропадают её куски
    фасада и перекрытий. Всё остальное — торцы плит, висящие куски,
    арматура, обломки, огрызки простенков — достраивается на ГРАНИЦЕ
    живого и мёртвого, а не рисуется отдельно.
    """
    rnd = random.Random(seed)
    T = 0.28
    H = floors * fh
    nx = max(2, int(round(W / bay)))
    ny = max(2, int(round(D / bay)))
    bx, by = W / nx, D / ny
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2

    def dead_pt(x, y, z):
        for hx, hy, hz, rx, ry, rz in holes:
            if ((x - hx) / rx) ** 2 + ((y - hy) / ry) ** 2 + ((z - hz) / rz) ** 2 < 1.0:
                return True
        return False

    alive = {}
    for f in range(floors):
        for i in range(nx):
            for j in range(ny):
                cx = x0 + (i + 0.5) * bx
                cy = y0 + (j + 0.5) * by
                alive[(i, j, f)] = not dead_pt(cx, cy, (f + 0.5) * fh)

    def A(i, j, f):
        return alive.get((i, j, f), False)

    def cell_of(x, y):
        return (min(nx - 1, max(0, int((x - x0) / bx))),
                min(ny - 1, max(0, int((y - y0) / by))))

    # ------------------------------------------------------------ фасады
    faces = (("front", x0, x1, y0, nx, bx), ("back", x0, x1, y1, nx, bx),
             ("left", y0, y1, x0, ny, by), ("right", y0, y1, x1, ny, by))
    mix = WIN_MIX[state] if skin != "glass" else WIN_MIX["glass"]
    for face, a0, a1, plane, nb, bw in faces:
        i0 = len(p)
        fseed = seed * 101 + {"front": 1, "back": 2, "left": 3, "right": 4}[face]
        shop_face = shops and face in ("front", "right")
        for f in range(floors):
            z0 = f * fh
            bays_alive = []
            for k in range(nb):
                ac = a0 + (k + 0.5) * bw
                wx, wy = _face_world(face, ac, a0, a1, plane)
                ci, cj = cell_of(wx, wy)
                bays_alive.append(A(ci, cj, f))
            # Нижний этаж с витринами выше и шире: магазины первого
            # этажа — то, что отличает улицу от двора.
            g_shop = shop_face and f == 0
            s_ = 0.35 if g_shop else (sill if f > 0 else max(sill, 1.0))
            h_ = min(fh - 0.5, 2.55) if g_shop else min(wh, fh - s_ - 0.35)
            w_ = bw * (0.80 if g_shop else ww_k)
            k = 0
            while k < nb:
                if not bays_alive[k]:
                    # огрызок простенка над рухнувшим пролётом: стоит,
                    # только если под ним этаж уцелел
                    ac = a0 + (k + 0.5) * bw
                    wx, wy = _face_world(face, ac, a0, a1, plane)
                    ci, cj = cell_of(wx, wy)
                    if f > 0 and A(ci, cj, f - 1) and rnd.random() < 0.55:
                        sx = a0 + k * bw + rnd.choice((0.0, bw - 0.5))
                        sh = rnd.uniform(0.35, fh * 0.6)
                        xbox("Stub", sx, sx + 0.5, 0.0, T, z0, z0 + sh, wall, p)
                        rebar_fan(p, (sx + 0.25, T / 2, z0 + sh), (0, 0, 1),
                                  n=2, L=0.5, seed=fseed + f * 13 + k,
                                  droop=-0.2)
                    k += 1
                    continue
                k0 = k
                while k < nb and bays_alive[k]:
                    k += 1
                k1 = k - 1
                xa, xb = a0 + k0 * bw, a0 + (k1 + 1) * bw
                # рваные края: ленты уходят в провал на разную длину —
                # получается ступенчатый слом, а не ровный срез ножом
                ext_l = ext_r = (0.0, 0.0)
                if k0 > 0 and not bays_alive[k0 - 1]:
                    ext_l = (rnd.uniform(0.0, 0.45) * bw, rnd.uniform(0.1, 0.8) * bw)
                if k1 < nb - 1 and not bays_alive[k1 + 1]:
                    ext_r = (rnd.uniform(0.0, 0.45) * bw, rnd.uniform(0.1, 0.8) * bw)
                if skin == "glass":
                    # навесной фасад: тёмный парапет-спандрел + стекло
                    xbox("Spandrel", xa - ext_l[0], xb + ext_r[0], 0.0, T * 0.6,
                         z0, z0 + 0.95, band, p)
                    for kk in range(k0, k1 + 2):
                        mx = a0 + kk * bw
                        xbox("Mullion", mx - 0.06, mx + 0.06, -0.08, T * 0.5,
                             z0 + 0.95, z0 + fh, "steel_d", p)
                    for kk in range(k0, k1 + 1):
                        xc = a0 + (kk + 0.5) * bw
                        kind = _pick(rnd, mix)
                        if kind == "glass":
                            xbox("Pane", xc - bw / 2 + 0.06, xc + bw / 2 - 0.06,
                                 -0.02, 0.02, z0 + 0.95, z0 + fh, "glass_t", p)
                        elif kind == "shards":
                            _win_fill(p, xc, z0 + 0.95, bw - 0.12, fh - 0.95,
                                      0.0, "shards", fseed + f * 31 + kk)
                    continue
                # подоконная лента и перемычка
                xbox("Sill", xa - ext_l[0], xb + ext_r[0], 0.0, T, z0, z0 + s_,
                     wall if f > 0 or not g_shop else base, p)
                xbox("Lintel", xa - ext_l[1], xb + ext_r[1], 0.0, T,
                     z0 + s_ + h_, z0 + fh, wall, p)
                # межэтажный пояс — горизонтальный ритм фасада
                if band and f > 0:
                    xbox("Band", xa - ext_l[0], xb + ext_r[0], -0.06, 0.0,
                         z0 - 0.06, z0 + 0.14, band, p)
                # простенки между окнами
                cs = [a0 + (kk + 0.5) * bw for kk in range(k0, k1 + 1)]
                edges = [xa] + [c for c in cs for _ in (0, 1)] + [xb]
                for m in range(len(cs) + 1):
                    pa = xa if m == 0 else cs[m - 1] + w_ / 2
                    pb = xb if m == len(cs) else cs[m] - w_ / 2
                    if pb - pa > 0.02:
                        xbox("Pier", pa, pb, 0.0, T, z0 + s_, z0 + s_ + h_,
                             wall if f > 0 or not g_shop else base, p)
                for kk, xc in zip(range(k0, k1 + 1), cs):
                    ks = fseed + f * 37 + kk * 5
                    r2 = random.Random(ks)
                    if f == 0 and doors and kk in doors.get(face, ()):
                        # Дверной проём: пробивается в подоконной ленте и
                        # закрывается досками или остаётся чёрной дырой.
                        dw = min(1.15, bw * 0.55)
                        xbox("DoorVoid", xc - dw / 2, xc + dw / 2, T * 0.6, T,
                             0.0, 2.25, "void", p)
                        if r2.random() < 0.6:
                            _win_fill(p, xc, 0.1, dw, 2.1, T, "boards", ks)
                        xbox("Step", xc - dw / 2 - 0.2, xc + dw / 2 + 0.2, -0.5,
                             0.0, 0.0, 0.16, base, p)
                        continue
                    if g_shop:
                        kind = r2.choice(("shards", "open", "open", "sheet"))
                        _win_fill(p, xc, z0 + s_, w_, h_, T, kind, ks)
                        # ржавая рольставня, застрявшая на полпути
                        if r2.random() < 0.45:
                            drop = r2.uniform(0.25, 0.75) * h_
                            xbox("Shutter", xc - w_ / 2, xc + w_ / 2, -0.06, -0.02,
                                 z0 + s_ + h_ - drop, z0 + s_ + h_,
                                 r2.choice(("rust", "steel", "rust_d")), p)
                            for q in range(int(drop / 0.35)):
                                zz = z0 + s_ + h_ - 0.18 - q * 0.35
                                xbox("ShutRib", xc - w_ / 2, xc + w_ / 2, -0.08, -0.06,
                                     zz, zz + 0.04, "rust_d", p)
                        continue
                    kind = _pick(r2, mix)
                    sooty = r2.random() < soot * (1.0 + f / max(1, floors))
                    _win_fill(p, xc, z0 + s_, w_, h_, T, kind, ks, soot=sooty)
                    # отлив под окном — рельеф, без него фасад плоский
                    xbox("Ledge", xc - w_ / 2 - 0.08, xc + w_ / 2 + 0.08, -0.12,
                         0.0, z0 + s_ - 0.07, z0 + s_, band or wall, p)
                    # потёк из-под отлива: десятилетия дождя без ремонта
                    if r2.random() < 0.45:
                        sw = r2.uniform(0.10, 0.28)
                        sxp = xc + r2.uniform(-w_ * 0.35, w_ * 0.35)
                        sl = r2.uniform(0.5, min(1.9, s_ + fh * 0.5))
                        # Низ потёка не ниже пола этажа. Длина считалась от
                        # отлива вниз без учёта земли, и на первом этаже
                        # потёк уходил на 0.9 м под асфальт — экспорт это
                        # поймал: габарит здания ехал вниз.
                        zb_ = max(z0 + 0.02, z0 + s_ - 0.07 - sl)
                        xbox("Streak", sxp - sw / 2, sxp + sw / 2, -0.008, -0.002,
                             zb_, z0 + s_ - 0.07, "stain", p)
                    # балконы через пролёт, часть сорвана и висит
                    if balconies and face == "front" and f > 0 and kk % 2 == 1:
                        if r2.random() < 0.18:
                            continue
                        bw2 = w_ + 0.9
                        if r2.random() < 0.25:
                            i1 = len(p)
                            xbox("BalcSlab", -bw2 / 2, bw2 / 2, -1.1, 0.0,
                                 -0.14, 0.0, "cc", p)
                            spin(p, i1, r2.uniform(28, 55), 0, 0, (0, 0, 0))
                            _move(p, i1, dx=xc, dz=z0)
                            continue
                        xbox("BalcSlab", xc - bw2 / 2, xc + bw2 / 2, -1.1, 0.0,
                             z0 - 0.14, z0, "cc", p)
                        if r2.random() < 0.7:
                            xbox("BalcWall", xc - bw2 / 2, xc + bw2 / 2, -1.1, -0.98,
                                 z0, z0 + 0.95, r2.choice((band or "cc", wall)), p)
                            for sx in (-1, 1):
                                xbox("BalcSide", xc + sx * bw2 / 2 - 0.06,
                                     xc + sx * bw2 / 2 + 0.06, -1.1, 0.0,
                                     z0, z0 + 0.95, band or "cc", p)
                        else:
                            for q in range(4):
                                px = xc - bw2 / 2 + 0.05 + q * (bw2 - 0.1) / 3
                                xbox("BalcPost", px - 0.02, px + 0.02, -1.06, -1.02,
                                     z0, z0 + 0.95, "rust", p)
                            xbox("BalcRail", xc - bw2 / 2, xc + bw2 / 2, -1.08,
                                 -1.0, z0 + 0.92, z0 + 0.98, "rust", p)
                # обломанный край: куски бетона на изломе и арматура
                for side, ex, sgn in (("l", ext_l, -1), ("r", ext_r, 1)):
                    if ex == (0.0, 0.0):
                        continue
                    ex_x = (xa - ex[1]) if side == "l" else (xb + ex[1])
                    # Обломки строго НА концах уцелевших лент — подоконной
                    # и перемычки. Первая версия ставила их на случайной
                    # высоте, и вдоль излома висели кубики в воздухе.
                    sill_x = (xa - ex[0]) if side == "l" else (xb + ex[0])
                    for q, (bx_, bz0, bz1) in enumerate(
                            ((sill_x, z0, z0 + s_), (ex_x, z0 + s_ + h_, z0 + fh))):
                        if bz1 - bz0 < 0.15:
                            continue
                        chunk("Edge", bx_, T / 2, (bz0 + bz1) / 2,
                              rnd.uniform(0.30, 0.48), T * 1.15,
                              (bz1 - bz0) * rnd.uniform(0.7, 1.0), wall, p,
                              seed=fseed + f * 7 + q + (50 if side == "r" else 0),
                              rot=(0, rnd.uniform(-12, 12), rnd.uniform(-8, 8)))
                    rebar_fan(p, (ex_x, T / 2, z0 + fh - 0.12), (sgn, 0, 0), n=2,
                              L=0.7, seed=fseed + f * 3 + (1 if side == "r" else 0))
        # Обвалившаяся штукатурка: под ней кирпич. Только на живых
        # участках — на провал пятно не клеится.
        if wall.startswith("pl_"):
            r4 = random.Random(fseed + 400)
            for q in range(int((a1 - a0) * H * 0.022) + 2):
                pa = a0 + r4.uniform(0.6, (a1 - a0) - 0.6)
                pz = r4.uniform(0.8, H - 1.0)
                wx, wy = _face_world(face, pa, a0, a1, plane)
                ci, cj = cell_of(wx, wy)
                if A(ci, cj, min(floors - 1, int(pz / fh))):
                    patch_wall("PlasterLoss", pa, pz, r4.uniform(0.6, 1.4),
                               r4.uniform(0.4, 0.9), "brick", p, seed=fseed + q)
        # грязный цоколь: брызги с улицы и сырость снизу
        for k in range(nb):
            ac = a0 + (k + 0.5) * bw
            wx, wy = _face_world(face, ac, a0, a1, plane)
            ci, cj = cell_of(wx, wy)
            if A(ci, cj, 0):
                xbox("Grime", a0 + k * bw, a0 + (k + 1) * bw, -0.008, -0.002,
                     0.0, 0.55, "stain", p)
        _orient(p, i0, face, a0, a1, plane, 0.0)
    # плющ отдельно, после фасадов: он стоит ПОВЕРХ стены
    # Сначала главные фасады: на них смотрит улица и камера. Первая
    # версия вешала плющ на заднюю и левую стены, и в кадре его не было.
    ivy_faces = ["front", "right", "left", "back"][:ivy]
    for face in ivy_faces:
        a0, a1, plane = {"front": (x0, x1, y0), "back": (x0, x1, y1),
                         "left": (y0, y1, x0), "right": (y0, y1, x1)}[face]
        i0 = len(p)
        L = a1 - a0
        nbays = max(2, int(round(L / bay)))
        for k in range(rnd.randint(1, 3)):
            # плющ цепляется за простенок, а не висит посреди окна
            ax = a0 + L * rnd.randint(1, nbays - 1) / nbays
            wx, wy = _face_world(face, ax, a0, a1, plane)
            ci, cj = cell_of(wx, wy)
            top = 0
            while top < floors and A(ci, cj, top):
                top += 1
            if top == 0:
                continue
            ivy_curtain(p, ax, 0.0, min(top * fh, rnd.uniform(0.35, 0.9) * H),
                        w=rnd.uniform(0.9, 1.8), seed=seed * 17 + k + len(face))
        _orient(p, i0, face, a0, a1, plane, 0.0)

    # ------------------------------------------------------- перекрытия
    if slabs:
        top_f = floors if roof else floors - 1
        for f in range(1, top_f + 1):
            zt = f * fh
            def has(i, j):
                return A(i, j, f) or A(i, j, f - 1)
            for j in range(ny):
                i = 0
                while i < nx:
                    if not has(i, j):
                        i += 1
                        continue
                    i_a = i
                    while i < nx and has(i, j):
                        i += 1
                    xbox("Slab", x0 + i_a * bx, x0 + i * bx, y0 + j * by,
                         y0 + (j + 1) * by, zt - 0.24, zt, "cc_in", p)
            # языки плит в провал: торец плиты, висящий кусок, арматура
            for i in range(nx):
                for j in range(ny):
                    if not has(i, j):
                        continue
                    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        ni, nj = i + di, j + dj
                        if not (0 <= ni < nx and 0 <= nj < ny) or has(ni, nj):
                            continue
                        r3 = random.Random(seed * 997 + f * 131 + i * 17 + j * 7
                                           + di * 3 + dj)
                        ex = x0 + (i + 0.5 + di * 0.5) * bx
                        ey = y0 + (j + 0.5 + dj * 0.5) * by
                        L = r3.uniform(0.3, 1.3)
                        if r3.random() < 0.3:
                            # кусок плиты повис на арматуре
                            i1 = len(p)
                            span = (by if di else bx) * r3.uniform(0.5, 0.9)
                            xbox("Hang", 0.0, L * 1.6, -span / 2, span / 2,
                                 -0.24, 0.0, "cc_in", p)
                            spin(p, i1, 0, r3.uniform(25, 55), 0, (0, 0, 0))
                            ang = degrees(atan2(dj, di))
                            spin(p, i1, 0, 0, ang, (0, 0, 0))
                            _move(p, i1, dx=ex, dy=ey, dz=zt)
                        else:
                            span = (by if di else bx) * r3.uniform(0.4, 0.95)
                            if di:
                                xa_, xb_ = sorted((ex, ex + di * L))
                                xbox("Tongue", xa_, xb_, ey - span / 2, ey + span / 2,
                                     zt - 0.24, zt, "cc_in", p)
                            else:
                                ya_, yb_ = sorted((ey, ey + dj * L))
                                xbox("Tongue", ex - span / 2, ex + span / 2, ya_, yb_,
                                     zt - 0.24, zt, "cc_in", p)
                            rebar_fan(p, (ex + di * L, ey + dj * L, zt - 0.12),
                                      (di, dj, 0), n=r3.randint(2, 4), L=0.8,
                                      seed=r3.randint(0, 9999))
        # пол первого этажа
        xbox("Floor0", x0 + T, x1 - T, y0 + T, y1 - T, 0.0, 0.10, "cc_in", p)

    # ------------------------------------------------- внутренние стены
    if core and ny >= 2:
        jl, jh = ny // 2 - 1, ny // 2
        ys = y0 + jh * by
        for f in range(floors):
            for i in range(nx):
                if i % 3 == 1:
                    continue        # дверной проём — без него коридор глухой
                if A(i, jl, f) and A(i, jh, f):
                    xbox("Spine", x0 + i * bx, x0 + (i + 1) * bx, ys - 0.1,
                         ys + 0.1, f * fh, (f + 1) * fh - 0.24, "cc_in", p)
        ci, cj = nx // 2, jh
        f = 0
        while f < floors and A(ci, cj, f) and A(ci - 1, cj, f):
            f += 1
        if f:
            xbox("Core", x0 + ci * bx - 1.2, x0 + ci * bx + 1.2, ys, ys + 2.3,
                 0.0, f * fh, "cc_d", p)

    # ------------------------------------------------------------ крыша
    if roof and roof_kit:
        top = floors - 1
        for face, a0, a1, plane, nb, bw in faces:
            i0 = len(p)
            k = 0
            bays = []
            for kk in range(nb):
                ac = a0 + (kk + 0.5) * bw
                wx, wy = _face_world(face, ac, a0, a1, plane)
                ci, cj = cell_of(wx, wy)
                bays.append(A(ci, cj, top))
            while k < nb:
                if not bays[k]:
                    k += 1
                    continue
                k0 = k
                while k < nb and bays[k]:
                    k += 1
                xbox("Parapet", a0 + k0 * bw, a0 + k * bw, 0.0, T, H, H + 0.75,
                     wall, p)
                xbox("Coping", a0 + k0 * bw, a0 + k * bw, -0.05, T + 0.05,
                     H + 0.75, H + 0.85, band or "cc_l", p)
            _orient(p, i0, face, a0, a1, plane, 0.0)
        live = [(i, j) for i in range(nx) for j in range(ny) if A(i, j, top)]
        if live:
            # бак, вентшахты, мох и трава; иногда дерево прямо из крыши
            # Бак не на каждой крыше и разного цвета: одинаковый
            # оранжевый бак на всех домах подряд бил в глаза повтором.
            i, j = live[rnd.randrange(len(live))]
            tx, ty = x0 + (i + 0.5) * bx, y0 + (j + 0.5) * by
            if rnd.random() < 0.5:
                tm = rnd.choice(("rust", "rust_d", "tin", "wood_d"))
                for sx in (-1, 1):
                    for sy in (-1, 1):
                        cyl("TankLeg", 0.06, 1.3, tx + sx * 0.7, ty + sy * 0.7, H,
                            "rust_d", p, verts=5)
                cyl("Tank", 1.05, 1.7, tx, ty, H + 1.3, tm, p, verts=10)
                cone_z("TankTop", 1.1, 0.0, H + 3.0, H + 3.55, tx, ty, "rust_d", p,
                       seg=10)
            else:
                xbox("Stairhouse", tx - 1.3, tx + 1.3, ty - 1.1, ty + 1.1, H,
                     H + 2.4, "cc_d", p)
                xbox("StairDoor", tx - 0.45, tx + 0.45, ty - 1.13, ty - 1.1, H,
                     H + 2.0, "void", p)
            for k in range(min(len(live), 3)):
                i, j = live[rnd.randrange(len(live))]
                vx, vy = x0 + (i + 0.5) * bx, y0 + (j + 0.5) * by
                xbox("Vent", vx - 0.45, vx + 0.45, vy - 0.35, vy + 0.35, H,
                     H + rnd.uniform(0.5, 1.1), "cc_d", p)
            for k in range(min(len(live) * 2, 9)):
                i, j = live[rnd.randrange(len(live))]
                mx = x0 + (i + rnd.uniform(0.2, 0.8)) * bx
                my = y0 + (j + rnd.uniform(0.2, 0.8)) * by
                ngon_flat("Moss", mx, my, H + 0.012, rnd.uniform(0.5, 1.2),
                          "moss", p, seed=seed + k)
                grass_tuft(p, mx, my, H, s=rnd.uniform(0.8, 1.3),
                           seed=seed * 5 + k)
            if rnd.random() < 0.55:
                i, j = live[rnd.randrange(len(live))]
                tree_small(p, x0 + (i + 0.5) * bx, y0 + (j + 0.5) * by, H,
                           h=rnd.uniform(2.2, 3.6), seed=seed + 77)

    # ------------------------------------------------------------- завал
    if rubble and holes:
        dead = [(i, j) for i in range(nx) for j in range(ny)
                if any(not A(i, j, f) for f in range(floors))]
        if dead:
            mx = sum(x0 + (i + 0.5) * bx for i, j in dead) / len(dead)
            my = sum(y0 + (j + 0.5) * by for i, j in dead) / len(dead)
            nd = sum(1 for k_, v in alive.items() if not v)
            size = min(5.2, 1.9 + 0.55 * nd ** 0.5)
            # Завал вываливается НАРУЖУ, на улицу под провалом. Первая
            # версия клала его в центр мёртвых ячеек — а это внутри
            # уцелевшего первого этажа, и в кадре завала не было вовсе.
            ox = (1 if mx > 0 else -1) * (abs(mx) > W * 0.2)
            oy = (1 if my > 0 else -1) * (abs(my) > D * 0.2)
            rx = ox * (W / 2 + size * 0.55) if ox else mx
            ry = oy * (D / 2 + size * 0.55) if oy else my
            rubble_mound(p, rx, ry, size, size * 0.8, size * 0.55,
                         seed=seed + 5, mats=(wall, "cc", "cc_d", band or "cc_l"),
                         bits=int(10 + size * 4), slabs=2)
            debris_scatter(p, rx - size * 1.6, rx + size * 1.6,
                           ry - size * 1.6, ry + size * 1.6, int(8 + size * 4),
                           seed=seed + 9, mats=(wall, "cc", "cc_d"))
        # куски на нижнем уцелевшем перекрытии под провалом
        if slabs:
            r5 = random.Random(seed + 33)
            for (i, j) in dead:
                for f in range(1, floors):
                    if not A(i, j, f) and A(i, j, f - 1):
                        cx_, cy_ = x0 + (i + 0.5) * bx, y0 + (j + 0.5) * by
                        for q in range(r5.randint(2, 4)):
                            s_ = r5.uniform(0.25, 0.6)
                            chunk("SlabDebris", cx_ + r5.uniform(-0.4, 0.4) * bx,
                                  cy_ + r5.uniform(-0.4, 0.4) * by, f * fh + s_ * 0.2,
                                  s_, s_ * 0.8, s_ * 0.4,
                                  r5.choice((wall, "cc", "cc_in")), p,
                                  seed=r5.randint(0, 99999))
                        break
    return p


def tree_small(p, x, y, z, h=3.0, seed=0, leaf=None):
    """Деревце из трещины: тонкий ствол с изгибом и пара комков листвы."""
    rnd = random.Random(seed)
    lean = rnd.uniform(-0.35, 0.35), rnd.uniform(-0.35, 0.35)
    mid = (x + lean[0] * 0.4, y + lean[1] * 0.4, z + h * 0.55)
    top = (x + lean[0], y + lean[1], z + h * 0.85)
    strut("Trunk", 0.07 * h / 3, (x, y, z), mid, "bark", p, verts=5)
    strut("Trunk", 0.05 * h / 3, mid, top, "bark", p, verts=5)
    for k in range(rnd.randint(2, 3)):
        blob("Crown", top[0] + rnd.uniform(-0.5, 0.5) * h / 3,
             top[1] + rnd.uniform(-0.5, 0.5) * h / 3,
             top[2] + rnd.uniform(-0.1, 0.4) * h / 3,
             rnd.uniform(0.6, 0.9) * h / 3, rnd.uniform(0.6, 0.9) * h / 3,
             rnd.uniform(0.45, 0.7) * h / 3,
             leaf or rnd.choice(("leaf", "leaf_d", "leaf_y")), p, seed=seed + k)
    return p


# =================================================================== свет

def dust_lights(sun=3.4, studio=False, elev=30.0, azim=-62.0, glare=True):
    """Пыльный день: низкое тёплое солнце и выгоревшее небо.

    Постапокалипсис почти всегда показывают днём, а не ночью: руины
    должны быть ВИДНЫ, иначе это просто тёмный город. Тёплое солнце
    плюс пыльная дымка дают ощущение «после», без единой текстуры.
    """
    scene = lc._set_engine()
    for attr, val in (("taa_render_samples", 160), ("use_shadows", True),
                      ("use_raytracing", True), ("shadow_ray_count", 2),
                      ("shadow_step_count", 8), ("use_volumetric_shadows", True),
                      ("volumetric_start", 0.5), ("volumetric_end", 600.0),
                      ("volumetric_samples", 64)):
        try: setattr(scene.eevee, attr, val)
        except Exception: pass
    try:
        scene.eevee.ray_tracing_options.use_denoise = True
    except Exception:
        pass
    for vt in ('AgX', 'Filmic', 'Standard'):
        try:
            scene.view_settings.view_transform = vt
            break
        except Exception:
            continue
    for lk in ('AgX - Medium High Contrast', 'Medium High Contrast', 'None'):
        try:
            scene.view_settings.look = lk
            break
        except Exception:
            continue
    scene.view_settings.exposure = 0.0

    w = bpy.data.worlds.new("DustSky"); scene.world = w; w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    mapr = nt.nodes.new("ShaderNodeMapRange")
    mapr.inputs[1].default_value = -0.02
    mapr.inputs[2].default_value = 0.35 if not studio else 0.55
    # Выход Generated, а не Normal. В шейдере мира Normal смотрит В
    # ОБРАТНУЮ сторону (замер: взгляд вверх даёт z = 0, вниз 0.54), и весь
    # видимый купол получал цвет горизонта — небо выходило ровным бурым
    # листом и тёплым светом со всех сторон съедало тени.
    nt.links.new(coord.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], mapr.inputs[0])
    nt.links.new(mapr.outputs[0], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bg.inputs[0])
    e = ramp.color_ramp.elements
    if studio:
        # карточка товара: нейтральное небо, чтобы цвет модели не врал
        e[0].position, e[0].color = 0.0, (0.60, 0.58, 0.55, 1)
        e[1].position, e[1].color = 1.0, (0.42, 0.45, 0.50, 1)
        bg.inputs[1].default_value = 0.9
    else:
        # Пыльный горизонт, выгоревший зенит. Первая версия (0.80, 0.68,
        # 0.50) после AgX вышла серой: AgX съедает насыщенность, и тёплый
        # цвет нужно задавать с запасом, иначе вечер выглядит пасмурным.
        # Тёплая только узкая полоса у горизонта, выше — пыльная синева.
        # Когда тёплый цвет занимал всё видимое небо, оно выходило
        # плоским бурым листом.
        e[0].position, e[0].color = 0.0, (0.92, 0.72, 0.52, 1)
        e[1].position, e[1].color = 1.0, (0.36, 0.48, 0.66, 1)
        # Небо заметно тусклее солнца: при равной силе тени высветляются
        # небом до нуля, и кадр теряет объём.
        bg.inputs[1].default_value = 0.62

    s = bpy.data.lights.new("Sun", 'SUN')
    s.energy, s.angle = sun, radians(1.6)
    s.color = (1.0, 0.80, 0.58) if not studio else (1.0, 0.88, 0.72)
    so = bpy.data.objects.new("Sun", s)
    so.rotation_euler = (radians(90 - elev), 0.0, radians(azim + 90))
    bpy.context.collection.objects.link(so)
    if glare and "--noglare" not in ARGS:
        # Порог высокий: светиться должен только огонь. Освещённая стена
        # днём даёт около 0.6, небо около 0.8 — при пороге 1.0 весь кадр
        # поплыл бы в молочный туман.
        lc.add_glare(strength=0.22, size=0.06, threshold=2.5)
    return so


# ============================================================ сборка, рендер

def build_one(name):
    p = []
    ASSETS[name](p)
    ob = lc.join(p, name.title().replace("_", ""))
    lc.recalc_normals(ob)
    bake_origin(ob)
    # Страховка для мелочи: углы повёрнутых обломков и концы арматуры в
    # завалах задевают грунт на сантиметры. Такие вершины прижимаются к
    # полу. Крупные провалы так не прячутся — всё, что ниже 10 см,
    # печатается, и это повод чинить геометрию, а не срезать.
    n, lo = 0, 0.0
    for v in ob.data.vertices:
        if v.co.z < 0.0:
            lo = min(lo, v.co.z)
            v.co.z = 0.0
            n += 1
    if lo < -0.10:
        print("CLAMP %-20s verts=%d deepest=%.2f" % (name, n, lo))
    lc.shade(ob, 22)
    return ob


def _bbox(ob):
    bb = [ob.matrix_world @ v.co for v in ob.data.vertices]
    return (min(v.x for v in bb), max(v.x for v in bb),
            min(v.y for v in bb), max(v.y for v in bb),
            min(v.z for v in bb), max(v.z for v in bb))


def closeup(name, res=(1200, 900)):
    """Карточка товара на пыльной земле, солнце с камерной стороны."""
    lc.clean_scene(); build_materials()
    g = []
    box("Ground", -300, 300, -300, 300, -0.40, -0.02, "dirt", g)
    ob = build_one(name)
    X0, X1, Y0, Y1, Z0, HTOP = _bbox(ob)
    W = max(X1 - X0, Y1 - Y0, 1.2)
    tris = sum(len(f.vertices) - 2 for f in ob.data.polygons)
    print("ASSET %-20s tris=%-6d H=%.2f W=%.2f" % (name, tris, HTOP, W))
    dust_lights(sun=3.0, studio=True, elev=38.0, azim=-118.0)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = res
    LENS = 55.0
    HALF_H = atan(18.0 / LENS)
    HALF_V = atan(18.0 * res[1] / res[0] / LENS)
    ZT = HTOP * 0.42
    R = max(W * 0.9, HTOP * 1.3, 2.0)
    while R < 900:
        ZC = HTOP * 0.42 + R * 0.16
        axis = atan((ZT - ZC) / R)
        top = atan((HTOP - ZC) / R)
        bot = atan((0.0 - ZC) / R)
        wide = atan((W * 0.62) / R)
        if (max(abs(top - axis), abs(bot - axis)) < HALF_V * 0.90
                and wide < HALF_H * 0.90):
            break
        R += max(0.25, R * 0.06)
    cam = lc.make_camera((0, 0, ZT), lens=LENS)
    cam.data.clip_start, cam.data.clip_end = 0.10, 1200.0
    az = radians(float(arg("--az", "-45")))
    cam.location = (R * cos(az), R * sin(az), ZC)
    sc.render.filepath = os.path.join(OUT_DIR, "closeup_" + name + ".png")
    bpy.ops.render.render(write_still=True)


def gable_roof(p, x0, x1, y0, y1, z, rise, over=0.45, seed=0, hole=None,
               tile="brick_d", wall="brick", rafter="wood_d"):
    """Двускатная крыша с проломом: стропила видны сквозь дыру.

    Покрытие собирается полосами вдоль ската, а не одной плоскостью.
    Пролом — это просто пропущенные полосы, и под ними сами собой
    открываются стропила: дешёвый и очень узнаваемый силуэт заброшки.
    hole = (cx, half_w, side): центр по X, полуширина, скат (-1 / +1).
    """
    rnd = random.Random(seed)
    ym = (y0 + y1) / 2
    zr = z + rise
    n_r = max(3, int((x1 - x0) / 0.62))
    for k in range(n_r + 1):
        x = x0 + (x1 - x0) * k / n_r
        for ye in (y0 - over, y1 + over):
            zz = z - over * rise / ((y1 - y0) / 2)
            strut("Rafter", 0.05, (x, ye, zz), (x, ym, zr), rafter, p, verts=4)
    strut("Ridge", 0.07, (x0 - 0.2, ym, zr), (x1 + 0.2, ym, zr), rafter, p, verts=4)
    n_s = max(4, int((x1 - x0) / 0.9))
    sw = (x1 - x0 + 0.4) / n_s
    for side in (-1, 1):
        ye = y0 - over if side < 0 else y1 + over
        ze = z - over * rise / ((y1 - y0) / 2)
        for k in range(n_s):
            xa = x0 - 0.2 + k * sw
            xc = xa + sw / 2
            # длина полосы: в зоне пролома полоса обломана у конька
            frac = 1.0
            if hole and side == hole[2] and abs(xc - hole[0]) < hole[1]:
                d = abs(xc - hole[0]) / hole[1]
                frac = rnd.uniform(0.0, 0.25) + 0.55 * d
                if frac < 0.12:
                    continue
            # полоса идёт от свеса к коньку
            a = (xc, ye, ze)
            b = (xc, ye + (ym - ye) * frac, ze + (zr - ze) * frac)
            plank("RoofStrip", a, b, sw * 1.02, 0.09, tile, p, up=(0, 0, 1))
            # ряды черепицы — рельеф поперёк ската
            for q in range(1, int(4 * frac) + 1):
                t = q / 4.6
                pa = (xc - sw / 2, ye + (ym - ye) * t, ze + (zr - ze) * t + 0.05)
                pb = (xc + sw / 2, ye + (ym - ye) * t, ze + (zr - ze) * t + 0.05)
                plank("TileRow", pa, pb, 0.10, 0.05, tile, p,
                      up=(0, -side * rise, (ym - ye) * side))
    # щипцы на торцах
    T = 0.28
    for xx in (x0, x1 - T):
        prism3("Gable", [(xx, y0, z), (xx, y1, z), (xx, ym, zr - 0.05)],
               (T, 0.0, 0.0), wall, p)
    # моховые пятна на скатах
    for k in range(rnd.randint(2, 4)):
        side = rnd.choice((-1, 1))
        t = rnd.uniform(0.15, 0.6)
        ye = y0 - over if side < 0 else y1 + over
        ze = z - over * rise / ((y1 - y0) / 2)
        blob("RoofMoss", rnd.uniform(x0 + 0.5, x1 - 0.5),
             ye + (ym - ye) * t, ze + (zr - ze) * t + 0.08,
             rnd.uniform(0.4, 0.8), rnd.uniform(0.3, 0.5), 0.10, "moss", p,
             seed=seed + k, jit=0.2)
    return p


def bld_ruin_house(p, W=9.0, D=7.6, seed=0, wall="brick", tile="brick_d"):
    """Двухэтажный дом: заколоченные окна, пробитая крыша, дымоход."""
    rnd = random.Random(seed)
    fh = 2.8
    bld_ruin_block(p, W, D, 2, fh, 2.0, seed=seed, wall=wall, band="cc_l",
                   base="cc_d", holes=[], state="held", roof=True,
                   roof_kit=False, core=False, ivy=2, soot=0.1, rubble=False,
                   ww_k=0.5, wh=1.35, sill=0.95, doors={"front": [2]})
    H = 2 * fh
    gable_roof(p, -W / 2, W / 2, -D / 2, D / 2, H, 2.6, seed=seed,
               hole=(W * 0.18, 1.9, -1), tile=tile, wall=wall)
    # дымоход с обломанным верхом
    cx, cy = -W / 2 + 1.4, D * 0.18
    xbox("Chimney", cx - 0.38, cx + 0.38, cy - 0.38, cy + 0.38, H, H + 3.4,
         "brick", p)
    xbox("ChimTop", cx - 0.38, cx + 0.05, cy - 0.38, cy + 0.38, H + 3.4,
         H + 3.75, "brick", p)
    # крыльцо: козырёк на столбах, одна стойка подломилась
    xbox("PorchFloor", -1.6, 1.6, -D / 2 - 1.6, -D / 2, 0.0, 0.22, "wood_g", p)
    for sx in (-1, 1):
        cyl("PorchPost", 0.07, 2.5 if sx < 0 else 1.9, sx * 1.45, -D / 2 - 1.45,
            0.22, "wood", p, verts=6)
    i0 = len(p)
    xbox("PorchRoof", -1.75, 1.75, -1.75, 0.0, 0.0, 0.1, "tin", p)
    spin(p, i0, -14, 9, 0, (0, 0, 0))
    _move(p, i0, dy=-D / 2, dz=2.72)
    # обломки черепицы и бурьян у стен
    for k in range(9):
        a = rnd.uniform(-W / 2 - 1.0, W / 2 + 1.0)
        chunk("TileBit", a, -D / 2 - rnd.uniform(0.3, 1.6), 0.04, 0.32, 0.22,
              0.05, tile, p, seed=seed + k)
    for k in range(12):
        side = rnd.choice((-1, 1))
        grass_tuft(p, rnd.uniform(-W / 2, W / 2), side * (D / 2 + rnd.uniform(0.1, 0.5)),
                   0.0, s=rnd.uniform(1.0, 1.6), seed=seed * 3 + k)
    return p


def hanging_sign(p, x0, x1, z, y, h=0.9, seed=0, mat="sign_r", drop=1.6):
    """Вывеска, сорванная с одного кронштейна: висит по диагонали.

    Строится в плоскости фасада (лицом на -Y), поворот вокруг оси Y на
    уцелевшем крае.
    """
    rnd = random.Random(seed)
    L = x1 - x0
    ang = degrees(atan2(drop, L))
    i0 = len(p)
    xbox("SignBoard", 0.0, L, -0.10, 0.0, -h, 0.0, mat, p)
    xbox("SignFrame", 0.0, L, -0.13, -0.10, -h, -h + 0.08, "rust", p)
    xbox("SignFrame", 0.0, L, -0.13, -0.10, -0.08, 0.0, "rust", p)
    # «буквы»: выцветшие плашки — без текста, чтобы пак был без языка
    nl = rnd.randint(4, 7)
    for k in range(nl):
        if rnd.random() < 0.2:
            continue
        lx = 0.3 + k * (L - 0.6) / nl
        xbox("Letter", lx, lx + (L - 0.6) / nl * 0.7, -0.14, -0.10,
             -h + 0.22, -0.22, "sign_w", p)
    spin(p, i0, 0, ang, 0, (0, 0, 0))
    _move(p, i0, dx=x0, dy=y, dz=z)
    strut("SignBracket", 0.03, (x0, y + 0.05, z + 0.3), (x0, y - 0.16, z), "rust",
          p, verts=4)
    return p


def bld_ruin_shop(p, W=10.0, D=8.0, seed=0, wall="pl_b"):
    """Одноэтажный магазин: выбитые витрины, сорванная вывеска, внутри
    поваленные стеллажи и провал крыши над задним углом."""
    rnd = random.Random(seed)
    fh = 4.2
    bld_ruin_block(p, W, D, 1, fh, 3.3, seed=seed, wall=wall, band="cc_l",
                   # Воронкой провал одноэтажного дома не задевал ни одной
                   # ячейки: центр ячейки на 2.1 м, а эллипсоиды выше.
                   # Нужен один, проходящий через центр угловой ячейки.
                   base="cc", holes=[(W * 0.30, D * 0.25, fh, 3.5, 3.0, 2.6)],
                   state="abandoned", shops=True, core=False, roof_kit=True,
                   ivy=1, soot=0.2, rubble=True)
    hanging_sign(p, -W * 0.38, W * 0.30, fh - 0.15, -D / 2 - 0.02,
                 seed=seed, mat="sign_r", drop=1.5)
    # поваленные стеллажи и прилавок
    for k in range(4):
        i0 = len(p)
        xbox("Shelf", -1.1, 1.1, -0.22, 0.22, 0.0, 1.9, "steel", p)
        for q in range(4):
            xbox("ShelfBoard", -1.1, 1.1, -0.3, 0.3, 0.2 + q * 0.5, 0.24 + q * 0.5,
                 "steel_d", p)
        tilt = rnd.choice((0, 0, rnd.uniform(55, 80)))
        spin(p, i0, tilt, 0, rnd.uniform(-20, 20), (0, 0, 0))
        _move(p, i0, dx=-W * 0.25 + k * 1.6, dy=rnd.uniform(-0.5, 1.8), dz=0.1)
    xbox("Counter", W * 0.18, W * 0.42, -D * 0.2, -D * 0.05, 0.1, 1.05, "wood_d", p)
    debris_scatter(p, -W / 2 + 0.5, W / 2 - 0.5, -D / 2 + 0.5, D / 2 - 0.5, 18,
                   z=0.1, seed=seed + 4, mats=("cc", wall, "glass", "cc_l"))
    return p


def bld_ruin_shell(p, W=12.0, D=9.0, seed=0, wall="brick"):
    """Выгоревшая коробка: только стены, ни перекрытий, ни крыши.

    Самый полезный модуль для уровней — внутри можно ходить, и через
    проёмы видно небо. Копоть над каждым вторым окном, обугленные балки
    на полу, внутри уже выросло дерево.
    """
    rnd = random.Random(seed)
    fh = 3.2
    bld_ruin_block(p, W, D, 3, fh, 2.4, seed=seed, wall=wall, band="cc_d",
                   base="cc_d",
                   holes=(bite(W / 2, -D / 2, 3 * fh + 1.5, 4.2, 5.0, seed=seed)
                          + bite(-W / 2, D / 2, 3 * fh + 1.0, 3.2, 3.6,
                                 seed=seed + 1)),
                   state="burned", slabs=False, roof=False, core=False,
                   roof_kit=False, soot=0.75, ivy=1, rubble=True)
    xbox("ShellFloor", -W / 2 + 0.28, W / 2 - 0.28, -D / 2 + 0.28, D / 2 - 0.28,
         0.0, 0.08, "dirt", p)
    # гнёзда балок по внутренней стене — следы сгоревших перекрытий
    for f in (1, 2):
        for k in range(int(W / 1.2)):
            x = -W / 2 + 0.8 + k * 1.2
            for sy in (-1, 1):
                xbox("BeamPocket", x - 0.11, x + 0.11, sy * (D / 2 - 0.29),
                     sy * (D / 2 - 0.27), f * fh - 0.32, f * fh - 0.08, "char", p)
    for k in range(6):
        a = (rnd.uniform(-W * 0.4, W * 0.4), rnd.uniform(-D * 0.4, D * 0.4), 0.0)
        L = rnd.uniform(2.5, 4.5)
        yaw = rnd.uniform(0, pi)
        lift = rnd.uniform(0.0, 1.6)
        plank("CharBeam", (a[0], a[1], 0.1),
              (a[0] + cos(yaw) * L, a[1] + sin(yaw) * L, 0.1 + lift),
              0.22, 0.22, rnd.choice(("char", "wood_d", "char")), p)
    rubble_mound(p, W * 0.12, D * 0.05, 2.6, 2.0, 1.1, seed=seed + 2,
                 mats=(wall, "cc_d", "char"), bits=14, slabs=1)
    tree_small(p, -W * 0.25, -D * 0.1, 0.0, h=5.0, seed=seed + 8)
    return p

def corrugated(p, x0, x1, z0, z1, mat, seed=0, step=0.34, y=0.0):
    """Лист профнастила в плоскости стены, лицом на -Y.

    Рёбра обязательны: гладкий лист читается крашеной стеной, а не
    железом. Шаг 0.34 — компромисс между узнаваемостью и треугольниками.
    """
    xbox("Sheet", x0, x1, y - 0.025, y, z0, z1, mat, p)
    n = max(1, int((x1 - x0) / step))
    for k in range(n):
        xc = x0 + (x1 - x0) * (k + 0.5) / n
        xbox("Rib", xc - 0.045, xc + 0.045, y - 0.07, y - 0.025, z0, z1, mat, p)
    return p


def bld_ruin_warehouse(p, W=20.0, D=13.0, H=7.0, seed=0):
    """Склад: стальные рамы, цоколь из блоков, профлист выше, крыша с
    дырой, через которую видно фермы. Ворота застряли на полпути."""
    rnd = random.Random(seed)
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    rise = 1.4
    nb = max(3, int(round(W / 4.0)))
    bwid = W / nb
    BASE = 1.6
    rust_mix = ("tin", "rust", "rust_l", "tin_g", "rust", "tin_b")
    # --- рамы
    for k in range(nb + 1):
        x = x0 + k * bwid
        for yy in (y0, y1):
            xbox("Column", x - 0.16, x + 0.16, yy - 0.16, yy + 0.16, 0.0, H,
                 "steel_d", p)
        for side in (-1, 1):
            yy = y0 if side < 0 else y1
            strut("RafterBeam", 0.12, (x, yy, H), (x, 0.0, H + rise), "steel_d",
                  p, verts=4)
            # подкос фермы
            strut("Truss", 0.05, (x, yy * 0.55, H + rise * 0.45), (x, yy * 0.55, H - 0.1),
                  "steel_d", p, verts=4)
        strut("TieBeam", 0.06, (x, y0, H), (x, y1, H), "steel_d", p, verts=4)
    # --- цоколь из блоков по периметру, с проёмом ворот на фасаде
    gate = (x0 + bwid * 1.0 + 0.4, x0 + bwid * 2.0 - 0.4)
    for face, a0, a1, plane in (("front", x0, x1, y0), ("back", x0, x1, y1),
                                ("left", y0, y1, x0), ("right", y0, y1, x1)):
        i0 = len(p)
        L = a1 - a0
        nbf = max(2, int(round(L / bwid)))
        bwf = L / nbf
        for k in range(nbf):
            xa, xb = a0 + k * bwf, a0 + (k + 1) * bwf
            if face == "front" and k == 1:
                # Ворота: проём на всю высоту цоколя и выше, рольставня
                # застряла в метре от земли и перекосилась.
                xbox("GateHead", xa, xb, 0.0, 0.28, 4.6, H, "cc_d", p)
                i1 = len(p)
                xbox("GateDoor", xa + 0.15, xb - 0.15, -0.10, -0.04, 1.1, 4.6,
                     "rust", p)
                for q in range(9):
                    zz = 1.25 + q * 0.38
                    xbox("GateRib", xa + 0.15, xb - 0.15, -0.13, -0.10, zz,
                         zz + 0.05, "rust_d", p)
                spin(p, i1, 0, 4.0, 0, ((xa + xb) / 2, 0, 1.1))
                continue
            xbox("BlockWall", xa, xb, 0.0, 0.28, 0.0, BASE, "cc_d", p)
            xbox("BlockCap", xa - 0.02, xb + 0.02, -0.04, 0.32, BASE, BASE + 0.1,
                 "cc", p)
            # Профлист выше цоколя. Часть листов сорвана, часть
            # отогнута ветром — именно дыры делают из ангара заброшку.
            r2 = random.Random(seed * 13 + k * 7 + len(face))
            top = H if face in ("front", "back") else H
            if r2.random() < 0.16:
                continue
            m = r2.choice(rust_mix)
            i1 = len(p)
            corrugated(p, xa + 0.05, xb - 0.05, BASE + 0.1, top, m, seed=k)
            if r2.random() < 0.2:
                spin(p, i1, r2.uniform(-14, -6), 0, 0, (0, 0, BASE + 0.1))
            elif r2.random() < 0.3:
                # нижний угол листа отогнут
                xbox("BentCorner", xa + 0.05, xa + 0.05 + bwf * 0.4, -0.40,
                     -0.05, BASE + 0.1, BASE + 1.1, m, p)
        # фронтон над стеной на торцах
        if face in ("left", "right"):
            prism3("GableTin", [(a0, -0.03, H), (a1, -0.03, H),
                                ((a0 + a1) / 2, -0.03, H + rise)],
                   (0.0, 0.03, 0.0), "tin", p)
        _orient(p, i0, face, a0, a1, plane, 0.0)
    # --- кровля: панели по скатам, пролом посередине
    hole_c = x0 + W * 0.6
    for side in (-1, 1):
        ye = y0 - 0.3 if side < 0 else y1 + 0.3
        ze = H - 0.3 * rise / (D / 2)
        for k in range(nb):
            xa = x0 + k * bwid
            xc = xa + bwid / 2
            r3 = random.Random(seed * 31 + k * 3 + side)
            frac = 1.0
            if side < 0 and abs(xc - hole_c) < bwid * 1.1:
                frac = r3.uniform(0.15, 0.45)
            elif r3.random() < 0.10:
                frac = r3.uniform(0.3, 0.7)
            a = (xc, ye, ze + 0.12)
            b = (xc, ye + (0.0 - ye) * frac, ze + (H + rise - ze) * frac + 0.12)
            plank("RoofPanel", a, b, bwid * 0.98, 0.04,
                  r3.choice(("tin", "rust", "tin", "rust_l")), p, up=(0, 0, 1))
            for q in range(5):
                xr = xa + bwid * (q + 0.5) / 5
                plank("RoofRib", (xr, a[1], a[2] + 0.04), (xr, b[1], b[2] + 0.04),
                      0.07, 0.05, "rust_d", p, up=(0, 0, 1))
    # --- внутри: поддоны, ящики, бурьян под дырой
    for k in range(5):
        px, py = rnd.uniform(x0 + 1.5, x1 - 1.5), rnd.uniform(y0 + 1.5, y1 - 1.5)
        for q in range(rnd.randint(1, 3)):
            xbox("Pallet", px - 0.6, px + 0.6, py - 0.5, py + 0.5,
                 q * 0.16, q * 0.16 + 0.14, "wood_g", p)
        if rnd.random() < 0.6:
            xbox("Crate", px - 0.5, px + 0.5, py - 0.45, py + 0.45, 0.48,
                 1.3, "wood", p)
    for k in range(14):
        grass_tuft(p, hole_c + rnd.uniform(-2.5, 2.5), rnd.uniform(y0 + 1, -0.5),
                   0.0, s=rnd.uniform(1.2, 1.9), seed=seed * 5 + k)
    bush(p, hole_c, -D * 0.22, 0.0, r=1.1, seed=seed + 3)
    xbox("Slab", x0, x1, y0, y1, -0.02, 0.06, "cc", p)
    return p


def bld_ruin_parking(p, W=24.0, D=16.0, levels=3, lh=3.0, seed=0):
    """Каркас многоуровневой парковки: плиты, колонны, парапеты.

    Угловой пролёт верхних уровней сложился «блином» на нижний — это
    читается сильнее любой дыры: видно, КАК рухнуло.
    """
    rnd = random.Random(seed)
    nx, ny = 3, 2
    cx_, cy_ = W / nx, D / ny
    x0, y0 = -W / 2, -D / 2
    dead = {(2, 0, 2), (2, 0, 3)}         # уровень = номер плиты сверху
    for lv in range(1, levels + 1):
        z = lv * lh
        for i in range(nx):
            for j in range(ny):
                if (i, j, lv) in dead:
                    continue
                xbox("Deck", x0 + i * cx_, x0 + (i + 1) * cx_, y0 + j * cy_,
                     y0 + (j + 1) * cy_, z - 0.3, z, "cc", p)
        # парапеты по краю, с пропуском в мёртвом пролёте
        for i in range(nx):
            for j, yy, sgn in ((0, y0, -1), (ny - 1, y0 + D, 1)):
                if (i, j, lv) in dead:
                    continue
                xbox("Parapet", x0 + i * cx_, x0 + (i + 1) * cx_,
                     yy if sgn < 0 else yy - 0.22, yy + 0.22 if sgn < 0 else yy,
                     z, z + 0.95, "cc_l", p)
        for j in range(ny):
            for i, xx, sgn in ((0, x0, -1), (nx - 1, x0 + W, 1)):
                if (i, j, lv) in dead:
                    continue
                xbox("Parapet", xx if sgn < 0 else xx - 0.22,
                     xx + 0.22 if sgn < 0 else xx, y0 + j * cy_, y0 + (j + 1) * cy_,
                     z, z + 0.95, "cc_l", p)
        # полосы разметки мест
        for i in range(nx):
            for j in range(ny):
                if (i, j, lv) in dead:
                    continue
                for q in range(3):
                    xx = x0 + i * cx_ + cx_ * (q + 0.5) / 3
                    xbox("Bay", xx - 0.05, xx + 0.05, y0 + j * cy_ + 0.6,
                         y0 + j * cy_ + 4.8, z, z + 0.01, "mark", p)
    # колонны
    for i in range(nx + 1):
        for j in range(ny + 1):
            x, y = x0 + i * cx_, y0 + j * cy_
            top = levels * lh
            if (i, j) in ((3, 0),):
                top = lh * 1.0 + rnd.uniform(0.6, 1.4)   # обломок
            xbox("Column", x - 0.3, x + 0.3, y - 0.3, y + 0.3, 0.0, top - 0.3,
                 "cc_d", p)
            if top < levels * lh:
                rebar_fan(p, (x, y, top - 0.3), (0, 0, 1), n=4, L=0.7,
                          seed=seed + i, droop=-0.3)
    # «блин»: плиты двух верхних уровней лежат наклонно на первом
    for k, lv in enumerate((3, 2)):
        i0 = len(p)
        xbox("Pancake", 0.0, cx_ * 0.96, -cy_ / 2 * 0.95, cy_ / 2 * 0.95, -0.3,
             0.0, "cc", p)
        rebar_fan(p, (0.0, 0.0, -0.15), (-1, 0, 0), n=5, L=1.0, seed=seed + k)
        spin(p, i0, 0, -(14 + k * 9), 0, (0, 0, 0))
        _move(p, i0, dx=x0 + 2 * cx_, dy=y0 + cy_ / 2, dz=lv * lh - 0.15 - k * 1.4)
    rubble_mound(p, x0 + W - 2.5, y0 - 1.5, 3.2, 2.4, 1.6, seed=seed + 4,
                 bits=16, slabs=2)
    # пандус между уровнями вдоль задней стены
    for lv in range(levels):
        strut_len = cx_ * 0.9
        i0 = len(p)
        xbox("Ramp", 0.0, strut_len, -1.6, 1.6, -0.25, 0.0, "cc", p)
        spin(p, i0, 0, -degrees(atan2(lh, strut_len)), 0, (0, 0, 0))
        _move(p, i0, dx=x0 + 0.3, dy=y0 + D - 2.0, dz=lv * lh + 0.05)
    # лестничная клетка в углу
    xbox("Stair", x0 - 3.2, x0, y0 + D - 3.6, y0 + D, 0.0, levels * lh + 2.6,
         "cc_d", p)
    for lv in range(levels + 1):
        xbox("StairSlit", x0 - 3.22, x0 - 3.18, y0 + D - 2.4, y0 + D - 1.2,
             lv * lh + 0.8, lv * lh + 2.2, "void", p)
    # трава и деревце на верхней палубе
    for k in range(16):
        grass_tuft(p, rnd.uniform(x0 + 1, x0 + W * 0.6), rnd.uniform(y0 + 1, y0 + D - 1),
                   levels * lh, s=rnd.uniform(1.0, 1.6), seed=seed * 7 + k)
    tree_small(p, x0 + W * 0.25, y0 + D * 0.6, levels * lh, h=4.2, seed=seed + 9)
    return p


def ruin_gas_station(p, seed=0):
    """Заправка: навес просел на сломанной колонне, колонки облезли,
    стела цен без половины табличек."""
    rnd = random.Random(seed)
    CW, CD, CH = 13.0, 8.0, 5.2
    # колонны навеса, передняя правая сломана
    for sx in (-1, 1):
        for sy in (-1, 1):
            # обломок колонны по высоте осевшего угла навеса (~2.0 м)
            h = CH if not (sx > 0 and sy < 0) else 1.95
            xbox("CanCol", sx * 4.4 - 0.25, sx * 4.4 + 0.25, sy * 2.2 - 0.25,
                 sy * 2.2 + 0.25, 0.0, h, "cc_l", p)
            if h < CH:
                rebar_fan(p, (sx * 4.4, sy * 2.2, h), (0, 0, 1), n=4, L=0.8,
                          seed=seed + 3, droop=-0.3)
    # Навес: плита с фризом, повёрнутая вокруг ЗАДНЕГО ЛЕВОГО угла, так
    # что передний правый угол лёг на обломок колонны.
    i0 = len(p)
    xbox("Canopy", -CW / 2, CW / 2, -CD / 2, CD / 2, -0.25, 0.0, "cc_l", p)
    for sy in (-1, 1):
        xbox("Fascia", -CW / 2, CW / 2, sy * CD / 2 - 0.06, sy * CD / 2 + 0.06,
             -0.9, 0.35, "sign_w", p)
        xbox("FasciaStripe", -CW / 2, CW / 2, sy * (CD / 2 + 0.07) - 0.01,
             sy * (CD / 2 + 0.07) + 0.01, -0.55, -0.25, "sign_r", p)
    for sx in (-1, 1):
        xbox("FasciaE", sx * CW / 2 - 0.06, sx * CW / 2 + 0.06, -CD / 2, CD / 2,
             -0.9, 0.35, "sign_w", p)
    # провалы потолочных панелей
    for k in range(5):
        hx, hy = rnd.uniform(-CW / 2 + 1, CW / 2 - 1), rnd.uniform(-CD / 2 + 1, CD / 2 - 1)
        xbox("SoffitHole", hx - 0.6, hx + 0.6, hy - 0.5, hy + 0.5, -0.27, -0.24,
             "void", p)
    # Знаки поворотов проверены замером: при -9 по Y правый край ПОДНИМАЛСЯ
    # на 2 м, и навес задирался вверх над сломанной колонной вместо того,
    # чтобы на неё лечь. +9 опускает правый край, +6.5 по X — передний.
    spin(p, i0, 6.5, 9.0, 0, (-CW / 2, CD / 2, 0.0))
    _move(p, i0, dz=CH)
    # островки с колонками
    for ix in (-2.6, 2.6):
        xbox("Island", ix - 0.6, ix + 0.6, -2.4, 2.4, 0.0, 0.18, "cc", p)
        for sy in (-1, 1):
            py = sy * 1.2
            r2 = random.Random(seed + int(ix * 10) + sy)
            body = r2.choice(("sign_r", "sign_w", "rust"))
            i1 = len(p)
            xbox("Pump", -0.35, 0.35, -0.28, 0.28, 0.18, 1.9, body, p)
            xbox("PumpHead", -0.38, 0.38, -0.30, 0.30, 1.9, 2.2, "cc_d", p)
            xbox("PumpDisp", -0.25, 0.25, -0.31, -0.29, 1.35, 1.75, "void", p)
            strut("Hose", 0.03, (0.36, 0.0, 1.5), (0.55, -0.4, 0.3), "rubber", p,
                  verts=4)
            if r2.random() < 0.35:
                spin(p, i1, 0, 0, 0)
                spin(p, i1, r2.uniform(60, 80), 0, r2.uniform(-30, 30),
                     (0, 0, 0.18))
            _move(p, i1, dx=ix, dy=py)
    # киоск
    i0 = len(p)
    bld_ruin_block(p, 7.0, 5.0, 1, 3.4, 2.4, seed=seed + 2, wall="pl_w",
                   band="sign_r", base="cc", holes=[], state="abandoned",
                   shops=True, core=False, roof_kit=False, ivy=1, rubble=False)
    _move(p, i0, dy=CD / 2 + 4.0)
    # стела с ценами
    xbox("PylonLeg", 7.6, 7.9, -3.8, -3.5, 0.0, 6.2, "steel_d", p)
    xbox("PylonLeg", 9.0, 9.3, -3.8, -3.5, 0.0, 6.2, "steel_d", p)
    xbox("PylonTop", 7.4, 9.5, -3.85, -3.45, 4.9, 6.6, "sign_w", p)
    xbox("PylonLogo", 7.6, 9.3, -3.88, -3.84, 5.6, 6.4, "sign_r", p)
    for q in range(3):
        if rnd.random() < 0.45:
            continue
        zz = 2.2 + q * 0.85
        xbox("PricePlate", 7.5, 9.4, -3.86, -3.5, zz, zz + 0.65, "sign_w", p)
        xbox("PriceNum", 8.2, 9.2, -3.88, -3.85, zz + 0.12, zz + 0.52, "void", p)
    rubble_mound(p, 4.4, -2.4, 1.6, 1.4, 0.9, seed=seed + 7, bits=10, slabs=1)
    xbox("Forecourt", -CW / 2 - 1.5, CW / 2 + 3.5, -CD / 2 - 1.5, CD / 2 + 7.0,
         -0.02, 0.04, "asph", p)
    for k in range(4):
        x = rnd.uniform(-CW / 2, CW / 2)
        crack(p, x, rnd.uniform(-CD / 2, CD / 2), rnd.uniform(1.5, 3.5),
              rnd.uniform(0, pi), z=0.04, seed=seed + k)
    return p


def water_tower(p, seed=0):
    """Водонапорная башня: доминанта на горизонте разрушенного города.

    Без высокой вертикали силуэт руин ровный, как забор. Бак на ногах
    виден за три квартала и сразу говорит «это бывший город».
    """
    rnd = random.Random(seed)
    LH = 12.0
    legs = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            a = (sx * 2.9, sy * 2.9, 0.0)
            b = (sx * 2.0, sy * 2.0, LH)
            strut("Leg", 0.16, a, b, "rust_d", p, verts=6)
            legs.append((a, b))
            xbox("Footing", a[0] - 0.45, a[0] + 0.45, a[1] - 0.45, a[1] + 0.45,
                 0.0, 0.5, "cc", p)
    order = [0, 1, 3, 2]
    for lvl in (0.25, 0.55, 0.82):
        for k in range(4):
            la, lb = legs[order[k]], legs[order[(k + 1) % 4]]
            pa = tuple(la[0][q] + (la[1][q] - la[0][q]) * lvl for q in range(3))
            pb = tuple(lb[0][q] + (lb[1][q] - lb[0][q]) * lvl for q in range(3))
            strut("Ring", 0.07, pa, pb, "rust", p, verts=4)
            if rnd.random() < 0.85:
                lvl2 = lvl + 0.27 if lvl < 0.8 else lvl - 0.27
                qa = tuple(lb[0][q] + (lb[1][q] - lb[0][q]) * lvl2 for q in range(3))
                strut("Brace", 0.04, pa, qa, "rust", p, verts=4)
    cyl("Catwalk", 3.2, 0.12, 0.0, 0.0, LH, "steel_d", p, verts=12)
    for k in range(12):
        a = 2 * pi * k / 12
        cyl("RailPost", 0.03, 1.0, 3.1 * cos(a), 3.1 * sin(a), LH + 0.12,
            "rust", p, verts=4)
    for k in range(12):
        a, b = 2 * pi * k / 12, 2 * pi * (k + 1) / 12
        strut("Rail", 0.025, (3.1 * cos(a), 3.1 * sin(a), LH + 1.1),
              (3.1 * cos(b), 3.1 * sin(b), LH + 1.1), "rust", p, verts=4)
    cyl("Tank", 2.6, 3.8, 0.0, 0.0, LH + 0.12, "rust_l", p, verts=14)
    cone_z("TankRoof", 2.75, 0.25, LH + 3.9, LH + 5.3, 0.0, 0.0, "rust", p, seg=14)
    # потёки ржавчины по баку
    for k in range(6):
        a = rnd.uniform(0, 2 * pi)
        zt = LH + 3.9
        L = rnd.uniform(1.0, 3.0)
        xbox("TankStreak", -0.14, 0.14, -0.02, 0.02, zt - L, zt, "rust_d", p)
        i0 = len(p) - 1
        spin(p, i0, 0, 0, degrees(a) + 90)
        _move(p, i0, dx=2.62 * cos(a), dy=2.62 * sin(a))
    # лестница по одной ноге
    for side in (-0.28, 0.28):
        strut("LadderRail", 0.03, (2.9 + 0.25, -2.9 + side, 0.6),
              (2.0 + 0.25, -2.0 + side, LH), "steel_d", p, verts=4)
    for k in range(22):
        t = (k + 1) / 23
        x = 2.9 + 0.25 + (2.0 - 2.9) * t
        y = -2.9 + (-2.0 + 2.9) * t
        strut("Rung", 0.02, (x, y - 0.28, 0.6 + (LH - 0.6) * t),
              (x, y + 0.28, 0.6 + (LH - 0.6) * t), "steel_d", p, verts=4)
    for k in range(10):
        grass_tuft(p, rnd.uniform(-3.5, 3.5), rnd.uniform(-3.5, 3.5), 0.0,
                   s=rnd.uniform(1.0, 1.7), seed=seed * 9 + k)
    return p


def crack(p, x, y, L, ang, z=0.0, seed=0, grass=True):
    """Трещина в асфальте ломаной линией, с травой по шву."""
    rnd = random.Random(seed)
    pts = [(x, y)]
    a = ang
    for k in range(4):
        a += rnd.uniform(-0.6, 0.6)
        seg = L / 4 * rnd.uniform(0.7, 1.3)
        pts.append((pts[-1][0] + cos(a) * seg, pts[-1][1] + sin(a) * seg))
    for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
        plank("Crack", (ax, ay, z + 0.004), (bx, by, z + 0.004),
              rnd.uniform(0.05, 0.11), 0.008, "char", p)
        if grass and rnd.random() < 0.7:
            grass_line(p, ax, ay, bx, by, z, seed=seed + int(ax * 7), step=0.45,
                       s=0.7)
    return p


def bush(p, x, y, z, r=1.0, seed=0, mats=("leaf", "leaf_d", "leaf_y")):
    """Куст: несколько сплюснутых комков листвы у земли."""
    rnd = random.Random(seed)
    for k in range(rnd.randint(3, 5)):
        a = rnd.uniform(0, 2 * pi)
        d = rnd.uniform(0.0, 0.55) * r
        rr = rnd.uniform(0.45, 0.75) * r
        blob("Bush", x + cos(a) * d, y + sin(a) * d, z + rr * 0.55, rr,
             rr * rnd.uniform(0.8, 1.0), rr * rnd.uniform(0.6, 0.85),
             mats[k % len(mats)], p, seed=seed * 7 + k, flat=0.35)
    return p


# ========================================================== лагерь выживших

def sandbag(p, x, y, z, seed=0, yaw=0.0):
    """Мешок с песком: сплюснутый кривой икосаэдр, лежит на грани."""
    ob = blob("Sandbag", 0.0, 0.0, 0.0, 0.34, 0.19, 0.125, "sand", p, seed=seed,
              jit=0.10, flat=0.25)
    i0 = len(p) - 1
    spin(p, i0, 0, 0, yaw)
    _move(p, i0, dx=x, dy=y, dz=z + 0.08)
    return ob


def barricade_sandbags(p, L=4.0, rows=3, seed=0, bow=0.45):
    """Бруствер из мешков дугой. Нижний ряд двойной: одинарная стенка
    сверху читается забором, а не укреплением."""
    rnd = random.Random(seed)
    n = int(L / 0.56)
    for r in range(rows):
        off = 0.28 if r % 2 else 0.0
        depth = (0.0, 0.30) if r == 0 else (0.15,)
        for dy in depth:
            for k in range(n - (1 if r % 2 else 0)):
                x = -L / 2 + 0.28 + off + k * (L - 0.56) / max(1, n - 1)
                t = x / (L / 2)
                y = bow * t * t + dy - 0.15
                yaw = degrees(atan2(2 * bow * t / (L / 2), 1.0))
                sandbag(p, x + rnd.uniform(-0.03, 0.03), y, r * 0.21,
                        seed=seed * 97 + r * 31 + k + int(dy * 10), yaw=yaw)
    for k in range(3):
        x = rnd.uniform(-L / 2, L / 2)
        t = x / (L / 2)
        sandbag(p, x, bow * t * t - 0.65 - rnd.uniform(0, 0.3), 0.0,
                seed=seed + 500 + k, yaw=rnd.uniform(-60, 60))
    return p


def barricade_planks(p, L=4.0, h=2.2, seed=0):
    """Стена из досок с кольями наружу и заплатой из железа."""
    rnd = random.Random(seed)
    posts = [-L / 2, 0.0, L / 2]
    for x in posts:
        cyl("Post", 0.09, h + rnd.uniform(0.0, 0.35), x, 0.0, 0.0,
            "wood_d", p, verts=6)
    z = 0.15
    while z < h - 0.15:
        w = rnd.uniform(0.18, 0.28)
        tilt = rnd.uniform(-0.12, 0.12)
        plank("WallPlank", (-L / 2 - rnd.uniform(0.0, 0.25), -0.12, z - tilt),
              (L / 2 + rnd.uniform(0.0, 0.25), -0.12, z + tilt), w, 0.04,
              rnd.choice(("wood", "wood_g", "wood_d", "wood")), p,
              up=(0, -1, 0))
        z += w + rnd.uniform(0.02, 0.12)
    # заплата из профлиста
    i0 = len(p)
    corrugated(p, -0.6, 0.6, 0.0, 1.1, rnd.choice(("rust", "tin_g", "tin")), seed=seed)
    spin(p, i0, 0, rnd.uniform(-8, 8), 0)
    _move(p, i0, dx=rnd.uniform(-L * 0.3, L * 0.3), dy=-0.16, dz=rnd.uniform(0.3, 0.8))
    # подкосы с тыльной стороны
    for x in (-L / 2, L / 2):
        strut("Brace", 0.06, (x, 0.0, h * 0.8), (x, 1.2, 0.0), "wood_d", p, verts=5)
    # колья наружу — главная деталь, отличающая баррикаду от забора
    for k in range(int(L / 0.5)):
        x = -L / 2 + 0.25 + k * 0.5 + rnd.uniform(-0.08, 0.08)
        spike("Stake", (x, -0.35, 0.0), (x + rnd.uniform(-0.1, 0.1), -1.15,
              rnd.uniform(0.75, 1.05)), 0.055, "wood", p, seg=4)
    return p


def scrap_wall(p, L=4.0, h=2.6, seed=0):
    """Стена из всего, что нашли: листы разного цвета внахлёст, покрышки
    у основания, колючка поверху."""
    rnd = random.Random(seed)
    for x in (-L / 2, -L / 6, L / 6, L / 2):
        cyl("Pipe", 0.055, h + 0.2, x, 0.04, 0.0, "steel_d", p, verts=6)
    x = -L / 2 - 0.1
    while x < L / 2:
        w = rnd.uniform(0.8, 1.3)
        top = h * rnd.uniform(0.82, 1.0)
        i0 = len(p)
        corrugated(p, 0.0, w, 0.0, top, rnd.choice(("rust", "tin", "tin_g", "tin_b",
                                                    "rust_l")), seed=int(x * 10))
        spin(p, i0, 0, rnd.uniform(-4, 4), rnd.uniform(-3, 3))
        _move(p, i0, dx=x, dy=rnd.uniform(-0.05, 0.03), dz=rnd.uniform(0.0, 0.12))
        x += w * rnd.uniform(0.78, 0.92)
    # колючая проволока: спираль приближена зигзагом по верху
    n = int(L / 0.25)
    for k in range(n):
        xa = -L / 2 + k * L / n
        xb = xa + L / n
        za = h + 0.25 + (0.12 if k % 2 else -0.12)
        zb = h + 0.25 + (-0.12 if k % 2 else 0.12)
        strut("Barb", 0.012, (xa, -0.05 + (0.1 if k % 2 else -0.1), za),
              (xb, -0.05 + (-0.1 if k % 2 else 0.1), zb), "steel_d", p, verts=3)
    for k in range(rnd.randint(2, 3)):
        tire(p, rnd.uniform(-L / 2 + 0.5, L / 2 - 0.5), -0.55, 0.0,
             seed=seed + k, lying=True)
    return p


def watchtower(p, seed=0, H=4.5):
    """Сторожевая вышка: ноги из бруса, площадка с бортами, навес."""
    rnd = random.Random(seed)
    B, T = 1.7, 1.35
    legs = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            a, b = (sx * B, sy * B, 0.0), (sx * T, sy * T, H)
            plank("Leg", a, b, 0.2, 0.2, "wood_d", p, up=(sx, sy, 0))
            legs.append((a, b))
    for lvl in (0.15, 0.55):
        for (la, lb), (ma, mb) in ((legs[0], legs[1]), (legs[2], legs[3]),
                                   (legs[0], legs[2]), (legs[1], legs[3])):
            pa = tuple(la[q] + (lb[q] - la[q]) * lvl for q in range(3))
            pb = tuple(ma[q] + (mb[q] - ma[q]) * (lvl + 0.38) for q in range(3))
            plank("XBrace", pa, pb, 0.12, 0.06, "wood", p, up=(0, 0, 1))
    xbox("Deck", -T - 0.35, T + 0.35, -T - 0.35, T + 0.35, H, H + 0.14, "wood_g", p)
    # борта: доски и лист, проём под лестницу сзади
    for face, a0, a1, plane in (("front", -T - 0.35, T + 0.35, -T - 0.35),
                                ("left", -T - 0.35, T + 0.35, -T - 0.35),
                                ("right", -T - 0.35, T + 0.35, T + 0.35)):
        i0 = len(p)
        if face == "front":
            corrugated(p, a0, a1, H + 0.14, H + 1.25, "rust", seed=seed)
        else:
            for k in range(3):
                zz = H + 0.3 + k * 0.32
                xbox("Rail", a0, a1, -0.05, 0.0, zz, zz + 0.22,
                     rnd.choice(("wood", "wood_g")), p)
        _orient(p, i0, face, a0, a1, plane, 0.0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cyl("RoofPost", 0.07, 2.2 if sy < 0 else 1.9, sx * (T + 0.3),
                sy * (T + 0.3), H + 0.14, "wood_d", p, verts=5)
    i0 = len(p)
    corrugated(p, -T - 0.7, T + 0.7, -T - 0.7, T + 0.7, "tin", seed=seed + 1)
    spin(p, i0, -90 + 7, 0, 0, (0, 0, 0))
    _move(p, i0, dz=H + 2.25)
    # лестница сзади
    for sx in (-0.3, 0.3):
        strut("LadRail", 0.04, (sx, T + 1.4, 0.0), (sx, T + 0.4, H + 0.8),
              "wood_d", p, verts=5)
    for k in range(11):
        t = (k + 0.5) / 11
        y = T + 1.4 + (T + 0.4 - T - 1.4) * t
        strut("LadRung", 0.03, (-0.3, y, H * t + 0.1), (0.3, y, H * t + 0.1),
              "wood", p, verts=4)
    # мешки по краю площадки и прожектор
    for k in range(5):
        sandbag(p, -T + k * T * 0.5, -T - 0.1, H + 0.14, seed=seed + k, yaw=0)
    cyl("Spot", 0.18, 0.32, T - 0.2, -T + 0.1, H + 1.3, "steel_d", p, verts=8,
        rot=(70, 0, 0))
    # тряпка-флаг на шесте
    cyl("FlagPole", 0.03, 2.2, -T - 0.3, -T - 0.3, H + 2.2, "wood", p, verts=4)
    i0 = len(p)
    xbox("Flag", 0.0, 0.9, -0.01, 0.01, -0.55, 0.0, rnd.choice(("tarp_o", "cloth",
                                                                 "sign_r")), p)
    spin(p, i0, 0, 8, 0)
    _move(p, i0, dx=-T - 0.3, dy=-T - 0.3, dz=H + 4.35)
    return p


def scrap_shack(p, W=3.4, D=2.8, seed=0):
    """Лачуга из профлиста и фанеры: односкатная крыша с покрышками-
    грузами, жестяная труба, вместо двери брезент."""
    rnd = random.Random(seed)
    H0, H1 = 2.45, 2.05
    for sx in (-1, 1):
        for sy in (-1, 1):
            cyl("ShPost", 0.06, H0 if sy < 0 else H1, sx * W / 2, sy * D / 2, 0.0,
                "wood_d", p, verts=5)
    for face, a0, a1, plane, top in (("front", -W / 2, W / 2, -D / 2, H0),
                                     ("back", -W / 2, W / 2, D / 2, H1),
                                     ("left", -D / 2, D / 2, -W / 2, (H0 + H1) / 2),
                                     ("right", -D / 2, D / 2, W / 2, (H0 + H1) / 2)):
        i0 = len(p)
        x = a0
        while x < a1 - 0.05:
            w = min(a1 - x, rnd.uniform(0.85, 1.2))
            if face == "front" and abs(x + w / 2) < 0.55:
                # проём двери с брезентом
                xbox("DoorTarp", x, x + w, -0.08, -0.05, 0.25, top - 0.15,
                     rnd.choice(("tarp_b", "tarp_g", "cloth")), p)
                x += w
                continue
            if rnd.random() < 0.35:
                xbox("Plywood", x, x + w, -0.04, 0.0, 0.0, top - rnd.uniform(0, 0.2),
                     "wood_g", p)
            else:
                corrugated(p, x, x + w, 0.0, top - rnd.uniform(0, 0.15),
                           rnd.choice(("rust", "tin", "tin_g", "tin_b")), seed=int(x * 9))
            x += w * 0.95
        if face == "left":
            xbox("Window", -0.35, 0.35, -0.09, -0.06, 1.2, 1.7, "void", p)
            plank("WinBoard", (-0.5, -0.11, 1.35), (0.5, -0.11, 1.55), 0.16, 0.03,
                  "wood", p, up=(0, -1, 0))
        _orient(p, i0, face, a0, a1, plane, 0.0)
    i0 = len(p)
    corrugated(p, -W / 2 - 0.3, W / 2 + 0.3, -D / 2 - 0.35, D / 2 + 0.35, "rust",
               seed=seed + 4)
    spin(p, i0, -90 - degrees(atan2(H0 - H1, D)), 0, 0, (0, 0, 0))
    _move(p, i0, dz=(H0 + H1) / 2 + 0.07)
    for k in range(2):
        tire(p, rnd.uniform(-W / 3, W / 3), rnd.uniform(-D / 4, D / 4),
             (H0 + H1) / 2 + 0.12, seed=seed + k, lying=True)
    cyl("Stovepipe", 0.09, 1.5, W / 2 - 0.5, D / 2 - 0.5, H1 - 0.2, "steel_d", p,
        verts=8)
    cone_z("PipeCap", 0.2, 0.0, H1 + 1.3, H1 + 1.5, W / 2 - 0.5, D / 2 - 0.5,
           "steel_d", p, seg=6)
    for k in range(8):
        grass_tuft(p, rnd.uniform(-W / 2 - 0.4, W / 2 + 0.4),
                   rnd.choice((-1, 1)) * (D / 2 + rnd.uniform(0.1, 0.4)), 0.0,
                   s=rnd.uniform(1.0, 1.5), seed=seed * 3 + k)
    return p


def tent(p, L=2.6, W=2.0, H=1.4, seed=0):
    """Двускатная палатка из брезента, одна пола откинута."""
    rnd = random.Random(seed)
    mat = rnd.choice(("tarp_b", "tarp_g", "tarp_o"))
    for y in (-L / 2, L / 2):
        strut("TentPole", 0.025, (0.0, y, 0.0), (0.0, y, H + 0.1), "wood", p, verts=4)
    strut("Ridge", 0.025, (0.0, -L / 2 - 0.1, H), (0.0, L / 2 + 0.1, H), "wood", p,
          verts=4)
    for sx in (-1, 1):
        plank("TentSide", (sx * W / 2 * 0.25, -L / 2, H - 0.32 * 0.25 * 2.2),
              (sx * W / 2 * 0.25, L / 2, H - 0.32 * 0.25 * 2.2), 0.01, 0.01, mat, p)
        p.pop()
        solid("TentSide", [(0.0, -L / 2, H), (0.0, L / 2, H),
                           (sx * W / 2, L / 2, 0.02), (sx * W / 2, -L / 2, 0.02)],
              (0.0, 0.0, 0.03), mat, p)
    # задняя стенка и откинутая передняя пола
    prism3("TentBack", [(-W / 2, L / 2, 0.02), (W / 2, L / 2, 0.02), (0.0, L / 2, H)],
           (0.0, 0.03, 0.0), mat, p)
    prism3("TentFlap", [(0.0, -L / 2, H), (-W / 2, -L / 2, 0.02),
                        (-W * 0.35, -L / 2 - 0.55, 0.02)], (0.0, 0.0, 0.03), mat, p)
    xbox("TentFloor", -W / 2, W / 2, -L / 2, L / 2, 0.0, 0.02, "tarp_g", p)
    # растяжки с колышками
    for sy in (-1, 1):
        for sx in (-1, 1):
            a = (0.0, sy * (L / 2 + 0.1), H)
            b = (sx * (W / 2 + 0.6), sy * (L / 2 + 0.7), 0.0)
            if sy < 0 and sx < 0:
                continue
            strut("GuyRope", 0.008, a, b, "cloth", p, verts=3)
            spike("Peg", (b[0], b[1], 0.15), (b[0], b[1], -0.0), 0.03, "wood", p)
    return p


def campfire(p, seed=0, pot=True):
    """Костёр: кольцо камней, поленья шалашом, огонь, котелок на треноге."""
    rnd = random.Random(seed)
    for k in range(9):
        a = 2 * pi * k / 9 + rnd.uniform(-0.1, 0.1)
        blob("FireStone", cos(a) * 0.62, sin(a) * 0.62, 0.08, 0.17, 0.14, 0.12,
             "stone", p, seed=seed + k, flat=0.4)
    ngon_flat("Ash", 0.0, 0.0, 0.012, 0.5, "char", p, seed=seed, n=8, jit=0.2)
    for k in range(4):
        a = pi * k / 2 + 0.4
        plank("Log", (cos(a) * 0.45, sin(a) * 0.45, 0.04), (cos(a) * 0.05,
              sin(a) * 0.05, 0.42), 0.11, 0.11, "wood_d", p)
    for k in range(6):
        a = 2 * pi * k / 6 + rnd.uniform(-0.3, 0.3)
        r = rnd.uniform(0.05, 0.22)
        spike("Flame", (cos(a) * r, sin(a) * r, 0.08),
              (cos(a) * r * 0.3, sin(a) * r * 0.3, rnd.uniform(0.55, 0.95)),
              rnd.uniform(0.08, 0.13), "fire", p, seg=4, rot0=a)
    for k in range(3):
        a = 2 * pi * k / 3
        spike("FlameCore", (cos(a) * 0.06, sin(a) * 0.06, 0.08),
              (0.0, 0.0, rnd.uniform(0.4, 0.6)), 0.07, "fire_y", p, seg=4)
    for k in range(5):
        a = rnd.uniform(0, 2 * pi)
        blob("Ember", cos(a) * rnd.uniform(0.15, 0.4), sin(a) * rnd.uniform(0.15, 0.4),
             0.03, 0.05, 0.05, 0.03, "ember", p, seed=seed + 30 + k)
    if pot:
        for k in range(3):
            a = 2 * pi * k / 3 + 0.5
            strut("Tripod", 0.022, (cos(a) * 0.85, sin(a) * 0.85, 0.0),
                  (0.0, 0.0, 1.45), "steel_d", p, verts=4)
        strut("PotChain", 0.008, (0.0, 0.0, 1.45), (0.0, 0.0, 1.05), "steel_d", p,
              verts=3)
        cyl("Pot", 0.2, 0.26, 0.0, 0.0, 0.8, "steel_d", p, verts=10)
    # бревно-лавка
    cyl_at("SeatLog", 0.17, 1.5, 1.35, 0.3, 0.17, "bark", p, verts=8,
           rot=(0, 90, 20))
    return p


def fire_barrel(p, seed=0):
    """Бочка-печка: ржавая бочка с огнём и дырами по бокам."""
    rnd = random.Random(seed)
    barrel(p, 0.0, 0.0, seed=seed, mat="rust", open_top=True)
    for k in range(5):
        a = 2 * pi * k / 5 + rnd.uniform(-0.2, 0.2)
        z = rnd.uniform(0.2, 0.6)
        i0 = len(p)
        xbox("FireHole", -0.06, 0.06, -0.01, 0.01, z, z + 0.08, "ember", p)
        spin(p, i0, 0, 0, degrees(a) + 90)
        _move(p, i0, dx=0.302 * cos(a), dy=0.302 * sin(a))
    for k in range(5):
        a = 2 * pi * k / 5
        spike("Flame", (cos(a) * 0.14, sin(a) * 0.14, 0.86),
              (cos(a) * 0.04, sin(a) * 0.04, 0.86 + rnd.uniform(0.35, 0.6)),
              0.09, "fire", p, seg=4, rot0=a)
    spike("FlameCore", (0, 0, 0.86), (0, 0, 1.2), 0.08, "fire_y", p, seg=4)
    return p


# ================================================================== обломки

def tire(p, x, y, z, seed=0, lying=True, r=0.36, w=0.24):
    """Покрышка: резиновый цилиндр плюс тёмная «дырка» по оси.

    Тор слишком дорог для лоу-поли. Цилиндр с утопленным тёмным
    диском читается покрышкой и сверху, и сбоку.
    """
    if lying:
        cyl("Tire", r, w, x, y, z, "rubber", p, verts=10)
        cyl("TireHole", r * 0.52, w + 0.006, x, y, z - 0.003, "void", p, verts=8)
    else:
        cyl_at("Tire", r, w, x, y, z + r, "rubber", p, verts=10, rot=(0, 90, 0))
        cyl_at("TireHole", r * 0.52, w + 0.006, x, y, z + r, "void", p, verts=8,
               rot=(0, 90, 0))
    return p


def tire_stack(p, seed=0):
    rnd = random.Random(seed)
    for k in range(4):
        tire(p, rnd.uniform(-0.05, 0.05), rnd.uniform(-0.05, 0.05), k * 0.245,
             seed=seed + k)
    i0 = len(p)
    tire(p, 0.0, 0.0, 0.0, lying=False)
    spin(p, i0, 0, 0, 20)
    spin(p, i0, 0, -18, 0, (0, 0, 0))
    _move(p, i0, dx=0.72, dy=0.25, dz=0.05)
    tire(p, -0.55, 0.65, 0.0, seed=seed + 9)
    return p


def barrel(p, x=0.0, y=0.0, seed=0, mat=None, open_top=False, lying=False):
    """Бочка 200 л с рёбрами жёсткости."""
    rnd = random.Random(seed)
    mat = mat or rnd.choice(("rust", "rust_l", "tin_b", "sign_r", "tin_g"))
    i0 = len(p)
    cyl("Barrel", 0.30, 0.88, 0.0, 0.0, 0.0, mat, p, verts=12)
    for zz in (0.28, 0.60):
        cyl("BarrelRib", 0.315, 0.04, 0.0, 0.0, zz, "rust_d", p, verts=12)
    if open_top:
        cyl("BarrelIn", 0.27, 0.02, 0.0, 0.0, 0.875, "char", p, verts=10)
    else:
        cyl("BarrelLid", 0.25, 0.02, 0.0, 0.0, 0.88, "rust_d", p, verts=10)
    # потёки ржавчины
    for k in range(2):
        a = rnd.uniform(0, 2 * pi)
        j0 = len(p)
        xbox("BarStreak", -0.05, 0.05, -0.01, 0.01, 0.15, 0.85, "rust_d", p)
        spin(p, j0, 0, 0, degrees(a) + 90)
        _move(p, j0, dx=0.302 * cos(a), dy=0.302 * sin(a))
    if lying:
        spin(p, i0, 90, 0, rnd.uniform(0, 180), (0, 0, 0))
        _move(p, i0, dz=0.315)
    _move(p, i0, dx=x, dy=y)
    return p


def barrel_group(p, seed=0):
    barrel(p, 0.0, 0.0, seed=seed)
    barrel(p, 0.66, 0.12, seed=seed + 1)
    barrel(p, 0.25, 0.62, seed=seed + 2)
    barrel(p, -0.55, 0.8, seed=seed + 3, lying=True)
    return p


def crate_wood(p, s=1.0, seed=0):
    """Ящик из досок: рёбра каркаса, щелястые стенки, крышка сдвинута."""
    rnd = random.Random(seed)
    h = 0.85 * s
    w = 1.0 * s
    for sx in (-1, 1):
        for sy in (-1, 1):
            xbox("CrEdge", sx * w / 2 - 0.06 * (sx > 0), sx * w / 2 + 0.06 * (sx < 0) - 0.06 * (sx > 0) + 0.06 * (sx > 0),
                 sy * w / 2 - 0.06, sy * w / 2 + 0.06, 0.0, h, "wood_d", p)
    for face, a0, a1, plane in (("front", -w / 2, w / 2, -w / 2), ("back", -w / 2, w / 2, w / 2),
                                ("left", -w / 2, w / 2, -w / 2), ("right", -w / 2, w / 2, w / 2)):
        i0 = len(p)
        for k in range(4):
            zz = 0.05 + k * (h - 0.1) / 4
            xbox("CrSlat", a0, a1, -0.02, 0.03, zz, zz + (h - 0.1) / 4 * 0.78,
                 rnd.choice(("wood", "wood", "wood_g")), p)
        _orient(p, i0, face, a0, a1, plane, 0.0)
    xbox("CrBottom", -w / 2, w / 2, -w / 2, w / 2, 0.0, 0.05, "wood_d", p)
    i0 = len(p)
    xbox("CrLid", -w / 2 - 0.02, w / 2 + 0.02, -w / 2 - 0.02, w / 2 + 0.02, 0.0,
         0.05, "wood", p)
    spin(p, i0, 0, 0, rnd.uniform(8, 25))
    _move(p, i0, dx=rnd.uniform(0.1, 0.3), dy=rnd.uniform(-0.2, 0.1), dz=h)
    return p


def dumpster_rusty(p, seed=0):
    """Мусорный контейнер: ржавый, одна крышка откинута, мусор через край."""
    rnd = random.Random(seed)
    L, D, H = 1.95, 1.2, 1.2
    solid("DumpBody", [(-L / 2, -D / 2 + 0.12, 0.18), (L / 2, -D / 2 + 0.12, 0.18),
                       (L / 2, D / 2, 0.18), (-L / 2, D / 2, 0.18)],
          (0.0, 0.0, H - 0.18), rnd.choice(("tin_g", "tin_b", "rust")), p)
    xbox("DumpLip", -L / 2 - 0.04, L / 2 + 0.04, -D / 2 + 0.05, D / 2 + 0.04, H - 0.06,
         H + 0.02, "rust_d", p)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cyl("Caster", 0.08, 0.12, sx * (L / 2 - 0.2), sy * (D / 2 - 0.22), 0.0,
                "rubber", p, verts=6)
    i0 = len(p)
    xbox("DumpLid", -L / 2, -0.02, 0.0, D + 0.04, 0.0, 0.05, "rubber", p)
    spin(p, i0, 0, 0, 0)
    spin(p, i0, -105, 0, 0, (0, 0, 0))
    _move(p, i0, dy=D / 2, dz=H + 0.02)
    xbox("DumpLid2", 0.02, L / 2, -D / 2 + 0.08, D / 2 + 0.04, H + 0.02, H + 0.07,
         "rubber", p)
    for k in range(4):
        patch_wall("DumpRust", rnd.uniform(-L / 2 + 0.3, L / 2 - 0.3),
                   rnd.uniform(0.4, 1.0), rnd.uniform(0.15, 0.3), rnd.uniform(0.1, 0.25),
                   "rust", p, seed=seed + k, y=-D / 2 + 0.11)
    for k in range(4):
        blob("Overflow", rnd.uniform(-L / 2 + 0.3, -0.2), rnd.uniform(-0.3, 0.3),
             H + rnd.uniform(-0.05, 0.15), 0.32, 0.28, 0.26,
             rnd.choice(("bag", "bag_g")), p, seed=seed + 20 + k)
    return p


def trash_bags(p, seed=0, n=7):
    rnd = random.Random(seed)
    for k in range(n):
        a = rnd.uniform(0, 2 * pi)
        d = rnd.uniform(0.0, 0.8)
        r = rnd.uniform(0.25, 0.38)
        blob("Bag", cos(a) * d, sin(a) * d, r * 0.75 + (0.2 if k > n - 3 else 0.0),
             r, r * 0.9, r * 0.85, rnd.choice(("bag", "bag", "bag_g")), p,
             seed=seed + k, flat=0.3)
    debris_scatter(p, -1.2, 1.2, -1.2, 1.2, 6, seed=seed + 50,
                   mats=("cloth", "wood_g", "sign_w"))
    return p


def extrude_xz(name, pts, y0, y1, mat, p):
    """Профиль в плоскости XZ, вытянутый вдоль Y: бетонный блок, кузов."""
    n = len(pts)
    v = [(x, y0, z) for x, z in pts] + [(x, y1, z) for x, z in pts]
    f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    f += [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    ob = mesh_obj(name, v, f, mat)
    p.append(ob)
    return ob


def jersey_barrier(p, L=3.0, seed=0):
    """Бетонный блок-разделитель: профиль «нью-джерси», сколы, полосы."""
    rnd = random.Random(seed)
    prof = [(-0.30, 0.0), (0.30, 0.0), (0.30, 0.08), (0.18, 0.30), (0.10, 0.82),
            (-0.10, 0.82), (-0.18, 0.30), (-0.30, 0.08)]
    extrude_xz("Jersey", prof, -L / 2, L / 2, "cc_l", p)
    for k in range(3):
        y = -L / 2 + 0.4 + k * (L - 0.8) / 2
        xbox("Stripe", -0.135, -0.105, y - 0.18, y + 0.18, 0.40, 0.76,
             "sign_r" if k % 2 else "sign_w", p)
    for k in range(rnd.randint(2, 4)):
        chunk("Chip", rnd.choice((-0.2, 0.2)), rnd.uniform(-L / 2, L / 2), 0.78,
              0.18, 0.22, 0.12, "cc_l", p, seed=seed + k)
    for k in range(3):
        chunk("ChipOff", rnd.uniform(-0.8, 0.8), rnd.uniform(-L / 2, L / 2), 0.05,
              0.16, 0.14, 0.09, "cc_l", p, seed=seed + 10 + k)
    xbox("Grime", -0.31, 0.31, -L / 2 - 0.005, L / 2 + 0.005, 0.0, 0.12, "stain", p)
    return p


def power_pole(p, H=9.0, seed=0):
    """Покосившийся деревянный столб: траверса, изоляторы, трансформатор,
    оборванные провода свисают до земли."""
    rnd = random.Random(seed)
    i0 = len(p)
    cyl("Pole", 0.16, H, 0.0, 0.0, 0.0, "wood_d", p, verts=8)
    xbox("CrossArm", -1.3, 1.3, -0.08, 0.08, H - 0.9, H - 0.72, "wood_d", p)
    for x in (-1.15, -0.4, 0.4, 1.15):
        cyl("Insulator", 0.05, 0.18, x, 0.0, H - 0.72, "cc_l", p, verts=6)
    cyl("Transformer", 0.32, 0.9, 0.36, 0.0, H - 2.4, "steel", p, verts=10)
    tops = [(x, 0.0, H - 0.54) for x in (-1.15, -0.4, 0.4, 1.15)]
    lean = 7.5
    spin(p, i0, lean, 0, 0, (0, 0, 0))
    import mathutils
    R = mathutils.Euler((radians(lean), 0, 0)).to_matrix()
    tops = [tuple(R @ mathutils.Vector(t)) for t in tops]
    # провода: два уходят пролётом в сторону, два оборваны и висят
    for k, t in enumerate(tops):
        if k in (1, 2):
            # Пролёт оборван и лежит на земле. Первая версия тянула провод
            # к «следующему» столбу — поставленный в одиночку столб висел с
            # проводами, обрывающимися в воздухе.
            cable_sag(p, t, (t[0] + rnd.uniform(-0.5, 0.5), t[1] + 6.5, 0.03),
                      sag=1.4, r=0.016, mat="cable", seg=9)
        else:
            mid = (t[0] + rnd.uniform(-0.4, 0.4), t[1] - rnd.uniform(0.6, 1.4),
                   t[2] * 0.45)
            end = (t[0] + rnd.uniform(-0.8, 0.8), t[1] - rnd.uniform(1.5, 2.6), 0.02)
            cable_sag(p, t, mid, sag=0.5, r=0.016, mat="cable", seg=5)
            cable_sag(p, mid, end, sag=0.2, r=0.016, mat="cable", seg=4)
    for k in range(6):
        grass_tuft(p, rnd.uniform(-0.6, 0.6), rnd.uniform(-0.6, 0.6), 0.0,
                   s=rnd.uniform(1.0, 1.6), seed=seed + k)
    return p


def billboard_ruined(p, W=7.0, Hh=3.2, H0=4.2, seed=0):
    """Рекламный щит: рама на двух ногах, полотно порвано на полосы,
    одна свисает, одной нет вовсе."""
    rnd = random.Random(seed)
    for x in (-W * 0.3, W * 0.3):
        xbox("BbLeg", x - 0.16, x + 0.16, -0.16, 0.16, 0.0, H0 + Hh, "rust_d", p)
        xbox("BbFoot", x - 0.5, x + 0.5, -0.5, 0.5, 0.0, 0.4, "cc", p)
    xbox("BbFrameT", -W / 2, W / 2, 0.16, 0.30, H0 + Hh - 0.12, H0 + Hh, "rust_d", p)
    xbox("BbFrameB", -W / 2, W / 2, 0.16, 0.30, H0, H0 + 0.12, "rust_d", p)
    cols = ("sign_b", "sign_w", "sign_r", "car_y", "pl_g")
    n = 5
    for k in range(n):
        xa = -W / 2 + k * W / n
        xb = xa + W / n
        r2 = random.Random(seed * 7 + k)
        if k == 3:
            continue                      # полосы нет
        if k == 1:
            # полоса оторвалась сверху и висит на нижнем крае
            i0 = len(p)
            xbox("BbStrip", xa + 0.02, xb - 0.02, -0.02, 0.0, 0.0, Hh * 0.9,
                 cols[k % len(cols)], p)
            spin(p, i0, 160, 0, 0, (0, 0, 0))
            _move(p, i0, dy=0.15, dz=H0 + 0.12)
            continue
        top = Hh - 0.1 if r2.random() < 0.6 else Hh * r2.uniform(0.5, 0.8)
        xbox("BbStrip", xa + 0.02, xb - 0.02, 0.14, 0.16, H0 + 0.1, H0 + top,
             cols[(k + seed) % len(cols)], p)
        if r2.random() < 0.6:
            xbox("BbBlock", xa + 0.25, xb - 0.25, 0.12, 0.14, H0 + 0.7, H0 + 1.6,
                 r2.choice(("sign_w", "void", "car_r")), p)
    # мостик обслуживания с остатками перил
    xbox("BbWalk", -W / 2, W / 2, -0.75, 0.10, H0 - 0.25, H0 - 0.15, "steel_d", p)
    for k in range(6):
        if rnd.random() < 0.3:
            continue
        x = -W / 2 + 0.2 + k * (W - 0.4) / 5
        cyl("BbRail", 0.025, 0.9, x, -0.72, H0 - 0.15, "rust", p, verts=4)
    return p


def lamp_bent(p, H=6.0, seed=0):
    """Фонарь, согнутый ударом: ствол переломлен, голова смотрит в землю."""
    rnd = random.Random(seed)
    xbox("LampBase", -0.22, 0.22, -0.22, 0.22, 0.0, 0.5, "steel_d", p)
    k1 = (0.0, 0.0, H * 0.48)
    k2 = (1.6, 0.25, H * 0.78)
    k3 = (2.4, 0.4, H * 0.62)
    strut("LampPole", 0.08, (0, 0, 0.5), k1, "steel", p, verts=7)
    strut("LampPole", 0.07, k1, k2, "steel", p, verts=7)
    strut("LampArm", 0.05, k2, k3, "steel", p, verts=6)
    ico("LampKink", 0.085, k1[0], k1[1], k1[2], "steel", p)
    plank("LampHead", (k3[0] - 0.1, k3[1], k3[2]), (k3[0] + 0.25, k3[1], k3[2] - 0.55),
          0.32, 0.14, "steel_d", p, up=(0, 1, 0))
    xbox("LampHatch", -0.12, 0.12, -0.21, -0.17, 1.0, 1.35, "rust", p)
    return p


def sign_bent(p, seed=0):
    """Дорожный знак на погнутой стойке, с дырами от пуль."""
    rnd = random.Random(seed)
    k1 = (0.0, 0.0, 1.3)
    top = (0.35, -0.55, 2.35)
    strut("SignPole", 0.035, (0, 0, 0), k1, "steel", p, verts=6)
    strut("SignPole", 0.035, k1, top, "steel", p, verts=6)
    i0 = len(p)
    cyl("SignDisc", 0.38, 0.03, 0.0, 0.0, -0.015, "sign_r", p, verts=8)
    cyl("SignRim", 0.40, 0.025, 0.0, 0.0, -0.035, "sign_w", p, verts=8)
    for k in range(5):
        a = rnd.uniform(0, 2 * pi)
        r = rnd.uniform(0.0, 0.3)
        cyl("BulletHole", 0.022, 0.035, cos(a) * r, sin(a) * r, -0.005, "void", p,
            verts=5)
    spin(p, i0, 90 - 28, 0, 32, (0, 0, 0))
    _move(p, i0, dx=top[0], dy=top[1], dz=top[2] + 0.1)
    xbox("SignBase", -0.1, 0.1, -0.1, 0.1, 0.0, 0.08, "cc", p)
    return p


def concrete_slab(p, seed=0):
    """Обломок плиты перекрытия: лежит наклонно, из обломанного края
    торчит пучок арматуры."""
    rnd = random.Random(seed)
    i0 = len(p)
    xbox("SlabPiece", -1.4, 1.1, -0.8, 0.8, -0.12, 0.12, "cc", p)
    for k in range(4):
        chunk("SlabEdge", 1.1 + rnd.uniform(0.0, 0.35), -0.6 + k * 0.4, 0.0,
              rnd.uniform(0.25, 0.45), 0.36, 0.22, "cc", p, seed=seed + k,
              rot=(0, 0, rnd.uniform(-20, 20)))
    rebar_fan(p, (1.3, 0.0, 0.0), (1, 0, 0), n=6, L=1.1, seed=seed, droop=0.15)
    spin(p, i0, 0, -13, 0, (0, 0, 0))
    _move(p, i0, dz=0.45)
    chunk("Prop", 1.0, 0.1, 0.18, 0.5, 0.6, 0.36, "cc_d", p, seed=seed + 9)
    for k in range(8):
        grass_tuft(p, rnd.uniform(-1.6, 1.6), rnd.choice((-1, 1)) * rnd.uniform(0.85, 1.1),
                   0.0, s=rnd.uniform(0.9, 1.4), seed=seed * 3 + k)
    return p


def sheet(names=None, cols=5, res=(1800, 1200), out="sheet.png"):
    """Контактный лист: все ассеты сеткой в один кадр.

    Шаг сетки по САМОМУ БОЛЬШОМУ ассету, а не общий: иначе водонапорная
    башня наезжает на соседей, а покрышки теряются в пустоте.
    """
    lc.clean_scene(); build_materials()
    g = []
    box("Ground", -600, 600, -600, 600, -0.40, -0.02, "dirt", g)
    names = names or list(ASSETS)
    built = []
    for n in names:
        ob = build_one(n)
        X0, X1, Y0, Y1, Z0, hh = _bbox(ob)
        # центр по габариту, а не по началу координат: у заправки и
        # парковки начало сдвинуто, и они вылезали на соседние клетки
        ob.location.x -= (X0 + X1) / 2
        ob.location.y -= (Y0 + Y1) / 2
        built.append((n, ob, max(X1 - X0, Y1 - Y0), hh))
    step = max(max(b[2] for b in built), max(b[3] for b in built) * 0.55) * 1.18
    rows = (len(built) + cols - 1) // cols
    for i, (n, ob, w, hh) in enumerate(built):
        ob.location.x += (i % cols - (cols - 1) / 2.0) * step
        ob.location.y += ((i // cols) - (rows - 1) / 2.0) * step
        print("SHEET %-20s tris=%-6d H=%.2f" % (
            n, sum(len(f.vertices) - 2 for f in ob.data.polygons), hh))
    dust_lights(sun=3.0, studio=True, elev=40.0, azim=-118.0)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = res
    LENS = 46.0
    gw, gd = cols * step, rows * step
    hmax = max(b[3] for b in built)
    HALF_H = atan(18.0 / LENS)
    HALF_V = atan(18.0 * res[1] / res[0] / LENS)
    EL = radians(36.0)
    vert = gd * sin(EL) + hmax * cos(EL)
    R = max((gw * 0.5) / tan(HALF_H), (vert * 0.5) / tan(HALF_V)) * 1.10
    cam = lc.make_camera((0, 0, hmax * 0.25), lens=LENS)
    cam.data.clip_start, cam.data.clip_end = 0.1, 6000.0
    cam.location = (0.0, -R * cos(EL), R * sin(EL))
    sc.render.filepath = os.path.join(OUT_DIR, out)
    bpy.ops.render.render(write_still=True)
    print("SHEET saved %s" % sc.render.filepath)


# ==================================================================== улица

def _kerb(p, sx, L, seed=0, gaps=2):
    """Бордюр с выбитыми кусками: ровный бордюр — первое, что выдаёт
    «новую» улицу."""
    rnd = random.Random(seed)
    W = L
    cuts = sorted(rnd.uniform(-L / 2 + 1, L / 2 - 1) for _ in range(gaps))
    y = -L / 2
    for c in cuts + [L / 2]:
        gap = rnd.uniform(0.4, 1.1) if c < L / 2 else 0.0
        if c - gap / 2 > y:
            xbox("Kerb", sx * (W / 2 - 0.22), sx * W / 2, y, c - gap / 2, 0.0, 0.17,
                 "cc_l", p)
        if gap:
            chunk("KerbBit", sx * (W / 2 - 0.3 - rnd.uniform(0, 0.6)), c, 0.09,
                  0.26, 0.2, 0.12, "cc_l", p, seed=seed + int(c * 10))
        y = c + gap / 2
    return p


def road_tile(p, L=12.0, seed=0, cross=False, damaged=False):
    """Модуль дороги 12 x 12 м: выцветшая разметка, трещины с травой,
    ямы, заплаты, ржавые решётки стока.

    Габарит и толщина те же, что у городского и киберпанк-паков:
    плитки встают на сетку 12 м без подгонки.
    """
    rnd = random.Random(seed)
    W = L
    xbox("Road", -W / 2, W / 2, -L / 2, L / 2, 0.0, 0.04, "asph", p)
    if cross:
        # зебры по четырём сторонам, часть полос стёрлась
        for side in range(4):
            for i in range(7):
                if rnd.random() < 0.3:
                    continue
                t = -L / 2 + 1.2 + i * (L - 2.4) / 6.5
                ln = rnd.uniform(1.2, 2.2)
                if side == 0:
                    xbox("Zebra", t, t + 0.45, -L / 2 + 0.4, -L / 2 + 0.4 + ln,
                         0.04, 0.046, "mark", p)
                elif side == 1:
                    xbox("Zebra", t, t + 0.45, L / 2 - 0.4 - ln, L / 2 - 0.4,
                         0.04, 0.046, "mark", p)
                elif side == 2:
                    xbox("Zebra", -L / 2 + 0.4, -L / 2 + 0.4 + ln, t, t + 0.45,
                         0.04, 0.046, "mark", p)
                else:
                    xbox("Zebra", L / 2 - 0.4 - ln, L / 2 - 0.4, t, t + 0.45,
                         0.04, 0.046, "mark", p)
        cyl("Manhole", 0.38, 0.012, rnd.uniform(-2, 2), rnd.uniform(-2, 2), 0.04,
            "rust_d", p, verts=10)
    else:
        for i in range(int(L / 2.4)):
            if rnd.random() < 0.35:
                continue
            y = -L / 2 + 0.5 + i * 2.4
            xbox("Dash", -0.08, 0.08, y, y + rnd.uniform(0.5, 1.3), 0.04, 0.046,
                 "mark_y", p)
        for sx in (-1, 1):
            y = -L / 2
            while y < L / 2:
                ln = rnd.uniform(1.5, 4.0)
                if rnd.random() < 0.65:
                    xbox("Edge", sx * (W / 2 - 0.5), sx * (W / 2 - 0.38), y,
                         min(L / 2, y + ln), 0.04, 0.046, "mark", p)
                y += ln + rnd.uniform(0.3, 1.5)
            _kerb(p, sx, L, seed=seed + sx * 7)
            gy = rnd.uniform(-L / 2 + 2, L / 2 - 2)
            xbox("Drain", sx * (W / 2 - 0.85), sx * (W / 2 - 0.30), gy, gy + 0.62,
                 0.04, 0.052, "rust_d", p)
            # трава вдоль бордюра — там, где копится грязь
            for q in range(2):
                ya = rnd.uniform(-L / 2, L / 2 - 3)
                grass_line(p, sx * (W / 2 - 0.32), ya, sx * (W / 2 - 0.32),
                           ya + rnd.uniform(1.5, 3.0), 0.04, seed=seed + q + sx,
                           step=0.6, s=0.8)
    for k in range(rnd.randint(1, 2)):
        px, py = rnd.uniform(-W / 2 + 1.5, W / 2 - 1.5), rnd.uniform(-L / 2 + 1, L / 2 - 1)
        ngon_flat("Patch", px, py, 0.0415, rnd.uniform(0.7, 1.4), "asph_d", p,
                  seed=seed + k, n=5, jit=0.15)
    for k in range(rnd.randint(1, 3)):
        px, py = rnd.uniform(-W / 2 + 1.5, W / 2 - 1.5), rnd.uniform(-L / 2 + 1, L / 2 - 1)
        r = rnd.uniform(0.35, 0.75)
        ngon_flat("Pothole", px, py, 0.043, r, "char", p, seed=seed + 20 + k)
        for q in range(3):
            a = rnd.uniform(0, 2 * pi)
            chunk("PotBit", px + cos(a) * r * 1.1, py + sin(a) * r * 1.1, 0.06,
                  0.16, 0.12, 0.05, "asph", p, seed=seed + 40 + k * 3 + q)
    for k in range(rnd.randint(2, 4)):
        crack(p, rnd.uniform(-W / 2 + 1, W / 2 - 1), rnd.uniform(-L / 2 + 1, L / 2 - 1),
              rnd.uniform(2.0, 4.5), rnd.uniform(0, 2 * pi), z=0.04,
              seed=seed * 3 + k, grass=rnd.random() < 0.6)
    if damaged:
        # Провал: тёмная яма, вокруг вздыбленные плиты асфальта, на дне
        # обломки и куст. Края плитки целые — она встаёт в сетку как
        # обычная дорога.
        cx, cy, R = rnd.uniform(-1.2, 1.2), rnd.uniform(-1.5, 1.5), 2.3
        ngon_flat("Sinkhole", cx, cy, 0.045, R, "dirt", p, seed=seed + 60, n=9,
                  jit=0.25)
        ngon_flat("SinkDeep", cx, cy, 0.047, R * 0.55, "char", p, seed=seed + 61,
                  n=7, jit=0.3)
        for k in range(9):
            a = 2 * pi * k / 9 + rnd.uniform(-0.2, 0.2)
            i0 = len(p)
            xbox("Heave", -0.7, 0.7, -0.5, 0.5, -0.05, 0.05, "asph", p)
            spin(p, i0, rnd.uniform(-6, 6), rnd.uniform(10, 22), 0)
            spin(p, i0, 0, 0, degrees(a))
            _move(p, i0, dx=cx + cos(a) * R * 0.95, dy=cy + sin(a) * R * 0.95,
                  dz=0.30)
        rubble_mound(p, cx + 0.4, cy - 0.3, 0.9, 0.7, 0.35, seed=seed + 62,
                     mats=("asph", "cc", "dirt"), bits=6, slabs=0)
        bush(p, cx - 0.6, cy + 0.5, 0.04, r=0.8, seed=seed + 63)
    return p


def sidewalk_tile(p, L=12.0, w=3.2, seed=0):
    """Тротуар: плиты вздыблены корнями, часть выломана — под ними земля
    и трава. Бордюр по внешней кромке (-X)."""
    rnd = random.Random(seed)
    xbox("WalkBase", -w / 2, w / 2, -L / 2, L / 2, 0.0, 0.12, "dirt", p)
    xbox("Kerb", -w / 2, -w / 2 + 0.22, -L / 2, L / 2, 0.0, 0.19, "cc_l", p)
    n = int(L / 1.5)
    for i in range(n):
        for j in range(2):
            y0 = -L / 2 + i * L / n + 0.02
            y1 = -L / 2 + (i + 1) * L / n - 0.02
            x0 = -w / 2 + 0.24 + j * (w - 0.24) / 2 + 0.02
            x1 = -w / 2 + 0.24 + (j + 1) * (w - 0.24) / 2 - 0.02
            r = rnd.random()
            if r < 0.08:
                # плиты нет: земля и бурьян
                for q in range(3):
                    grass_tuft(p, rnd.uniform(x0, x1), rnd.uniform(y0, y1), 0.12,
                               s=rnd.uniform(1.0, 1.5), seed=seed + i * 9 + j * 3 + q)
                continue
            if r < 0.20:
                # вздыблена корнем
                i0 = len(p)
                xbox("Slab", x0 - (x0 + x1) / 2, x1 - (x0 + x1) / 2, y0 - (y0 + y1) / 2,
                     y1 - (y0 + y1) / 2, -0.03, 0.03, "walk", p)
                spin(p, i0, rnd.uniform(-9, 9), rnd.uniform(-7, 7), rnd.uniform(-4, 4))
                _move(p, i0, dx=(x0 + x1) / 2, dy=(y0 + y1) / 2, dz=0.20)
                continue
            xbox("Slab", x0, x1, y0, y1, 0.12, 0.17,
                 "walk" if rnd.random() < 0.85 else "cc", p)
        if rnd.random() < 0.45:
            ys = -L / 2 + (i + 1) * L / n
            grass_line(p, -w / 2 + 0.3, ys, w / 2 - 0.1, ys, 0.17, seed=seed + i,
                       step=0.5, s=0.6)
    for k in range(rnd.randint(2, 4)):
        chunk("WalkBit", rnd.uniform(-w / 2 + 0.4, w / 2 - 0.2),
              rnd.uniform(-L / 2, L / 2), 0.2, 0.2, 0.16, 0.06, "walk", p,
              seed=seed + 90 + k)
    return p


def fence_chain(p, L=4.0, h=2.2, seed=0):
    """Сетка-рабица: столбы, полотно, колючка; угол полотна оторван и
    отогнут, один столб покосился."""
    rnd = random.Random(seed)
    xs = [-L / 2, 0.0, L / 2]
    for k, x in enumerate(xs):
        i0 = len(p)
        cyl("FPost", 0.045, h + 0.1, 0.0, 0.0, 0.0, "steel", p, verts=6)
        if k == 2:
            spin(p, i0, 0, 7.0, 0)
        _move(p, i0, dx=x)
    cyl_at("FRail", 0.03, L, 0.0, 0.0, h, "steel", p, verts=5, rot=(0, 90, 0))
    # полотно: полупрозрачная плоскость плюс редкая сетка проволоки —
    # лоу-поли рабицу честной сеткой не сделать, это тысячи палочек
    xbox("FMesh", -L / 2, -0.15, -0.006, 0.006, 0.06, h - 0.04, "mesh", p)
    prism3("FMeshA", [(0.15, 0.0, h - 0.04), (L / 2, 0.0, h - 0.04), (L / 2, 0.0, 0.06)],
           (0.0, 0.012, 0.0), "mesh", p)
    prism3("FMeshTorn", [(0.15, -0.0, h - 0.04), (L / 2, 0.0, 0.06),
                         (0.4, -0.75, 0.25)], (0.0, 0.012, 0.0), "mesh", p)
    for k in range(7):
        x = -L / 2 + k * (L / 2 - 0.15) / 6
        strut("FWire", 0.008, (x, 0.0, 0.06), (min(-0.15, x + 1.0), 0.0, h - 0.04),
              "steel_d", p, verts=3)
    for side in (-1, 1):
        x = xs[0] if side < 0 else xs[1]
        strut("FArm", 0.02, (x, 0.0, h), (x, -0.3, h + 0.35), "steel", p, verts=4)
    for k in range(3):
        f = (k + 1) / 3
        cable_sag(p, (-L / 2, -0.3 * f, h + 0.35 * f), (0.0, -0.3 * f, h + 0.35 * f),
                  sag=0.05, r=0.01, mat="steel_d", seg=4)
    for k in range(6):
        grass_tuft(p, rnd.uniform(-L / 2, L / 2), rnd.uniform(-0.3, 0.3), 0.0,
                   s=rnd.uniform(1.0, 1.7), seed=seed + k)
    return p


# ================================================================== природа

def dead_tree(p, H=6.0, seed=0):
    """Сухое дерево: голый ствол с развилками — силуэт на фоне пыли."""
    rnd = random.Random(seed)
    tube_z("DeadTrunk", [(0.0, 0.28), (H * 0.35, 0.18), (H * 0.6, 0.12)], "deadwood",
           p, seg=7)
    def branch(a, d, L, r, depth):
        b = (a[0] + d[0] * L, a[1] + d[1] * L, a[2] + d[2] * L)
        strut("DeadBranch", r, a, b, "deadwood", p, verts=5)
        if depth <= 0:
            return
        for k in range(2):
            ang = rnd.uniform(0.4, 0.9) * (1 if k else -1)
            nd = (d[0] * cos(ang) - d[1] * sin(ang), d[0] * sin(ang) + d[1] * cos(ang),
                  d[2] + rnd.uniform(0.0, 0.35))
            n = sqrt(sum(c * c for c in nd))
            branch(b, tuple(c / n for c in nd), L * rnd.uniform(0.5, 0.7), r * 0.6,
                   depth - 1)
    for k in range(4):
        a = 2 * pi * k / 4 + rnd.uniform(-0.4, 0.4)
        z = H * rnd.uniform(0.35, 0.6)
        d = (cos(a) * 0.75, sin(a) * 0.75, 0.66)
        branch((0.0, 0.0, z), d, H * rnd.uniform(0.25, 0.38), 0.085, 2)
    return p


def tree_overgrown(p, H=7.5, seed=0):
    """Разросшееся дерево — то, что пробилось сквозь асфальт за годы."""
    rnd = random.Random(seed)
    tube_z("Trunk", [(0.0, 0.32), (H * 0.3, 0.22), (H * 0.5, 0.16)], "bark", p, seg=7)
    tips = []
    for k in range(3):
        a = 2 * pi * k / 3 + rnd.uniform(-0.3, 0.3)
        b = (cos(a) * H * 0.18, sin(a) * H * 0.18, H * rnd.uniform(0.68, 0.8))
        strut("Limb", 0.11, (0.0, 0.0, H * 0.45), b, "bark", p, verts=5)
        tips.append(b)
    for k, t in enumerate(tips):
        for q in range(2):
            blob("Crown", t[0] + rnd.uniform(-0.6, 0.6), t[1] + rnd.uniform(-0.6, 0.6),
                 t[2] + rnd.uniform(0.0, 0.8), rnd.uniform(1.2, 1.7), rnd.uniform(1.2, 1.7),
                 rnd.uniform(0.9, 1.3), rnd.choice(("leaf", "leaf_d", "leaf_y")), p,
                 seed=seed + k * 5 + q)
    blob("CrownTop", 0.0, 0.0, H * 0.92, 1.5, 1.5, 1.1, "leaf", p, seed=seed + 40)
    for k in range(8):
        a = rnd.uniform(0, 2 * pi)
        grass_tuft(p, cos(a) * rnd.uniform(0.3, 1.2), sin(a) * rnd.uniform(0.3, 1.2), 0.0,
                   s=rnd.uniform(1.0, 1.6), seed=seed + 60 + k)
    return p


def grass_clump(p, R=1.3, seed=0):
    """Пятно бурьяна: пучки травы и сухие стебли с метёлками."""
    rnd = random.Random(seed)
    for k in range(18):
        a = rnd.uniform(0, 2 * pi)
        d = R * sqrt(rnd.random())
        grass_tuft(p, cos(a) * d, sin(a) * d, 0.0, s=rnd.uniform(1.0, 2.0),
                   seed=seed + k)
    for k in range(5):
        a = rnd.uniform(0, 2 * pi)
        d = R * 0.6 * sqrt(rnd.random())
        x, y = cos(a) * d, sin(a) * d
        top = (x + rnd.uniform(-0.15, 0.15), y + rnd.uniform(-0.15, 0.15),
               rnd.uniform(0.8, 1.25))
        strut("Stalk", 0.012, (x, y, 0.0), top, "grass_y", p, verts=3)
        blob("SeedHead", top[0], top[1], top[2] + 0.06, 0.05, 0.05, 0.11, "grass_y", p,
             seed=seed + 50 + k, jit=0.15)
    return p


# ================================================================== машины

def extrude_yz(name, pts, x0, x1, mat, p):
    """Профиль в плоскости YZ, вытянутый вдоль X: борт машины."""
    n = len(pts)
    v = [(x0, y, z) for y, z in pts] + [(x1, y, z) for y, z in pts]
    f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    f += [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    ob = mesh_obj(name, v, f, mat)
    p.append(ob)
    return ob


def plate_yz(name, pts, x, th, mat, p):
    """Тонкая пластина в плоскости YZ на борту: окно, ржавое пятно."""
    n = len(pts)
    v = [(x, y, z) for y, z in pts] + [(x + th, y, z) for y, z in pts]
    f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    f += [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    ob = mesh_obj(name, v, f, mat)
    p.append(ob)
    return ob


def car_wreck(p, L=4.4, W=1.8, seed=0, paint=None, crush=0.0, missing=1,
              hood_open=None, grass=True):
    """Брошенная легковушка, перед смотрит на -Y.

    Колёса спущены, одно снято — машина осела на этот угол. Стёкла в
    основном выбиты (тёмные проёмы), кузов в ржавых пятнах, у колёс
    трава. Профиль кузова — одна вытянутая ломаная, поэтому машина
    стоит около 400 треугольников.
    """
    rnd = random.Random(seed)
    paint = paint or rnd.choice(("car_r", "car_b", "car_y", "car_g", "car_w"))
    rz = 1.38 - crush
    prof = [(-L / 2, 0.30), (-L / 2 - 0.03, 0.60), (-L / 2 + 0.30, 0.80),
            (-L * 0.20, 0.88), (-L * 0.07, rz), (L * 0.20, rz + 0.02),
            (L * 0.34, 0.94), (L / 2 - 0.06, 0.88), (L / 2, 0.58), (L / 2 - 0.03, 0.30)]
    i_car = len(p)
    extrude_yz("Body", prof, -W / 2, W / 2, paint, p)
    # окна: тёмный проём или грязное стекло
    win = [(-L * 0.18, 0.92), (-L * 0.07 + 0.04, rz - 0.06), (L * 0.19, rz - 0.04),
           (L * 0.31, 0.95)]
    # Окна выбиты все, кроме одного случайного. Когда выбор делался
    # монеткой на каждое окно, у первой же машины оба боковых выпали
    # «стеклом»: полупрозрачное поверх краски, оно не читалось вовсе,
    # и кабина выглядела крашеной коробкой.
    keep = rnd.randrange(4)
    for k_, sx in enumerate((-1, 1)):
        plate_yz("SideWin", win, sx * (W / 2) + (0.0 if sx > 0 else -0.006), 0.006,
                 "glass" if keep == k_ else "void", p)
        xbox("DoorSeam", sx * W / 2 - 0.004 * (sx < 0), sx * W / 2 + 0.004 * (sx > 0),
             L * 0.06 - 0.01, L * 0.06 + 0.01, 0.34, 0.9, "void", p)
        for k in range(rnd.randint(1, 3)):
            yc, zc = rnd.uniform(-L * 0.4, L * 0.4), rnd.uniform(0.4, 0.78)
            rw, rh = rnd.uniform(0.15, 0.4), rnd.uniform(0.08, 0.18)
            plate_yz("RustSpot", [(yc - rw, zc), (yc - rw * 0.3, zc - rh),
                                  (yc + rw, zc - rh * 0.6), (yc + rw * 0.6, zc + rh),
                                  (yc - rw * 0.4, zc + rh * 0.8)],
                     sx * W / 2 + (0.0 if sx > 0 else -0.005), 0.005,
                     rnd.choice(("rust", "rust_d")), p)
    for k_, (a, b) in enumerate((((-L * 0.20 + 0.03, 0.89), (-L * 0.07, rz - 0.01)),
                                 ((L * 0.20, rz), (L * 0.33, 0.95)))):
        plank("Screen", (0.0, a[0], a[1] + 0.012), (0.0, b[0], b[1] + 0.012),
              W - 0.22, 0.012, "glass" if keep == k_ + 2 else "void", p,
              up=(0, 0, 1))
    for sx in (-1, 1):
        xbox("Headlamp", sx * W * 0.32 - 0.18, sx * W * 0.32 + 0.18, -L / 2 - 0.035,
             -L / 2 + 0.01, 0.62, 0.74, "void", p)
        xbox("Taillamp", sx * W * 0.34 - 0.16, sx * W * 0.34 + 0.16, L / 2 - 0.02,
             L / 2 + 0.01, 0.66, 0.78, "rust_d", p)
    xbox("Grille", -W * 0.18, W * 0.18, -L / 2 - 0.035, -L / 2 + 0.01, 0.50, 0.72,
         "cc_d", p)
    xbox("BumperR", -W / 2 + 0.05, W / 2 - 0.05, L / 2 - 0.02, L / 2 + 0.07, 0.30,
         0.46, "steel_d", p)
    i0 = len(p)
    xbox("BumperF", -W / 2 + 0.05, W / 2 - 0.05, -0.07, 0.02, -0.08, 0.08, "steel_d", p)
    spin(p, i0, 0, rnd.choice((0, 0, 14)), 0)
    _move(p, i0, dy=-L / 2, dz=0.38)
    if hood_open if hood_open is not None else rnd.random() < 0.3:
        xbox("EngineBay", -W / 2 + 0.12, W / 2 - 0.12, -L / 2 + 0.3, -L * 0.21,
             0.80, 0.83, "void", p)
        plank("Hood", (0.0, -L * 0.21, 0.88), (0.0, -L * 0.21 - 0.4, 1.55), W - 0.15,
              0.03, paint, p, up=(0, 0, 1))
    # колёса: спущенные; снятое — только тормозной диск на кирпичах
    wheels = [(sx, sy) for sx in (-1, 1) for sy in (-1, 1)]
    gone = set(rnd.sample(wheels, missing)) if missing else set()
    for sx, sy in wheels:
        wx, wy = sx * (W / 2 - 0.08), sy * L * 0.31
        if (sx, sy) in gone:
            cyl_at("Hub", 0.15, 0.1, wx, wy, 0.22, "rust_d", p, verts=8, rot=(0, 90, 0))
            xbox("Brick", wx - 0.15, wx + 0.15, wy - 0.12, wy + 0.12, 0.0, 0.16,
                 "brick", p)
            continue
        cyl_at("Tire", 0.31, 0.22, wx, wy, 0.27, "rubber", p, verts=10, rot=(0, 90, 0))
        cyl_at("Rim", 0.17, 0.235, wx, wy, 0.27, "steel_d", p, verts=8, rot=(0, 90, 0))
    # Осел на снятый угол. Знаки проверены по картинке: с (+sy, -sx)
    # машина ПОДНИМАЛАСЬ на угол без колеса. Поворот по X на +a задирает
    # точки с y > 0, по Y на +a опускает точки с x > 0.
    if gone:
        sx, sy = next(iter(gone))
        spin(p, i_car, -sy * 2.5, sx * 3.0, 0, (0.0, 0.0, 0.0))
    for k in range(6 if grass else 0):
        a = rnd.uniform(0, 2 * pi)
        grass_tuft(p, rnd.choice((-1, 1)) * (W / 2 + rnd.uniform(0.0, 0.3)),
                   rnd.uniform(-L / 2, L / 2), 0.0, s=rnd.uniform(1.0, 1.6),
                   seed=seed + 70 + k)
    blob("RoofDust", 0.0, L * 0.05, rz + 0.01, W * 0.3, L * 0.12, 0.03, "dirt", p,
         seed=seed + 5, jit=0.1, flat=0.6)
    ground_parts(p, i_car)
    return p


def car_flipped(p, seed=0):
    """Машина на крыше: крыша смята, колёса в небо."""
    # Трава не строится: она росла у колёс и после переворота торчала
    # из днища вверх. Крыша смята сильнее — перевёрнутая машина лежит на
    # ней, а с несмятой кабиной она стояла как на подставке.
    i0 = len(p)
    car_wreck(p, seed=seed, crush=0.46, missing=0, hood_open=False, grass=False)
    spin(p, i0, 0, 180 + 6, 0, (0, 0, 0.7))
    ground_parts(p, i0)
    rnd = random.Random(seed)
    for k in range(5):
        grass_tuft(p, rnd.choice((-1, 1)) * rnd.uniform(0.9, 1.3),
                   rnd.uniform(-2.0, 2.0), 0.0, s=rnd.uniform(1.0, 1.5),
                   seed=seed + 90 + k)
    return p


def pickup_wreck(p, L=5.2, W=1.95, seed=0, paint=None):
    """Пикап: кабина и кузов-корыто, задний борт откинут, в кузове хлам."""
    rnd = random.Random(seed)
    paint = paint or rnd.choice(("car_g", "car_b", "car_r", "car_y"))
    cab_end = L * 0.10
    prof = [(-L / 2, 0.36), (-L / 2 - 0.03, 0.70), (-L / 2 + 0.35, 0.95),
            (-L * 0.18, 1.02), (-L * 0.08, 1.62), (cab_end - 0.05, 1.62),
            (cab_end, 1.0), (cab_end, 0.36)]
    i_car = len(p)
    extrude_yz("Cab", prof, -W / 2, W / 2, paint, p)
    for sx in (-1, 1):
        plate_yz("SideWin", [(-L * 0.16, 1.06), (-L * 0.07 + 0.04, 1.55),
                             (cab_end - 0.12, 1.55), (cab_end - 0.12, 1.06)],
                 sx * W / 2 + (0.0 if sx > 0 else -0.006), 0.006, "void", p)
    plank("Screen", (0.0, -L * 0.18 + 0.03, 1.03), (0.0, -L * 0.08, 1.6), W - 0.22,
          0.012, "void", p, up=(0, 0, 1))
    # кузов
    xbox("BedFloor", -W / 2, W / 2, cab_end, L / 2, 0.36, 0.62, paint, p)
    # Борта с ржавой кромкой: одного цвета с кабиной тонкий борт сливался
    # с ней, и дальний край кузова читался торчащим «плавником».
    for xa_, xb_ in ((-W / 2, -W / 2 + 0.10), (W / 2 - 0.10, W / 2)):
        xbox("BedSide", xa_, xb_, cab_end, L / 2, 0.62, 1.0, paint, p)
        xbox("BedRail", xa_ - 0.01, xb_ + 0.01, cab_end, L / 2, 1.0, 1.06, "rust_d", p)
    xbox("BedInside", -W / 2 + 0.1, W / 2 - 0.1, cab_end + 0.08, L / 2, 0.62, 0.63,
         "rust_d", p)
    xbox("BedFront", -W / 2, W / 2, cab_end, cab_end + 0.08, 0.62, 1.05, paint, p)
    i0 = len(p)
    xbox("Tailgate", -W / 2 + 0.05, W / 2 - 0.05, 0.0, 0.45, -0.04, 0.04, paint, p)
    spin(p, i0, 8, 0, 0)
    _move(p, i0, dy=L / 2, dz=0.6)
    tire(p, 0.2, L * 0.3, 0.62, seed=seed, lying=True)
    for k in range(3):
        blob("Junk", rnd.uniform(-0.5, 0.5), rnd.uniform(cab_end + 0.4, L / 2 - 0.4), 0.8,
             0.28, 0.24, 0.2, rnd.choice(("tarp_b", "cloth", "bag")), p, seed=seed + k)
    for sx in (-1, 1):
        xbox("Headlamp", sx * W * 0.32 - 0.18, sx * W * 0.32 + 0.18, -L / 2 - 0.035,
             -L / 2 + 0.01, 0.72, 0.84, "void", p)
    xbox("Grille", -W * 0.24, W * 0.24, -L / 2 - 0.04, -L / 2 + 0.01, 0.48, 0.80,
         "steel_d", p)
    for sx in (-1, 1):
        for wy in (-L * 0.32, L * 0.30):
            cyl_at("Tire", 0.36, 0.26, sx * (W / 2 - 0.08), wy, 0.30, "rubber", p,
                   verts=10, rot=(0, 90, 0))
            cyl_at("Rim", 0.2, 0.275, sx * (W / 2 - 0.08), wy, 0.30, "steel_d", p,
                   verts=8, rot=(0, 90, 0))
    for k in range(3):
        yc, zc = rnd.uniform(-L * 0.4, L * 0.4), rnd.uniform(0.45, 0.85)
        sx = rnd.choice((-1, 1))
        plate_yz("RustSpot", [(yc - 0.3, zc), (yc, zc - 0.15), (yc + 0.32, zc),
                              (yc, zc + 0.14)],
                 sx * W / 2 + (0.0 if sx > 0 else -0.005), 0.005, "rust", p)
    spin(p, i_car, 0, 2.0, 0, (0, 0, 0))
    ground_parts(p, i_car)
    return p


def bus_wreck(p, L=10.5, W=2.5, H=2.95, seed=0):
    """Школьный автобус: длинный короб, ряды выбитых окон, ржавчина,
    спущенные колёса. Самый узнаваемый силуэт брошенного шоссе."""
    rnd = random.Random(seed)
    prof = [(-L / 2, 0.42), (-L / 2, 1.2), (-L / 2 + 0.25, 1.45),
            (-L / 2 + 0.55, 2.62), (-L / 2 + 0.9, H), (L / 2 - 0.15, H),
            (L / 2, H - 0.25), (L / 2, 0.42)]
    i_car = len(p)
    extrude_yz("BusBody", prof, -W / 2, W / 2, "bus_y", p)
    xbox("BusRoof", -W / 2 + 0.12, W / 2 - 0.12, -L / 2 + 1.0, L / 2 - 0.2, H, H + 0.06,
         "pl_w", p)
    nwin = 9
    for sx in (-1, 1):
        xx = sx * W / 2 + (0.0 if sx > 0 else -0.006)
        plate_yz("Stripe", [(-L / 2 + 0.3, 1.18), (L / 2, 1.18), (L / 2, 1.26),
                            (-L / 2 + 0.3, 1.26)], xx, 0.006, "void", p)
        for k in range(nwin):
            y0 = -L / 2 + 1.6 + k * (L - 2.0) / nwin
            y1 = y0 + (L - 2.0) / nwin - 0.14
            if sx > 0 and k == 0:
                continue                     # дверь
            mat = "void" if rnd.random() < 0.75 else "glass"
            plate_yz("BusWin", [(y0, 1.55), (y1, 1.55), (y1, 2.45), (y0, 2.45)], xx,
                     0.006, mat, p)
        for k in range(rnd.randint(3, 5)):
            yc, zc = rnd.uniform(-L * 0.45, L * 0.45), rnd.uniform(0.6, 1.1)
            rw = rnd.uniform(0.3, 0.8)
            plate_yz("RustSpot", [(yc - rw, zc), (yc - rw * 0.2, zc - 0.25),
                                  (yc + rw, zc - 0.1), (yc + rw * 0.4, zc + 0.3)],
                     xx + (0.006 if sx > 0 else -0.006), 0.005,
                     rnd.choice(("rust", "rust_d", "rust_l")), p)
    xbox("BusDoor", W / 2, W / 2 + 0.01, -L / 2 + 1.55, -L / 2 + 2.45, 0.45, 2.5,
         "void", p)
    plank("BusScreen", (0.0, -L / 2 + 0.27, 1.5), (0.0, -L / 2 + 0.55, 2.55),
          W - 0.2, 0.015, "void", p, up=(0, 0, 1))
    xbox("BusBumper", -W / 2, W / 2, -L / 2 - 0.12, -L / 2, 0.42, 0.66, "rubber", p)
    for sx in (-1, 1):
        xbox("BusLamp", sx * W * 0.36 - 0.14, sx * W * 0.36 + 0.14, -L / 2 - 0.02,
             -L / 2 + 0.005, 0.9, 1.05, "void", p)
        for wy in (-L * 0.30, L * 0.28):
            cyl_at("Tire", 0.48, 0.3, sx * (W / 2 - 0.12), wy, 0.40, "rubber", p,
                   verts=10, rot=(0, 90, 0))
            cyl_at("Rim", 0.26, 0.315, sx * (W / 2 - 0.12), wy, 0.40, "steel_d", p,
                   verts=8, rot=(0, 90, 0))
    for k in range(10):
        grass_tuft(p, rnd.choice((-1, 1)) * (W / 2 + rnd.uniform(0.0, 0.4)),
                   rnd.uniform(-L / 2, L / 2), 0.0, s=rnd.uniform(1.2, 1.9),
                   seed=seed + 80 + k)
    spin(p, i_car, 1.6, -1.8, 0, (0, 0, 0))
    ground_parts(p, i_car)
    return p


# ================================================================ демо-сцена

_CACHE = {}


def spawn(name):
    """Экземпляр ассета: первый строится, дальше копии ОБЩЕГО меша.

    Пересборка на каждое размещение вешала бы кнопку «Generate» в
    аддоне на десятки минут (проверено на киберпанке).
    """
    src = _CACHE.get(name)
    try:
        if src is not None:
            src.name
    except ReferenceError:
        src = None
    if src is None:
        src = build_one(name)
        _CACHE[name] = src
        return src
    ob = src.copy()
    bpy.context.collection.objects.link(ob)
    return ob


def _put(name, x, y, rot=0.0, dz=0.0, s=1.0):
    ob = spawn(name)
    ob.rotation_euler = (0, 0, radians(rot))
    ob.location = (x, y, dz)
    if s != 1.0:
        ob.scale = (s, s, s)
    return ob


def _backdrop_ruin(p, W, D, H, seed=0):
    """Дешёвая фоновая руина со ступенчатым силуэтом.

    Корпус собран из ЧЕТЫРЁХ частей разной высоты, одна обрушена почти до
    земли. Первая версия была коробкой с мелкими уступами на крыше: сверху
    и издали она читалась целой многоэтажкой, и горизонт выглядел живым
    городом. Разрушение должно быть видно силуэтом, а не деталью.
    """
    rnd = random.Random(seed)
    q = []
    mat = rnd.choice(("cc", "cc_d", "cc_raw", "cc", "cc_d", "brick_d"))
    hs = [H * rnd.uniform(0.62, 1.0) for _ in range(4)]
    for k in rnd.sample(range(4), rnd.choice((1, 2, 2))):
        hs[k] = H * rnd.uniform(0.16, 0.42)
    quads = ((-W / 2, 0.0, -D / 2, 0.0), (0.0, W / 2, -D / 2, 0.0),
             (-W / 2, 0.0, 0.0, D / 2), (0.0, W / 2, 0.0, D / 2))
    for (x0, x1, y0, y1), h in zip(quads, hs):
        xbox("BdPart", x0, x1, y0, y1, 0.0, h, mat, q)
        # торцы перекрытий и обломки колонн по рваному верху
        for k in range(rnd.randint(1, 3)):
            cx, cy = rnd.uniform(x0 + 0.4, x1 - 0.4), rnd.uniform(y0 + 0.4, y1 - 0.4)
            xbox("BdCol", cx - 0.3, cx + 0.3, cy - 0.3, cy + 0.3, h,
                 h + rnd.uniform(1.0, 3.5), "cc", q)
        if rnd.random() < 0.6:
            sx = rnd.choice((-1, 1))
            ex = x1 if sx > 0 else x0
            xbox("BdSlab", min(ex, ex + sx * 1.6), max(ex, ex + sx * 1.6), y0 + 0.5,
                 y1 - 0.5, h - 0.35, h, "cc_d", q)
    # окна-провалы на двух гранях, по высоте своей части
    for sgn in (-1, 1):
        y_face = sgn * D / 2
        for (x0, x1, y0, y1), h in zip(quads, hs):
            if (sgn < 0) != (y0 < 0):
                continue
            cols = max(1, int((x1 - x0) / 2.8))
            rows = max(1, int((h - 2.0) / 3.2))
            for cx in range(cols):
                for cz in range(rows):
                    if rnd.random() < 0.35:
                        continue
                    px = x0 + (x1 - x0) * (cx + 0.5) / cols
                    pz = 1.6 + cz * 3.2
                    xbox("BdWin", px - 0.7, px + 0.7,
                         y_face - 0.05 * (sgn < 0), y_face + 0.05 * (sgn > 0),
                         pz, pz + 1.3, "void", q)
            # Пробоина на два этажа и два пролёта — издали она говорит
            # «разрушено» сильнее любого рваного верха: регулярная сетка
            # окон без неё читалась целой многоэтажкой.
            if h > 9.0 and rnd.random() < 0.7:
                hw = min((x1 - x0) * 0.45, 3.4)
                hx = rnd.uniform(x0 + hw, x1 - hw)
                hz = rnd.uniform(3.0, max(3.5, h - 7.0))
                xbox("BdHole", hx - hw, hx + hw,
                     y_face - 0.07 * (sgn < 0), y_face + 0.07 * (sgn > 0),
                     hz, hz + rnd.uniform(4.5, 6.5), "void", q)
    ob = lc.join(q, "BackdropRuin")
    lc.recalc_normals(ob)
    lc.shade(ob, 22)
    p.append(ob)
    return ob


_BD_POOL = []


def backdrop_pool(n=9, seed=0):
    """Девять прототипов фоновых руин; дальше ставятся копии.

    Прототип ОТВЯЗЫВАЕТСЯ от сцены. На киберпанке он оставался в начале
    координат, и девять башен стояли посреди центрального проспекта —
    это ушло в проданный пак, пришлось перевыпускать файлы.
    """
    rnd = random.Random(seed)
    _BD_POOL.clear()
    for i in range(n):
        q = []
        ob = _backdrop_ruin(q, rnd.uniform(12.0, 20.0), rnd.uniform(11.0, 18.0),
                            rnd.uniform(18.0, 60.0), seed=seed * 13 + i)
        for coll in list(ob.users_collection):
            coll.objects.unlink(ob)
        _BD_POOL.append(ob)
    return _BD_POOL


def backdrop_at(p, x, y, hscale=1.0, seed=0, sxy=None):
    if not _BD_POOL:
        backdrop_pool(seed=seed)
    rnd = random.Random(seed)
    src = _BD_POOL[rnd.randrange(len(_BD_POOL))]
    try:
        src.name
    except ReferenceError:
        backdrop_pool(seed=seed)
        src = _BD_POOL[rnd.randrange(len(_BD_POOL))]
    ob = src.copy()
    bpy.context.collection.objects.link(ob)
    ob.location = (x, y, 0.0)
    ob.rotation_euler = (0, 0, radians(rnd.choice((0, 90, 180, 270))))
    sxy = sxy if sxy is not None else rnd.uniform(0.85, 1.2)
    ob.scale = (sxy, sxy, max(0.4, hscale))
    p.append(ob)
    return ob


# Габарит зданий в СОБСТВЕННЫХ осях: (вдоль фасада по X, глубина по Y).
# Фасад у всех смотрит на -Y. В сцене здание разворачивается фасадом к
# проспекту, и вдоль улицы идёт его X — то есть W.
FOOT = {"ruin_apartment": (16.8, 10.2), "ruin_tower": (16.0, 14.0),
        "ruin_office": (18.0, 12.0), "ruin_house": (9.0, 9.4),
        "ruin_shop": (10.0, 8.0), "ruin_shell": (12.0, 9.0),
        "ruin_warehouse": (20.0, 13.0), "ruin_parking": (27.2, 16.0)}


def district(avenues=3, crossings=2, spacing=4, length=9, overhang=6,
             buildings=True, fill=1.0, wrecks=26, junk=150, trees=46,
             bushes=60, checkpoint=True, camp=True, landmarks=True,
             poles=True, backdrop=True, backdrop_rings=6, wasteland=True,
             roads=True, lights=True, haze=True, seed=11, cams=None,
             cross_step=4, yards=True, camp_y=None):
    """Разрушенный район на сетке улиц. Общий код демо-сцены и аддона.

    Все дорожные плитки лежат на ОДНОЙ глобальной сетке с центрами на
    кратных 12 м, а проспекты и поперечные улицы привязаны к ней. Первая
    версия считала центры от длины полотна: при чётном числе плиток
    (192 м = 16 штук) центры попадали на 6, 18, 30..., а улицы стояли
    на 36. Плитка перекрёстка не ставилась нигде, поперечная улица
    ложилась внахлёст на проспект, и бордюры проспекта перегораживали
    её поперёк. Та же ловушка, что и в киберпанке, только с другой
    стороны.
    """
    rnd = random.Random(seed)
    made = []
    g = made
    TILE = 12.0
    # С окраиной улицы района продолжаются её дорогами, а не «хвостами»
    # плиток, обрывающимися в песок.
    if backdrop:
        overhang = 0
    SIDE = TILE / 2 + 3.2
    STEP = spacing * TILE
    LEN = length * TILE

    def snap(v):
        return round(v / TILE) * TILE

    AVEN = [snap((i - (avenues - 1) / 2.0) * STEP) for i in range(avenues)]
    CROSS = ([snap((i - (crossings - 1) / 2.0) * cross_step * TILE)
              for i in range(crossings)] if crossings else [])
    KY = int(round((LEN / 2 + overhang * TILE) / TILE))
    KX = int(round(((max(AVEN) - min(AVEN)) / 2 + overhang * TILE) / TILE))
    xmax = (max(AVEN) - min(AVEN)) / 2

    def put(name, x, y, rot=0.0, dz=0.0, s=1.0):
        ob = _put(name, x, y, rot, dz, s)
        made.append(ob)
        return ob

    # Земля почти до горизонта: на краю квадрата 1 км вьюпорт показывал
    # обрыв и серую сетку Blender за ним.
    # С окраиной земля опущена на 0.6 м. Когда она лежала на 5-6 см ниже
    # асфальта и площадок, вьюпорт на 700-1000 м (весь город в кадре)
    # различал глубину шагами по 5-8 см, и дороги при каждом движении
    # мыши мерцали и пропадали. Сдвигом границы отсечения это не лечится
    # до конца — лечится зазором. Всё, что стоит на пустырях за городом,
    # опущено вместе с землёй; внутри города щелей до земли нет.
    GZ = -0.60 if backdrop else -0.02
    box("Ground", -3000, 3000, -3000, 3000, GZ - 0.40, GZ, "dirt", g)
    keep_clear = []                       # точки, куда фон не ставится

    if roads:
        for ax in AVEN:
            for k in range(-KY, KY + 1):
                y = k * TILE
                is_x = any(abs(y - cy) < 0.5 for cy in CROSS)
                if is_x:
                    put("road_cross", ax, y)
                else:
                    put("road_damaged" if rnd.random() < 0.12 else "road_tile", ax, y,
                        rot=rnd.choice((0.0, 180.0)))
                if not is_x and abs(y) < LEN / 2 + TILE:
                    for sx in (-1, 1):
                        put("sidewalk_tile", ax + sx * (TILE / 2 + 1.6), y,
                            rot=0.0 if sx > 0 else 180.0)
        for cy in CROSS:
            for k in range(-KX, KX + 1):
                x = k * TILE
                if any(abs(x - a) < 0.5 for a in AVEN):
                    continue
                put("road_tile", x, cy, rot=90.0)
                if abs(x) < xmax + STEP / 2:
                    for sy in (-1, 1):
                        put("sidewalk_tile", x, cy + sy * (TILE / 2 + 1.6),
                            rot=90.0 if sy > 0 else 270.0)

    # --- застройка фасадом к проспекту; глубокие корпуса — только на
    #     внешних сторонах крайних проспектов
    inner = ["ruin_apartment", "ruin_shop", "ruin_office", "ruin_house",
             "ruin_shell", "ruin_tower", "ruin_apartment", "ruin_house",
             "ruin_shop", "ruin_office", "ruin_shell"]
    outer = ["ruin_warehouse", "ruin_parking", "ruin_apartment", "ruin_tower",
             "ruin_warehouse", "ruin_shell"]
    # глубина, которую выдерживает внутренняя сторона квартала
    inner_depth = STEP / 2 - SIDE - 1.2
    if buildings:
        k = 0
        for ax in AVEN:
            for sx in (-1, 1):
                is_outer = (ax == AVEN[0] and sx < 0) or (ax == AVEN[-1] and sx > 0)
                plan = outer if is_outer else inner
                y = -LEN / 2 + 3.0
                while y < LEN / 2 - 6.0:
                    name = plan[k % len(plan)]
                    k += 1
                    W, D = FOOT[name]
                    if not is_outer and D > inner_depth:
                        continue
                    if rnd.random() > fill:
                        y += rnd.uniform(5.0, 10.0)
                        continue
                    if any(y < cy + TILE / 2 + 3.5 and y + W > cy - TILE / 2 - 3.5
                           for cy in CROSS):
                        y += 6.0
                        continue
                    if y + W > LEN / 2 + 2.0:
                        break
                    xc = ax + sx * (SIDE + D / 2 + 0.6)
                    # Фасад (-Y) к проспекту: запад смотрит на +X (+90),
                    # восток на -X (-90).
                    put(name, xc, y + W / 2, rot=90.0 if sx < 0 else -90.0)
                    gap = rnd.uniform(1.5, 5.0)
                    if gap > 3.2:
                        put(rnd.choice(("tree_overgrown", "dead_tree", "bush")),
                            ax + sx * (SIDE + 4.5), y + W + gap / 2,
                            rot=rnd.uniform(0, 360))
                    y += W + gap

    # Дворы: середина квартала между соседними проспектами. Дома стоят
    # только вдоль улиц, и без заполнения сверху видно пустой песок —
    # кварталы читаются кольцами домов вокруг пустыря.
    if yards and buildings:
        for a0, a1 in zip(AVEN[:-1], AVEN[1:]):
            xc = (a0 + a1) / 2.0
            y = -LEN / 2 + 10.0
            while y < LEN / 2 - 8.0:
                if any(abs(y - cy) < TILE / 2 + 6.0 for cy in CROSS):
                    y += 8.0
                    continue
                # Во дворах только завалы и зелень. Низкие фоновые коробки
                # здесь читались с воздуха ЦЕЛЫМИ серыми домами, а в кадре
                # лагеря одна встала глухой стеной без окон.
                r = rnd.random()
                if r < 0.5:
                    put("rubble_pile", xc + rnd.uniform(-3, 3), y,
                        rot=rnd.uniform(0, 360), s=rnd.uniform(0.9, 1.5))
                else:
                    put("tree_overgrown", xc + rnd.uniform(-3, 3), y,
                        rot=rnd.uniform(0, 360), s=rnd.uniform(0.9, 1.4))
                for k in range(3):
                    put(rnd.choice(("bush", "grass_clump", "bush", "dead_tree")),
                        xc + rnd.uniform(-7, 7), y + rnd.uniform(-6, 6),
                        rot=rnd.uniform(0, 360), s=rnd.uniform(0.8, 1.3))
                ngon_flat("Yard", xc + rnd.uniform(-2, 2), y, 0.065, rnd.uniform(5, 8),
                          rnd.choice(("grass_y", "moss", "grass")), g,
                          seed=seed + int(y), n=8)
                y += rnd.uniform(14.0, 20.0)

    # Мощёные кварталы: бетонная площадка под домами и дворами, с травой
    # в трещинах. Верх 3 см над землёй — иначе на расстоянии площадка
    # мерцает вперемешку с землёй.
    if buildings:
        edges = [-LEN / 2 - 2.0] + sorted(CROSS) + [LEN / 2 + 2.0]
        ext = (STEP - 6.0) if backdrop else (SIDE + 24.0)
        xs = [AVEN[0] - ext] + list(AVEN) + [AVEN[-1] + ext]
        for xa, xb in zip(xs[:-1], xs[1:]):
            lx0 = xa + (SIDE if xa in AVEN else 0.0)
            lx1 = xb - (SIDE if xb in AVEN else 0.0)
            for ya, yb in zip(edges[:-1], edges[1:]):
                ly0 = ya + (SIDE if ya in CROSS else 0.0)
                ly1 = yb - (SIDE if yb in CROSS else 0.0)
                if lx1 - lx0 < 4 or ly1 - ly0 < 4:
                    continue
                xbox("Lot", lx0, lx1, ly0, ly1, GZ, 0.03, "lot", g)
                for k in range(int((lx1 - lx0) * (ly1 - ly0) / 160) + 2):
                    ngon_flat("LotGrass", rnd.uniform(lx0 + 1, lx1 - 1),
                              rnd.uniform(ly0 + 1, ly1 - 1), 0.06,
                              rnd.uniform(1.2, 3.5),
                              rnd.choice(("grass_y", "moss", "grass", "dirt")),
                              g, seed=seed + k + int(lx0 * 3 + ly0), n=7)

    north = (camp_y if camp_y is not None
             else (max(CROSS) if CROSS else LEN / 2 - 12.0))
    south = min(CROSS) if CROSS else -LEN / 2 + 12.0
    mid = AVEN[len(AVEN) // 2]
    STEPY = cross_step * TILE
    yref = max(CROSS) if CROSS else 0.0
    if landmarks:
        # Ориентиры — в центрах кварталов окраины, а не впритык к домам
        # района: там им не на кого налезть.
        wt = (AVEN[-1] + STEP * 1.5, (CROSS[len(CROSS) // 2] if CROSS else 0.0)
              + STEPY * 0.5)
        gs = (AVEN[0] - STEP * 1.5, yref - STEPY * 0.5)
        bb = (mid + STEP * 0.5, yref + STEPY * 0.5)
        put("water_tower", wt[0], wt[1], rot=20.0)
        put("ruin_gas_station", gs[0], gs[1], rot=90.0)
        put("billboard_ruined", bb[0], bb[1], rot=-90.0)
        keep_clear += [(wt[0], wt[1], 16.0), (gs[0], gs[1], 20.0),
                       (bb[0], bb[1], 10.0)]

    cpy = north - 10.0
    if checkpoint:
        for x in (-4.2, 0.0):
            put("barricade_sandbags", mid + x - 0.5, cpy, rot=180.0)
        put("jersey_barrier", mid + 4.0, cpy + 0.5, rot=90.0)
        put("jersey_barrier", mid + 3.4, cpy - 1.6, rot=70.0)
        put("scrap_wall", mid - 2.0, cpy + 4.0, rot=0.0)
        put("scrap_wall", mid + 2.6, cpy + 4.2, rot=6.0)
        put("watchtower", mid + SIDE - 1.2, cpy + 2.0, rot=-90.0)
        put("fire_barrel", mid - 1.6, cpy + 2.0)
        put("fire_barrel", mid + 3.1, cpy + 2.5)
        put("pickup_wreck", mid - 4.0, cpy + 8.0, rot=78.0)
        put("barricade_planks", mid - SIDE + 1.0, cpy + 2.0, rot=-90.0)
    if camp:
        for x, y, r in ((-3.0, north - 2.0, 20), (3.5, north + 1.5, -35),
                        (-6.5, north + 3.0, 80)):
            put("tent", mid + x, y, rot=r)
        put("campfire", mid + 0.5, north - 0.5)
        put("scrap_shack", mid + 8.5, north + 5.0, rot=-20.0)
        put("barrel_group", mid + 6.0, north - 3.5)
        put("crate_wood", mid - 8.0, north - 1.0, rot=15.0)
        put("tire_stack", mid + 7.5, north - 6.0)

    def busy(ax, yy, pad):
        if any(abs(yy - cy) < pad for cy in CROSS):
            return True
        return (checkpoint or camp) and ax == mid and yy > cpy - 14.0 and yy < north + 10

    cars = ["car_wreck", "car_wreck", "car_flipped", "pickup_wreck", "car_wreck"]
    for i in range(wrecks):
        ax = rnd.choice(AVEN)
        yy = rnd.uniform(-LEN / 2 - 30, LEN / 2 + 30)
        if busy(ax, yy, 8.0):
            continue
        lane = rnd.choice((-1, 1))
        put(rnd.choice(cars), ax + lane * rnd.uniform(1.3, 3.8), yy,
            rot=(0.0 if lane > 0 else 180.0) + rnd.uniform(-35, 35))
    if wrecks:
        put("bus_wreck", mid - 2.0, -8.0, rot=24.0)
        if len(AVEN) > 1:
            put("bus_wreck", AVEN[0] + 1.5, 20.0, rot=-12.0)
        if CROSS:
            put("car_flipped", mid + 3.0, south + 2.5, rot=50.0)

    stuff = ["rubble_small", "rubble_small", "trash_bags", "dumpster_rusty",
             "barrel", "tire_stack", "crate_wood", "concrete_slab", "jersey_barrier",
             "grass_clump", "grass_clump", "bush", "lamp_bent", "sign_bent",
             "fence_chain", "rubble_pile"]
    for i in range(junk):
        ax = rnd.choice(AVEN)
        sx = rnd.choice((-1, 1))
        yy = rnd.uniform(-LEN / 2, LEN / 2)
        if busy(ax, yy, 8.0):
            continue
        put(rnd.choice(stuff), ax + sx * (TILE / 2 + rnd.uniform(0.6, 2.9)), yy,
            rot=rnd.uniform(0, 360), dz=0.12)
    for i in range(junk // 5):
        put("grass_clump", rnd.choice(AVEN) + rnd.uniform(-5, 5),
            rnd.uniform(-LEN / 2 - 36, LEN / 2 + 36), rot=rnd.uniform(0, 360),
            dz=0.04)
    for i in range(trees):
        ax = rnd.choice(AVEN)
        sx = rnd.choice((-1, 1))
        yy = rnd.uniform(-LEN / 2 - 20, LEN / 2 + 20)
        if busy(ax, yy, 7.0):
            continue
        put("tree_overgrown" if rnd.random() < 0.7 else "dead_tree",
            ax + sx * (TILE / 2 + rnd.uniform(1.0, 2.6)), yy,
            rot=rnd.uniform(0, 360), dz=0.12, s=rnd.uniform(0.75, 1.25))
    for i in range(bushes):
        ax = rnd.choice(AVEN)
        put("bush", ax + rnd.choice((-1, 1)) * rnd.uniform(4.5, 8.5),
            rnd.uniform(-LEN / 2 - 20, LEN / 2 + 20), rot=rnd.uniform(0, 360),
            dz=0.05, s=rnd.uniform(0.6, 1.3))
    if poles:
        for yy in (-50.0, -26.0, -2.0, 22.0):
            if abs(yy) < LEN / 2:
                put("power_pole", mid - TILE / 2 - 2.2, yy, rot=rnd.uniform(-15, 15))

    def in_view_corridor(x, y, pad=26.0):
        for (cx, cy_, cz), (tx, ty, tz), lens in (cams or []):
            if cz < 20.0:
                continue                 # уличные камеры фон не загораживает
            dx, dy = tx - cx, ty - cy_
            L2 = dx * dx + dy * dy
            t = max(0.0, min(1.0, ((x - cx) * dx + (y - cy_) * dy) / L2))
            if hypot(x - (cx + dx * t), y - (cy_ + dy * t)) < pad + 30.0 * (1 - t):
                return True
        return False

    # ================================================== окраина города
    # Улицы НЕ обрываются на краю района. Первая версия ставила вокруг
    # россыпь фоновых руин по своей сетке 36 м — без единой дороги к ним,
    # и сверху город выглядел пятном асфальта в поле отдельных коробок.
    # Здесь та же сетка района (STEP по X, STEPY по Y) продолжается до
    # края города: улицы района — настоящими плитками, новые улицы —
    # дешёвыми полосами асфальта, а руины стоят КВАРТАЛАМИ между ними.
    env_x = (AVEN[0] - SIDE - 20.0, AVEN[-1] + SIDE + 20.0)
    env_y = (-LEN / 2 - 4.0, LEN / 2 + 4.0)
    Rc = max(AVEN[-1], (CROSS[-1] if CROSS else 0.0), LEN / 2) + backdrop_rings * STEP
    if backdrop:
        def first_out(edge, base, step):
            v = base
            while v < edge:
                v += step
            return v
        x_out = first_out(env_x[1] + 6.0, AVEN[-1], STEP)
        y_hi = first_out(env_y[1] + 6.0, CROSS[-1] if CROSS else 0.0, STEPY)
        y_lo = -first_out(-env_y[0] + 6.0, -(CROSS[0] if CROSS else 0.0), STEPY)
        xl = sorted(set(AVEN + [x_out + k * STEP for k in range(backdrop_rings + 1)]
                        + [-(x_out + k * STEP) for k in range(backdrop_rings + 1)]))
        yl = sorted(set(CROSS + [y_hi + k * STEPY for k in range(backdrop_rings + 2)]
                        + [y_lo - k * STEPY for k in range(backdrop_rings + 2)]))
        xl = [x for x in xl if abs(x) <= Rc + 1]
        yl = [y for y in yl if abs(y) <= Rc + 1]
        core_x_tiles = (min(AVEN) - 6.0, max(AVEN) + 6.0)
        KYc = int(round((LEN / 2) / TILE)) * TILE
        fr = []                                    # полосы — в один объект

        def inside(x, y, pad=0.0):
            return hypot(x, y) <= Rc + pad

        # 1) улицы района продолжаются плитками
        for ax in AVEN:
            for y in (k * TILE for k in range(-int(Rc / TILE) - 1, int(Rc / TILE) + 2)):
                if abs(y) <= KYc or not inside(ax, y, 6.0):
                    continue
                if any(abs(y - yy) < 0.5 for yy in yl):
                    put("road_cross", ax, y)
                elif any(abs(y - yy) < 6.5 for yy in yl):
                    continue
                else:
                    put("road_damaged" if rnd.random() < 0.10 else "road_tile", ax, y,
                        rot=rnd.choice((0.0, 180.0)))
        for cy in CROSS:
            for x in (k * TILE for k in range(-int(Rc / TILE) - 1, int(Rc / TILE) + 2)):
                # Район кладёт плитки поперечной улицы до последнего
                # проспекта, продолжение — сразу за ним. С запасом в одну
                # плитку здесь была дыра: плитку на 108 м не ставил никто.
                if min(AVEN) <= x <= max(AVEN) or not inside(x, cy, 6.0):
                    continue
                if any(abs(x - xx) < 0.5 for xx in xl):
                    put("road_cross", x, cy)
                elif any(abs(x - xx) < 6.5 for xx in xl):
                    continue
                else:
                    put("road_tile", x, cy, rot=90.0)
                    # между площадками района и дорогой — тротуар, иначе
                    # полоса в 3.2 м открывала опущенную землю
                    if abs(x) < x_out - 6.0:
                        for sy in (-1, 1):
                            put("sidewalk_tile", x, cy + sy * (TILE / 2 + 1.6),
                                rot=90.0 if sy > 0 else 270.0)

        # 2) новые улицы окраины — полосы между перекрёстками
        def strip(x0, x1, y0, y1, along_y):
            xbox("FarRoad", x0, x1, y0, y1, GZ, 0.04, "asph", fr)
            if along_y:
                for xk in (x0, x1 - 0.22):
                    xbox("FarKerb", xk, xk + 0.22, y0, y1, 0.0, 0.17, "cc_l", fr)
                y = y0 + 1.0
                while y < y1 - 2.5:
                    if rnd.random() > 0.35:
                        xc = (x0 + x1) / 2
                        xbox("FarDash", xc - 0.08, xc + 0.08, y, y + 2.2, 0.04, 0.046,
                             "mark_y", fr)
                    y += 6.0
            else:
                for yk in (y0, y1 - 0.22):
                    xbox("FarKerb", x0, x1, yk, yk + 0.22, 0.0, 0.17, "cc_l", fr)
                x = x0 + 1.0
                while x < x1 - 2.5:
                    if rnd.random() > 0.35:
                        yc = (y0 + y1) / 2
                        xbox("FarDash", x, x + 2.2, yc - 0.08, yc + 0.08, 0.04, 0.046,
                             "mark_y", fr)
                    x += 6.0

        for x in xl:
            if x in AVEN:
                continue
            for ya, yb in zip(yl[:-1], yl[1:]):
                if inside(x, (ya + yb) / 2, 6.0):
                    strip(x - 6.0, x + 6.0, ya + 6.0, yb - 6.0, True)
        for y in yl:
            if y in CROSS:
                continue
            for xa, xb in zip(xl[:-1], xl[1:]):
                if inside((xa + xb) / 2, y, 6.0):
                    strip(xa + 6.0, xb - 6.0, y - 6.0, y + 6.0, False)
        # перекрёстки полос: квадрат асфальта БЕЗ бордюров, иначе бордюр
        # перегораживает поперечную улицу
        for x in xl:
            for y in yl:
                if x in AVEN or y in CROSS or not inside(x, y, 6.0):
                    continue
                xbox("FarCross", x - 6.0, x + 6.0, y - 6.0, y + 6.0, GZ, 0.04,
                     "asph", fr)

        # 3) кварталы окраины
        nb = 0
        for xa, xb in zip(xl[:-1], xl[1:]):
            for ya, yb in zip(yl[:-1], yl[1:]):
                cx, cy = (xa + xb) / 2, (ya + yb) / 2
                if not inside(cx, cy):
                    continue
                # Площадка вплотную к кромке дороги: с зазором в метр сквозь
                # щель была видна опущенная земля.
                bx0, bx1, by0, by1 = xa + 6.0, xb - 6.0, ya + 6.0, yb - 6.0
                if bx1 - bx0 < 8 or by1 - by0 < 8:
                    continue
                # квартал задевает застройку района — его нет
                if bx0 < env_x[1] and bx1 > env_x[0] and by0 < env_y[1] and by1 > env_y[0]:
                    continue
                xbox("OuterLot", bx0, bx1, by0, by1, GZ, 0.03, "lot", g)
                for k in range(rnd.randint(2, 5)):
                    ngon_flat("OuterGrass", rnd.uniform(bx0 + 2, bx1 - 2),
                              rnd.uniform(by0 + 2, by1 - 2), 0.06, rnd.uniform(2.0, 5.0),
                              rnd.choice(("grass_y", "moss", "grass")), g,
                              seed=seed + nb * 7 + k, n=7)
                d = hypot(cx, cy)
                htop = 12.0 + min(26.0, d * 0.09)
                hs = htop / 40.0
                busy_lm = any(hypot(cx - kx, cy - ky) < kr + 14.0 for kx, ky, kr in keep_clear)
                r = rnd.random()
                qx, qy = (bx1 - bx0) / 4.0, (by1 - by0) / 4.0
                if busy_lm or in_view_corridor(cx, cy) or r > 0.86:
                    # Заросший пустырь. В коридоре обзора воздушных камер —
                    # с НИЗКИМИ руинами: голая бетонная площадь вблизи
                    # читалась пустой стоянкой, а дом в 10 м кадр с высоты
                    # 90 м не загораживает.
                    if not busy_lm and in_view_corridor(cx, cy):
                        put(rnd.choice(("ruin_house", "ruin_shell", "ruin_shop")),
                            cx + rnd.uniform(-qx, qx) * 0.5, cy - qy * 0.6,
                            rot=rnd.choice((0.0, 90.0, 180.0, -90.0)))
                    if not busy_lm:
                        put("rubble_pile", cx + rnd.uniform(-4, 4), cy + rnd.uniform(-4, 4),
                            rot=rnd.uniform(0, 360), s=rnd.uniform(1.0, 1.6))
                    for k in range(rnd.randint(3, 6)):
                        put(rnd.choice(("tree_overgrown", "tree_overgrown", "dead_tree",
                                        "bush")),
                            rnd.uniform(bx0 + 2, bx1 - 2), rnd.uniform(by0 + 2, by1 - 2),
                            rot=rnd.uniform(0, 360), s=rnd.uniform(0.8, 1.4))
                    continue
                if r < 0.45:
                    spots = [(cx - qx, cy - qy), (cx + qx, cy - qy),
                             (cx - qx, cy + qy), (cx + qx, cy + qy)]
                    sc_ = min(qx, qy) * 2 / 18.0
                elif r < 0.72:
                    spots = [(cx - qx, cy - qy), (cx + qx, cy - qy)]
                    sc_ = min(qx, qy) * 2 / 18.0
                    for k in range(3):
                        put(rnd.choice(("tree_overgrown", "bush")),
                            cx + rnd.uniform(-qx * 1.5, qx * 1.5), cy + qy * rnd.uniform(0.6, 1.4),
                            rot=rnd.uniform(0, 360), s=rnd.uniform(0.8, 1.3))
                else:
                    spots = [(cx, cy)]
                    sc_ = min(qx, qy) * 4 / 22.0
                for k, (sx_, sy_) in enumerate(spots):
                    backdrop_at(g, sx_, sy_, hscale=hs * rnd.uniform(0.8, 1.15),
                                seed=seed * 7 + 400 + nb * 5 + k,
                                sxy=sc_ * rnd.uniform(0.85, 1.0))
                nb += 1
        if fr:
            ob = lc.join(fr, "OuterRoads")
            lc.recalc_normals(ob)
            made.append(ob)
        print("OUTER blocks=%d" % nb)
    if wasteland:
        # За краем города — заросшие пустыри с редкими руинами, чтобы
        # город не обрывался ровным кругом в голую землю.
        span = Rc + 180.0
        for k in range(int(220 * (span / 400.0) ** 2)):
            a_, d_ = rnd.uniform(0, 2 * pi), rnd.uniform(Rc - 10.0, span)
            x, y = cos(a_) * d_, sin(a_) * d_
            ngon_flat("Meadow", x, y, GZ + 0.03, rnd.uniform(6, 16),
                      rnd.choice(("grass_y", "moss", "grass", "grass_y")), g,
                      seed=seed + k, n=8)
        for k in range(int(260 * (span / 400.0) ** 2)):
            a_, d_ = rnd.uniform(0, 2 * pi), rnd.uniform(Rc + 4.0, span)
            x, y = cos(a_) * d_, sin(a_) * d_
            r = rnd.random()
            if r < 0.06 and backdrop:
                ob = backdrop_at(g, x, y, hscale=rnd.uniform(0.3, 0.6),
                                 seed=seed * 11 + k, sxy=rnd.uniform(0.6, 0.9))
                ob.location.z = GZ
                continue
            nm = ("tree_overgrown" if r < 0.5 else "bush" if r < 0.78
                  else "dead_tree" if r < 0.88 else "rubble_pile")
            put(nm, x, y, rot=rnd.uniform(0, 360), dz=GZ, s=rnd.uniform(0.8, 1.6))

    if lights:
        # Боковое солнце с востока на 45°: вдоль проспекта оно било в
        # фасады по касательной (косинус 0.2), и обе стороны улицы
        # выходили одинаково тусклыми.
        dust_lights(sun=4.4, elev=45.0, azim=-32.0)
        bpy.context.scene.view_settings.exposure = -0.2
    if haze:
        # Пыль работает на дальних руинах, а не перед камерой: при
        # 0.0024 солнце со спины подсвечивало дымку перед каждым домом.
        span = Rc + 160.0
        hz = haze_cube(-span, span, -span, span, -1.0, 70.0, dens=0.0011,
                       col=(0.92, 0.66, 0.42))
        # Пыль — только в финальном рендере (F12). Во вьюпорте её объём
        # рисовался рамкой, и издали город стоял внутри чёрного куба.
        hz.hide_viewport = True
        made.append(hz)
    fix_viewport_clipping()
    return made


def set_viewport_lit():
    """Вьюпорт в Material Preview со СВЕТОМ И НЕБОМ СЦЕНЫ.

    Режим Rendered Blender сбрасывает в Solid при открытии файла —
    проверено: в памяти ставится, после сохранения и загрузки читается
    Solid, а Material Preview сохраняется. С включёнными Scene Lights и
    Scene World превью рисует тем же EEVEE с нашим солнцем и небом,
    то есть файл открывается почти как финальный рендер.
    """
    n = 0
    for scr in bpy.data.screens:
        for area in scr.areas:
            if area.type != 'VIEW_3D':
                continue
            for sp in area.spaces:
                if sp.type != 'VIEW_3D':
                    continue
                sh = sp.shading
                sh.type = 'MATERIAL'
                for attr in ("use_scene_lights", "use_scene_world"):
                    try:
                        setattr(sh, attr, True)
                    except Exception:
                        pass
                n += 1
    return n


def fix_viewport_clipping(near=1.0, far=4000.0):
    """Ближняя граница вьюпорта 0.5 м вместо стандартного 1 см.

    При 1 см точность буфера глубины на 200 м — около 24 см, а дорога
    лежит на 6 см выше земли: издали асфальт мерцал и пропадал, дороги
    становились цвета песка. При 0.5 м точность на тех же 200 м — 5 мм.
    """
    n = 0
    for scr in bpy.data.screens:
        for area in scr.areas:
            if area.type != 'VIEW_3D':
                continue
            for sp in area.spaces:
                if sp.type == 'VIEW_3D':
                    sp.clip_start = near
                    sp.clip_end = max(sp.clip_end, far)
                    n += 1
    return n


# Параметры демо — они же значения по умолчанию в аддоне: кнопка
# Generate должна давать тот же город, что покупатель видит в демо.
DEMO_PARAMS = dict(avenues=5, crossings=5, length=16, cross_step=4, wrecks=50,
                   junk=300, trees=90, bushes=110, backdrop_rings=4, seed=11,
                   camp_y=48.0)


def demo_scene(render=True, res=(1920, 1080), shot=0, seed=11):
    """Демо: три проспекта, две поперечные улицы, блокпост и лагерь
    выживших на главном проспекте, руины до горизонта.

    Шаг проспектов 48 м (4 плитки), а не 36, как в киберпанке: дома
    здесь глубже (до 14 м) и с завалами перед фасадом — на 36 м дома
    соседних проспектов налезали бы друг на друга задними стенами.
    """
    lc.clean_scene(); build_materials()
    _CACHE.clear()
    _BD_POOL.clear()
    # Поперечные улицы на ±24 м (шаг 4 плитки): при ±36 крайние отрезки
    # улиц выходили по 18 м, дома туда не помещались, и на общем плане
    # стояли пустые кварталы. Камера лагеря привязана к северной улице.
    # Район вдвое больше первой версии: пять проспектов, три поперечные
    # улицы, 192 м застройки. На трёх проспектах город терялся посреди
    # поля фоновых башен — «маленький и пустой».
    north = 48.0
    cams = DEMO_CAMS = [((2.0, -70.0, 6.5), (-0.5, 10.0, 6.5), 34.0),
            ((150.0, -175.0, 88.0), (0.0, -8.0, 6.0), 44.0),
            ((6.5, north + 9.0, 2.3), (-1.5, north - 5.0, 1.2), 30.0),
            ((0.0, -250.0, 150.0), (0.0, 0.0, 6.0), 42.0),
            ((-3.5, -40.0, 2.4), (1.0, 20.0, 4.0), 26.0),
            ((5.0, 26.0, 1.7), (-2.0, 38.0, 3.0), 24.0)]
    district(cams=cams, haze="--nohaze" not in ARGS, **DEMO_PARAMS)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = res
    loc, tgt, lens = cams[min(shot, len(cams) - 1)]
    cam = lc.make_camera(tgt, lens=lens)
    cam.data.clip_start, cam.data.clip_end = 0.1, 3000.0
    cam.location = loc
    nobj = len(bpy.context.scene.objects)
    print("DEMO objects=%d" % nobj)
    if render:
        sc.render.filepath = os.path.join(OUT_DIR, "scene_%d.png" % shot)
        bpy.ops.render.render(write_still=True)
        print("DEMO rendered", sc.render.filepath)
    return nobj


# ================================================================== экспорт

def export_one(cat, name):
    d = os.path.join(OUT_DIR, "export", cat, name)
    os.makedirs(d, exist_ok=True)
    lc.clean_scene()
    build_materials()
    ob = build_one(name)
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.gltf(filepath=os.path.join(d, name + ".glb"),
                              export_format='GLB', use_selection=True,
                              export_apply=True, export_yup=True)
    for fn, err in ((lambda: bpy.ops.export_scene.fbx(
                        filepath=os.path.join(d, name + ".fbx"),
                        use_selection=True, path_mode='COPY',
                        apply_scale_options='FBX_SCALE_ALL'), "FBX"),
                    (lambda: bpy.ops.wm.obj_export(
                        filepath=os.path.join(d, name + ".obj"),
                        export_selected_objects=True,
                        export_materials=True), "OBJ")):
        try:
            fn()
        except Exception as e:
            print(err, "skip", name, e)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(d, name + ".blend"))
    me = ob.data
    tris = sum(len(f.vertices) - 2 for f in me.polygons)
    zs = [(ob.matrix_world @ v.co).z for v in me.vertices]
    lo = min(zs)
    # Проверка основания при экспорте: bake_origin только применяет
    # трансформации и не двигает геометрию к нулю, поэтому ошибку видно
    # лишь замером. В этом паке НЕТ ассетов, которым положено висеть.
    flag = ""
    if lo < -0.05:
        flag = "  <-- УХОДИТ В ПОЛ на %.2f м" % (-lo)
    elif lo > 0.05:
        flag = "  <-- ВИСИТ над полом на %.2f м" % lo
    print("EXPORT %-10s %-20s tris=%-6d low=%+.3f%s" % (cat, name, tris, lo, flag))
    return tris, len(me.vertices)


def export_all(only=None):
    os.makedirs(os.path.join(OUT_DIR, "export"), exist_ok=True)
    rows, total, vtot = [], 0, 0
    for cat, names in CATS.items():
        for n in names:
            if only and n not in only:
                continue
            t, v = export_one(cat, n)
            rows.append((cat, n, t, v))
            total += t
            vtot += v
    with open(os.path.join(OUT_DIR, "export", "ASSETS.txt"), "w") as f:
        f.write("%s - %d assets, %d tris, %d verts total\n\n"
                % ("POST-APOCALYPTIC CITY - FREE SAMPLE" if only
                   else "POST-APOCALYPTIC CITY PACK", len(rows), total, vtot))
        f.write("Every asset ships as .blend, .fbx, .obj and .glb.\n")
        f.write("Flat-shaded low poly, solid colours, no textures,\n")
        f.write("origins at the object base, real-world scale in metres.\n\n")
        f.write("%-10s %-22s %8s %8s\n" % ("category", "asset", "tris", "verts"))
        for cat, n, t, v in rows:
            f.write("%-10s %-22s %8d %8d\n" % (cat, n, t, v))
    print("EXPORT TOTAL assets=%d tris=%d verts=%d" % (len(rows), total, vtot))


def lineup(names, rows=1, res=(1920, 1080), out="lineup.png", el=28.0, az=-90.0):
    """Каталожная раскладка: ассеты рядами по РЕАЛЬНОЙ ширине.

    Лист sheet() делит кадр на равные клетки по самому крупному ассету —
    для проверки годится, для витрины нет: рядом с водонапорной башней
    бочки превращаются в точки посреди пустой земли. Здесь каждый ряд
    плотно набран по ширинам, а камера отодвигается ровно на столько,
    чтобы влезли фактические габариты всей раскладки.
    """
    lc.clean_scene(); build_materials()
    g = []
    box("Ground", -800, 800, -800, 800, -0.40, -0.02, "dirt", g)
    built = []
    for n in names:
        ob = build_one(n)
        X0, X1, Y0, Y1, Z0, Z1 = _bbox(ob)
        ob.location.x -= (X0 + X1) / 2
        ob.location.y -= (Y0 + Y1) / 2
        built.append((ob, X1 - X0, Y1 - Y0, Z1))
    per = (len(built) + rows - 1) // rows
    groups = [built[i * per:(i + 1) * per] for i in range(rows)]
    y = 0.0
    for gi, grp in enumerate(groups):
        if not grp:
            continue
        gap = 1.2 + 0.08 * max(b[1] for b in grp)
        total = sum(b[1] for b in grp) + gap * (len(grp) - 1)
        x = -total / 2
        depth = max(b[2] for b in grp)
        for ob, w, d, h in grp:
            ob.location.x += x + w / 2
            ob.location.y += y + depth / 2
            x += w + gap
        y += depth + gap * 1.2
    # matrix_world обновляется только после пересчёта сцены: без этого
    # замер видел все объекты в начале координат, и камера кадрировала
    # один ассет вместо всей раскладки.
    bpy.context.view_layer.update()
    X0 = min(_bbox(b[0])[0] for b in built); X1 = max(_bbox(b[0])[1] for b in built)
    Y0 = min(_bbox(b[0])[2] for b in built); Y1 = max(_bbox(b[0])[3] for b in built)
    ZT = max(b[3] for b in built)
    dust_lights(sun=3.0, studio=True, elev=40.0, azim=-118.0)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = res
    LENS = 50.0
    HALF_H = atan(18.0 / LENS)
    HALF_V = atan(18.0 * res[1] / res[0] / LENS)
    E = radians(el)
    wid = X1 - X0
    hgt = (Y1 - Y0) * sin(E) + ZT * cos(E)
    R = max((wid * 0.5) / tan(HALF_H), (hgt * 0.5) / tan(HALF_V)) * 1.06 \
        + (Y1 - Y0) * 0.5 * cos(E)
    cx, cy = (X0 + X1) / 2, (Y0 + Y1) / 2
    cam = lc.make_camera((cx, cy, ZT * 0.28), lens=LENS)
    cam.data.clip_start, cam.data.clip_end = 0.1, 6000.0
    a = radians(az)
    cam.location = (cx + R * cos(E) * cos(a), cy + R * cos(E) * sin(a),
                    ZT * 0.28 + R * sin(E))
    sc.render.filepath = os.path.join(OUT_DIR, out)
    bpy.ops.render.render(write_still=True)
    print("LINEUP saved %s span=%.1fx%.1f R=%.1f" % (out, wid, Y1 - Y0, R))



# ============================================================== РЕЕСТР
# Новый код вставляется ВЫШЕ этой строки: всё ниже исполняется при запуске.
ASSETS = {
    "ruin_house":     lambda p: bld_ruin_house(p, 9.0, 7.6, 21, "brick"),
    "ruin_shop":      lambda p: bld_ruin_shop(p, 10.0, 8.0, 23, "pl_b"),
    "ruin_shell":     lambda p: bld_ruin_shell(p, 12.0, 9.0, 25, "brick"),
    # Башня шире первой версии: 12 x 12 при 41 м читалась спичкой.
    "ruin_tower":     lambda p: bld_ruin_block(
        p, 16.0, 14.0, 12, 3.4, 3.2, seed=27, wall="cc", band="cc_d",
        base="cc_d", skin="glass", state="abandoned", core=True, ivy=1,
        holes=(bite(8.0, -7.0, 43.0, 7.0, 15.0, seed=27, lean=(-0.3, 0.3))
               + [(-2.0, -7.0, 15.5, 3.4, 3.2, 2.8)])),
    "ruin_office":    lambda p: bld_ruin_block(
        p, 18.0, 12.0, 4, 3.5, 3.0, seed=29, wall="cc", band="cc_d",
        base="cc_d", state="abandoned", ww_k=0.80, wh=1.45, sill=1.0,
        holes=bite(0.0, -6.0, 15.5, 5.5, 9.0, seed=29), ivy=2, soot=0.25),
    "ruin_warehouse": lambda p: bld_ruin_warehouse(p, 20.0, 13.0, 7.0, 31),
    "ruin_parking":   lambda p: bld_ruin_parking(p, 24.0, 16.0, 3, 3.0, 33),
    "ruin_gas_station": lambda p: ruin_gas_station(p, 35),
    "water_tower":    lambda p: water_tower(p, 37),
    # --- лагерь выживших
    "barricade_sandbags": lambda p: barricade_sandbags(p, 4.0, 4, 41),
    "barricade_planks": lambda p: barricade_planks(p, 4.0, 2.2, 43),
    "scrap_wall":       lambda p: scrap_wall(p, 4.0, 2.6, 45),
    "watchtower":       lambda p: watchtower(p, 47),
    "scrap_shack":      lambda p: scrap_shack(p, 3.4, 2.8, 49),
    "tent":             lambda p: tent(p, 2.6, 2.0, 1.4, 51),
    "campfire":         lambda p: campfire(p, 53),
    "fire_barrel":      lambda p: fire_barrel(p, 55),
    # --- обломки и уличный хлам
    "rubble_pile":      lambda p: rubble_mound(p, 0.0, 0.0, 3.4, 2.7, 1.8, seed=57,
                                               bits=26, slabs=3),
    "rubble_small":     lambda p: rubble_mound(p, 0.0, 0.0, 1.3, 1.0, 0.6, seed=59,
                                               bits=10, slabs=1),
    "concrete_slab":    lambda p: concrete_slab(p, 61),
    "tire_stack":       lambda p: tire_stack(p, 63),
    "barrel":           lambda p: barrel(p, 0.0, 0.0, seed=65),
    "barrel_group":     lambda p: barrel_group(p, 67),
    "crate_wood":       lambda p: crate_wood(p, 1.0, 69),
    "dumpster_rusty":   lambda p: dumpster_rusty(p, 71),
    "trash_bags":       lambda p: trash_bags(p, 73),
    "jersey_barrier":   lambda p: jersey_barrier(p, 3.0, 75),
    "power_pole":       lambda p: power_pole(p, 9.0, 77),
    "billboard_ruined": lambda p: billboard_ruined(p, 7.0, 3.2, 4.2, 79),
    "lamp_bent":        lambda p: lamp_bent(p, 6.0, 81),
    "sign_bent":        lambda p: sign_bent(p, 83),
    # --- улица
    "road_tile":        lambda p: road_tile(p, 12.0, 85),
    "road_cross":       lambda p: road_tile(p, 12.0, 87, cross=True),
    "road_damaged":     lambda p: road_tile(p, 12.0, 89, damaged=True),
    "sidewalk_tile":    lambda p: sidewalk_tile(p, 12.0, 3.2, 91),
    "fence_chain":      lambda p: fence_chain(p, 4.0, 2.2, 93),
    # --- природа
    "dead_tree":        lambda p: dead_tree(p, 6.0, 95),
    "tree_overgrown":   lambda p: tree_overgrown(p, 7.5, 97),
    "bush":             lambda p: bush(p, 0.0, 0.0, 0.0, 1.2, 99),
    "grass_clump":      lambda p: grass_clump(p, 1.3, 101),
    # --- машины
    "car_wreck":        lambda p: car_wreck(p, 4.4, 1.8, 103),
    "car_flipped":      lambda p: car_flipped(p, 105),
    "pickup_wreck":     lambda p: pickup_wreck(p, 5.2, 1.95, 107),
    "bus_wreck":        lambda p: bus_wreck(p, 10.5, 2.5, 2.95, 109),
    "ruin_apartment": lambda p: bld_ruin_block(
        p, 16.8, 10.2, 6, 3.0, 2.8, seed=3, wall="pl_y", band="cc_l",
        base="cc", holes=bite(8.4, -5.1, 19.5, 6.2, 10.5, seed=3,
                              lean=(-0.2, 0.25)),
        shops=True, balconies=True, ivy=2),
}


CATS = {
    "buildings": ["ruin_apartment", "ruin_tower", "ruin_office", "ruin_house",
                  "ruin_shop", "ruin_shell", "ruin_warehouse", "ruin_parking"],
    "landmarks": ["ruin_gas_station", "water_tower"],
    "survivor": ["barricade_sandbags", "barricade_planks", "scrap_wall",
                 "watchtower", "scrap_shack", "tent", "campfire", "fire_barrel"],
    "debris": ["rubble_pile", "rubble_small", "concrete_slab", "tire_stack",
               "barrel", "barrel_group", "crate_wood", "dumpster_rusty",
               "trash_bags", "jersey_barrier", "power_pole", "billboard_ruined",
               "lamp_bent", "sign_bent"],
    "street": ["road_tile", "road_cross", "road_damaged", "sidewalk_tile",
               "fence_chain"],
    "nature": ["dead_tree", "tree_overgrown", "bush", "grass_clump"],
    "vehicles": ["car_wreck", "car_flipped", "pickup_wreck", "bus_wreck"],
}

# Листы для ПРОВЕРКИ: мелочь отдельно от крупного, иначе столб с
# проводами раздвигает сетку и бочки превращаются в точки.
PREVIEW = {
    "debris_big": ["rubble_pile", "concrete_slab", "power_pole",
                   "billboard_ruined", "lamp_bent", "sign_bent"],
    "debris_small": ["rubble_small", "tire_stack", "barrel", "barrel_group",
                     "crate_wood", "dumpster_rusty", "trash_bags",
                     "jersey_barrier"],
    "nature_street": ["dead_tree", "tree_overgrown", "bush", "grass_clump",
                      "fence_chain"],
    "tiles": ["road_tile", "road_cross", "road_damaged", "sidewalk_tile"],
}
SHEET_COLS = {"buildings": 4, "landmarks": 2, "survivor": 4, "debris_small": 4,
              "debris_big": 3, "vehicles": 2, "nature_street": 5, "tiles": 4}


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    if "--closeup" in ARGS:
        closeup(arg("--closeup"))
    elif "--allshots" in ARGS:
        # Все кадры демо за ОДНУ сборку: большой район строится около трёх
        # минут, и пересборка на каждый кадр стоила бы двадцать.
        demo_scene(render=False)
        sc = bpy.context.scene
        sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
        north = 48.0
        cams = [((2.0, -70.0, 6.5), (-0.5, 10.0, 6.5), 34.0),
                ((150.0, -175.0, 88.0), (0.0, -8.0, 6.0), 44.0),
                ((6.5, north + 9.0, 2.3), (-1.5, north - 5.0, 1.2), 30.0),
                ((0.0, -250.0, 150.0), (0.0, 0.0, 6.0), 42.0),
                ((-3.5, -40.0, 2.4), (1.0, 20.0, 4.0), 26.0),
                ((5.0, 26.0, 1.7), (-2.0, 38.0, 3.0), 24.0)]
        for i, (loc, tgt, lens) in enumerate(cams):
            cam = lc.make_camera(tgt, lens=lens)
            cam.data.clip_start, cam.data.clip_end = 0.1, 3000.0
            cam.location = loc
            sc.camera = cam
            sc.render.filepath = os.path.join(OUT_DIR, "scene_%d.png" % i)
            bpy.ops.render.render(write_still=True)
            print("SHOT", i, "saved")
    elif "--camlist" in ARGS:
        # Подбор ракурса: сцена строится ОДИН раз, кадры рендерятся в
        # уменьшенном размере. Пересборка района на каждый пробный кадр
        # стоила бы минуту на вариант.
        demo_scene(render=False)
        sc = bpy.context.scene
        sc.render.resolution_x, sc.render.resolution_y = 960, 540
        for i, spec in enumerate(arg("--camlist").split(";")):
            x, y, z, tx, ty, tz, lens = (float(v) for v in spec.split(","))
            cam = lc.make_camera((tx, ty, tz), lens=lens)
            cam.data.clip_start, cam.data.clip_end = 0.1, 3000.0
            cam.location = (x, y, z)
            sc.camera = cam
            sc.render.filepath = os.path.join(OUT_DIR, "try_%d.png" % i)
            bpy.ops.render.render(write_still=True)
            print("TRY", i, spec)
    elif "--scene" in ARGS:
        demo_scene(render=True, shot=int(arg("--shot", "0")))
    elif "--export" in ARGS:
        export_all()
    elif "--demoblend" in ARGS:
        demo_scene(render=False)
        set_viewport_lit()
        fix_viewport_clipping()
        d = os.path.join(OUT_DIR, "export", "demo_scene")
        os.makedirs(d, exist_ok=True)
        f = os.path.join(d, "ruins_demo.blend")
        bpy.ops.wm.save_as_mainfile(filepath=f)
        print("DEMO saved", f, "objects=%d" % len(bpy.context.scene.objects))
    elif "--lineup" in ARGS:
        cat = arg("--lineup")
        names = CATS.get(cat) or PREVIEW.get(cat) or cat.split(",")
        lineup(names, rows=int(arg("--rows", "1")),
               out="lineup_%s.png" % arg("--name", cat),
               res=tuple(int(v) for v in arg("--res", "1920x1080").split("x")))
    elif "--sheet" in ARGS:
        cat = arg("--sheet")
        sheet(CATS.get(cat) or PREVIEW.get(cat), cols=SHEET_COLS.get(cat, 4),
              out="sheet_%s.png" % (cat or "all"))


if __name__ == "__main__":
    main()
