import { DoubleSide, Group, Mesh, MeshStandardMaterial, Object3D, Sphere, Box3 } from 'three';
import type { PlanetView } from '../../../models/system.model';
import { cloneMaterials, flattenGltfScene, loadGltfScene } from './gltf-asset.loader';
import { planetSeedInt } from './planet-seed';

/**
 * Modèles Blender (`tools/blender/`) des objets artificiels et rocheux du système.
 * Le soleil et les planètes restent des shaders générés depuis leur graine.
 * Chaque GLB est téléchargé à la demande ; tant qu'il n'est pas prêt,
 * `celestial-body.builder.ts` garde sa version procédurale.
 */
interface CelestialModelSpec {
  url: string;
  /** Rayon du modèle rapporté au rayon de rendu du waypoint. */
  scale: number;
  /** Variantes disponibles dans le GLB ; le waypoint en choisit une par graine. */
  variants?: readonly string[];
}

const ROCK_VARIANTS = ['variant-0', 'variant-1', 'variant-2', 'variant-3'] as const;

const CELESTIAL_MODELS: Readonly<Record<string, CelestialModelSpec>> = {
  ORBITAL_STATION: { url: 'assets/models/celestial/orbital-station.glb', scale: 1.35 },
  FUEL_STATION: { url: 'assets/models/celestial/fuel-station.glb', scale: 1.35 },
  JUMP_GATE: { url: 'assets/models/celestial/jump-gate.glb', scale: 1.25 },
  ASTEROID_BASE: { url: 'assets/models/celestial/asteroid-base.glb', scale: 1.2 },
  ASTEROID: { url: 'assets/models/celestial/asteroids.glb', scale: 1.0, variants: ROCK_VARIANTS },
  ENGINEERED_ASTEROID: {
    url: 'assets/models/celestial/asteroids.glb',
    scale: 1.05,
    variants: ['variant-engineered'],
  },
  ASTEROID_FIELD: { url: 'assets/models/celestial/debris-field.glb', scale: 1.1 },
  DEBRIS_FIELD: { url: 'assets/models/celestial/debris-field.glb', scale: 1.1 },
};

/** Gabarit normalisé : une entrée par variante, chacune dans une sphère de rayon 1. */
type Template = Map<string, Group>;

const templates = new Map<string, Template>();
const pending = new Map<string, Promise<boolean>>();

export function hasCelestialModel(type: string): boolean {
  return type in CELESTIAL_MODELS;
}

export function isCelestialModelReady(type: string): boolean {
  const spec = CELESTIAL_MODELS[type];
  return !!spec && templates.has(spec.url);
}

function loadUrl(url: string): Promise<boolean> {
  if (templates.has(url)) return Promise.resolve(true);
  const inFlight = pending.get(url);
  if (inFlight) return inFlight;
  const task = loadGltfScene(url)
    .then((scene) => {
      templates.set(url, prepareCelestialTemplate(scene));
      return true;
    })
    .catch((error: unknown) => {
      console.warn(`[celestial-model] ${url} indisponible, modèle procédural conservé`, error);
      return false;
    })
    .finally(() => pending.delete(url));
  pending.set(url, task);
  return task;
}

/** Précharge tous les GLB célestes ; résout `true` si au moins un est prêt. */
export function loadCelestialModels(): Promise<boolean> {
  const urls = new Set(Object.values(CELESTIAL_MODELS).map((spec) => spec.url));
  return Promise.all([...urls].map(loadUrl)).then((results) => results.some(Boolean));
}

/**
 * Regroupe les meshes par variante (préfixe du nom de nœud Blender, par
 * exemple `variant-2-rock` → `variant-2`) et ramène chaque variante dans une
 * sphère de rayon 1 centrée à l'origine. Les nœuds `spin-…` sont marqués pour
 * tourner sur eux-mêmes ; le matériau `portal_field` devient transparent.
 */
export function prepareCelestialTemplate(scene: Object3D): Template {
  const { meshes } = flattenGltfScene(scene);
  const groups: Template = new Map();
  for (const mesh of meshes) {
    const node = String(mesh.userData['gltfNode'] ?? '');
    const variant = /^variant-[a-z0-9]+/.exec(node)?.[0] ?? 'default';
    let group = groups.get(variant);
    if (!group) {
      group = new Group();
      group.name = variant;
      groups.set(variant, group);
    }
    mesh.userData['spin'] = node.startsWith('spin');
    group.add(mesh);
  }
  for (const group of groups.values()) normalizeToUnitSphere(group);
  return groups;
}

function normalizeToUnitSphere(group: Group): void {
  const sphere = new Box3().setFromObject(group).getBoundingSphere(new Sphere());
  if (sphere.radius <= 0) return;
  const inv = 1 / sphere.radius;
  for (const child of group.children) {
    child.position.sub(sphere.center).multiplyScalar(inv);
    child.scale.multiplyScalar(inv);
  }
}

/** Choix stable de la variante d'un waypoint (hash mélangé : les noms voisins ne tombent pas tous sur la même). */
export function pickVariant(variants: readonly string[], planetName: string): string {
  let h = planetSeedInt(planetName);
  h = Math.imul(h ^ (h >>> 16), 0x45d9f3b);
  h = Math.imul(h ^ (h >>> 16), 0x45d9f3b);
  h = (h ^ (h >>> 16)) >>> 0;
  return variants[h % variants.length]!;
}

/**
 * Instancie le modèle du type si son GLB est chargé, sinon renvoie `null`.
 * Les meshes à animer sont listés dans `group.userData['spinParts']`.
 */
export function buildCelestialModel(
  type: string,
  planet: PlanetView,
  radius: number,
): Group | null {
  const spec = CELESTIAL_MODELS[type];
  const template = spec && templates.get(spec.url);
  if (!spec || !template) return null;
  return instantiateCelestialTemplate(template, spec, planet, radius);
}

export function instantiateCelestialTemplate(
  template: Template,
  spec: Pick<CelestialModelSpec, 'scale' | 'variants'>,
  planet: PlanetView,
  radius: number,
): Group | null {
  const key = spec.variants ? pickVariant(spec.variants, planet.name) : 'default';
  const source = template.get(key) ?? template.values().next().value;
  if (!source) return null;

  const model = source.clone(true);
  model.scale.setScalar(radius * spec.scale);
  // Orientation propre à chaque waypoint, pour que deux stations voisines diffèrent.
  model.rotation.y = ((planetSeedInt(planet.name) % 360) * Math.PI) / 180;

  const spinParts: Mesh[] = [];
  model.traverse((child) => {
    if (!(child instanceof Mesh)) return;
    child.material = cloneMaterials(child.material);
    child.userData['planet'] = planet;
    if (child.userData['spin']) spinParts.push(child);
    const material = child.material;
    if (material instanceof MeshStandardMaterial && material.name === 'portal_field') {
      material.transparent = true;
      material.opacity = 0.42;
      material.depthWrite = false;
      material.side = DoubleSide;
    }
  });
  model.userData['spinParts'] = spinParts;
  return model;
}

/** Réservé aux tests. */
export function resetCelestialModelCache(): void {
  templates.clear();
  pending.clear();
}
