import { appRelativePath, isSpectatePath, shouldRedirectToRegister } from './app-path';
import { HIDDEN_FEATURE_PATHS, isFeatureVisible } from './public-features';

describe('appRelativePath', () => {
  it('keeps root-hosted paths unchanged', () => {
    expect(appRelativePath('/login', '/')).toBe('/login');
    expect(appRelativePath('/', '/')).toBe('/');
  });

  it('strips a GitHub Pages sub-path base href', () => {
    const base = '/SpaceTraders_interface/';
    expect(appRelativePath('/SpaceTraders_interface/login', base)).toBe('/login');
    expect(appRelativePath('/SpaceTraders_interface/spectate/X', base)).toBe('/spectate/X');
    expect(appRelativePath('/SpaceTraders_interface/', base)).toBe('/');
    expect(appRelativePath('/SpaceTraders_interface', base)).toBe('/');
  });
});

describe('startup redirect', () => {
  it('does not bounce a direct /login visit to /register (regression)', () => {
    expect(shouldRedirectToRegister('/login')).toBe(false);
    expect(shouldRedirectToRegister('/register')).toBe(false);
  });

  it('redirects other paths when the session is invalid', () => {
    expect(shouldRedirectToRegister('/')).toBe(true);
    expect(shouldRedirectToRegister('/home')).toBe(true);
    expect(shouldRedirectToRegister('/loginx')).toBe(true);
  });

  it('recognises spectator links', () => {
    expect(isSpectatePath('/spectate')).toBe(true);
    expect(isSpectatePath('/spectate?agent=A')).toBe(true);
    expect(isSpectatePath('/spectator')).toBe(false);
  });
});

describe('isFeatureVisible', () => {
  it('hides every listed feature and keeps the core ones', () => {
    for (const path of HIDDEN_FEATURE_PATHS) expect(isFeatureVisible(`/${path}`)).toBe(false);
    for (const path of ['home', 'ships', 'systems', 'contracts', 'dashboard', 'leaderboard']) {
      expect(isFeatureVisible(path)).toBe(true);
    }
    expect(isFeatureVisible('/codex/abc?x=1')).toBe(false);
  });
});
