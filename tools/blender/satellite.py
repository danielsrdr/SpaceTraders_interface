"""Sonde satellite (rôle SATELLITE) : bus en isolant doré, ailes solaires, grande parabole."""

from __future__ import annotations

import math

import bpy  # doit précéder bmesh avec le module PyPI
import bmesh

import ship_kit as k


def build() -> None:
    # métal modéré : sans carte d'environnement, Three.js rend un métal pur presque noir
    foil = k.material("foil_gold", 0xE0AC48, metallic=0.55, roughness=0.36)
    foil_silver = k.material("foil_silver", 0xC9CED6, metallic=0.5, roughness=0.3)
    white = k.material("white_panel", 0xE6E9EE, metallic=0.1, roughness=0.45)
    frame_mat = k.material("frame", 0x6B7480, metallic=0.8, roughness=0.35)
    dark = k.material("dark", 0x1F252E, metallic=0.6, roughness=0.4)
    cell = k.material("solar_cell", 0x1A2A78, metallic=0.3, roughness=0.32, emission=0x1E3A8A, strength=0.12)
    glow = k.material("ion_glow", 0x9FE8FF, emission=0x38BDF8, strength=2.4)
    reg = k.material("registration", 0xFBBF24, metallic=0.2, roughness=0.45, emission=0xFBBF24, strength=0.5)
    lens = k.material("lens", 0x0B1020, metallic=0.2, roughness=0.05, emission=0x60A5FA, strength=0.6)
    rtg_mat = k.material("rtg", 0x3B4048, metallic=0.7, roughness=0.5, emission=0xF97316, strength=0.0)
    rtg_hot = k.material("rtg_hot", 0xFF8A3D, emission=0xF97316, strength=1.6)

    frame: list = []
    nav: list = []
    crew: list = []
    cargo: list = []
    fuel: list = []
    reactor: list = []
    regs: list = []

    # ---- bus : prisme octogonal emballé d'isolant multicouche froissé
    bus = k.lathe(
        "bus",
        [(0.001, -0.55), (0.62, -0.55), (0.62, 0.55), (0.001, 0.55)],
        foil,
        segments=8,
        axis="Z",
    )
    bus.rotation_euler = (0, 0, math.pi / 8)
    _crinkle(bus, 0.012, seed=3)
    frame.append(k.finish(bus, 0.0, angle=30))
    for z in (-0.58, 0.58):
        deck = k.lathe("deck", [(0.001, -0.03), (0.66, -0.03), (0.66, 0.03), (0.001, 0.03)], white, segments=8, axis="Z", location=(0, 0, z))
        deck.rotation_euler = (0, 0, math.pi / 8)
        frame.append(k.finish(deck, 0.01))
    # montants d'angle
    for i in range(8):
        a = math.pi / 8 + i * math.pi / 4
        frame.append(k.finish(k.box(f"strut_{i}", (0.04, 0.04, 1.12), (math.cos(a) * 0.63, math.sin(a) * 0.63, 0), frame_mat)))

    # ---- grande parabole (navigation / communication) sur le pont supérieur
    dish_profile = [(0.001, 0.0)]
    for i in range(1, 11):
        r = 0.62 * i / 10
        dish_profile.append((r, (r * r) / 1.6))
    outer = [(r * 1.0, z - 0.025) for r, z in reversed(dish_profile)]
    dish = k.lathe("dish", dish_profile + outer, white, segments=40, axis="Z", location=(0, 0, 0.95))
    nav.append(k.finish(dish, angle=60))
    nav.append(k.finish(k.lathe("dish_rim", [(0.615, 0.225), (0.645, 0.235), (0.645, 0.255), (0.615, 0.25)], frame_mat, 40, "Z", (0, 0, 0.95)), angle=60))
    nav.append(k.finish(k.cylinder("dish_mount", 0.09, 0.34, (0, 0, 0.78), frame_mat, segments=16), 0.01))
    # cornet d'alimentation + tripode
    nav.append(k.finish(k.cylinder("feed", 0.05, 0.16, (0, 0, 1.52), dark, segments=14, radius_top=0.035)))
    nav.append(k.finish(k.sphere("feed_tip", 0.04, (0, 0, 1.61), lens, 12, 6)))
    for i in range(3):
        a = i * 2 * math.pi / 3
        x0, y0, z0 = math.cos(a) * 0.55, math.sin(a) * 0.55, 0.95 + 0.19
        x1, y1, z1 = 0, 0, 1.48
        _rod(f"tripod_{i}", (x0, y0, z0), (x1, y1, z1), 0.012, frame_mat, nav)

    # ---- ailes solaires sur bras (±X)
    for side in (-1, 1):
        _rod(f"yoke_{side}", (side * 0.62, 0, 0), (side * 1.15, 0, 0), 0.035, frame_mat, frame)
        frame.append(k.finish(k.cylinder(f"drive_{side}", 0.08, 0.12, (side * 0.70, 0, 0), dark, (0, math.pi / 2, 0), 16), 0.01))
        for p in range(2):
            x0 = side * (1.15 + p * 1.42)
            cx = x0 + side * 0.68
            panel_frame = k.box(f"panel_frame_{side}_{p}", (1.36, 1.24, 0.035), (cx, 0, 0), frame_mat)
            frame.append(k.finish(panel_frame, 0.008))
            cells = _cell_grid(f"cells_{side}_{p}", cx, cell, cols=6, rows=5, width=1.30, height=1.18)
            frame.append(cells)
            back = k.box(f"panel_back_{side}_{p}", (1.32, 1.20, 0.01), (cx, 0, -0.022), white)
            frame.append(k.finish(back))
            if p == 0:
                _rod(f"hinge_{side}", (side * 2.51, -0.5, 0), (side * 2.51, 0.5, 0), 0.02, dark, frame)

    # ---- module électronique (crew) et charge utile (cargo) sur les faces du bus
    avionics = k.box("avionics", (0.40, 0.08, 0.40), (0, -0.66, 0.10), foil_silver)
    crew.append(k.finish(avionics, 0.01))
    for i in range(3):
        crew.append(k.finish(k.box(f"radiator_{i}", (0.34, 0.012, 0.06), (0, -0.705, 0.0 + i * 0.1), white)))
    payload = k.cylinder("payload", 0.17, 0.42, (0, 0.80, -0.08), white, (math.pi / 2, 0, 0), 20)
    cargo.append(k.finish(payload, 0.012))
    cargo.append(k.finish(k.cylinder("payload_lens", 0.12, 0.04, (0, 1.02, -0.08), lens, (math.pi / 2, 0, 0), 20)))
    cargo.append(k.finish(k.lathe("payload_hood", [(0.14, 0.0), (0.17, 0.0), (0.19, 0.16), (0.16, 0.16)], dark, 20, "Y", (0, 1.0, -0.08), False, False), angle=60))
    # viseurs d'étoiles
    for i, (x, y) in enumerate(((0.40, 0.48), (-0.40, 0.48))):
        st = k.cylinder(f"star_tracker_{i}", 0.06, 0.16, (x, y, 0.42), dark, (math.radians(-35), 0, 0), 14)
        cargo.append(k.finish(st, 0.006))
        cargo.append(k.finish(k.cylinder(f"star_lens_{i}", 0.045, 0.02, (x, y + 0.045, 0.485), lens, (math.radians(-35), 0, 0), 14)))

    # ---- réservoirs (fuel) sous le pont inférieur
    for i, (x, y) in enumerate(((0.28, 0.28), (-0.28, 0.28), (0.28, -0.28), (-0.28, -0.28))):
        fuel.append(k.finish(k.sphere(f"tank_{i}", 0.2, (x, y, -0.78), foil_silver, 24, 12)))
    fuel.append(k.finish(k.cylinder("tank_ring", 0.5, 0.05, (0, 0, -0.66), frame_mat, segments=24), 0.01))

    # ---- propulseurs ioniques + RTG sur mât arrière (reactor)
    for i, (x, z) in enumerate(((0.0, -0.95), (0.0, -0.25))):
        pass
    for i, (x, y) in enumerate(((0.18, -0.45), (-0.18, -0.45))):
        body = k.cylinder(f"ion_body_{i}", 0.09, 0.14, (x, y - 0.12, -0.45), dark, (math.pi / 2, 0, 0), 16)
        reactor.append(k.finish(body, 0.008))
        grid = k.lathe(f"ion_bell_{i}", [(0.08, 0.0), (0.11, -0.12), (0.10, -0.125), (0.07, -0.01)], frame_mat, 18, "Y", (x, y - 0.18, -0.45), False, False)
        reactor.append(k.finish(grid, angle=60))
        reactor.append(k.finish(k.cylinder(f"ion_glow_{i}", 0.085, 0.01, (x, y - 0.28, -0.45), glow, (math.pi / 2, 0, 0), 18)))
    _rod("rtg_boom", (0, -0.62, -0.25), (0, -1.45, -0.25), 0.025, frame_mat, reactor)
    rtg = k.cylinder("rtg", 0.11, 0.42, (0, -1.68, -0.25), rtg_mat, (math.pi / 2, 0, 0), 16)
    reactor.append(k.finish(rtg, 0.01))
    for i in range(8):
        a = i * math.pi / 4
        fin = k.box(f"rtg_fin_{i}", (0.012, 0.38, 0.16), (math.cos(a) * 0.17, -1.68, -0.25 + math.sin(a) * 0.17), rtg_mat)
        fin.rotation_euler = (0, -a, 0)
        reactor.append(k.finish(fin))
    reactor.append(k.finish(k.cylinder("rtg_core", 0.06, 0.03, (0, -1.905, -0.25), rtg_hot, (math.pi / 2, 0, 0), 16)))

    # ---- antennes fouet et immatriculation
    _rod("whip_a", (0.45, -0.3, 0.6), (0.85, -0.55, 1.4), 0.01, frame_mat, nav)
    _rod("whip_b", (-0.45, 0.3, -0.6), (-0.8, 0.6, -1.35), 0.01, frame_mat, nav)
    reg_plate = k.box("reg_plate", (0.32, 0.012, 0.10), (0.30, -0.64, -0.32), reg)
    regs.append(k.finish(reg_plate, 0.003))

    k.merge_by_material("hotspot-frame", frame, "hotspot-frame")
    k.merge_by_material("hotspot-nav", nav, "hotspot-nav")
    k.merge_by_material("hotspot-crew", crew, "hotspot-crew")
    k.merge_by_material("hotspot-cargo", cargo, "hotspot-cargo")
    k.merge_by_material("hotspot-fuel", fuel, "hotspot-fuel")
    k.merge_by_material("hotspot-reactor", reactor, "hotspot-reactor")
    k.merge_by_material("hotspot-reg", regs, "hotspot-reg")


def _rod(name, a, b, radius, mat, bucket) -> None:
    from mathutils import Vector

    va, vb = Vector(a), Vector(b)
    d = vb - va
    obj = k.cylinder(name, radius, d.length, tuple((va + vb) / 2), mat, segments=8)
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    bucket.append(k.finish(obj))


def _cell_grid(name, cx, mat, cols, rows, width, height):
    bm = bmesh.new()
    gap = 0.018
    cw = (width - gap * (cols + 1)) / cols
    ch = (height - gap * (rows + 1)) / rows
    for c in range(cols):
        for r in range(rows):
            x = cx - width / 2 + gap + c * (cw + gap) + cw / 2
            y = -height / 2 + gap + r * (ch + gap) + ch / 2
            geom = bmesh.ops.create_cube(bm, size=1.0)
            for v in geom["verts"]:
                v.co.x = x + v.co.x * cw
                v.co.y = y + v.co.y * ch
                v.co.z = 0.02 + v.co.z * 0.008
    obj = k.object_from_bmesh(name, bm, mat)
    k.smooth_by_angle(obj, 30)
    return obj


def _crinkle(obj, amount: float, seed: int) -> None:
    """Froissage déterministe de l'isolant : on subdivise puis on déplace les sommets."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=5, use_grid_fill=True)
    r = k.rng(seed)
    for v in bm.verts:
        if abs(v.co.z) < 0.54 and v.co.length > 0.1:
            n = v.co.copy()
            n.z = 0
            if n.length:
                n.normalize()
                v.co += n * r.uniform(-amount, amount)
    bm.to_mesh(obj.data)
    bm.free()
