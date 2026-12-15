/**
 * Routes masquées dans la version publique (v1). Le code reste en place :
 * retirer un chemin de cette liste suffit à réactiver la fonctionnalité.
 */
export const HIDDEN_FEATURE_PATHS: readonly string[] = [
  'api',
  'data',
  'codex',
  'logbook',
  'autopilot',
  'factions',
];

/** Vrai si une route (avec ou sans « / » initial, paramètres ignorés) est visible. */
export function isFeatureVisible(path: string): boolean {
  const first = path.replace(/^\/+/, '').split(/[/?#]/)[0];
  return !HIDDEN_FEATURE_PATHS.includes(first);
}
