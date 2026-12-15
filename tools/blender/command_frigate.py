"""Frégate de commandement (rôle COMMAND, le vaisseau de départ SpaceTraders)."""

from __future__ import annotations

import math

import ship_kit as k

ACCENT = 0xEAB308
NACELLE_X = 1.52
NACELLE_SCALE = 0.84  # couleur de rôle COMMAND dans ship-procedural.builder.ts


def build() -> None:
    hull = k.material("hull", 0xC9D0D8, metallic=0.55, roughness=0.38)
    hull_dark = k.material("hull_dark", 0x5B6573, metallic=0.6, roughness=0.42)
    gunmetal = k.material("gunmetal", 0x262D37, metallic=0.75, roughness=0.36)
    accent = k.material("accent", ACCENT, metallic=0.35, roughness=0.4, emission=ACCENT, strength=0.12)
    glass = k.material("glass", 0x0B3B5C, metallic=0.2, roughness=0.12, emission=0x38BDF8, strength=1.4)
    glow = k.material("engine_glow", 0x8BEFFF, metallic=0.0, roughness=0.3, emission=0x22D3EE, strength=2.2)
    nozzle = k.material("nozzle", 0x3A3F47, metallic=0.9, roughness=0.3)
    reg = k.material("registration", 0xFBBF24, metallic=0.2, roughness=0.45, emission=0xFBBF24, strength=0.5)
    lamp_red = k.material("lamp_red", 0xFF4D4D, emission=0xFF2222, strength=2.0)
    lamp_green = k.material("lamp_green", 0x5CFF8A, emission=0x22FF66, strength=2.0)
    sensor = k.material("sensor", 0x93C5FD, metallic=0.3, roughness=0.3, emission=0x60A5FA, strength=0.9)

    frame: list = []
    crew: list = []
    nav: list = []
    fuel: list = []
    reactor: list = []
    cargo: list = []
    regs: list = []

    # ---- coque principale : proue effilée, ventre plat, poupe large
    main = k.loft(
        "hull_main",
        [
            (-2.55, 0.62, 0.36, 0.00, 0.20),
            (-2.05, 0.76, 0.44, 0.03, 0.24),
            (-1.10, 0.86, 0.50, 0.05, 0.28),
            (0.10, 0.88, 0.50, 0.05, 0.30),
            (1.20, 0.78, 0.44, 0.03, 0.27),
            (2.15, 0.56, 0.32, 0.00, 0.20),
            (2.85, 0.30, 0.18, -0.04, 0.11),
            (3.35, 0.07, 0.05, -0.07, 0.03),
        ],
        hull,
    )
    frame.append(k.finish(main, 0.035))

    # dorsale + plaques de blindage latérales (teinte sombre)
    spine = k.loft(
        "spine",
        [
            (-2.35, 0.26, 0.08, 0.53, 0.05),
            (-0.80, 0.30, 0.10, 0.58, 0.06),
            (1.10, 0.20, 0.07, 0.50, 0.04),
            (2.05, 0.06, 0.03, 0.34, 0.01),
        ],
        hull_dark,
    )
    frame.append(k.finish(spine, 0.02))
    for side in (-1, 1):
        armor = k.loft(
            f"armor_{side}",
            [
                (-2.20, 0.05, 0.22, -0.02, 0.02),
                (-1.00, 0.06, 0.28, 0.02, 0.03),
                (0.80, 0.06, 0.26, 0.02, 0.03),
                (1.75, 0.04, 0.16, 0.00, 0.02),
            ],
            hull_dark,
            x=side * 0.86,
        )
        frame.append(k.finish(armor, 0.015))
    # bande de ceinture jaune qui suit la coque (identité COMMAND)
    waist = k.loft(
        "waist_stripe",
        [
            (-2.05, 0.775, 0.035, 0.06, 0.0),
            (-1.10, 0.875, 0.035, 0.06, 0.0),
            (0.10, 0.895, 0.035, 0.06, 0.0),
            (1.20, 0.795, 0.035, 0.05, 0.0),
            (2.15, 0.575, 0.03, 0.02, 0.0),
            (2.85, 0.315, 0.02, -0.03, 0.0),
            (3.20, 0.14, 0.012, -0.05, 0.0),
        ],
        accent,
    )
    frame.append(k.finish(waist, angle=40))

    # liseré de proue jaune
    nose_band = k.loft(
        "nose_band",
        [
            (2.38, 0.50, 0.29, 0.00, 0.18),
            (2.52, 0.46, 0.27, -0.005, 0.17),
        ],
        accent,
    )
    nose_band.scale = (1.025, 1.0, 1.03)
    frame.append(k.finish(nose_band))

    # ---- passerelle de commandement à gradins + verrière
    bridge = k.loft(
        "bridge",
        [
            (-0.95, 0.42, 0.20, 0.66, 0.10),
            (-0.10, 0.44, 0.22, 0.70, 0.11),
            (0.55, 0.36, 0.17, 0.66, 0.09),
            (0.85, 0.22, 0.08, 0.60, 0.05),
        ],
        hull,
    )
    crew.append(k.finish(bridge, 0.025))
    bridge_top = k.loft(
        "bridge_top",
        [
            (-0.70, 0.28, 0.10, 0.94, 0.06),
            (0.10, 0.30, 0.11, 0.96, 0.07),
            (0.45, 0.20, 0.06, 0.92, 0.04),
        ],
        hull_dark,
    )
    crew.append(k.finish(bridge_top, 0.02))
    canopy = k.loft(
        "canopy",
        [
            (0.30, 0.37, 0.055, 0.78, 0.03),
            (0.62, 0.30, 0.045, 0.70, 0.025),
            (0.80, 0.18, 0.03, 0.64, 0.015),
        ],
        glass,
    )
    crew.append(k.finish(canopy, 0.01))
    for side in (-1, 1):
        k.finish(
            win := k.box(f"side_window_{side}", (0.012, 0.42, 0.05), (side * 0.435, -0.35, 0.74), glass)
        )
        crew.append(win)

    # ---- mât d'antenne, radôme et parabole dorsale
    mast = k.cylinder("mast", 0.022, 0.75, (0, -0.45, 1.38), gunmetal, segments=10)
    nav.append(k.finish(mast))
    nav.append(k.finish(k.sphere("radome", 0.075, (0, -0.45, 1.77), sensor, 16, 8)))
    for z, length in ((1.25, 0.42), (1.48, 0.28)):
        nav.append(k.finish(k.box(f"yard_{z}", (length, 0.025, 0.02), (0, -0.45, z), gunmetal)))
    dish = k.lathe(
        "dish",
        [(0.001, 0.0), (0.10, 0.012), (0.18, 0.04), (0.22, 0.07), (0.205, 0.075), (0.16, 0.05), (0.08, 0.025), (0.001, 0.018)],
        hull,
        segments=24,
        axis="Z",
        location=(0, 0.25, 1.08),
    )
    dish.rotation_euler = (math.radians(-30), 0, 0)
    nav.append(k.finish(dish))
    nav.append(k.finish(k.cylinder("dish_post", 0.03, 0.12, (0, 0.2, 1.03), gunmetal, segments=10)))

    # ---- soute ventrale
    pod = k.loft(
        "cargo_pod",
        [
            (-1.45, 0.50, 0.17, -0.58, 0.08),
            (-0.20, 0.56, 0.20, -0.62, 0.10),
            (1.00, 0.46, 0.16, -0.56, 0.08),
            (1.40, 0.26, 0.08, -0.48, 0.04),
        ],
        hull_dark,
    )
    cargo.append(k.finish(pod, 0.025))
    for i, y in enumerate((-1.05, -0.55, -0.05, 0.45)):
        cargo.append(k.finish(k.box(f"cargo_rib_{i}", (1.16, 0.06, 0.40), (0, y, -0.60), gunmetal), 0.008))

    # ---- pylônes et nacelles moteurs
    for side in (-1, 1):
        sx = side * NACELLE_X
        frame.extend(_pylon_parts(k, side, hull_dark, accent))

        body = k.lathe(
            f"nacelle_{side}",
            [
                (0.001, 0.95),
                (0.14, 0.93),
                (0.24, 0.84),
                (0.30, 0.66),
                (0.32, 0.30),
                (0.33, -1.30),
                (0.31, -1.70),
                (0.27, -1.90),
            ],
            hull,
            segments=28,
            location=(sx, 0, -0.12),
            radial_scale=NACELLE_SCALE,
        )
        fuel.append(k.finish(body, 0.0, angle=40))
        # anneaux de renfort et carénage sombre
        for j, y in enumerate((0.15, -0.55, -1.25)):
            ring = k.lathe(
                f"nacelle_ring_{side}_{j}",
                [(0.330, y + 0.07), (0.345, y + 0.05), (0.345, y - 0.05), (0.330, y - 0.07)],
                gunmetal if j else accent,
                segments=28,
                location=(sx, 0, -0.12),
            radial_scale=NACELLE_SCALE,
            )
            fuel.append(k.finish(ring, angle=50))
        intake = k.lathe(
            f"intake_{side}",
            [(0.001, 0.90), (0.10, 0.90), (0.13, 0.88)],
            gunmetal,
            segments=20,
            location=(sx, 0.0, -0.12),
            radial_scale=NACELLE_SCALE,
            cap_end=False,
        )
        fuel.append(k.finish(intake))

        bell = k.lathe(
            f"bell_{side}",
            [(0.25, -1.86), (0.26, -2.02), (0.30, -2.25), (0.33, -2.42), (0.31, -2.43), (0.27, -2.26), (0.22, -2.04), (0.20, -1.90)],
            nozzle,
            segments=28,
            location=(sx, 0, -0.12),
            radial_scale=NACELLE_SCALE,
            cap_start=False,
            cap_end=False,
        )
        reactor.append(k.finish(bell, angle=50))
        flame = k.lathe(
            f"glow_{side}",
            [(0.001, -1.96), (0.21, -1.98), (0.27, -2.30), (0.001, -2.18)],
            glow,
            segments=24,
            location=(sx, 0, -0.12),
            radial_scale=NACELLE_SCALE,
        )
        reactor.append(k.finish(flame, angle=60))

        # ailerons verticaux à l'arrière des nacelles
        fin = k.plate(
            f"fin_{side}",
            [(-1.70, 0.10), (-1.00, 0.10), (-1.45, 0.72), (-1.80, 0.72)],
            0.05,
            hull_dark,
            plane="YZ",
            offset=sx,
        )
        frame.append(k.finish(fin, 0.012))
        tip = k.box(f"fin_tip_{side}", (0.06, 0.36, 0.04), (sx, -1.62, 0.74), accent)
        frame.append(k.finish(tip, 0.01))
        frame.append(
            k.finish(k.sphere(f"nav_lamp_{side}", 0.03, (sx, -1.82, 0.74), lamp_green if side > 0 else lamp_red, 10, 6))
        )

    # ---- bloc propulseur central et tuyère principale
    stern = k.loft(
        "stern_block",
        [
            (-2.95, 0.46, 0.27, -0.02, 0.14),
            (-2.75, 0.56, 0.32, -0.01, 0.17),
            (-2.50, 0.62, 0.36, 0.00, 0.20),
        ],
        gunmetal,
    )
    reactor.append(k.finish(stern, 0.02))
    main_bell = k.lathe(
        "main_bell",
        [(0.34, -2.92), (0.36, -3.08), (0.42, -3.30), (0.45, -3.42), (0.42, -3.43), (0.37, -3.30), (0.31, -3.08), (0.29, -2.95)],
        nozzle,
        segments=32,
        location=(0, 0, -0.03),
        cap_start=False,
        cap_end=False,
    )
    reactor.append(k.finish(main_bell, angle=50))
    main_glow = k.lathe(
        "main_glow",
        [(0.001, -3.00), (0.31, -3.02), (0.38, -3.32), (0.001, -3.18)],
        glow,
        segments=28,
        location=(0, 0, -0.03),
    )
    reactor.append(k.finish(main_glow, angle=60))
    for side in (-1, 1):
        small = k.lathe(
            f"aux_bell_{side}",
            [(0.10, -2.88), (0.12, -3.05), (0.14, -3.14), (0.12, -3.15), (0.09, -3.04), (0.08, -2.90)],
            nozzle,
            segments=16,
            location=(side * 0.42, 0, 0.18),
            cap_start=False,
            cap_end=False,
        )
        reactor.append(k.finish(small, angle=50))
        reactor.append(
            k.finish(
                k.lathe(
                    f"aux_glow_{side}",
                    [(0.001, -2.95), (0.09, -2.96), (0.115, -3.10), (0.001, -3.04)],
                    glow,
                    segments=14,
                    location=(side * 0.42, 0, 0.18),
                ),
                angle=60,
            )
        )

    # ---- plaque d'immatriculation, feux, propulseurs RCS et détails
    for side in (-1, 1):
        plate_obj = k.box(f"reg_plate_{side}", (0.012, 0.50, 0.12), (side * 0.885, -0.25, 0.10), reg)
        regs.append(k.finish(plate_obj, 0.004))
    r = k.rng(7)
    for side in (-1, 1):
        for y in (2.25, -2.25):
            rcs = k.box(f"rcs_{side}_{y}", (0.08, 0.12, 0.08), (side * (0.60 if y > 0 else 0.66), y, 0.30), gunmetal)
            frame.append(k.finish(rcs, 0.01))
        # petites trappes et caissons sur le dos
        for i in range(5):
            y = -2.0 + i * 0.55 + r.uniform(-0.08, 0.08)
            w = r.uniform(0.10, 0.18)
            l = r.uniform(0.14, 0.30)
            gx = side * r.uniform(0.40, 0.62)
            if -1.05 < y < 0.95 and abs(gx) < 0.5:
                continue
            g = k.box(f"greeble_{side}_{i}", (w, l, 0.05), (gx, y, 0.50 + (0.02 if y < 1 else -0.05)), gunmetal, taper=(0.8, 0.85))
            frame.append(k.finish(g, 0.008))
    beacon = k.sphere("beacon_top", 0.035, (0, -1.9, 0.64), lamp_red, 10, 6)
    frame.append(k.finish(beacon))

    # ---- regroupement par hotspot (un objet par matériau)
    k.merge_by_material("hotspot-frame", frame, "hotspot-frame")
    k.merge_by_material("hotspot-crew", crew, "hotspot-crew")
    k.merge_by_material("hotspot-nav", nav, "hotspot-nav")
    k.merge_by_material("hotspot-fuel", fuel, "hotspot-fuel")
    k.merge_by_material("hotspot-reactor", reactor, "hotspot-reactor")
    k.merge_by_material("hotspot-cargo", cargo, "hotspot-cargo")
    k.merge_by_material("hotspot-reg", regs, "hotspot-reg")


def _pylon_parts(k, side: int, mat, accent) -> list:
    """Pylône en aile delta reliant la coque à la nacelle."""
    sx = side * NACELLE_X
    outline = [(side * 0.80, -1.75), (side * 0.80, -0.35), (sx, -0.05), (sx, -1.55)]
    outline = _ccw(side, outline)
    wing = k.plate(f"pylon_{side}", outline, 0.09, mat, plane="XY", offset=-0.11)
    parts = [k.finish(wing, 0.02)]
    edge = k.plate(
        f"pylon_edge_{side}",
        _ccw(side, [(side * 0.80, -0.35), (sx, -0.05), (sx, -0.16), (side * 0.80, -0.47)]),
        0.095,
        accent,
        plane="XY",
        offset=-0.11,
    )
    parts.append(k.finish(edge, 0.008))
    return parts


def _ccw(side: int, outline: list) -> list:
    return outline if side > 0 else list(reversed(outline))
