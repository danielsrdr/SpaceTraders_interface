import { Group, Mesh, Object3D } from 'three';
import {
  cloneMaterials,
  flattenGltfScene,
  loadGltfScene,
  SHARED_GEOMETRY_KEY,
} from '../systems/three/gltf-asset.loader';
import type { ShipHotspotName } from './ship-hotspots';
import { buildProceduralShip, type ProceduralShipResult } from './ship-procedural.builder';

/**
 * Modèles Blender (`tools/blender/`) qui remplacent la version procédurale d'un rôle.
 * Ils sont servis depuis `assets/` et téléchargés à la demande : ni le GLB, ni
 * GLTFLoader, ni le décodeur meshopt n'entrent dans le bundle initial.
 */
interface AuthoredModel {
  url: string;
  /** Ramène l'encombrement à celui du modèle procédural (caméras, colliders, échelles de rendu). */
  scale: number;
}

const AUTHORED_MODELS: Readonly<Record<string, AuthoredModel>> = {
  COMMAND: { url: 'assets/models/ships/command-frigate.glb', scale: 0.91 },
  SATELLITE: { url: 'assets/models/ships/satellite.glb', scale: 0.9 },
};

const HOTSPOTS: readonly ShipHotspotName[] = [
  'hotspot-reg',
  'hotspot-nav',
  'hotspot-crew',
  'hotspot-frame',
  'hotspot-reactor',
  'hotspot-fuel',
  'hotspot-cargo',
];

export { SHARED_GEOMETRY_KEY };

const templates = new Map<string, Group>();
const pending = new Map<string, Promise<boolean>>();

export function hasAuthoredShipModel(role: string): boolean {
  return role in AUTHORED_MODELS;
}

export function isShipModelReady(role: string): boolean {
  return templates.has(role);
}

/**
 * Télécharge et prépare le modèle du rôle. Résout `true` quand il est prêt,
 * `false` si le rôle n'a pas de modèle ou si le chargement échoue (la version
 * procédurale reste alors affichée).
 */
export function loadShipModel(role: string): Promise<boolean> {
  if (templates.has(role)) return Promise.resolve(true);
  const model = AUTHORED_MODELS[role];
  if (!model) return Promise.resolve(false);
  const { url } = model;
  const inFlight = pending.get(role);
  if (inFlight) return inFlight;

  const task = fetchTemplate(url)
    .then((template) => {
      template.scale.setScalar(model.scale);
      templates.set(role, template);
      return true;
    })
    .catch((error: unknown) => {
      console.warn(`[ship-model] ${url} indisponible, modèle procédural conservé`, error);
      return false;
    })
    .finally(() => pending.delete(role));
  pending.set(role, task);
  return task;
}

/** Précharge tous les modèles Blender ; résout `true` si au moins un est prêt. */
export function loadAuthoredShipModels(): Promise<boolean> {
  return Promise.all(Object.keys(AUTHORED_MODELS).map(loadShipModel)).then((results) =>
    results.some(Boolean),
  );
}

/** Construit le vaisseau : modèle Blender s'il est chargé, sinon version procédurale. */
export function buildShipModel(role: string): ProceduralShipResult {
  const template = templates.get(role);
  return template ? instantiate(template, role) : buildProceduralShip(role);
}

async function fetchTemplate(url: string): Promise<Group> {
  return prepareTemplate(await loadGltfScene(url));
}

/**
 * Normalise la scène glTF : chaque mesh prend le nom de son hotspot (porté par
 * les `extras` Blender) pour que l'inspecteur, l'état de santé et l'animation
 * des réacteurs fonctionnent comme avec le modèle procédural.
 */
export function prepareTemplate(scene: Object3D): Group {
  const hotspots = new Map<Mesh, ShipHotspotName | null>();
  scene.traverse((child) => {
    if (child instanceof Mesh) hotspots.set(child, resolveHotspot(child));
  });
  const { root, meshes } = flattenGltfScene(scene);
  for (const mesh of meshes) mesh.name = hotspots.get(mesh) ?? '';
  return root;
}

function resolveHotspot(object: Object3D): ShipHotspotName | null {
  for (let node: Object3D | null = object; node; node = node.parent) {
    const tagged = node.userData['hotspot'];
    if (typeof tagged === 'string' && (HOTSPOTS as readonly string[]).includes(tagged)) {
      return tagged as ShipHotspotName;
    }
    const byName = HOTSPOTS.find((name) => node!.name.startsWith(name));
    if (byName) return byName;
  }
  return null;
}

/**
 * Clone le gabarit. La géométrie est partagée ; les matériaux sont clonés par
 * mesh car survol, avarie et pulsation des réacteurs les modifient un par un.
 */
export function instantiate(template: Group, role: string): ProceduralShipResult {
  const shipRoot = template.clone(true);
  const root = new Group();
  root.name = `ship-${role}`;
  root.add(shipRoot);

  const reactorMeshes: Mesh[] = [];
  const hullMeshes: Mesh[] = [];
  shipRoot.traverse((child) => {
    if (!(child instanceof Mesh)) return;
    child.material = cloneMaterials(child.material);
    if (child.name === 'hotspot-reactor') reactorMeshes.push(child);
    if (child.name === 'hotspot-frame' || child.name === 'hotspot-cargo') hullMeshes.push(child);
  });

  root.rotation.y = Math.PI * 0.12;
  return { root, reactorMeshes, hullMeshes };
}

/** Réservé aux tests. */
export function resetShipModelCache(): void {
  templates.clear();
  pending.clear();
}
