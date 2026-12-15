"""Astéroïdes (ASTEROID / ENGINEERED_ASTEROID) : 4 variantes rocheuses + 1 astéroïde aménagé.

Toutes les variantes sont centrées à l'origine (le jeu en affiche une seule, choisie
par graine). `ASTEROID_SPREAD=1` les écarte le long de X pour les rendus de contrôle.
"""

from __future__ import annotations

import math
import os

import bpy  # doit précéder bmesh avec le module PyPI
import bmesh
from mathutils import Vector, noise

import ship_kit as k

ROCK_BASE = 0x78716C
SPREAD = os.environ.get("ASTEROID_SPREAD") == "1"

# (graine, étirement xyz, amplitude du bruit, nombre de cratères)
VARIANTS = [
    (11, (1.00, 0.72, 0.64), 0.22, 7),
    (23, (0.95, 0.88, 0.80), 0.30, 5),
    (37, (1.00, 0.55, 0.60), 0.18, 9),
    (51, (0.88, 0.84, 0.74), 0.36, 4),
]


def _srgb(value: int) -> tuple[float, float, float, float]:
    return (((value >> 16) & 255) / 255, ((value >> 8) & 255) / 255, (value & 255) / 255, 1.0)


# couleurs de sommets en sRGB (Blender les linéarise à l'export)
TONES = {
    "mid": _srgb(ROCK_BASE),
    "dark": _srgb(0x4A4643),
    "light": _srgb(0xA8A29E),
}


def _materials() -> list:
    """Un seul matériau roche teinté par couleurs de sommets (exportées en COLOR_0)."""
    mat = k.material("rock", 0xFFFFFF, metallic=0.0, roughness=0.92)
    nodes = mat.node_tree.nodes
    attr = nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "tone"
    mat.node_tree.links.new(attr.outputs["Color"], nodes["Principled BSDF"].inputs["Base Color"])
    return [mat]


def _mix(a, b, t: float):
    t = max(0.0, min(1.0, t))
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(4))


def rock_mesh(
    name: str,
    seed: int,
    stretch: tuple[float, float, float],
    amp: float,
    craters: int,
    mats: list,
    cuts: int = 15,
    hollow: Vector | None = None,
) -> bpy.types.Object:
    """Sphère-cube déplacée par plusieurs octaves de bruit + cratères à bord relevé."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    r = k.rng(seed)
    noise.seed_set(seed)
    offset = Vector((r.uniform(-50, 50), r.uniform(-50, 50), r.uniform(-50, 50)))
    crater_list = []
    for _ in range(craters):
        c = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized()
        crater_list.append((c, r.uniform(0.2, 0.5), r.uniform(0.10, 0.22)))
    for v in bm.verts:
        d = v.co.normalized()
        # grande forme cabossée + détail fin
        h = 1.0
        h += amp * noise.fractal(d * 1.1 + offset, 0.6, 2.1, 3)
        h += amp * 0.35 * noise.fractal(d * 3.2 + offset * 1.7, 0.5, 2.3, 4)
        h += 0.018 * noise.noise(d * 9.0 + offset)
        for c, radius, depth in crater_list:
            dist = (d - c).length / radius
            if dist < 1.0:
                h -= depth * (1.0 - dist * dist)
            elif dist < 1.35:
                h += depth * 0.35 * (1.0 - (dist - 1.0) / 0.35)
        if hollow is not None:
            dist = (d - hollow).length / 0.62
            if dist < 1.0:
                h -= 0.32 * (1.0 - dist * dist) ** 0.6
        v.co = Vector((d.x * stretch[0], d.y * stretch[1], d.z * stretch[2])) * h
    bm.normal_update()
    # tons de roche : creux sombres, plaques claires, transitions douces
    mean = sum(v.co.length for v in bm.verts) / len(bm.verts)
    layer = bm.loops.layers.color.new("tone")
    for v in bm.verts:
        tone = noise.fractal(v.co * 1.3 + offset * 0.3, 0.5, 2.0, 3)
        cavity = (mean - v.co.length) / (mean * 0.25)
        col = _mix(TONES["mid"], TONES["light"], (tone - 0.05) * 1.6)
        col = _mix(col, TONES["dark"], max(cavity * 0.8, -tone * 1.2 - 0.1))
        for loop in v.link_loops:
            loop[layer] = col
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    k.smooth_by_angle(obj, 85)
    return obj


def _fit_unit(objs: list) -> None:
    """Ramène l'ensemble dans une sphère de rayon 1 centrée à l'origine."""
    pts = [v.co for o in objs for v in o.data.vertices]
    radius = max(p.length for p in pts)
    s = 0.98 / radius
    for o in objs:
        for v in o.data.vertices:
            v.co *= s


def _engineered(mats: list) -> list:
    teal = k.material("teal_hull", 0x0D9488, metallic=0.45, roughness=0.4)
    glow = k.material("teal_glow", 0x99F6E4, emission=0x2DD4BF, strength=2.2)
    steel = k.material("steel", 0x4B5563, metallic=0.5, roughness=0.45)
    dark = k.material("dark_metal", 0x1F252E, metallic=0.5, roughness=0.45)

    hollow_dir = Vector((0.2, -0.35, 1.0)).normalized()
    rock = rock_mesh("eng_rock", 71, (1.0, 0.8, 0.75), 0.2, 5, mats, hollow=hollow_dir)
    parts = [rock]
    _fit_unit([rock])

    # cuvette minière : plateforme, modules et tour de forage dans le creux
    base = hollow_dir * 0.52
    up = hollow_dir

    def place(obj, along: float, side: Vector = Vector((0, 0, 0))) -> None:
        obj.location = base + up * along + side
        obj.rotation_euler = up.to_track_quat("Z", "Y").to_euler()
        parts.append(k.finish(obj))

    tangent = up.cross(Vector((1, 0, 0))).normalized()
    bitangent = up.cross(tangent).normalized()
    place(k.cylinder("pad", 0.24, 0.10, (0, 0, 0), dark, segments=24), -0.03)
    place(k.cylinder("pad_deck", 0.22, 0.012, (0, 0, 0), steel, segments=24), 0.02)
    place(k.cylinder("pad_ring", 0.245, 0.01, (0, 0, 0), glow, segments=24), 0.02)
    for i, (a, b) in enumerate(((0.16, 0.0), (-0.12, 0.12), (-0.06, -0.16))):
        side = tangent * a + bitangent * b
        place(k.box(f"module_{i}", (0.10, 0.08, 0.07), (0, 0, 0), teal), 0.06, side)
        place(k.box(f"window_{i}", (0.085, 0.082, 0.01), (0, 0, 0), glow), 0.07, side)
    place(k.cylinder("drill_tower", 0.025, 0.42, (0, 0, 0), steel, segments=10), 0.24)
    place(k.cylinder("drill_head", 0.05, 0.05, (0, 0, 0), dark, segments=12), 0.46)
    place(k.sphere("beacon", 0.022, (0, 0, 0), glow, 10, 6), 0.50)
    # bande de rails ceinturant l'astéroïde
    belt = k.lathe(
        "belt",
        [(0.95, -0.02), (0.97, -0.018), (0.97, 0.018), (0.95, 0.02)],
        teal,
        segments=48,
        axis="Z",
        cap_start=False,
        cap_end=False,
    )
    belt.rotation_euler = (math.radians(18), math.radians(-12), 0)
    parts.append(k.finish(belt, angle=40))
    for i in range(6):
        a = i * math.pi / 3
        lamp = k.sphere(f"belt_lamp_{i}", 0.02, (math.cos(a) * 0.975, math.sin(a) * 0.975, 0), glow, 8, 5)
        lamp.location.rotate(belt.rotation_euler)
        parts.append(k.finish(lamp))
    # antenne parabolique sur le flanc opposé
    back = -hollow_dir
    dish = k.lathe("dish", [(0.001, 0.0), (0.07, 0.01), (0.12, 0.035), (0.11, 0.04), (0.001, 0.015)], steel, 20, "Z")
    dish.location = back * 0.72
    dish.rotation_euler = back.to_track_quat("Z", "Y").to_euler()
    parts.append(k.finish(dish))
    return parts


def build() -> None:
    mats = _materials()
    for i, (seed, stretch, amp, craters) in enumerate(VARIANTS):
        rock = rock_mesh(f"rock_{i}", seed, stretch, amp, craters, mats)
        _fit_unit([rock])
        if SPREAD:
            rock.location.x = (i - 2) * 2.3
        k.merge_by_material(f"variant-{i}", [rock], "")
    eng = _engineered(mats)
    if SPREAD:
        for o in eng:
            o.location.x += 2 * 2.3
    k.merge_by_material("variant-engineered", eng, "")
