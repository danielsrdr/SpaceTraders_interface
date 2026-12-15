"""Base sur astéroïde (ASTEROID_BASE) : rocher irrégulier coiffé d'installations minières."""

from __future__ import annotations

import math

import bpy  # doit précéder bmesh avec le module PyPI
import bmesh
from mathutils import Vector, noise

import ship_kit as k

RUST = 0x92400E
GLOW = 0xD97706
STRETCH = Vector((1.12, 0.92, 0.78))


def surface_radius(d: Vector) -> float:
    """Rayon de la roche dans la direction unitaire d (bruit à graine fixe)."""
    p = Vector((d.x * 1.7 + 11.3, d.y * 1.7 - 4.1, d.z * 1.7 + 7.7))
    q = Vector((d.x * 4.3 - 2.0, d.y * 4.3 + 9.0, d.z * 4.3 + 1.5))
    w = Vector((d.x * 9.1 + 3.3, d.y * 9.1 - 6.6, d.z * 9.1 + 0.4))
    craters = -0.05 * max(0.0, noise.noise(q * 0.8) - 0.15)
    base = 0.60 * (1 + 0.22 * noise.noise(p) + 0.08 * noise.noise(q) + 0.025 * noise.noise(w) + craters)
    # plateau aplani sur le dessus pour poser la base
    if d.z > 0.55:
        base = base * 0.88 + 0.60 * 0.12
    return base


def surface_point(d: Vector) -> Vector:
    d = d.normalized()
    v = d * surface_radius(d)
    return Vector((v.x * STRETCH.x, v.y * STRETCH.y, v.z * STRETCH.z))


def place(obj, d: Vector, sink: float = 0.0):
    d = d.normalized()
    p = surface_point(d)
    obj.location = p - d * sink
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
    return obj


def build() -> None:
    rock_mat = k.material("rock", 0x4F4239, metallic=0.0, roughness=0.92)
    rock_dark = k.material("rock_dark", 0x2F2721, metallic=0.0, roughness=0.95)
    rust = k.material("base_rust", RUST, metallic=0.35, roughness=0.5, emission=RUST, strength=0.15)
    hull = k.material("base_hull", 0xB8BEC6, metallic=0.4, roughness=0.45)
    dark = k.material("base_dark", 0x2B2F36, metallic=0.5, roughness=0.5)
    dome_mat = k.material("dome_glass", 0x3A2A1A, metallic=0.2, roughness=0.15, emission=GLOW, strength=0.9)
    lamp = k.material("base_lamp", 0xFFD08A, emission=GLOW, strength=2.4)

    body: list = []

    # ---- la roche
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1.0)
    for v in bm.verts:
        v.co = surface_point(v.co.copy())
    rock = k.object_from_bmesh("rock", bm, rock_mat)
    body.append(k.finish(rock, angle=60))

    # quelques blocs rocheux sombres en saillie
    r = k.rng(21)
    for i in range(6):
        d = Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 0.3)))
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r.uniform(0.07, 0.13))
        for v in bm.verts:
            v.co *= 1 + 0.25 * noise.noise(v.co * 9 + Vector((i, 0, 0)))
        boulder = k.object_from_bmesh(f"boulder_{i}", bm, rock_dark)
        body.append(k.finish(place(boulder, d, 0.04), angle=20))

    up = Vector((0, 0, 1))

    # ---- dômes d'habitation
    for i, (dx, dy, rad) in enumerate(((0.15, 0.10, 0.13), (-0.12, 0.22, 0.09), (-0.05, -0.12, 0.10))):
        d = Vector((dx, dy, 1))
        dome = k.sphere(f"dome_{i}", rad, (0, 0, 0), dome_mat, 20, 10)
        body.append(k.finish(place(dome, d, rad * 0.35)))
        ring = k.cylinder(f"dome_ring_{i}", rad * 1.08, 0.03, (0, 0, 0), hull, segments=20)
        body.append(k.finish(place(ring, d, -0.005), 0.005))

    # ---- tour de forage
    d = Vector((-0.35, -0.05, 1))
    tower_parts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            leg = k.box(f"leg_{sx}_{sy}", (0.018, 0.018, 0.42), (sx * 0.05, sy * 0.05, 0.21), rust)
            leg.rotation_euler = (sy * 0.08, -sx * 0.08, 0)
            tower_parts.append(leg)
    for z in (0.10, 0.22, 0.34):
        tower_parts.append(k.box(f"brace_{z}", (0.11, 0.11, 0.012), (0, 0, z), rust))
    tower_parts.append(k.cylinder("drill", 0.022, 0.5, (0, 0, 0.18), dark, segments=10))
    tower_parts.append(k.box("winch", (0.07, 0.07, 0.05), (0, 0, 0.45), hull))
    tower_parts.append(k.sphere("tower_lamp", 0.02, (0, 0, 0.49), lamp, 10, 6))
    tower = k.join("tower", tower_parts)
    body.append(k.finish(place(tower, d, 0.02)))

    # ---- mât d'antenne + parabole
    d = Vector((0.40, -0.25, 1))
    mast = k.join(
        "mast",
        [
            k.cylinder("mast_pole", 0.012, 0.30, (0, 0, 0.15), dark, segments=8),
            k.sphere("mast_lamp", 0.016, (0, 0, 0.31), lamp, 8, 6),
        ],
    )
    body.append(k.finish(place(mast, d, 0.01)))
    dish = k.lathe("dish", [(0.001, 0.0), (0.05, 0.006), (0.09, 0.022), (0.10, 0.034), (0.092, 0.036), (0.05, 0.016), (0.001, 0.01)], hull, 20, "Z", (0, 0, 0.06))
    dish.rotation_euler = (0.35, 0, 0)
    dish_post = k.cylinder("dish_post", 0.015, 0.09, (0, 0, 0.03), dark, segments=8)
    dish_g = k.join("dish_group", [dish, dish_post])
    body.append(k.finish(place(dish_g, Vector((0.25, -0.40, 1)), 0.04)))

    # ---- quai d'amarrage latéral avec feux
    d = Vector((1, 0.15, 0.25))
    dock_parts = [
        k.box("dock_root", (0.16, 0.14, 0.10), (0, 0, 0.04), hull),
        k.box("dock_arm", (0.05, 0.05, 0.30), (0, 0, 0.22), dark),
        k.box("dock_pad", (0.22, 0.16, 0.025), (0, 0, 0.37), rust),
    ]
    for sx in (-1, 1):
        for sy in (-1, 1):
            dock_parts.append(k.sphere(f"dock_lamp_{sx}_{sy}", 0.012, (sx * 0.1, sy * 0.07, 0.39), lamp, 8, 6))
    dock = k.join("dock", dock_parts)
    body.append(k.finish(place(dock, d, 0.03), 0.004))

    # ---- modules cylindriques reliés aux dômes + feux de balisage
    for i, (dx, dy) in enumerate(((0.32, 0.20), (0.05, 0.35))):
        hab = k.cylinder(f"hab_{i}", 0.05, 0.20, (0, 0, 0), hull, (0, math.pi / 2, 0), 14)
        body.append(k.finish(place(hab, Vector((dx, dy, 1)), -0.04), 0.006))
        stripe = k.cylinder(f"hab_stripe_{i}", 0.052, 0.04, (0, 0, 0), rust, (0, math.pi / 2, 0), 14)
        body.append(k.finish(place(stripe, Vector((dx, dy, 1)), -0.04)))
    for i in range(8):
        a = i * math.pi / 4 + 0.3
        d = Vector((math.cos(a), math.sin(a), 0.55))
        body.append(k.finish(place(k.sphere(f"beacon_{i}", 0.014, (0, 0, 0), lamp, 8, 6), d, -0.005)))

    k.merge_by_material("body", body, "")
