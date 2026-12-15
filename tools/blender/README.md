# Modèles Blender

Scripts Python qui construisent les modèles 3D des vaisseaux avec Blender en mode
headless, puis les exportent en GLB compressé (meshopt) dans `assets/models/ships/`.

| Fichier | Rôle |
| --- | --- |
| `build_models.py` | Point d'entrée : construit, exporte, compresse et rend en option |
| `ship_kit.py` | Primitives hard-surface (loft, révolution, biseaux, fusion par matériau) |
| `command_frigate.py` | Frégate de commandement (`COMMAND`) |
| `satellite.py` | Sonde satellite (`SATELLITE`) |
| `render_preview.py` | Rendus Cycles de contrôle |

```bash
# Blender installé
blender -b -P tools/blender/build_models.py -- --render /tmp/renders
# ou module bpy de PyPI (Python 3.13)
python -m venv .bpy && .bpy/bin/pip install bpy
.bpy/bin/python tools/blender/build_models.py --render /tmp/renders
```

La compression passe par `npx @gltf-transform/cli` (dedup, weld, meshopt) ;
`--no-optimize` la désactive.

Conventions à respecter pour que l'inspecteur 3D, l'état de santé et les réacteurs
fonctionnent : l'avant pointe vers +Y dans Blender (-Z dans Three.js) et chaque
objet porte une propriété `hotspot` (`hotspot-frame`, `hotspot-reactor`…), posée par
`ship_kit.merge_by_material`. Les pièces lumineuses des réacteurs sont des matériaux
émissifs du hotspot `hotspot-reactor`. Le chargement côté application est dans
`src/app/features/ships/ship-model.registry.ts`.
