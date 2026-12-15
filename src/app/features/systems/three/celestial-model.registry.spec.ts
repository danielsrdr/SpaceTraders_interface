import { Box3, BoxGeometry, Group, Mesh, MeshStandardMaterial, Sphere } from 'three';
import type { PlanetView } from '../../../models/system.model';
import {
  buildCelestialModel,
  hasCelestialModel,
  instantiateCelestialTemplate,
  pickVariant,
  prepareCelestialTemplate,
  resetCelestialModelCache,
} from './celestial-model.registry';
import { disposeObject3D } from './three-dispose.util';

const planet = (name: string, type = 'ORBITAL_STATION'): PlanetView => ({
  name,
  type,
  system: 'X1-TEST',
  position: { x: 0, y: 0 },
  traits: [],
});

function node(name: string, size: number, x = 0, materialName = 'hull'): Group {
  const group = new Group();
  group.name = name;
  group.position.x = x;
  const material = new MeshStandardMaterial();
  material.name = materialName;
  group.add(new Mesh(new BoxGeometry(size, size, size), material));
  return group;
}

describe('celestial-model.registry', () => {
  beforeEach(() => resetCelestialModelCache());

  it('ne remplace que les objets artificiels et rocheux, jamais les planètes', () => {
    expect(hasCelestialModel('ORBITAL_STATION')).toBe(true);
    expect(hasCelestialModel('JUMP_GATE')).toBe(true);
    expect(hasCelestialModel('ASTEROID')).toBe(true);
    expect(hasCelestialModel('PLANET')).toBe(false);
    expect(hasCelestialModel('GAS_GIANT')).toBe(false);
    expect(hasCelestialModel('MOON')).toBe(false);
  });

  it('renvoie null tant que le GLB n’est pas chargé', () => {
    expect(buildCelestialModel('ORBITAL_STATION', planet('X1-TEST-A1'), 2)).toBeNull();
  });

  it('regroupe les variantes par préfixe et ramène chacune dans une sphère de rayon 1', () => {
    const scene = new Group();
    scene.add(
      node('variant-0-rock', 4, 10),
      node('variant-1-rock', 0.5),
      node('variant-engineered-teal', 2),
      node('variant-engineered-rock', 2),
    );
    const template = prepareCelestialTemplate(scene);

    expect([...template.keys()].sort()).toEqual(['variant-0', 'variant-1', 'variant-engineered']);
    for (const group of template.values()) {
      const sphere = new Box3().setFromObject(group).getBoundingSphere(new Sphere());
      expect(sphere.radius).toBeCloseTo(1, 5);
      expect(sphere.center.length()).toBeLessThan(1e-6);
    }
    expect(template.get('variant-engineered')!.children).toHaveLength(2);
  });

  it('choisit une variante stable par waypoint', () => {
    const variants = ['a', 'b', 'c', 'd'];
    expect(pickVariant(variants, 'X1-AB12-C3')).toBe(pickVariant(variants, 'X1-AB12-C3'));
    const picks = new Set(
      ['A1', 'B2', 'C3', 'D4', 'E5', 'F6', 'G7'].map((n) => pickVariant(variants, n)),
    );
    expect(picks.size).toBeGreaterThan(1);
  });

  it('marque les pièces tournantes, isole les matériaux et rend le champ du portail transparent', () => {
    const scene = new Group();
    scene.add(node('body-hull', 2), node('spin-rail', 2), node('body-field', 1, 0, 'portal_field'));
    const template = prepareCelestialTemplate(scene);
    const gate = planet('X1-TEST-I9', 'JUMP_GATE');

    const a = instantiateCelestialTemplate(template, { scale: 1.25 }, gate, 2)!;
    const b = instantiateCelestialTemplate(template, { scale: 1.25 }, gate, 2)!;

    expect(a.scale.x).toBeCloseTo(2.5);
    const spinParts = a.userData['spinParts'] as Mesh[];
    expect(spinParts).toHaveLength(1);
    const meshes: Mesh[] = [];
    a.traverse((c) => c instanceof Mesh && meshes.push(c));
    const field = meshes.find((m) => (m.material as MeshStandardMaterial).name === 'portal_field')!;
    expect((field.material as MeshStandardMaterial).transparent).toBe(true);
    expect(field.userData['planet']).toBe(gate);
    // Le gabarit et l'autre instance gardent leurs propres matériaux.
    const otherMeshes: Mesh[] = [];
    b.traverse((c) => c instanceof Mesh && otherMeshes.push(c));
    expect(otherMeshes[0]!.material).not.toBe(meshes[0]!.material);
    expect(otherMeshes[0]!.geometry).toBe(meshes[0]!.geometry);
  });

  it('disposeObject3D épargne la géométrie partagée du gabarit', () => {
    const scene = new Group();
    scene.add(node('body-hull', 2));
    const template = prepareCelestialTemplate(scene);
    const mesh = template.get('default')!.children[0] as Mesh;
    const spy = vi.spyOn(mesh.geometry, 'dispose');
    disposeObject3D(template.get('default')!);
    expect(spy).not.toHaveBeenCalled();
  });
});
