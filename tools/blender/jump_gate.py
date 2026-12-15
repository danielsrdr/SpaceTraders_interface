"""Portail de saut (JUMP_GATE) : anneau segmenté à plat, émetteurs, champ intérieur."""

from __future__ import annotations

import math

import bpy  # doit précéder bmesh avec le module PyPI
import bmesh

import ship_kit as k

CYAN = 0x06B6D4
GLOW = 0x22D3EE


def arc_sweep(name, profile, a0, a1, steps, mat):
    """Balaye un profil fermé (r, z) autour de Z entre les angles a0 et a1, extrémités fermées."""
    bm = bmesh.new()
    rings = []
    for s in range(steps + 1):
        a = a0 + (a1 - a0) * s / steps
        ca, sa = math.cos(a), math.sin(a)
        rings.append([bm.verts.new((ca * r, sa * r, z)) for r, z in profile])
    n = len(profile)
    for ra, rb in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((ra[i], ra[j], rb[j], rb[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k.object_from_bmesh(name, bm, mat)


def chamfer_profile(r0, r1, h, c):
    """Section rectangulaire chanfreinée dans le plan (r, z)."""
    return [
        (r0 + c, -h), (r1 - c, -h), (r1, -h + c), (r1, h - c),
        (r1 - c, h), (r0 + c, h), (r0, h - c), (r0, -h + c),
    ]


def build() -> None:
    hull = k.material("gate_hull", 0x6F7B88, metallic=0.5, roughness=0.42)
    dark = k.material("gate_dark", 0x2A323D, metallic=0.55, roughness=0.45)
    accent = k.material("gate_accent", CYAN, metallic=0.4, roughness=0.35, emission=CYAN, strength=0.25)
    glow = k.material("gate_glow", 0x9FF4FF, emission=GLOW, strength=2.4)
    field = k.material("portal_field", 0x22D3EE, roughness=0.2, emission=GLOW, strength=1.2)
    bsdf = field.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Alpha"].default_value = 0.4
    if hasattr(field, "blend_method"):
        field.blend_method = "BLEND"
    if hasattr(field, "surface_render_method"):
        field.surface_render_method = "BLENDED"

    body: list = []
    spin: list = []

    segments = 8
    gap = math.radians(3.2)
    step = 2 * math.pi / segments
    for i in range(segments):
        a0 = i * step + gap / 2
        a1 = (i + 1) * step - gap / 2
        seg = arc_sweep(f"segment_{i}", chamfer_profile(0.70, 0.90, 0.075, 0.03), a0, a1, 8, hull)
        body.append(k.finish(seg, 0.008, angle=30))
        # rainure lumineuse sur le dessus et le dessous
        for z in (0.078, -0.078):
            groove = arc_sweep(f"groove_{i}_{z}", chamfer_profile(0.77, 0.83, 0.008, 0.0), a0 + 0.04, a1 - 0.04, 6, glow)
            groove.location.z = z
            body.append(k.finish(groove, angle=30))
        # bande intérieure sombre (bobines)
        coil = arc_sweep(f"coil_{i}", chamfer_profile(0.665, 0.705, 0.05, 0.012), a0 + 0.02, a1 - 0.02, 6, dark)
        body.append(k.finish(coil, angle=30))

    # jonctions + émetteurs entre segments
    for i in range(segments):
        a = i * step
        ca, sa = math.cos(a), math.sin(a)
        joint = k.box(f"joint_{i}", (0.26, 0.09, 0.20), (ca * 0.80, sa * 0.80, 0), dark)
        joint.rotation_euler = (0, 0, a)
        body.append(k.finish(joint, 0.012))
        clamp_ = k.box(f"clamp_{i}", (0.30, 0.05, 0.22), (ca * 0.80, sa * 0.80, 0), accent)
        clamp_.rotation_euler = (0, 0, a)
        body.append(k.finish(clamp_, 0.008))
        if i % 2 == 0:
            # émetteur orienté vers le centre
            em = k.cylinder(f"emitter_{i}", 0.045, 0.16, (ca * 0.60, sa * 0.60, 0), dark, segments=12, radius_top=0.025)
            em.rotation_mode = "ZYX"
            em.rotation_euler = (0, -math.pi / 2, a)
            body.append(k.finish(em, 0.005))
            body.append(k.finish(k.sphere(f"emitter_tip_{i}", 0.032, (ca * 0.515, sa * 0.515, 0), glow, 12, 6)))
        else:
            # pylône extérieur avec feu
            py = k.box(f"pylon_{i}", (0.20, 0.06, 0.06), (ca * 0.99, sa * 0.99, 0), hull, taper=(0.6, 1.0))
            py.rotation_euler = (0, 0, a)
            body.append(k.finish(py, 0.01))
            body.append(k.finish(k.sphere(f"pylon_lamp_{i}", 0.022, (ca * 1.09, sa * 1.09, 0), glow, 10, 6)))

    # champ intérieur
    disc = k.lathe("field", [(0.001, -0.004), (0.56, -0.004), (0.56, 0.004), (0.001, 0.004)], field, segments=48, axis="Z")
    body.append(k.finish(disc, angle=60))

    # anneau extérieur qui tourne (spin) : rail fin + nacelles
    rail = arc_sweep("spin_rail", chamfer_profile(0.955, 0.975, 0.018, 0.005), 0.0, 2 * math.pi, 64, dark)
    rail.location.z = 0.16
    spin.append(k.finish(rail, angle=30))
    for i in range(3):
        a = i * 2 * math.pi / 3 + 0.4
        ca, sa = math.cos(a), math.sin(a)
        pod = k.box(f"spin_pod_{i}", (0.12, 0.07, 0.06), (ca * 0.965, sa * 0.965, 0.16), accent)
        pod.rotation_euler = (0, 0, a)
        spin.append(k.finish(pod, 0.01))
        spin.append(k.finish(k.sphere(f"spin_lamp_{i}", 0.018, (ca * 0.965, sa * 0.965, 0.20), glow, 10, 6)))
    # bras de support du rail
    for i in range(segments):
        if i % 2:
            continue
        a = i * step + step / 2
        ca, sa = math.cos(a), math.sin(a)
        arm = k.box(f"rail_arm_{i}", (0.10, 0.025, 0.02), (ca * 0.91, sa * 0.91, 0.12), dark)
        arm.rotation_euler = (0, 0, a)
        body.append(k.finish(arm))
        post = k.box(f"rail_post_{i}", (0.02, 0.02, 0.09), (ca * 0.955, sa * 0.955, 0.12), dark)
        body.append(k.finish(post))

    k.merge_by_material("body", body, "")
    k.merge_by_material("spin", spin, "")
