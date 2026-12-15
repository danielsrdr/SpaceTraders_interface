"""Station orbitale (ORBITAL_STATION) : anneau habité tournant, moyeu, quais, radiateurs."""

from __future__ import annotations

import math

import ship_kit as k

AMBER = 0xF59E0B
AMBER_EMISSIVE = 0xB45309
AMBER_GLOW = 0xFBBF24


def build() -> None:
    hull = k.material("hull", 0xC9D0D8, metallic=0.5, roughness=0.4)
    hull_dark = k.material("hull_dark", 0x5B6573, metallic=0.55, roughness=0.42)
    gunmetal = k.material("gunmetal", 0x262D37, metallic=0.6, roughness=0.38)
    accent = k.material("accent", AMBER, metallic=0.35, roughness=0.4, emission=AMBER_EMISSIVE, strength=0.35)
    windows = k.material("windows", 0xFFE7A3, emission=AMBER_GLOW, strength=2.2)
    panel = k.material("radiator", 0xE6E9EE, metallic=0.1, roughness=0.5)
    cell = k.material("solar_cell", 0x1A2A78, metallic=0.3, roughness=0.32, emission=0x1E3A8A, strength=0.12)
    lamp_red = k.material("lamp_red", 0xFF4D4D, emission=0xFF2222, strength=2.0)
    lamp_green = k.material("lamp_green", 0x5CFF8A, emission=0x22FF66, strength=2.0)
    dock_glow = k.material("dock_glow", 0x9FE8FF, emission=0x38BDF8, strength=1.6)

    spin: list = []
    body: list = []

    # ---- anneau habité (révolution autour de Z) : section rectangulaire chanfreinée fermée
    ring_r, half_w, half_h = 0.74, 0.07, 0.085
    section = [
        (ring_r - half_w, -half_h + 0.02),
        (ring_r - half_w + 0.02, -half_h),
        (ring_r + half_w - 0.02, -half_h),
        (ring_r + half_w, -half_h + 0.02),
        (ring_r + half_w, half_h - 0.02),
        (ring_r + half_w - 0.02, half_h),
        (ring_r - half_w + 0.02, half_h),
        (ring_r - half_w, half_h - 0.02),
    ]
    section.append(section[0])
    ring = k.lathe("hab_ring", section, hull, segments=64, axis="Z", cap_start=False, cap_end=False)
    spin.append(k.finish(ring, angle=35))
    # bande de hublots sur la face extérieure + bandes ambre de part et d'autre
    for z0, z1, mat in ((-0.018, 0.018, windows), (0.045, 0.06, accent), (-0.06, -0.045, accent)):
        band = k.lathe(
            f"band_{z0}",
            [(ring_r + half_w + 0.004, z0), (ring_r + half_w + 0.004, z1)],
            mat,
            segments=64,
            axis="Z",
            cap_start=False,
            cap_end=False,
        )
        spin.append(k.finish(band, angle=60))
    # modules sombres répartis sur l'anneau (rythme visuel)
    for i in range(12):
        a = i * 2 * math.pi / 12 + math.pi / 12
        mod = k.box(
            f"ring_module_{i}",
            (0.16, 0.10, 0.20),
            (math.cos(a) * ring_r, math.sin(a) * ring_r, 0),
            hull_dark,
            rotation=(0, 0, a + math.pi / 2),
        )
        spin.append(k.finish(mod, 0.01))
    # rayons (4) entre moyeu et anneau
    for i in range(4):
        a = i * math.pi / 2
        mid = (0.17 + ring_r - half_w) / 2
        length = ring_r - half_w - 0.17
        spoke = k.box(
            f"spoke_{i}",
            (length, 0.05, 0.05),
            (math.cos(a) * mid, math.sin(a) * mid, 0),
            hull_dark,
            rotation=(0, 0, a),
        )
        spin.append(k.finish(spoke, 0.008))
        lift = k.box(
            f"spoke_tube_{i}",
            (length * 0.9, 0.025, 0.025),
            (math.cos(a) * mid, math.sin(a) * mid, 0.04),
            gunmetal,
            rotation=(0, 0, a),
        )
        spin.append(k.finish(lift))
    # collier rotatif autour du moyeu
    collar = k.lathe("collar", [(0.16, -0.07), (0.2, -0.06), (0.2, 0.06), (0.16, 0.07)], accent, 32, "Z", cap_start=False, cap_end=False)
    spin.append(k.finish(collar, angle=50))

    # ---- moyeu central fixe (le long de Z)
    hub = k.lathe(
        "hub",
        [(0.001, -0.34), (0.08, -0.34), (0.13, -0.28), (0.15, -0.12), (0.15, 0.12), (0.13, 0.28), (0.08, 0.34), (0.001, 0.34)],
        hull,
        segments=32,
        axis="Z",
    )
    body.append(k.finish(hub, angle=40))
    for z in (-0.2, 0.2):
        body.append(k.finish(k.lathe(f"hub_ring_{z}", [(0.152, z - 0.02), (0.165, z - 0.015), (0.165, z + 0.015), (0.152, z + 0.02)], gunmetal, 32, "Z", cap_start=False, cap_end=False), angle=50))

    # ---- mât vertical avec radiateurs et panneaux solaires
    for side in (-1, 1):
        mast = k.cylinder(f"mast_{side}", 0.035, 0.5, (0, 0, side * 0.58), hull_dark, segments=12)
        body.append(k.finish(mast))
        # module de quai en bout de mât
        port = k.cylinder(f"dock_{side}", 0.08, 0.1, (0, 0, side * 0.86), hull, segments=20)
        body.append(k.finish(port, 0.01))
        body.append(k.finish(k.cylinder(f"dock_ring_{side}", 0.07, 0.02, (0, 0, side * 0.92), dock_glow, segments=20)))
        # radiateurs blancs (plan XZ) et panneaux solaires (plan YZ)
        for j, z in enumerate((0.45, 0.65)):
            rad = k.box(f"radiator_{side}_{j}", (0.46, 0.012, 0.12), (0, 0, side * z), panel)
            body.append(k.finish(rad, 0.004))
            frame_ = k.box(f"solar_frame_{side}_{j}", (0.012, 0.52, 0.13), (0, 0, side * z), gunmetal)
            body.append(k.finish(frame_, 0.003))
            for y in (-0.13, 0.13):
                c = k.box(f"cell_{side}_{j}_{y}", (0.016, 0.24, 0.11), (0, y, side * z), cell)
                body.append(k.finish(c))
        lamp = lamp_green if side > 0 else lamp_red
        body.append(k.finish(k.sphere(f"tip_lamp_{side}", 0.022, (0, 0, side * 0.96), lamp, 10, 6)))

    # ---- deux bras d'amarrage horizontaux sous l'anneau (fixes, hors du plan de l'anneau)
    for side in (-1, 1):
        arm = k.box(f"dock_arm_{side}", (0.06, 0.5, 0.06), (0, side * 0.32, -0.22), hull_dark)
        body.append(k.finish(arm, 0.01))
        pad = k.box(f"dock_pad_{side}", (0.16, 0.12, 0.05), (0, side * 0.6, -0.22), accent)
        body.append(k.finish(pad, 0.01))
        for x in (-0.07, 0.07):
            body.append(k.finish(k.sphere(f"pad_lamp_{side}_{x}", 0.014, (x, side * 0.66, -0.2), dock_glow, 8, 5)))

    k.merge_by_material("spin", spin, "")
    k.merge_by_material("body", body, "")
