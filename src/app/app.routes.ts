import { Route, Routes } from '@angular/router';
import { authGuard, guestGuard } from './core/auth/auth.guard';
import { isFeatureVisible } from './core/config/public-features';
import { AppShellComponent } from './shared/components/app-shell/app-shell.component';
import { LoginComponent } from './features/auth/login.component';
import { RegisterComponent } from './features/auth/register.component';

/**
 * Routes de l'application connectée. Les fonctionnalités listées dans
 * `HIDDEN_FEATURE_PATHS` ne sont pas enregistrées et tombent sur `**` → home.
 */
const featureRoutes: Route[] = [
  {
    path: 'home',
    loadComponent: () => import('./features/home/home.component').then((m) => m.HomeComponent),
    canActivate: [authGuard],
  },
  {
    path: 'dashboard',
    loadComponent: () =>
      import('./features/dashboard/dashboard.component').then((m) => m.DashboardComponent),
    canActivate: [authGuard],
  },
  {
    path: 'codex',
    loadComponent: () => import('./features/codex/codex.component').then((m) => m.CodexComponent),
    canActivate: [authGuard],
  },
  {
    path: 'profile',
    loadComponent: () =>
      import('./features/profile/profile.component').then((m) => m.ProfileComponent),
    canActivate: [authGuard],
  },
  {
    path: 'leaderboard',
    loadComponent: () =>
      import('./features/leaderboard/leaderboard.component').then((m) => m.LeaderboardComponent),
    canActivate: [authGuard],
  },
  {
    path: 'contracts',
    loadComponent: () =>
      import('./features/contracts/contracts.component').then((m) => m.ContractsComponent),
    canActivate: [authGuard],
  },
  {
    path: 'ships',
    loadComponent: () => import('./features/ships/ships.component').then((m) => m.ShipsComponent),
    canActivate: [authGuard],
  },
  {
    path: 'autopilot',
    loadComponent: () =>
      import('./features/automation/autopilot-panel.component').then(
        (m) => m.AutopilotPanelComponent,
      ),
    canActivate: [authGuard],
  },
  {
    path: 'factions',
    loadComponent: () =>
      import('./features/factions/factions.component').then((m) => m.FactionsComponent),
    canActivate: [authGuard],
  },
  {
    path: 'systems',
    loadComponent: () =>
      import('./features/systems/system-map.component').then((m) => m.SystemMapComponent),
    canActivate: [authGuard],
  },
  {
    path: 'logbook',
    loadComponent: () =>
      import('./features/logbook/logbook.component').then((m) => m.LogbookComponent),
    canActivate: [authGuard],
  },
  {
    path: 'data',
    loadComponent: () =>
      import('./features/data/supply-chain.component').then((m) => m.SupplyChainComponent),
    canActivate: [authGuard],
  },
  {
    path: 'api',
    loadComponent: () =>
      import('./features/api-explorer/api-explorer.component').then((m) => m.ApiExplorerComponent),
    canActivate: [authGuard],
  },
];

export const routes: Routes = [
  {
    path: 'spectate',
    loadComponent: () =>
      import('./features/spectate/spectate.component').then((m) => m.SpectateComponent),
  },
  {
    path: '',
    component: AppShellComponent,
    children: [
      { path: '', redirectTo: 'home', pathMatch: 'full' },
      { path: 'login', component: LoginComponent, canActivate: [guestGuard] },
      { path: 'register', component: RegisterComponent, canActivate: [guestGuard] },
      ...featureRoutes.filter((route) => isFeatureVisible(route.path ?? '')),
      { path: '**', redirectTo: 'home' },
    ],
  },
];
