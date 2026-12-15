"""Station de carburant (FUEL_STATION) : réservoirs sur poutre, bras de ravitaillement, quai."""

from __future__ import annotations

import math

from mathutils import Vector

import ship_kit as k

ORANGE = 0xEA580C
ORANGE_GLOW = 0xFB923C


def _rod(name, a, b, radius, mat, bucket) -> None:
    va, vb = Vector(a), Vector(b)
    d = vb - va
    obj = k.cylinder(name, radius, d.length, tuple((va + vb) / 2), mat, segments=8)
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    bucket.append(k.finish(obj))


def build() -> None:
    hull = k.material("hull", 0xC9D0D8, metallic=0.5, roughness=0.4)
    hull_dark = k.material("hull_dark", 0x5B6573, metallic=0.55, roughness=0.42)
    gunmetal = k.material("gunmetal", 0x262D37, metallic=0.6, roughness=0.38)
    tank = k.material("tank", 0xC3CAD3, metallic=0.3, roughness=0.42)
    accent = k.material("accent", ORANGE, metallic=0.3, roughness=0.42, emission=ORANGE, strength=0.25)
    glow = k.material("glow", 0xFFC58F, emission=ORANGE_GLOW, strength=2.2)
    windows = k.material("windows", 0x0B3B5C, roughness=0.12, emission=0x38BDF8, strength=1.4)
    lamp_red = k.material("lamp_red", 0xFF4D4D, emission=0xFF2222, strength=2.0)
    lamp_green = k.material("lamp_green", 0x5CFF8A, emission=0x22FF66, strength=2.0)

    body: list = []

    # ---- poutre treillis principale le long de X
    L, s = 0.9, 0.055
    for y in (-s, s):
        for z in (-s, s):
            _rod(f"chord_{y}_{z}", (-L, y, z), (L, y, z), 0.012, hull_dark, body)
    n = 12
    for i in range(n):
        x0 = -L + i * 2 * L / n
        x1 = x0 + 2 * L / n
        _rod(f"diag_a_{i}", (x0, -s, s), (x1, s, s), 0.007, gunmetal, body)
        _rod(f"diag_b_{i}", (x0, -s, -s), (x1, s, -s), 0.007, gunmetal, body)
        _rod(f"diag_c_{i}", (x0, s, -s), (x1, s, s), 0.007, gunmetal, body)
        _rod(f"diag_d_{i}", (x0, -s, -s), (x1, -s, s), 0.007, gunmetal, body)

    # ---- réservoirs sphériques au-dessus et au-dessous de la poutre
    tank_x = (-0.7, -0.33, 0.33, 0.7)
    for i, x in enumerate(tank_x):
        for side in (-1, 1):
            z = side * 0.24
            body.append(k.finish(k.sphere(f"tank_{i}_{side}", 0.165, (x, 0, z), tank, 32, 16), angle=60))
            band = k.lathe(
                f"tank_band_{i}_{side}",
                [(0.166, -0.025), (0.171, -0.02), (0.171, 0.02), (0.166, 0.025)],
                accent,
                32,
                "Z",
                (x, 0, z),
                cap_start=False,
                cap_end=False,
            )
            body.append(k.finish(band, angle=50))
            # berceau reliant le réservoir à la poutre
            body.append(k.finish(k.cylinder(f"saddle_{i}_{side}", 0.05, 0.07, (x, 0, side * 0.09), hull_dark, segments=12)))
            body.append(k.finish(k.cylinder(f"valve_{i}_{side}", 0.025, 0.04, (x, 0, side * 0.415), gunmetal, segments=10)))

    # ---- module de contrôle central
    core = k.loft(
        "control",
        [
            (-0.16, 0.13, 0.13, 0.0, 0.05),
            (0.0, 0.16, 0.16, 0.0, 0.06),
            (0.16, 0.13, 0.13, 0.0, 0.05),
        ],
        hull,
    )
    core.rotation_euler = (0, 0, math.pi / 2)  # le loft suit Y : on l'oriente le long de X
    body.append(k.finish(core, 0.015))
    for side in (-1, 1):
        body.append(k.finish(k.box(f"window_{side}", (0.2, 0.01, 0.035), (0, side * 0.162, 0.07), windows)))
        body.append(k.finish(k.box(f"stripe_{side}", (0.3, 0.012, 0.03), (0, side * 0.162, -0.06), accent)))

    # ---- bras de ravitaillement et quais (vers ±Y)
    for side in (-1, 1):
        _rod(f"arm_root_{side}", (0, side * 0.15, 0), (0, side * 0.45, 0.06), 0.02, hull_dark, body)
        _rod(f"arm_tip_{side}", (0, side * 0.45, 0.06), (0, side * 0.7, 0.0), 0.016, hull_dark, body)
        body.append(k.finish(k.sphere(f"elbow_{side}", 0.03, (0, side * 0.45, 0.06), gunmetal, 12, 6)))
        _rod(f"hose_{side}", (0.02, side * 0.15, -0.02), (0.02, side * 0.68, -0.03), 0.009, accent, body)
        clamp = k.cylinder(f"clamp_{side}", 0.06, 0.06, (0, side * 0.73, 0), hull, (math.pi / 2, 0, 0), 20)
        body.append(k.finish(clamp, 0.01))
        body.append(k.finish(k.cylinder(f"clamp_glow_{side}", 0.045, 0.01, (0, side * 0.765, 0), glow, (math.pi / 2, 0, 0), 20)))

    # ---- extrémités de poutre : balises et panneaux de signalisation orange
    for side in (-1, 1):
        cap = k.box(f"end_cap_{side}", (0.06, 0.16, 0.16), (side * 0.93, 0, 0), hull_dark)
        body.append(k.finish(cap, 0.01))
        sign = k.box(f"sign_{side}", (0.012, 0.22, 0.08), (side * 0.965, 0, 0), accent)
        body.append(k.finish(sign, 0.004))
        body.append(k.finish(k.sphere(f"beacon_{side}", 0.025, (side * 0.93, 0, 0.1), glow, 10, 6)))
        lamp = lamp_green if side > 0 else lamp_red
        body.append(k.finish(k.sphere(f"nav_{side}", 0.018, (side * 0.93, 0.09, -0.09), lamp, 8, 5)))

    k.merge_by_material("body", body, "")
