import { BoxGeometry, Group, Mesh, MeshStandardMaterial, Object3D } from 'three';
import { disposeShip } from './ship-procedural.builder';
import {
  buildShipModel,
  hasAuthoredShipModel,
  instantiate,
  isShipModelReady,
  loadShipModel,
  prepareTemplate,
  resetShipModelCache,
} from './ship-model.registry';

function taggedNode(hotspot: string, emissiveIntensity = 0): Object3D {
  const node = new Group();
  node.name = `${hotspot}-mat`;
  node.userData['hotspot'] = hotspot;
  node.position.set(1, 2, 3);
  const mesh = new Mesh(
    new BoxGeometry(1, 1, 1),
    new MeshStandardMaterial({ emissive: 0x22d3ee, emissiveIntensity }),
  );
  node.add(mesh);
  return node;
}

describe('ship-model.registry', () => {
  beforeEach(() => resetShipModelCache());

  it('ne déclare un modèle Blender que pour la frégate de commandement et le satellite', () => {
    expect(hasAuthoredShipModel('COMMAND')).toBe(true);
    expect(hasAuthoredShipModel('SATELLITE')).toBe(true);
    expect(hasAuthoredShipModel('HAULER')).toBe(false);
  });

  it('résout false sans rien télécharger pour un rôle sans modèle', async () => {
    await expect(loadShipModel('HAULER')).resolves.toBe(false);
    expect(isShipModelReady('HAULER')).toBe(false);
  });

  it('retombe sur le modèle procédural tant que le GLB n’est pas chargé', () => {
    const built = buildShipModel('COMMAND');
    expect(built.root.name).toBe('ship-COMMAND');
    expect(built.reactorMeshes.length).toBeGreaterThan(0);
  });

  it('renomme chaque mesh d’après son hotspot glTF et cuit la transformation monde', () => {
    const scene = new Group();
    scene.add(taggedNode('hotspot-frame'), taggedNode('hotspot-reactor', 2.2), taggedNode('bogus'));
    const template = prepareTemplate(scene);

    const names = template.children.map((c) => c.name);
    expect(names).toEqual(['hotspot-frame', 'hotspot-reactor', '']);
    expect(template.children[0]!.position.toArray()).toEqual([1, 2, 3]);
  });

  it('classe réacteurs et coque comme le modèle procédural et isole les matériaux', () => {
    const scene = new Group();
    scene.add(
      taggedNode('hotspot-frame'),
      taggedNode('hotspot-cargo'),
      taggedNode('hotspot-reactor', 2.2),
    );
    const template = prepareTemplate(scene);

    const a = instantiate(template, 'COMMAND');
    const b = instantiate(template, 'COMMAND');
    expect(a.reactorMeshes).toHaveLength(1);
    expect(a.hullMeshes).toHaveLength(2);
    expect((a.reactorMeshes[0]!.material as MeshStandardMaterial).emissiveIntensity).toBe(2.2);

    // Un survol ou une avarie sur une instance ne doit pas déteindre sur l'autre.
    (a.reactorMeshes[0]!.material as MeshStandardMaterial).emissiveIntensity = 0;
    expect((b.reactorMeshes[0]!.material as MeshStandardMaterial).emissiveIntensity).toBe(2.2);
    // La géométrie, elle, est partagée.
    expect(a.reactorMeshes[0]!.geometry).toBe(b.reactorMeshes[0]!.geometry);
  });

  it('disposeShip libère les matériaux clonés mais pas la géométrie du gabarit', () => {
    const scene = new Group();
    scene.add(taggedNode('hotspot-frame'));
    const template = prepareTemplate(scene);
    const built = instantiate(template, 'SATELLITE');
    const mesh = built.hullMeshes[0]!;
    const geometryDispose = vi.spyOn(mesh.geometry, 'dispose');
    const materialDispose = vi.spyOn(mesh.material as MeshStandardMaterial, 'dispose');

    disposeShip(built.root);

    expect(geometryDispose).not.toHaveBeenCalled();
    expect(materialDispose).toHaveBeenCalled();
  });
});
