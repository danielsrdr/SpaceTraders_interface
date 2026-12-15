/**
 * Chemin de l'application relatif à la base href, toujours préfixé de « / ».
 * Exemple : base `/SpaceTraders_interface/`, pathname `/SpaceTraders_interface/login` → `/login`.
 */
export function appRelativePath(pathname: string, baseHref: string): string {
  const base = baseHref.endsWith('/') ? baseHref : `${baseHref}/`;
  if (pathname === base.slice(0, -1)) return '/';
  const relative = pathname.startsWith(base)
    ? pathname.slice(base.length)
    : pathname.replace(/^\/+/, '');
  return `/${relative}`;
}

function startsWithSegment(path: string, segment: string): boolean {
  return path === segment || path.startsWith(`${segment}/`) || path.startsWith(`${segment}?`);
}

/** Lien public en lecture seule : ni relog, ni redirection vers /register. */
export function isSpectatePath(path: string): boolean {
  return startsWithSegment(path, '/spectate');
}

/** Sans session valide, faut-il renvoyer vers /register ? Pas si l'on vise déjà login/register. */
export function shouldRedirectToRegister(path: string): boolean {
  return !startsWithSegment(path, '/login') && !startsWithSegment(path, '/register');
}

/** Chemin courant du navigateur relatif à la base href du document. */
export function currentAppPath(doc: Document = document): string {
  const baseHref = new URL(doc.baseURI).pathname;
  return appRelativePath(doc.location.pathname, baseHref);
}
