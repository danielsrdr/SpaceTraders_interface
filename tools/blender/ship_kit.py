"""Petite boîte à outils de modélisation hard-surface pour bpy (Blender en module).

Convention : Blender est Z-up ; l'avant des vaisseaux pointe vers +Y.
À l'export glTF (Y-up), +Y Blender devient -Z Three.js : la proue reste donc
vers -Z, comme pour les modèles procéduraux de `ship-procedural.builder.ts`.
"""

from __future__ import annotations

import math
import random

import bpy  # doit précéder bmesh avec le module PyPI
import bmesh
from mathutils import Matrix, Vector

# ---------------------------------------------------------------- scène


def reset_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.objects):
        for block in list(coll):
            coll.remove(block)


def srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_color(value: int) -> tuple[float, float, float, float]:
    r = ((value >> 16) & 255) / 255
    g = ((value >> 8) & 255) / 255
    b = (value & 255) / 255
    return (srgb_to_linear(r), srgb_to_linear(g), srgb_to_linear(b), 1.0)


def material(
    name: str,
    color: int,
    metallic: float = 0.0,
    roughness: float = 0.5,
    emission: int | None = None,
    strength: float = 0.0,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = hex_color(color)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emission is not None and strength > 0:
        bsdf.inputs["Emission Color"].default_value = hex_color(emission)
        bsdf.inputs["Emission Strength"].default_value = strength
    mat.diffuse_color = hex_color(color)
    return mat


# ---------------------------------------------------------------- objets


def _link(obj: bpy.types.Object) -> bpy.types.Object:
    bpy.context.scene.collection.objects.link(obj)
    return obj


def object_from_bmesh(name: str, bm: bmesh.types.BMesh, mat: bpy.types.Material) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    return _link(obj)


def chamfer_ring(w: float, h: float, c: float, zc: float = 0.0) -> list[tuple[float, float]]:
    """Section octogonale (rectangle chanfreiné) dans le plan XZ, sens horaire depuis le haut."""
    c = max(0.0, min(c, w * 0.95, h * 0.95))
    return [
        (-w + c, zc + h),
        (w - c, zc + h),
        (w, zc + h - c),
        (w, zc - h + c),
        (w - c, zc - h),
        (-w + c, zc - h),
        (-w, zc - h + c),
        (-w, zc + h - c),
    ]


def loft(
    name: str,
    sections: list[tuple[float, float, float, float, float]],
    mat: bpy.types.Material,
    x: float = 0.0,
) -> bpy.types.Object:
    """Coque lissée le long de Y. Chaque section : (y, demi-largeur, demi-hauteur, centre z, chanfrein)."""
    bm = bmesh.new()
    rings = []
    for y, w, h, zc, c in sections:
        ring = [bm.verts.new((x + px, y, pz)) for px, pz in chamfer_ring(w, h, c, zc)]
        rings.append(ring)
    n = len(rings[0])
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return object_from_bmesh(name, bm, mat)


def lathe(
    name: str,
    profile: list[tuple[float, float]],
    mat: bpy.types.Material,
    segments: int = 32,
    axis: str = "Y",
    location: tuple[float, float, float] = (0, 0, 0),
    cap_start: bool = True,
    cap_end: bool = True,
    radial_scale: float = 1.0,
) -> bpy.types.Object:
    """Révolution d'un profil (rayon, position axiale) autour de l'axe donné."""
    bm = bmesh.new()
    rings = []
    for r, t in profile:
        r *= radial_scale
        ring = []
        for s in range(segments):
            a = 2 * math.pi * s / segments
            u, v = math.cos(a) * r, math.sin(a) * r
            if axis == "Y":
                co = (u, t, v)
            elif axis == "Z":
                co = (u, v, t)
            else:
                co = (t, u, v)
            ring.append(bm.verts.new(co))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for i in range(segments):
            j = (i + 1) % segments
            bm.faces.new((a[i], a[j], b[j], b[i]))
    if cap_start and profile[0][0] > 1e-5:
        bm.faces.new(list(reversed(rings[0])))
    if cap_end and profile[-1][0] > 1e-5:
        bm.faces.new(rings[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = object_from_bmesh(name, bm, mat)
    obj.location = location
    return obj


def box(
    name: str,
    size: tuple[float, float, float],
    location: tuple[float, float, float],
    mat: bpy.types.Material,
    rotation: tuple[float, float, float] = (0, 0, 0),
    taper: tuple[float, float] = (1.0, 1.0),
) -> bpy.types.Object:
    """Pavé ; `taper` réduit la face supérieure (+Z) en X et Y pour des formes biseautées."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        if v.co.z > 0:
            v.co.x *= taper[0]
            v.co.y *= taper[1]
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
    obj = object_from_bmesh(name, bm, mat)
    obj.location = location
    obj.rotation_euler = rotation
    return obj


def cylinder(
    name: str,
    radius: float,
    depth: float,
    location: tuple[float, float, float],
    mat: bpy.types.Material,
    rotation: tuple[float, float, float] = (0, 0, 0),
    segments: int = 24,
    radius_top: float | None = None,
) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        segments=segments,
        radius1=radius,
        radius2=radius if radius_top is None else radius_top,
        depth=depth,
    )
    obj = object_from_bmesh(name, bm, mat)
    obj.location = location
    obj.rotation_euler = rotation
    return obj


def sphere(name: str, radius: float, location, mat, segments: int = 24, rings: int = 12) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=rings, radius=radius)
    obj = object_from_bmesh(name, bm, mat)
    obj.location = location
    return obj


def plate(
    name: str,
    outline: list[tuple[float, float]],
    thickness: float,
    mat: bpy.types.Material,
    plane: str = "XY",
    offset: float = 0.0,
) -> bpy.types.Object:
    """Extrude un contour 2D (ailes, pylônes, ailerons). `plane` = plan du contour."""
    bm = bmesh.new()
    lo, hi = [], []
    for a, b in outline:
        for t, dest in ((offset - thickness / 2, lo), (offset + thickness / 2, hi)):
            if plane == "XY":
                co = (a, b, t)
            elif plane == "YZ":
                co = (t, a, b)
            else:  # XZ
                co = (a, t, b)
            dest.append(bm.verts.new(co))
    n = len(outline)
    bm.faces.new(lo)
    bm.faces.new(list(reversed(hi)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return object_from_bmesh(name, bm, mat)


def mirror_x(obj: bpy.types.Object, name: str | None = None) -> bpy.types.Object:
    dup = obj.copy()
    dup.data = obj.data.copy()
    dup.name = name or obj.name + "_R"
    _link(dup)
    dup.location.x = -obj.location.x
    dup.rotation_euler = (obj.rotation_euler.x, -obj.rotation_euler.y, -obj.rotation_euler.z)
    if abs(obj.location.x) < 1e-6:
        # objet centré : on retourne la géométrie elle-même
        dup.data.transform(Matrix.Scale(-1, 4, (1, 0, 0)))
        dup.data.flip_normals()
    return dup


# ---------------------------------------------------------------- finitions


def bevel(obj: bpy.types.Object, width: float, segments: int = 2, angle_deg: float = 32.0) -> None:
    mod = obj.modifiers.new("bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(angle_deg)
    mod.harden_normals = False
    mod.use_clamp_overlap = True


def apply_modifiers(obj: bpy.types.Object) -> None:
    if not obj.modifiers:
        return
    dg = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(dg)
    mesh = bpy.data.meshes.new_from_object(evaluated)
    old = obj.data
    obj.modifiers.clear()
    obj.data = mesh
    bpy.data.meshes.remove(old)


def smooth_by_angle(obj: bpy.types.Object, angle_deg: float = 34.0) -> None:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    limit = math.radians(angle_deg)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        if not e.is_manifold or e.calc_face_angle(math.pi) > limit:
            e.smooth = False
    bm.to_mesh(obj.data)
    bm.free()


def finish(obj: bpy.types.Object, bevel_width: float = 0.0, segments: int = 2, angle: float = 34.0) -> bpy.types.Object:
    if bevel_width > 0:
        bevel(obj, bevel_width, segments)
    apply_modifiers(obj)
    smooth_by_angle(obj, angle)
    return obj


def join(name: str, objects: list[bpy.types.Object]) -> bpy.types.Object:
    """Fusionne les objets (après application de leurs transformations)."""
    bm = bmesh.new()
    mats: list[bpy.types.Material] = []
    for obj in objects:
        apply_modifiers(obj)
        tmp = bmesh.new()
        tmp.from_mesh(obj.data)
        tmp.transform(obj.matrix_basis)
        if obj.matrix_basis.determinant() < 0:
            bmesh.ops.reverse_faces(tmp, faces=tmp.faces)
        index_map = []
        for m in obj.data.materials:
            if m not in mats:
                mats.append(m)
            index_map.append(mats.index(m))
        for f in tmp.faces:
            f.material_index = index_map[f.material_index] if index_map else 0
        mesh = bpy.data.meshes.new("_tmp")
        tmp.to_mesh(mesh)
        tmp.free()
        bm.from_mesh(mesh)
        bpy.data.meshes.remove(mesh)
    for obj in objects:
        data = obj.data
        bpy.data.objects.remove(obj)
        if data.users == 0:
            bpy.data.meshes.remove(data)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    return _link(obj)


def tag(obj: bpy.types.Object, hotspot: str) -> bpy.types.Object:
    """Le nom de hotspot voyage dans les `extras` glTF (userData côté Three.js)."""
    obj["hotspot"] = hotspot
    return obj


def merge_by_material(prefix: str, objects: list[bpy.types.Object], hotspot: str) -> list[bpy.types.Object]:
    """Regroupe un ensemble de pièces en un objet par matériau, tous tagués du même hotspot."""
    buckets: dict[str, list[bpy.types.Object]] = {}
    for obj in objects:
        key = obj.data.materials[0].name if obj.data.materials else "none"
        buckets.setdefault(key, []).append(obj)
    out = []
    for key, objs in buckets.items():
        merged = join(f"{prefix}-{key}", objs)
        out.append(tag(merged, hotspot))
    return out


def rng(seed: int) -> random.Random:
    return random.Random(seed)


# ---------------------------------------------------------------- export & rendu


def export_glb(path: str) -> None:
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_extras=True,
        export_normals=True,
        export_texcoords=False,
        export_materials="EXPORT",
        export_cameras=False,
        export_lights=False,
        export_animations=False,
    )


def stats() -> tuple[int, int]:
    tris = 0
    verts = 0
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        m = obj.data
        m.calc_loop_triangles()
        tris += len(m.loop_triangles)
        verts += len(m.vertices)
    return verts, tris
