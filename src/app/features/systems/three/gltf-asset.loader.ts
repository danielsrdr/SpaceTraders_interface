import { Group, Material, Mesh, Object3D } from 'three';

/** Marque une géométrie partagée avec un gabarit glTF en cache : les fonctions de libération l'épargnent. */
export const SHARED_GEOMETRY_KEY = 'sharedGeometry';

/**
 * Charge une scène glTF compressée en meshopt. GLTFLoader et le décodeur sont
 * importés dynamiquement : ils restent hors du bundle initial.
 */
export async function loadGltfScene(url: string): Promise<Object3D> {
  const [{ GLTFLoader }, { MeshoptDecoder }] = await Promise.all([
    import('three/examples/jsm/loaders/GLTFLoader.js'),
    import('three/examples/jsm/libs/meshopt_decoder.module.js'),
  ]);
  const loader = new GLTFLoader();
  loader.setMeshoptDecoder(MeshoptDecoder);
  const gltf = await loader.loadAsync(url);
  return gltf.scene;
}

/**
 * Aplatit une scène glTF : chaque mesh est rattaché directement à un nouveau
 * groupe, avec sa transformation monde cuite en local, et sa géométrie est
 * marquée comme partagée. `nodeName` reçoit le mesh et renvoie le nom du nœud
 * Blender d'origine (premier ancêtre nommé).
 */
export function flattenGltfScene(scene: Object3D): { root: Group; meshes: Mesh[] } {
  const root = new Group();
  const meshes: Mesh[] = [];
  scene.updateMatrixWorld(true);
  scene.traverse((child) => {
    if (child instanceof Mesh) meshes.push(child);
  });
  for (const mesh of meshes) {
    const sourceName = gltfNodeName(mesh);
    mesh.removeFromParent();
    mesh.matrixWorld.decompose(mesh.position, mesh.quaternion, mesh.scale);
    mesh.userData[SHARED_GEOMETRY_KEY] = true;
    mesh.userData['gltfNode'] = sourceName;
    root.add(mesh);
  }
  return { root, meshes };
}

/** Nom du premier ancêtre nommé (les primitives multiples d'un nœud glTF sont des enfants sans nom). */
export function gltfNodeName(object: Object3D): string {
  for (let node: Object3D | null = object; node; node = node.parent) {
    if (node.name) return node.name;
  }
  return '';
}

export function cloneMaterials(material: Material | Material[]): Material | Material[] {
  return Array.isArray(material) ? material.map((m) => m.clone()) : material.clone();
}
