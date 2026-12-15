import {
  ApplicationConfig,
  APP_INITIALIZER,
  inject,
  isDevMode,
  provideBrowserGlobalErrorListeners,
} from '@angular/core';
import { provideRouter } from '@angular/router';
import { provideHttpClient, withFetch } from '@angular/common/http';
import { provideServiceWorker } from '@angular/service-worker';

import { routes } from './app.routes';
import { provideSpaceTradersConfig } from './services/cache.service';
import { AuthService } from './core/auth/auth.service';
import { Router } from '@angular/router';
import { currentAppPath, isSpectatePath, shouldRedirectToRegister } from './core/config/app-path';

function initializeApp() {
  const auth = inject(AuthService);
  const router = inject(Router);
  return async () => {
    // Public read-only spectator links must work without a token and without
    // bouncing to /register, so skip relog + the auth redirect entirely.
    // The router has not navigated yet here (router.url is still '/'), so read
    // the real browser path, relative to the base href (GitHub Pages sub-path).
    const path = currentAppPath();
    if (isSpectatePath(path)) return;
    const relogged = await auth.relog();
    if (!relogged && shouldRedirectToRegister(path)) {
      await router.navigate(['/register']);
    }
  };
}

export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    provideRouter(routes),
    provideHttpClient(withFetch()),
    provideSpaceTradersConfig(),
    { provide: APP_INITIALIZER, useFactory: initializeApp, multi: true },
    provideServiceWorker('ngsw-worker.js', {
      enabled: !isDevMode(),
      registrationStrategy: 'registerWhenStable:30000',
    }),
  ],
};
