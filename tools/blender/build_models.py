"""Construit les modèles 3D Skamkraft avec Blender en mode headless.

Usage (Blender installé) :
    blender -b -P tools/blender/build_models.py -- [--render DOSSIER]
Ou avec le module bpy de PyPI :
    python tools/blender/build_models.py [--render DOSSIER]

Sortie : assets/models/ships/*.glb
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import ship_kit as k  # noqa: E402

import command_frigate  # noqa: E402
import satellite  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(ROOT, "assets", "models", "ships")

MODELS = {
    "command-frigate": command_frigate.build,
    "satellite": satellite.build,
}


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    parser = argparse.ArgumentParser()
    parser.add_argument("--render", help="dossier où écrire des rendus Cycles de contrôle")
    parser.add_argument("--only", help="ne construire qu'un modèle")
    parser.add_argument("--samples", type=int, default=48)
    parser.add_argument(
        "--no-optimize",
        action="store_true",
        help="ne pas compresser avec gltf-transform (meshopt)",
    )
    args = parser.parse_args(argv)

    os.makedirs(OUT, exist_ok=True)
    for name, build in MODELS.items():
        if args.only and args.only != name:
            continue
        k.reset_scene()
        build()
        verts, tris = k.stats()
        path = os.path.join(OUT, f"{name}.glb")
        k.export_glb(path)
        if not args.no_optimize:
            optimize(path)
        print(f"[skamkraft] {name}: {verts} sommets, {tris} triangles, {os.path.getsize(path) / 1024:.1f} ko")
        if args.render:
            import render_preview

            os.makedirs(args.render, exist_ok=True)
            render_preview.render(os.path.join(args.render, f"{name}.png"), samples=args.samples)


def optimize(path: str) -> None:
    """dedup + weld + meshopt : ~3x plus léger. Three.js le décode avec MeshoptDecoder."""
    npx = shutil.which("npx")
    if not npx:
        print("[skamkraft] npx introuvable : GLB laissé non compressé")
        return
    cli = [npx, "--yes", "@gltf-transform/cli@4"]
    tmp = path + ".tmp.glb"
    for step in ("dedup", "weld", "meshopt"):
        subprocess.run([*cli, step, path, tmp], check=True, stdout=subprocess.DEVNULL)
        os.replace(tmp, path)


if __name__ == "__main__":
    main()
