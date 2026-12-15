import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { Router } from '@angular/router';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { NavCommandsService } from './nav-commands.service';
import { AgentStore } from '../../core/state/agent.store';
import { FleetStore } from '../../core/state/fleet.store';
import { DiscoveryStore } from '../../core/state/discovery.store';
import { OrderQueueStore } from '../../core/state/order-queue.store';
import { AuthService } from '../../core/auth/auth.service';
import { NavActivityService } from '../services/nav-activity.service';
import { SnackbarService } from '../services/snackbar.service';
import { LogbookDrawerService } from '../services/logbook-drawer.service';
import { HIDDEN_FEATURE_PATHS } from '../../core/config/public-features';

describe('NavCommandsService (public v1 features)', () => {
  let service: NavCommandsService;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [
        { provide: AgentStore, useValue: { agent: signal(null) } },
        { provide: FleetStore, useValue: { ships: signal([]) } },
        {
          provide: DiscoveryStore,
          useValue: { dataUnlocked: signal(true), factionsUnlocked: signal(true) },
        },
        { provide: OrderQueueStore, useValue: { activeShips: signal([]) } },
        { provide: AuthService, useValue: { logout: vi.fn() } },
        {
          provide: NavActivityService,
          useValue: {
            shipArrivedAlert: signal(false),
            contractExpiringAlert: signal(false),
            activeContracts: signal([]),
          },
        },
        { provide: SnackbarService, useValue: { show: vi.fn() } },
        { provide: LogbookDrawerService, useValue: { toggle: vi.fn() } },
        { provide: Router, useValue: { navigate: vi.fn() } },
      ],
    });
    service = TestBed.inject(NavCommandsService);
  });

  it('leaves hidden features out of the rail and the palette', () => {
    const routes = service.items().map((i) => i.route?.replace('/', ''));
    for (const hidden of HIDDEN_FEATURE_PATHS) expect(routes).not.toContain(hidden);

    const railIds = service.railSections().flatMap((s) => s.items.map((i) => i.id));
    expect(railIds).toEqual(
      expect.arrayContaining(['home', 'dashboard', 'systems', 'ships', 'contracts', 'leaderboard']),
    );
    expect(service.search('explorer').map((c) => c.id)).not.toContain('api');
    expect(service.search('codex').map((c) => c.id)).not.toContain('codex');
  });

  it('keeps action items without a route (systems, logout)', () => {
    const ids = service.items().map((i) => i.id);
    expect(ids).toContain('systems');
    expect(ids).toContain('logout');
  });

  it('uses English section labels', () => {
    expect(service.railSections().map((s) => s.label)).toEqual([
      'Ops',
      'Economy',
      'Exploration',
      'Meta',
    ]);
  });
});
