"""Champ de débris (DEBRIS_FIELD / ASTEROID_FIELD) : rochers, fragments de coque, poutres tordues
et un panneau solaire brisé répartis dans une sphère de rayon ~1."""

from __future__ import annotations

import math

import bpy  # doit précéder bmesh avec le module PyPI
import bmesh
from mathutils import Euler, Vector, noise

import ship_kit as k


def _rock(name: str, seed: int, size: float, mat, cuts: int = 5) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    r = k.rng(seed)
    off = Vector((r.uniform(-40, 40), r.uniform(-40, 40), r.uniform(-40, 40)))
    stretch = Vector((1.0, r.uniform(0.55, 0.9), r.uniform(0.5, 0.85)))
    for v in bm.verts:
        d = v.co.normalized()
        h = 1.0 + 0.35 * noise.fractal(d * 1.4 + off, 0.6, 2.1, 3) + 0.06 * noise.noise(d * 5.0 + off)
        v.co = Vector((d.x * stretch.x, d.y * stretch.y, d.z * stretch.z)) * h * size
    obj = k.object_from_bmesh(name, bm, mat)
    k.smooth_by_angle(obj, 40)
    return obj


def _hull_fragment(name: str, seed: int, mat, stripe) -> list:
    """Plaque de coque courbée aux bords déchiquetés, avec une bande de peinture."""
    r = k.rng(seed)
    bm = bmesh.new()
    cols, rows = 6, 4
    w, h = r.uniform(0.18, 0.28), r.uniform(0.12, 0.2)
    grid = []
    for i in range(cols + 1):
        row = []
        for j in range(rows + 1):
            x = (i / cols - 0.5) * w
            y = (j / rows - 0.5) * h
            # bord déchiqueté
            if i in (0, cols) or j in (0, rows):
                x *= r.uniform(0.75, 1.1)
                y *= r.uniform(0.75, 1.1)
            z = -(x * x) * 2.2 + r.uniform(-0.004, 0.004)
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for i in range(cols):
        for j in range(rows):
            bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.012)
    # bande de peinture : les faces d'une rangée prennent le matériau de liseré
    band_y = h * 0.15
    for f in bm.faces:
        c = f.calc_center_median()
        f.material_index = 1 if abs(c.y - band_y) < h * 0.12 else 0
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    mesh.materials.append(stripe)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    k.smooth_by_angle(obj, 30)
    return [obj]


def _beam(name: str, seed: int, mat) -> bpy.types.Object:
    """Poutre en I tordue et pliée."""
    r = k.rng(seed)
    length = r.uniform(0.3, 0.5)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= length
        v.co.y *= 0.035
        v.co.z *= 0.035
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.x - e.verts[1].co.x) > 0.01], cuts=8)
    twist = r.uniform(0.8, 1.6)
    bend = r.uniform(0.6, 1.4)
    for v in bm.verts:
        t = v.co.x / length + 0.5
        a = twist * t
        y, z = v.co.y, v.co.z
        v.co.y = y * math.cos(a) - z * math.sin(a)
        v.co.z = y * math.sin(a) + z * math.cos(a) + bend * (t - 0.5) ** 2 * 0.3
    obj = k.object_from_bmesh(name, bm, mat)
    k.smooth_by_angle(obj, 30)
    return obj


def _broken_panel(frame_mat, cell_mat) -> list:
    parts = []
    frame = k.box("panel_frame", (0.42, 0.28, 0.012), (0, 0, 0), frame_mat)
    parts.append(frame)
    gap = 0.012
    cw, ch = (0.4 - gap * 5) / 4, (0.26 - gap * 4) / 3
    r = k.rng(5)
    for c in range(4):
        for j in range(3):
            if (c, j) in ((3, 0), (3, 1), (2, 0)):  # coin arraché
                continue
            x = -0.2 + gap + c * (cw + gap) + cw / 2
            y = -0.13 + gap + j * (ch + gap) + ch / 2
            cell = k.box(f"panel_cell_{c}_{j}", (cw, ch, 0.006), (x, y, 0.008), cell_mat)
            cell.rotation_euler = (r.uniform(-0.05, 0.05), r.uniform(-0.05, 0.05), 0)
            parts.append(cell)
    parts.append(k.cylinder("panel_stub", 0.012, 0.18, (-0.29, 0, 0), frame_mat, (0, math.pi / 2, 0), 8))
    return parts


def _place(objs: list, location: Vector, rotation: Euler) -> None:
    for o in objs:
        o.location = rotation.to_matrix() @ o.location + location
        o.rotation_euler = (rotation.to_matrix() @ o.rotation_euler.to_matrix()).to_euler()


def build() -> None:
    rock_a = k.material("debris_rock", 0x57534E, metallic=0.0, roughness=0.95)
    rock_b = k.material("debris_rock_light", 0x78716C, metallic=0.0, roughness=0.9)
    metal = k.material("debris_metal", 0x6B7280, metallic=0.5, roughness=0.42)
    dark = k.material("debris_dark", 0x2A2F36, metallic=0.45, roughness=0.5)
    stripe = k.material("debris_stripe", 0xB45309, metallic=0.2, roughness=0.6)
    cell = k.material("debris_cell", 0x1A2A78, metallic=0.3, roughness=0.32)
    spark = k.material("debris_spark", 0xFFB86B, emission=0xF97316, strength=1.8)

    r = k.rng(2026)
    parts: list = []

    def spot(radius_min: float = 0.15, radius_max: float = 0.85) -> Vector:
        d = Vector((r.gauss(0, 1), r.gauss(0, 0.55), r.gauss(0, 1))).normalized()
        return d * r.uniform(radius_min, radius_max)

    def rot() -> Euler:
        return Euler((r.uniform(0, math.tau), r.uniform(0, math.tau), r.uniform(0, math.tau)))

    # rochers répartis sans s'interpénétrer : quelques gros, beaucoup de petits
    placed: list[tuple[Vector, float]] = []
    for i in range(13):
        size = r.uniform(0.13, 0.2) if i < 4 else r.uniform(0.04, 0.09)
        for _ in range(40):
            pos = spot(0.1 if i < 4 else 0.3, 0.6 if i < 4 else 0.88)
            if all((pos - p).length > (size + s_) * 1.15 for p, s_ in placed):
                break
        placed.append((pos, size))
        rock = _rock(f"rock_{i}", 100 + i, size, rock_a if i % 3 else rock_b, cuts=6 if i < 4 else 3)
        rock.location = pos
        rock.rotation_euler = rot()
        parts.append(rock)
    for i in range(4):
        frag = _hull_fragment(f"hull_{i}", 300 + i, metal if i % 2 else dark, stripe)
        _place(frag, spot(0.3, 0.8), rot())
        parts.extend(frag)
    for i in range(3):
        beam = _beam(f"beam_{i}", 400 + i, metal)
        beam.location = spot(0.25, 0.8)
        beam.rotation_euler = rot()
        parts.append(beam)
    panel = _broken_panel(metal, cell)
    _place(panel, spot(0.45, 0.7), Euler((0.6, 0.3, 1.1)))
    parts.extend(panel)
    # quelques étincelles de matériau encore chaud
    for i in range(3):
        parts.append(k.sphere(f"spark_{i}", 0.012, tuple(spot(0.2, 0.7)), spark, 8, 5))

    merged = k.merge_by_material("body", parts, "")
    _preview_scale(merged)


def _preview_scale(objs: list) -> None:
    """PREVIEW_SCALE=3 agrandit la scène pour les rendus Cycles (éclairage de render_preview
    à énergie fixe, sinon surexposé sur un objet de rayon 1). Sans effet sur l'export normal."""
    import os

    scale = float(os.environ.get("PREVIEW_SCALE", "1"))
    if scale != 1:
        for o in objs:
            o.scale = (scale, scale, scale)
            o.location *= scale
